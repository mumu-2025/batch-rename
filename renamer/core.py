"""Core rename engine for batch-rename (standard library only).

Works on Windows and macOS, on the files directly inside one folder
(non-recursive), keeps every file's original extension, validates names
against both Windows and macOS rules, detects conflicts case-insensitively
and independent of Unicode normalization (NFC/NFD), renames in two phases so swaps never overwrite,
and keeps a persistent undo history in ``.batch_rename_undo.json``.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from pathlib import Path

UNDO_FILE = ".batch_rename_undo.json"
UNDO_VERSION = 1
TEMP_PREFIX = ".__wbr_tmp_"
# Older versions used this undo log name; it is still read and skipped.
LEGACY_UNDO_FILES = (".win_batch_rename_undo.json",)
# System metadata files that should never be renamed.
SYSTEM_FILES = {".ds_store", "thumbs.db", "desktop.ini", UNDO_FILE, *LEGACY_UNDO_FILES}

MODES = ("sequence", "replace", "affix", "template")
SORTS = ("name", "mtime", "ext", "size")
CASES = ("keep", "lower", "upper", "title")
SPACE_MODES = ("keep", "underscore", "dash")

FORBIDDEN_CHARS = '<>:"/\\|?*'
RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_TOKEN_RE = re.compile(r"\{(name|ext|n|date|today)(?::(0?\d{1,2}))?\}")


class RenameError(Exception):
    """Raised for invalid options or unsafe operations."""


@dataclass
class RenameOptions:
    mode: str = "sequence"
    extensions: str = ""            # e.g. ".jpg, .png" ; empty = all
    sort_by: str = "name"           # name | mtime | ext | size
    descending: bool = False
    # sequence
    prefix: str = ""
    separator: str = "_"
    start: int = 1
    step: int = 1
    padding: int = 3
    keep_original: bool = False
    group_by_stem: bool = False
    # replace
    find: str = ""
    replace: str = ""
    use_regex: bool = False
    case_sensitive: bool = True
    # affix
    add_prefix: str = ""
    add_suffix: str = ""
    # template
    template: str = "{name}"
    # post-processing (all modes)
    case_mode: str = "keep"         # keep | lower | upper | title
    trim_spaces: bool = False
    collapse_spaces: bool = False
    space_mode: str = "keep"        # keep | underscore | dash
    # conflicts
    auto_fix_conflicts: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "RenameOptions":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class PlanItem:
    old: str
    new: str
    status: str = "ok"   # ok | unchanged | fixed | conflict | invalid
    note: str = ""

    @property
    def changed(self) -> bool:
        return self.old != self.new


@dataclass
class Plan:
    folder: Path
    items: list[PlanItem] = field(default_factory=list)

    @property
    def change_count(self) -> int:
        return sum(1 for i in self.items if i.changed and i.status in ("ok", "fixed"))

    @property
    def problems(self) -> list[PlanItem]:
        return [i for i in self.items if i.status in ("conflict", "invalid")]

    @property
    def executable(self) -> bool:
        return not self.problems and self.change_count > 0


def _key(name: str) -> str:
    """Comparison key for file names.

    Windows and default macOS volumes compare names case-insensitively, and
    macOS may store accented or Chinese names in decomposed form (NFD), so
    names are normalized to NFC first and then case-folded.
    """
    return unicodedata.normalize("NFC", name).casefold()


def split_name(filename: str) -> tuple[str, str]:
    """Split into (stem, extension) keeping the last extension only.

    Dot-files such as ``.gitignore`` are treated as having no extension.
    """
    if filename.startswith(".") and filename.count(".") == 1:
        return filename, ""
    stem, ext = os.path.splitext(filename)
    if not stem:
        return filename, ""
    return stem, ext


def natural_key(text: str):
    parts = re.split(r"(\d+)", text)
    # Match \d and int(): circled digits and superscripts are text, not decimal digits.
    return [(1, int(p), "") if p.isdecimal() else (0, 0, p.lower()) for p in parts]


def parse_extensions(text: str) -> set[str]:
    result = set()
    for tok in re.split(r"[,;，；\s]+", text or ""):
        tok = tok.strip().lstrip("*")
        if not tok:
            continue
        if not tok.startswith("."):
            tok = "." + tok
        result.add(tok.lower())
    return result


def validate_filename(name: str) -> str | None:
    """Return an error code if *name* is not valid on both Windows and macOS.

    The macOS forbidden characters ':' and '/' are part of the Windows
    forbidden set, and Windows reserved device names are rejected too, so a
    name accepted here is safe on both systems.
    """
    if not name or not name.strip():
        return "empty"
    if any(ch in FORBIDDEN_CHARS for ch in name):
        return "forbidden_char"
    if any(ord(ch) < 32 for ch in name):
        return "forbidden_char"
    if name[-1] in " .":
        return "trailing"
    stem, _ = split_name(name)
    if not stem.strip():
        return "empty"
    if stem.split(".")[0].strip().upper() in RESERVED_NAMES or stem.upper() in RESERVED_NAMES:
        return "reserved"
    if len(name) > 255:
        return "too_long"
    return None


def list_files(folder: Path, extensions: str = "") -> list[Path]:
    exts = parse_extensions(extensions)
    files = []
    for p in folder.iterdir():
        if not p.is_file():
            continue
        if _key(p.name) in {_key(n) for n in SYSTEM_FILES} or p.name.startswith(TEMP_PREFIX):
            continue
        if exts and split_name(p.name)[1].lower() not in exts:
            continue
        files.append(p)
    return files


def sort_files(files: list[Path], sort_by: str = "name", descending: bool = False) -> list[Path]:
    if sort_by not in SORTS:
        raise RenameError(f"unknown sort: {sort_by}")

    def key(p: Path):
        st = p.stat()
        name_key = natural_key(p.name)
        if sort_by == "mtime":
            return (st.st_mtime, name_key)
        if sort_by == "size":
            return (st.st_size, name_key)
        if sort_by == "ext":
            return (split_name(p.name)[1].lower(), name_key)
        return (name_key,)

    return sorted(files, key=key, reverse=descending)


def _numbers_for(files: list[Path], opts: RenameOptions) -> list[int]:
    numbers: list[int] = []
    groups: dict[str, int] = {}
    counter = 0
    for p in files:
        if opts.group_by_stem:
            stem_key = _key(split_name(p.name)[0])
            if stem_key not in groups:
                groups[stem_key] = opts.start + counter * opts.step
                counter += 1
            numbers.append(groups[stem_key])
        else:
            numbers.append(opts.start + counter * opts.step)
            counter += 1
    return numbers


def _format_number(n: int, padding: int) -> str:
    return str(n).zfill(max(0, padding)) if n >= 0 else "-" + str(-n).zfill(max(0, padding))


def _render_template(template: str, path: Path, number: int, today: str) -> str:
    stem, ext = split_name(path.name)
    date = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y%m%d")

    def repl(m: re.Match) -> str:
        token, width = m.group(1), m.group(2)
        if token == "name":
            return stem
        if token == "ext":
            return ext[1:] if ext else ""
        if token == "n":
            w = int(width[1:]) if width and width.startswith("0") else int(width or 0)
            return _format_number(number, w)
        if token == "date":
            return date
        return today

    leftover = _TOKEN_RE.sub("", template)
    unknown = re.search(r"\{[^{}]*\}", leftover)
    if unknown:
        raise RenameError(f"unknown template token: {unknown.group(0)}")
    return _TOKEN_RE.sub(repl, template)


def _post_process(stem: str, opts: RenameOptions) -> str:
    if opts.trim_spaces:
        stem = stem.strip()
    if opts.collapse_spaces:
        stem = re.sub(r"\s+", " ", stem)
    if opts.space_mode == "underscore":
        stem = stem.replace(" ", "_")
    elif opts.space_mode == "dash":
        stem = stem.replace(" ", "-")
    if opts.case_mode == "lower":
        stem = stem.lower()
    elif opts.case_mode == "upper":
        stem = stem.upper()
    elif opts.case_mode == "title":
        stem = stem.title()
    return stem


def _check_options(opts: RenameOptions) -> None:
    if opts.mode not in MODES:
        raise RenameError(f"unknown mode: {opts.mode}")
    if opts.case_mode not in CASES:
        raise RenameError(f"unknown case mode: {opts.case_mode}")
    if opts.space_mode not in SPACE_MODES:
        raise RenameError(f"unknown space mode: {opts.space_mode}")
    if opts.mode in ("sequence", "template") and opts.step == 0:
        raise RenameError("step must not be 0")
    if opts.padding < 0:
        raise RenameError("padding must be >= 0")
    if opts.mode == "replace":
        if opts.find == "":
            raise RenameError("find text is empty")
        if opts.use_regex:
            try:
                re.compile(opts.find)
            except re.error as exc:
                raise RenameError(f"invalid regex: {exc}") from exc
    if opts.mode == "template" and not opts.template.strip():
        raise RenameError("template is empty")


def _new_stem(path: Path, number: int, opts: RenameOptions, today: str,
              pattern: re.Pattern | None) -> str:
    stem, _ = split_name(path.name)
    if opts.mode == "sequence":
        num = _format_number(number, opts.padding)
        head = f"{opts.prefix}{opts.separator}{num}" if opts.prefix else num
        return f"{head}{opts.separator}{stem}" if opts.keep_original else head
    if opts.mode == "replace":
        if pattern is not None:
            return pattern.sub(opts.replace, stem)
        if opts.case_sensitive:
            return stem.replace(opts.find, opts.replace)
        return re.sub(re.escape(opts.find), lambda m: opts.replace, stem, flags=re.IGNORECASE)
    if opts.mode == "affix":
        return f"{opts.add_prefix}{stem}{opts.add_suffix}"
    return _render_template(opts.template, path, number, today)


def build_plan(folder: str | os.PathLike, opts: RenameOptions) -> Plan:
    """Compute the rename preview without touching any file."""
    folder = Path(folder)
    if not folder.is_dir():
        raise RenameError(f"folder not found: {folder}")
    _check_options(opts)

    files = sort_files(list_files(folder, opts.extensions), opts.sort_by, opts.descending)
    numbers = _numbers_for(files, opts)
    today = datetime.now().strftime("%Y%m%d")
    pattern = None
    if opts.mode == "replace" and opts.use_regex:
        flags = 0 if opts.case_sensitive else re.IGNORECASE
        pattern = re.compile(opts.find, flags)

    plan = Plan(folder=folder)
    for p, n in zip(files, numbers):
        _, ext = split_name(p.name)
        stem = _post_process(_new_stem(p, n, opts, today, pattern), opts)
        item = PlanItem(old=p.name, new=stem + ext)
        if not stem.strip():
            item.status, item.note = "invalid", "empty"
        plan.items.append(item)

    _validate_and_resolve(plan, opts)
    return plan


def _validate_and_resolve(plan: Plan, opts: RenameOptions) -> None:
    folder = plan.folder
    selected = {_key(i.old) for i in plan.items}
    # Entries that stay in the folder and are not part of this batch: other
    # files, files excluded by the extension filter, sub-folders, undo log.
    untouched = {_key(e.name) for e in folder.iterdir() if _key(e.name) not in selected}

    for item in plan.items:
        if item.status == "invalid":
            continue
        err = validate_filename(item.new)
        if err:
            item.status, item.note = "invalid", err

    if opts.auto_fix_conflicts:
        used = set(untouched)
        for it in plan.items:
            if it.status == "invalid" or _key(it.new) == _key(it.old):
                used.add(_key(it.new))
        for it in plan.items:
            if it.status == "invalid" or _key(it.new) == _key(it.old):
                continue
            k = _key(it.new)
            if k in used:
                stem, ext = split_name(it.new)
                idx = 1
                cand = f"{stem}_{idx}{ext}"
                while _key(cand) in used or _key(cand) in selected:
                    idx += 1
                    cand = f"{stem}_{idx}{ext}"
                it.new = cand
                it.status, it.note = "fixed", "auto_fixed"
                err = validate_filename(it.new)
                if err:
                    it.status, it.note = "invalid", err
            used.add(_key(it.new))

    occ: dict[str, int] = {}
    for it in plan.items:
        occ[_key(it.new)] = occ.get(_key(it.new), 0) + 1
    for it in plan.items:
        if it.status == "invalid":
            continue
        k = _key(it.new)
        if occ.get(k, 0) > 1:
            it.status, it.note = "conflict", "duplicate_target"
        elif k in untouched:
            it.status, it.note = "conflict", "exists"
        elif it.status != "fixed":
            it.status = "ok" if it.changed else "unchanged"


def _two_phase(folder: Path, pairs: list[tuple[str, str]]) -> None:
    """Rename old->new safely even for swaps, cycles and case-only changes."""
    staged: list[tuple[Path, str, str]] = []
    try:
        for old, new in pairs:
            tmp = folder / f"{TEMP_PREFIX}{uuid.uuid4().hex}"
            os.rename(folder / old, tmp)
            staged.append((tmp, old, new))
    except OSError:
        for tmp, old, _ in staged:
            os.rename(tmp, folder / old)
        raise
    done: list[tuple[Path, str, str]] = []
    try:
        for tmp, old, new in staged:
            os.rename(tmp, folder / new)
            done.append((tmp, old, new))
    except OSError:
        for tmp, old, new in done:
            os.rename(folder / new, tmp)
        for tmp, old, _ in staged:
            os.rename(tmp, folder / old)
        raise


def _undo_path(folder: Path) -> Path:
    """Current undo log, or the legacy one if only that exists."""
    path = folder / UNDO_FILE
    if not path.exists():
        for legacy in LEGACY_UNDO_FILES:
            if (folder / legacy).exists():
                return folder / legacy
    return path


def load_history(folder: str | os.PathLike) -> list[dict]:
    path = _undo_path(Path(folder))
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return []
    try:
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise RenameError(f"cannot read undo log: {exc}") from exc
    return data.get("batches", []) if isinstance(data, dict) else []


def _save_history(folder: Path, batches: list[dict]) -> None:
    path = folder / UNDO_FILE
    for legacy in LEGACY_UNDO_FILES:
        if (folder / legacy).exists():
            (folder / legacy).unlink()
    if not batches:
        if path.exists():
            path.unlink()
        return
    payload = {"version": UNDO_VERSION, "batches": batches}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def execute_plan(plan: Plan) -> int:
    """Apply a plan. Returns the number of renamed files."""
    if plan.problems:
        raise RenameError("plan has conflicts or invalid names")
    pairs = [(i.old, i.new) for i in plan.items if i.changed]
    if not pairs:
        return 0
    folder = plan.folder
    for old, _ in pairs:
        if not (folder / old).exists():
            raise RenameError(f"file disappeared: {old}")
    history = load_history(folder)
    _two_phase(folder, pairs)
    history.append({
        "time": datetime.now().isoformat(timespec="seconds"),
        "renames": [{"from": o, "to": n} for o, n in pairs],
    })
    _save_history(folder, history)
    return len(pairs)


def undo_last_rename(folder: str | os.PathLike) -> int:
    """Roll back the most recent batch. Returns the number of restored files."""
    folder = Path(folder)
    history = load_history(folder)
    if not history:
        raise RenameError("nothing to undo")
    renames = history[-1].get("renames", [])
    present = {_key(e.name): e.name for e in folder.iterdir()}
    batch_targets = {_key(r["to"]) for r in renames}
    pairs: list[tuple[str, str]] = []
    for r in renames:
        src, dst = r["to"], r["from"]
        if _key(src) not in present:
            raise RenameError(f"cannot undo, file missing: {src}")
        if _key(dst) in present and _key(dst) not in batch_targets and _key(dst) != _key(src):
            raise RenameError(f"cannot undo, name already taken: {dst}")
        pairs.append((present[_key(src)], dst))
    if len({_key(d) for _, d in pairs}) != len(pairs):
        raise RenameError("cannot undo, duplicate restore names")
    _two_phase(folder, pairs)
    history.pop()
    _save_history(folder, history)
    return len(pairs)


def save_preset(path: str | os.PathLike, opts: RenameOptions) -> None:
    Path(path).write_text(json.dumps(opts.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")


def load_preset(path: str | os.PathLike) -> RenameOptions:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RenameError(f"cannot read preset: {exc}") from exc
    if not isinstance(data, dict):
        raise RenameError("preset must be a JSON object")
    return RenameOptions.from_dict(data)

import json
import os
import time
from datetime import datetime
from pathlib import Path

import pytest

from renamer import cli
from renamer.core import (
    UNDO_FILE, RenameError, RenameOptions, build_plan, execute_plan,
    list_files, load_history, load_preset, natural_key, parse_extensions,
    save_preset, sort_files, split_name, undo_last_rename, validate_filename,
)


def make(folder: Path, names, content=None):
    for i, n in enumerate(names):
        p = folder / n
        p.write_text((content or {}).get(n, f"content-{n}"), encoding="utf-8")
    return folder


def names(folder: Path):
    return sorted(p.name for p in folder.iterdir() if p.name != UNDO_FILE)


def mapping(plan):
    return {i.old: i.new for i in plan.items}


def statuses(plan):
    return {i.old: i.status for i in plan.items}


# ---------------------------------------------------------------- listing
def test_mixed_formats_keep_extensions(tmp_path):
    make(tmp_path, ["a.jpg", "b.png", "c.pdf", "d.docx", "e.mp4", "f.srt"])
    plan = build_plan(tmp_path, RenameOptions(prefix="F"))
    m = mapping(plan)
    assert len(m) == 6
    for old, new in m.items():
        assert split_name(old)[1] == split_name(new)[1]
    assert sorted(m.values()) == ["F_001.jpg", "F_002.png", "F_003.pdf", "F_004.docx", "F_005.mp4", "F_006.srt"]


def test_skips_subfolders_and_undo_log(tmp_path):
    make(tmp_path, ["a.txt"])
    (tmp_path / UNDO_FILE).write_text("", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "inner.txt").write_text("x")
    assert [p.name for p in list_files(tmp_path)] == ["a.txt"]
    execute_plan(build_plan(tmp_path, RenameOptions(prefix="X")))
    assert (tmp_path / "sub" / "inner.txt").exists()
    assert (tmp_path / "X_001.txt").exists()


def test_extension_filter_parsing():
    assert parse_extensions(".jpg, .png, .pdf") == {".jpg", ".png", ".pdf"}
    assert parse_extensions("jpg png") == {".jpg", ".png"}
    assert parse_extensions("JPG；*.png") == {".jpg", ".png"}
    assert parse_extensions("") == set()


def test_extension_filter_applies(tmp_path):
    make(tmp_path, ["a.jpg", "b.PNG", "c.pdf", "d.txt"])
    plan = build_plan(tmp_path, RenameOptions(prefix="P", extensions="jpg, .png"))
    assert set(mapping(plan)) == {"a.jpg", "b.PNG"}
    assert mapping(plan)["b.PNG"] == "P_002.PNG"


def test_dotfile_has_no_extension():
    assert split_name(".gitignore") == (".gitignore", "")
    assert split_name("archive.tar.gz") == ("archive.tar", ".gz")


# ---------------------------------------------------------------- sorting
def test_natural_sort():
    xs = ["10.jpg", "2.jpg", "1.jpg", "a10", "a9"]
    assert sorted(xs, key=natural_key) == ["1.jpg", "2.jpg", "10.jpg", "a9", "a10"]


def test_natural_sort_unicode_digits():
    for prefix in ("①", "²", "镜头", "①-"):
        xs = [prefix + "10.png", prefix + "2.png"]
        assert sorted(xs, key=natural_key) == xs[::-1]
    assert natural_key("镜头０２.png") == natural_key("镜头2.png")


@pytest.mark.parametrize("order", ["name", "mtime", "ext", "size"])
def test_circled_prefix_paired_preview(tmp_path, order):
    files = ["①10.mp4", "①10.srt", "①2.mp4", "①2.srt"]
    for name in files:
        path = tmp_path / name
        path.touch()
        os.utime(path, (1700000000, 1700000000))
    plan = build_plan(tmp_path, RenameOptions(prefix="PV", group_by_stem=True, sort_by=order))
    assert plan.executable
    assert mapping(plan) == {
        "①2.mp4": "PV_001.mp4", "①2.srt": "PV_001.srt",
        "①10.mp4": "PV_002.mp4", "①10.srt": "PV_002.srt",
    }
    assert names(tmp_path) == sorted(files)


def test_sort_options(tmp_path):
    make(tmp_path, ["b.txt", "a.jpg", "c.png"])
    now = time.time()
    os.utime(tmp_path / "b.txt", (now - 100, now - 100))
    os.utime(tmp_path / "a.jpg", (now - 50, now - 50))
    os.utime(tmp_path / "c.png", (now, now))
    (tmp_path / "c.png").write_text("x" * 100)
    files = list_files(tmp_path)
    assert [p.name for p in sort_files(files, "mtime")] == ["b.txt", "a.jpg", "c.png"]
    assert [p.name for p in sort_files(files, "ext")] == ["a.jpg", "c.png", "b.txt"]
    assert [p.name for p in sort_files(files, "size")][-1] == "c.png"
    assert [p.name for p in sort_files(files, "name", descending=True)] == ["c.png", "b.txt", "a.jpg"]
    with pytest.raises(RenameError):
        sort_files(files, "bogus")


# ---------------------------------------------------------------- sequence
def test_sequence_options(tmp_path):
    make(tmp_path, ["x.txt", "y.txt"])
    plan = build_plan(tmp_path, RenameOptions(prefix="IMG", separator="-", start=5, step=5, padding=2))
    assert mapping(plan) == {"x.txt": "IMG-05.txt", "y.txt": "IMG-10.txt"}
    plan = build_plan(tmp_path, RenameOptions(keep_original=True))
    assert mapping(plan) == {"x.txt": "001_x.txt", "y.txt": "002_y.txt"}


def test_sequence_bad_step(tmp_path):
    make(tmp_path, ["x.txt"])
    with pytest.raises(RenameError):
        build_plan(tmp_path, RenameOptions(step=0))


def test_group_by_stem_pairs_formats(tmp_path):
    make(tmp_path, ["demo.mp4", "demo.srt", "IMG_001.jpg", "IMG_001.raw", "zz.txt"])
    plan = build_plan(tmp_path, RenameOptions(prefix="V", group_by_stem=True))
    m = mapping(plan)
    assert m["demo.mp4"] == "V_001.mp4" and m["demo.srt"] == "V_001.srt"
    assert m["IMG_001.jpg"] == "V_002.jpg" and m["IMG_001.raw"] == "V_002.raw"
    assert m["zz.txt"] == "V_003.txt"
    assert plan.executable


def test_group_by_stem_case_insensitive(tmp_path):
    make(tmp_path, ["Movie.MKV", "movie.ass"])
    m = mapping(build_plan(tmp_path, RenameOptions(group_by_stem=True)))
    assert m == {"Movie.MKV": "001.MKV", "movie.ass": "001.ass"}


def test_group_by_stem_with_template(tmp_path):
    make(tmp_path, ["a.mp4", "a.srt", "b.mp4"])
    m = mapping(build_plan(tmp_path, RenameOptions(mode="template", template="clip{n}", group_by_stem=True)))
    assert m == {"a.mp4": "clip1.mp4", "a.srt": "clip1.srt", "b.mp4": "clip2.mp4"}


# ---------------------------------------------------------------- replace
def test_replace_plain(tmp_path):
    make(tmp_path, ["IMG_old name.jpg", "old.pdf"])
    m = mapping(build_plan(tmp_path, RenameOptions(mode="replace", find="old", replace="new")))
    assert m == {"IMG_old name.jpg": "IMG_new name.jpg", "old.pdf": "new.pdf"}


def test_replace_case_insensitive(tmp_path):
    make(tmp_path, ["Photo_COPY.jpg", "copy.png"])
    opts = RenameOptions(mode="replace", find="copy", replace="x", case_sensitive=False)
    m = mapping(build_plan(tmp_path, opts))
    assert m == {"Photo_COPY.jpg": "Photo_x.jpg", "copy.png": "x.png"}
    m = mapping(build_plan(tmp_path, RenameOptions(mode="replace", find="copy", replace="x")))
    assert m["Photo_COPY.jpg"] == "Photo_COPY.jpg"


def test_replace_regex(tmp_path):
    make(tmp_path, ["2024-01-report.docx", "2024-02-report.docx"])
    opts = RenameOptions(mode="replace", find=r"^(\d{4})-(\d{2})-", replace=r"\2月_", use_regex=True)
    m = mapping(build_plan(tmp_path, opts))
    assert m == {"2024-01-report.docx": "01月_report.docx", "2024-02-report.docx": "02月_report.docx"}


def test_replace_does_not_touch_extension(tmp_path):
    make(tmp_path, ["txt.txt"])
    m = mapping(build_plan(tmp_path, RenameOptions(mode="replace", find="txt", replace="doc")))
    assert m == {"txt.txt": "doc.txt"}


def test_replace_errors(tmp_path):
    make(tmp_path, ["a.txt"])
    with pytest.raises(RenameError):
        build_plan(tmp_path, RenameOptions(mode="replace", find=""))
    with pytest.raises(RenameError):
        build_plan(tmp_path, RenameOptions(mode="replace", find="(", use_regex=True))


# ---------------------------------------------------------------- affix
def test_affix(tmp_path):
    make(tmp_path, ["report.pdf", "photo.jpg"])
    m = mapping(build_plan(tmp_path, RenameOptions(mode="affix", add_prefix="2026_", add_suffix="_final")))
    assert m == {"report.pdf": "2026_report_final.pdf", "photo.jpg": "2026_photo_final.jpg"}


# ---------------------------------------------------------------- template
def test_template_tokens(tmp_path):
    make(tmp_path, ["a.jpg", "b.PNG"])
    ts = datetime(2025, 3, 4, 12, 0).timestamp()
    for n in ("a.jpg", "b.PNG"):
        os.utime(tmp_path / n, (ts, ts))
    today = datetime.now().strftime("%Y%m%d")
    m = mapping(build_plan(tmp_path, RenameOptions(mode="template", template="{date}-{n:03}-{name}-{ext}")))
    assert m == {"a.jpg": "20250304-001-a-jpg.jpg", "b.PNG": "20250304-002-b-PNG.PNG"}
    m = mapping(build_plan(tmp_path, RenameOptions(mode="template", template="{today}_{n}")))
    assert m == {"a.jpg": f"{today}_1.jpg", "b.PNG": f"{today}_2.PNG"}
    m = mapping(build_plan(tmp_path, RenameOptions(mode="template", template="x{n:02}", start=9)))
    assert m == {"a.jpg": "x09.jpg", "b.PNG": "x10.PNG"}


def test_template_unknown_token(tmp_path):
    make(tmp_path, ["a.jpg"])
    with pytest.raises(RenameError):
        build_plan(tmp_path, RenameOptions(mode="template", template="{foo}"))
    with pytest.raises(RenameError):
        build_plan(tmp_path, RenameOptions(mode="template", template="  "))


# ---------------------------------------------------------------- cleanup
def test_case_conversion(tmp_path):
    make(tmp_path, ["hello WORLD.txt", "abc.JPG"])
    base = dict(mode="affix")
    assert mapping(build_plan(tmp_path, RenameOptions(**base, case_mode="lower"))) == {
        "hello WORLD.txt": "hello world.txt", "abc.JPG": "abc.JPG"}
    assert mapping(build_plan(tmp_path, RenameOptions(**base, case_mode="upper")))["abc.JPG"] == "ABC.JPG"
    assert mapping(build_plan(tmp_path, RenameOptions(**base, case_mode="title")))["hello WORLD.txt"] == "Hello World.txt"


def test_space_cleanup(tmp_path):
    make(tmp_path, ["  my   file .txt"])
    base = dict(mode="affix")
    assert mapping(build_plan(tmp_path, RenameOptions(**base, trim_spaces=True)))["  my   file .txt"] == "my   file.txt"
    assert mapping(build_plan(tmp_path, RenameOptions(**base, collapse_spaces=True)))["  my   file .txt"] == " my file .txt"
    m = mapping(build_plan(tmp_path, RenameOptions(**base, trim_spaces=True, collapse_spaces=True, space_mode="underscore")))
    assert m["  my   file .txt"] == "my_file.txt"
    m = mapping(build_plan(tmp_path, RenameOptions(**base, trim_spaces=True, collapse_spaces=True, space_mode="dash")))
    assert m["  my   file .txt"] == "my-file.txt"


# ---------------------------------------------------------------- validation
PARAMS = ["a<b.txt", "a>b.txt", "a:b.txt", 'a"b.txt', "a|b.txt", "a?b.txt", "a*b.txt", "a\\b.txt"]


def test_forbidden_characters():
    for n in ["a<b.txt", "a>b.txt", "a:b.txt", 'a"b.txt', "a|b.txt", "a?b.txt", "a*b.txt", "a" + chr(92) + "b.txt", "a/b.txt", "a\tb.txt"]:
        assert validate_filename(n) == "forbidden_char", n
    assert validate_filename("正常文件.txt") is None


def test_trailing_empty_reserved():
    assert validate_filename("abc.") == "trailing"
    assert validate_filename("abc ") == "trailing"
    assert validate_filename("") == "empty"
    assert validate_filename("   ") == "empty"
    for n in ["CON", "con.txt", "PRN.pdf", "AUX", "NUL.jpg", "COM1.txt", "com9", "LPT1.doc", "lpt9"]:
        assert validate_filename(n) == "reserved", n
    assert validate_filename("COM10.txt") is None
    assert validate_filename("CONSOLE.txt") is None


def test_invalid_marked_in_plan(tmp_path):
    make(tmp_path, ["a.txt", "b.txt"])
    plan = build_plan(tmp_path, RenameOptions(mode="affix", add_prefix="x?"))
    assert set(statuses(plan).values()) == {"invalid"}
    assert not plan.executable
    with pytest.raises(RenameError):
        execute_plan(plan)
    plan = build_plan(tmp_path, RenameOptions(mode="replace", find="a", replace="CON"))
    assert statuses(plan)["a.txt"] == "invalid"
    plan = build_plan(tmp_path, RenameOptions(mode="replace", find="a", replace=""))
    # "a.txt" -> ".txt" is not allowed
    assert statuses(plan)["a.txt"] == "invalid"


# ---------------------------------------------------------------- conflicts
def test_duplicate_targets_case_insensitive(tmp_path):
    make(tmp_path, ["a.txt", "b.txt"])
    plan = build_plan(tmp_path, RenameOptions(mode="template", template="Same"))
    assert statuses(plan) == {"a.txt": "conflict", "b.txt": "conflict"}
    make(tmp_path, ["c.txt"])
    plan = build_plan(tmp_path, RenameOptions(mode="replace", find="c", replace="A", extensions="txt"))
    # "c" -> "A" makes A.txt, which equals a.txt ignoring case: both are flagged
    assert statuses(plan)["c.txt"] == "conflict" and statuses(plan)["a.txt"] == "conflict"
    assert statuses(plan)["b.txt"] == "unchanged"


def test_conflict_with_untouched_file(tmp_path):
    make(tmp_path, ["a.jpg", "keep.png"])
    # keep.png is filtered out, so it is untouched; target keep.png collides case-insensitively
    plan = build_plan(tmp_path, RenameOptions(mode="template", template="KEEP", extensions="jpg"))
    plan.items[0].new = "KEEP.png"
    from renamer.core import _validate_and_resolve
    plan.items[0].status = "ok"
    _validate_and_resolve(plan, RenameOptions())
    assert plan.items[0].status == "conflict" and plan.items[0].note == "exists"


def test_conflict_with_subfolder_name(tmp_path):
    make(tmp_path, ["a.txt"])
    (tmp_path / "target.txt").mkdir()
    plan = build_plan(tmp_path, RenameOptions(mode="template", template="Target"))
    assert plan.items[0].status == "conflict"


def test_chain_rename_is_not_conflict(tmp_path):
    make(tmp_path, ["1.txt", "2.txt"], {"1.txt": "one", "2.txt": "two"})
    plan = build_plan(tmp_path, RenameOptions(mode="template", template="{n}", start=2))
    assert mapping(plan) == {"1.txt": "2.txt", "2.txt": "3.txt"}
    assert plan.executable
    execute_plan(plan)
    assert (tmp_path / "2.txt").read_text() == "one"
    assert (tmp_path / "3.txt").read_text() == "two"


def test_auto_fix_conflicts(tmp_path):
    make(tmp_path, ["a.txt", "b.txt", "same_1.txt"])
    plan = build_plan(tmp_path, RenameOptions(mode="template", template="same", auto_fix_conflicts=True,
                                              extensions=""))
    m = mapping(plan)
    vals = [m["a.txt"], m["b.txt"]]
    assert len({v.lower() for v in vals} | {"same_1.txt"}) == 3
    assert m["same_1.txt"].startswith("same")
    assert plan.executable
    execute_plan(plan)
    assert (tmp_path / m["same_1.txt"]).read_text() == "content-same_1.txt"
    assert len(names(tmp_path)) == 3


def test_auto_fix_with_untouched(tmp_path):
    make(tmp_path, ["a.jpg", "new.png"])
    plan = build_plan(tmp_path, RenameOptions(mode="affix", add_prefix="", extensions="jpg", auto_fix_conflicts=True))
    # no change -> unchanged
    assert plan.items[0].status == "unchanged"
    plan = build_plan(tmp_path, RenameOptions(mode="template", template="zz", auto_fix_conflicts=True))
    assert plan.executable


# ---------------------------------------------------------------- execution
def test_swap_rename(tmp_path):
    make(tmp_path, ["1.jpg", "2.jpg"], {"1.jpg": "one", "2.jpg": "two"})
    plan = build_plan(tmp_path, RenameOptions(mode="replace", find="1", replace="TMP"))
    # do a real swap via regex on the stem
    plan = build_plan(tmp_path, RenameOptions(mode="replace", use_regex=True, find=r"^(1|2)$",
                                              replace=r"X"))
    # manual swap plan
    from renamer.core import Plan, PlanItem
    p = Plan(folder=tmp_path, items=[PlanItem("1.jpg", "2.jpg", "ok"), PlanItem("2.jpg", "1.jpg", "ok")])
    assert execute_plan(p) == 2
    assert (tmp_path / "1.jpg").read_text() == "two"
    assert (tmp_path / "2.jpg").read_text() == "one"
    assert not any(n.startswith(".__wbr_tmp_") for n in os.listdir(tmp_path))
    assert undo_last_rename(tmp_path) == 2
    assert (tmp_path / "1.jpg").read_text() == "one"
    assert (tmp_path / "2.jpg").read_text() == "two"


def test_undo_history_multiple(tmp_path):
    make(tmp_path, ["a.txt", "b.txt"])
    execute_plan(build_plan(tmp_path, RenameOptions(prefix="A")))
    assert names(tmp_path) == ["A_001.txt", "A_002.txt"]
    execute_plan(build_plan(tmp_path, RenameOptions(mode="affix", add_suffix="_x")))
    assert names(tmp_path) == ["A_001_x.txt", "A_002_x.txt"]
    assert len(load_history(tmp_path)) == 2
    data = json.loads((tmp_path / UNDO_FILE).read_text(encoding="utf-8"))
    assert data["version"] == 1
    undo_last_rename(tmp_path)
    assert names(tmp_path) == ["A_001.txt", "A_002.txt"]
    undo_last_rename(tmp_path)
    assert names(tmp_path) == ["a.txt", "b.txt"]
    assert not (tmp_path / UNDO_FILE).exists()
    with pytest.raises(RenameError):
        undo_last_rename(tmp_path)


def test_undo_conflict_refuses(tmp_path):
    make(tmp_path, ["a.txt"])
    execute_plan(build_plan(tmp_path, RenameOptions(prefix="N")))
    (tmp_path / "a.txt").write_text("intruder")
    with pytest.raises(RenameError):
        undo_last_rename(tmp_path)
    assert (tmp_path / "a.txt").read_text() == "intruder"
    assert (tmp_path / "N_001.txt").exists()
    assert len(load_history(tmp_path)) == 1


def test_undo_missing_file_refuses(tmp_path):
    make(tmp_path, ["a.txt"])
    execute_plan(build_plan(tmp_path, RenameOptions(prefix="N")))
    (tmp_path / "N_001.txt").unlink()
    with pytest.raises(RenameError):
        undo_last_rename(tmp_path)


def test_presets_roundtrip(tmp_path):
    opts = RenameOptions(mode="template", template="{n:02}_{name}", group_by_stem=True, case_mode="lower")
    p = tmp_path / "preset.json"
    save_preset(p, opts)
    assert load_preset(p) == opts
    (tmp_path / "bad.json").write_text("not json")
    with pytest.raises(RenameError):
        load_preset(tmp_path / "bad.json")


def test_missing_folder(tmp_path):
    with pytest.raises(RenameError):
        build_plan(tmp_path / "nope", RenameOptions())


# ---------------------------------------------------------------- CLI
def test_cli_dry_run_and_execute(tmp_path, capsys):
    make(tmp_path, ["b.mp4", "b.srt", "a.txt"])
    rc = cli.main(["--folder", str(tmp_path), "--prefix", "M", "--group-by-stem", "--dry-run"])
    assert rc == 0
    assert names(tmp_path) == ["a.txt", "b.mp4", "b.srt"]
    rc = cli.main(["--folder", str(tmp_path), "--prefix", "M", "--group-by-stem", "-y"])
    assert rc == 0
    assert names(tmp_path) == ["M_001.txt", "M_002.mp4", "M_002.srt"]
    assert cli.main(["--folder", str(tmp_path), "--history"]) == 0
    assert cli.main(["--folder", str(tmp_path), "--undo"]) == 0
    assert names(tmp_path) == ["a.txt", "b.mp4", "b.srt"]
    assert cli.main(["--folder", str(tmp_path), "--undo"]) == 2


def test_cli_conflict_exit_code(tmp_path):
    make(tmp_path, ["a.txt", "b.txt"])
    rc = cli.main(["--folder", str(tmp_path), "--mode", "template", "--template", "x", "-y"])
    assert rc == 1
    assert names(tmp_path) == ["a.txt", "b.txt"]


def test_cli_preset(tmp_path):
    make(tmp_path, ["a.txt"])
    preset = tmp_path.parent / "p.json"
    assert cli.main(["--folder", str(tmp_path), "--prefix", "Q", "--save-preset", str(preset), "--dry-run"]) == 0
    assert load_preset(preset).prefix == "Q"
    assert cli.main(["--folder", str(tmp_path), "--preset", str(preset), "-y"]) == 0
    assert names(tmp_path) == ["Q_001.txt"]


# ------------------------------------------------------- Windows + macOS
import os as _os
import stat as _stat
import unicodedata
from pathlib import Path as _Path

ROOT = _Path(__file__).resolve().parent.parent


def test_skip_macos_and_windows_system_files(tmp_path):
    make(tmp_path, ["a.txt", ".DS_Store", "Thumbs.db", "desktop.ini", ".batch_rename_undo.json",
                    ".win_batch_rename_undo.json"])
    assert [p.name for p in list_files(tmp_path)] == ["a.txt"]


def test_nfc_nfd_conflict_detection(tmp_path):
    nfc = unicodedata.normalize("NFC", "café.txt")
    nfd = unicodedata.normalize("NFD", "café.txt")
    assert nfc != nfd
    make(tmp_path, ["a.txt", nfd])
    # rename a.txt -> NFC "café.txt": same name as the existing NFD file on macOS
    from renamer.core import Plan, PlanItem, _validate_and_resolve
    plan = Plan(folder=tmp_path, items=[PlanItem("a.txt", nfc)])
    _validate_and_resolve(plan, RenameOptions())
    assert plan.items[0].status == "conflict"


def test_nfc_nfd_duplicate_targets(tmp_path):
    nfc = unicodedata.normalize("NFC", "简历")
    nfd = unicodedata.normalize("NFD", "简历")
    make(tmp_path, ["a.txt", "b.txt"])
    from renamer.core import Plan, PlanItem, _validate_and_resolve
    plan = Plan(folder=tmp_path, items=[PlanItem("a.txt", nfc + ".txt"), PlanItem("b.txt", nfd + ".txt")])
    _validate_and_resolve(plan, RenameOptions())
    assert [i.status for i in plan.items] == ["conflict", "conflict"]


def test_nfc_nfd_group_by_stem(tmp_path):
    stem_nfc = unicodedata.normalize("NFC", "视频é")
    stem_nfd = unicodedata.normalize("NFD", "视频é")
    make(tmp_path, [stem_nfc + ".mp4", stem_nfd + ".srt", "z.txt"])
    plan = build_plan(tmp_path, RenameOptions(prefix="G", group_by_stem=True))
    nums = {split_name(i.new)[0] for i in plan.items if not i.old.startswith("z")}
    assert len(nums) == 1
    assert plan.executable


def test_macos_forbidden_characters():
    assert validate_filename("a:b.txt") == "forbidden_char"
    assert validate_filename("a/b.txt") == "forbidden_char"


def test_legacy_undo_log_is_read_and_migrated(tmp_path):
    make(tmp_path, ["a.txt"])
    execute_plan(build_plan(tmp_path, RenameOptions(prefix="L")))
    (tmp_path / UNDO_FILE).rename(tmp_path / ".win_batch_rename_undo.json")
    assert len(load_history(tmp_path)) == 1
    assert undo_last_rename(tmp_path) == 1
    assert (tmp_path / "a.txt").exists()
    assert not (tmp_path / ".win_batch_rename_undo.json").exists()
    execute_plan(build_plan(tmp_path, RenameOptions(prefix="L")))
    assert (tmp_path / ".batch_rename_undo.json").exists()


def test_mac_launcher_exists_and_is_executable():
    p = ROOT / "start_mac.command"
    assert p.is_file()
    data = p.read_bytes()
    assert b"\r\n" not in data
    assert data.startswith(b"#!/bin/bash")
    if _os.name != "nt":
        assert p.stat().st_mode & _stat.S_IXUSR


def test_no_old_repo_name_in_docs():
    for name in ("README.md", "README.zh.md", "README.en.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "win-batch-rename" not in text, name
        assert ".win_batch_rename_undo.json" not in text, name

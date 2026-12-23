"""Command-line interface for win-batch-rename."""
from __future__ import annotations

import argparse
import sys

from .core import (
    CASES, MODES, SORTS, SPACE_MODES, RenameError, RenameOptions,
    build_plan, execute_plan, load_history, load_preset, save_preset,
    undo_last_rename,
)

STATUS_TEXT = {
    "ok": "rename / 将重命名",
    "unchanged": "unchanged / 不变",
    "fixed": "auto-fixed / 冲突已自动加后缀",
    "conflict": "CONFLICT / 冲突",
    "invalid": "INVALID / 不合法",
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m renamer",
        description="Batch rename files of many formats in one folder. / 同一文件夹内多格式文件批量重命名。",
    )
    p.add_argument("--folder", "-d", help="target folder / 目标文件夹")
    p.add_argument("--mode", "-m", choices=MODES, default="sequence")
    p.add_argument("--ext", default="", help='extension filter, e.g. ".jpg, .png" / 扩展名过滤')
    p.add_argument("--sort", choices=SORTS, default="name")
    p.add_argument("--desc", action="store_true", help="descending sort / 倒序")
    # sequence
    p.add_argument("--prefix", default="")
    p.add_argument("--separator", default="_")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--padding", type=int, default=3)
    p.add_argument("--keep-original", action="store_true")
    p.add_argument("--group-by-stem", action="store_true",
                   help="same stem, different formats share one number / 同名不同格式共用序号")
    # replace
    p.add_argument("--find", default="")
    p.add_argument("--replace", default="")
    p.add_argument("--regex", action="store_true")
    p.add_argument("--ignore-case", action="store_true")
    # affix
    p.add_argument("--add-prefix", default="")
    p.add_argument("--add-suffix", default="")
    # template
    p.add_argument("--template", default="{name}",
                   help="tokens: {name} {n} {n:03} {date} {today} {ext}")
    # cleanup
    p.add_argument("--case", choices=CASES, default="keep")
    p.add_argument("--trim", action="store_true")
    p.add_argument("--collapse-spaces", action="store_true")
    p.add_argument("--spaces", choices=SPACE_MODES, default="keep")
    p.add_argument("--auto-fix-conflicts", action="store_true")
    # presets
    p.add_argument("--preset", help="load options from a preset JSON / 从预设 JSON 载入")
    p.add_argument("--save-preset", help="save the options to a preset JSON / 保存为预设 JSON")
    # actions
    p.add_argument("--dry-run", action="store_true", help="preview only / 只预览")
    p.add_argument("--yes", "-y", action="store_true", help="do not ask for confirmation / 不再确认")
    p.add_argument("--undo", action="store_true", help="undo the last rename / 撤销上次重命名")
    p.add_argument("--history", action="store_true", help="show undo history / 查看撤销记录")
    p.add_argument("--gui", action="store_true", help="open the GUI / 打开图形界面")
    return p


def options_from_args(a: argparse.Namespace) -> RenameOptions:
    base = load_preset(a.preset).to_dict() if a.preset else {}
    explicit = {
        "mode": a.mode, "extensions": a.ext, "sort_by": a.sort, "descending": a.desc,
        "prefix": a.prefix, "separator": a.separator, "start": a.start, "step": a.step,
        "padding": a.padding, "keep_original": a.keep_original, "group_by_stem": a.group_by_stem,
        "find": a.find, "replace": a.replace, "use_regex": a.regex,
        "case_sensitive": not a.ignore_case,
        "add_prefix": a.add_prefix, "add_suffix": a.add_suffix, "template": a.template,
        "case_mode": a.case, "trim_spaces": a.trim, "collapse_spaces": a.collapse_spaces,
        "space_mode": a.spaces, "auto_fix_conflicts": a.auto_fix_conflicts,
    }
    defaults = RenameOptions().to_dict()
    merged = dict(defaults)
    merged.update(base)
    for k, v in explicit.items():
        if v != defaults[k]:
            merged[k] = v
    return RenameOptions.from_dict(merged)


def print_plan(plan) -> None:
    w_old = max([len(i.old) for i in plan.items] + [len("Original / 原文件名")])
    w_new = max([len(i.new) for i in plan.items] + [len("New / 新文件名")])
    print(f"{'Original / 原文件名'.ljust(w_old)}  {'New / 新文件名'.ljust(w_new)}  Status / 状态")
    for i in plan.items:
        note = f" ({i.note})" if i.note else ""
        print(f"{i.old.ljust(w_old)}  {i.new.ljust(w_new)}  {STATUS_TEXT[i.status]}{note}")
    print(f"\n{len(plan.items)} files, {plan.change_count} to rename, "
          f"{len(plan.problems)} problems / 共 {len(plan.items)} 个文件，"
          f"将重命名 {plan.change_count} 个，问题 {len(plan.problems)} 个")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = build_parser()
    a = parser.parse_args(argv)
    if a.gui or not argv:
        from .gui import run_gui
        run_gui()
        return 0
    if not a.folder:
        parser.error("--folder is required / 需要指定 --folder")
    try:
        if a.history:
            hist = load_history(a.folder)
            if not hist:
                print("No undo history. / 没有撤销记录。")
            for idx, b in enumerate(hist, 1):
                print(f"[{idx}] {b.get('time', '')}  {len(b.get('renames', []))} files")
            return 0
        if a.undo:
            n = undo_last_rename(a.folder)
            print(f"Undone, restored {n} files. / 已撤销，恢复 {n} 个文件。")
            return 0
        opts = options_from_args(a)
        if a.save_preset:
            save_preset(a.save_preset, opts)
            print(f"Preset saved: {a.save_preset} / 预设已保存")
        plan = build_plan(a.folder, opts)
        print_plan(plan)
        if a.dry_run:
            return 1 if plan.problems else 0
        if plan.problems:
            print("Not renamed: conflicts or invalid names. / 未执行：存在冲突或不合法名称。")
            return 1
        if plan.change_count == 0:
            print("Nothing to rename. / 没有需要重命名的文件。")
            return 0
        if not a.yes:
            try:
                ans = input(f"Rename {plan.change_count} files? [y/N] / 确定重命名 {plan.change_count} 个文件吗？")
            except EOFError:
                ans = ""
            if ans.strip().lower() not in ("y", "yes"):
                print("Cancelled. / 已取消。")
                return 0
        n = execute_plan(plan)
        print(f"Renamed {n} files. / 已重命名 {n} 个文件。")
        return 0
    except (RenameError, OSError) as exc:
        print(f"Error / 出错: {exc}", file=sys.stderr)
        return 2

"""Tkinter GUI for batch-rename (bilingual, Chinese by default)."""
from __future__ import annotations

import re
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .core import (
    RenameError, RenameOptions, build_plan, execute_plan, load_history,
    load_preset, save_preset, undo_last_rename,
)

TEXT = {
    "zh": {
        "title": "批量重命名工具（Windows / macOS）",
        "lang": "中文 / English",
        "folder": "文件夹：", "browse": "选择…", "browse_title": "选择文件夹", "refresh": "预览",
        "ext": "扩展名过滤：", "ext_hint": "留空=全部格式，例如 .jpg, .png, .pdf",
        "sort": "排序：", "desc": "倒序",
        "sort_name": "名称（自然排序）", "sort_mtime": "修改时间", "sort_ext": "扩展名", "sort_size": "大小",
        "mode_sequence": "序号命名", "mode_replace": "查找替换", "mode_affix": "添加前后缀", "mode_template": "模板命名",
        "prefix": "前缀：", "sep": "分隔符：", "start": "起始编号：", "step": "步长：",
        "padding": "位数：", "keep_original": "保留原文件名",
        "group": "同名不同格式共用同一序号（如 a.mp4 + a.srt）",
        "find": "查找：", "replace": "替换为：", "regex": "使用正则表达式", "case_sensitive": "区分大小写",
        "add_prefix": "前缀：", "add_suffix": "后缀（扩展名前）：",
        "template": "模板：",
        "template_hint": "可用：{name} 原名  {n} 序号  {n:03} 补零序号  {date} 修改日期  {today} 今天  {ext} 扩展名",
        "quick": "快捷模板：",
        "post": "整理",
        "case": "大小写：", "case_keep": "不变", "case_lower": "小写", "case_upper": "大写", "case_title": "首字母大写",
        "trim": "去掉首尾空格", "collapse": "合并连续空格",
        "spaces": "空格处理：", "spaces_keep": "不变", "spaces_underscore": "换成 _", "spaces_dash": "换成 -",
        "autofix": "冲突时自动加 _1、_2",
        "col_old": "原文件名", "col_new": "新文件名", "col_status": "状态",
        "st_ok": "将重命名", "st_unchanged": "不变", "st_fixed": "冲突已自动加后缀",
        "st_conflict": "冲突", "st_invalid": "名称不合法",
        "duplicate_target": "多个文件会变成同一个名字", "exists": "文件夹里已有同名文件",
        "forbidden_char": "含 Windows / macOS 不允许的字符", "trailing": "以点或空格结尾", "empty": "文件名为空",
        "reserved": "Windows 保留名称", "too_long": "名称过长",
        "execute": "执行重命名", "undo": "撤销上次", "save_preset": "保存预设", "load_preset": "载入预设",
        "summary": "共 {total} 个文件，将重命名 {change} 个，问题 {bad} 个",
        "confirm": "确定要重命名 {n} 个文件吗？", "done": "已重命名 {n} 个文件。", "undone": "已撤销，恢复 {n} 个文件。",
        "nothing": "没有需要重命名的文件。", "problems": "有冲突或不合法的名称，请先处理（红色/橙色行）。",
        "no_folder": "请先选择文件夹。", "error": "出错了", "no_undo": "没有可撤销的记录。",
        "int_error": "{field}请输入整数。", "field_start": "起始编号", "field_step": "步长", "field_padding": "位数",
        "preset_save_title": "保存预设", "preset_load_title": "载入预设", "preset_saved": "预设已保存。",
    },
    "en": {
        "title": "Batch File Renamer (Windows / macOS)",
        "lang": "中文 / English",
        "folder": "Folder:", "browse": "Browse…", "browse_title": "Choose a folder", "refresh": "Preview",
        "ext": "Extensions:", "ext_hint": "Empty = all formats, e.g. .jpg, .png, .pdf",
        "sort": "Sort:", "desc": "Descending",
        "sort_name": "Name (natural)", "sort_mtime": "Modified time", "sort_ext": "Extension", "sort_size": "Size",
        "mode_sequence": "Sequence", "mode_replace": "Find & Replace", "mode_affix": "Prefix / Suffix", "mode_template": "Template",
        "prefix": "Prefix:", "sep": "Separator:", "start": "Start:", "step": "Step:",
        "padding": "Digits:", "keep_original": "Keep original name",
        "group": "Same name, different formats share one number (e.g. a.mp4 + a.srt)",
        "find": "Find:", "replace": "Replace with:", "regex": "Use regular expression", "case_sensitive": "Case sensitive",
        "add_prefix": "Prefix:", "add_suffix": "Suffix (before extension):",
        "template": "Template:",
        "template_hint": "Tokens: {name} original  {n} number  {n:03} padded  {date} modified date  {today} today  {ext} extension",
        "quick": "Quick templates:",
        "post": "Cleanup",
        "case": "Case:", "case_keep": "Keep", "case_lower": "lower", "case_upper": "UPPER", "case_title": "Title",
        "trim": "Trim spaces", "collapse": "Collapse spaces",
        "spaces": "Spaces:", "spaces_keep": "Keep", "spaces_underscore": "to _", "spaces_dash": "to -",
        "autofix": "Auto-add _1, _2 on conflicts",
        "col_old": "Original name", "col_new": "New name", "col_status": "Status",
        "st_ok": "Will rename", "st_unchanged": "Unchanged", "st_fixed": "Conflict auto-fixed",
        "st_conflict": "Conflict", "st_invalid": "Invalid name",
        "duplicate_target": "Several files would get the same name", "exists": "A file with this name already exists",
        "forbidden_char": "Contains a character not allowed on Windows / macOS", "trailing": "Ends with a dot or space", "empty": "Empty name",
        "reserved": "Reserved Windows name", "too_long": "Name too long",
        "execute": "Rename", "undo": "Undo last", "save_preset": "Save preset", "load_preset": "Load preset",
        "summary": "{total} files, {change} to rename, {bad} problems",
        "confirm": "Rename {n} files?", "done": "Renamed {n} files.", "undone": "Undone, restored {n} files.",
        "nothing": "Nothing to rename.", "problems": "There are conflicts or invalid names (red/orange rows).",
        "no_folder": "Please choose a folder first.", "error": "Error", "no_undo": "Nothing to undo.",
        "int_error": "{field} must be an integer.", "field_start": "Start", "field_step": "Step", "field_padding": "Digits",
        "preset_save_title": "Save preset", "preset_load_title": "Load preset", "preset_saved": "Preset saved.",
    },
}

MODES = ("sequence", "replace", "affix", "template")
SORTS = ("name", "mtime", "ext", "size")
CASES = ("keep", "lower", "upper", "title")
SPACES = ("keep", "underscore", "dash")
QUICK_TEMPLATES = ("{n:03}_{name}", "{date}_{n:03}", "{today}_{name}", "{name}_{date}")

# Core error messages are English; map them to the current GUI language.
ERROR_PATTERNS = [
    (r"^unknown sort: (.*)$", "未知的排序方式：{0}", "Unknown sort: {0}"),
    (r"^unknown template token: (.*)$", "模板里有不认识的占位符：{0}", "Unknown template token: {0}"),
    (r"^unknown mode: (.*)$", "未知的改名方式：{0}", "Unknown mode: {0}"),
    (r"^unknown case mode: (.*)$", "未知的大小写选项：{0}", "Unknown case mode: {0}"),
    (r"^unknown space mode: (.*)$", "未知的空格处理选项：{0}", "Unknown space option: {0}"),
    (r"^step must not be 0$", "步长不能为 0。", "Step must not be 0."),
    (r"^padding must be >= 0$", "位数不能小于 0。", "Digits must be 0 or more."),
    (r"^find text is empty$", "请填写要查找的内容。", "Please enter the text to find."),
    (r"^invalid regex: (.*)$", "正则表达式不正确：{0}", "Invalid regular expression: {0}"),
    (r"^template is empty$", "请填写模板。", "Template is empty."),
    (r"^folder not found: (.*)$", "找不到文件夹：{0}", "Folder not found: {0}"),
    (r"^cannot read undo log: (.*)$", "无法读取撤销记录：{0}", "Cannot read the undo log: {0}"),
    (r"^plan has conflicts or invalid names$", "有冲突或不合法的名称，未执行。", "There are conflicts or invalid names."),
    (r"^file disappeared: (.*)$", "文件已不存在：{0}", "File no longer exists: {0}"),
    (r"^nothing to undo$", "没有可撤销的记录。", "Nothing to undo."),
    (r"^cannot undo, file missing: (.*)$", "无法撤销，文件已不存在：{0}", "Cannot undo, file missing: {0}"),
    (r"^cannot undo, name already taken: (.*)$", "无法撤销，原文件名已被占用：{0}", "Cannot undo, name already taken: {0}"),
    (r"^cannot undo, duplicate restore names$", "无法撤销，恢复后会有重名。", "Cannot undo, duplicate restore names."),
    (r"^cannot read preset: (.*)$", "无法读取预设：{0}", "Cannot read the preset: {0}"),
    (r"^preset must be a JSON object$", "预设文件格式不正确。", "Preset must be a JSON object."),
]


STATUS_COLORS = {
    "ok": "#0a7d28", "unchanged": "#777777", "fixed": "#b36b00",
    "conflict": "#c00000", "invalid": "#c00000",
}


def pick_font(root: tk.Misc) -> str:
    try:
        from tkinter import font as tkfont
        fams = set(tkfont.families(root))
    except Exception:
        fams = set()
    if sys.platform == "darwin":
        candidates = ("PingFang SC", "Hiragino Sans GB", "Helvetica Neue")
    elif sys.platform.startswith("win"):
        candidates = ("Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑")
    else:
        candidates = ("Noto Sans CJK SC", "WenQuanYi Micro Hei", "PingFang SC", "Microsoft YaHei UI")
    for name in candidates:
        if name in fams:
            return name
    return "TkDefaultFont"


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.lang = "zh"
        self.plan = None
        self.family = pick_font(root)
        self._init_vars()
        self._build()
        self.refresh()

    def err(self, exc: BaseException) -> str:
        msg = str(exc)
        if msg in (self.t("int_error").format(field=self.t("field_" + k)) for k in ("start", "step", "padding")):
            return msg
        if isinstance(exc, RenameError):
            for pat, zh, en in ERROR_PATTERNS:
                m = re.match(pat, msg)
                if m:
                    return (zh if self.lang == "zh" else en).format(*m.groups())
        prefix = "系统错误：" if self.lang == "zh" else "System error: "
        return prefix + msg

    def t(self, key: str) -> str:
        return TEXT[self.lang].get(key, key)

    def _init_vars(self):
        d = RenameOptions()
        v = self.v = {}
        v["folder"] = tk.StringVar()
        v["extensions"] = tk.StringVar(value=d.extensions)
        v["sort_by"] = tk.StringVar(value=d.sort_by)
        v["descending"] = tk.BooleanVar(value=d.descending)
        v["mode"] = tk.StringVar(value=d.mode)
        for k in ("prefix", "separator", "find", "replace", "add_prefix", "add_suffix", "template"):
            v[k] = tk.StringVar(value=getattr(d, k))
        for k in ("start", "step", "padding"):
            v[k] = tk.StringVar(value=str(getattr(d, k)))
        for k in ("keep_original", "group_by_stem", "use_regex", "case_sensitive",
                  "trim_spaces", "collapse_spaces", "auto_fix_conflicts"):
            v[k] = tk.BooleanVar(value=getattr(d, k))
        v["case_mode"] = tk.StringVar(value=d.case_mode)
        v["space_mode"] = tk.StringVar(value=d.space_mode)
        self._suspend = False
        for var in v.values():
            var.trace_add("write", lambda *_: self.refresh())

    # ---------------------------------------------------------------- UI
    def _build(self):
        for w in self.root.winfo_children():
            w.destroy()
        t = self.t
        f = (self.family, 10)
        style = ttk.Style(self.root)
        for s in (".", "TLabel", "TButton", "TCheckbutton", "TRadiobutton", "TEntry", "TCombobox", "Treeview", "Treeview.Heading", "TLabelframe.Label"):
            style.configure(s, font=f)
        self.root.title(t("title"))
        self.root.minsize(860, 600)

        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text=t("folder")).grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.v["folder"]).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(top, text=t("browse"), command=self.browse).grid(row=0, column=2)
        ttk.Button(top, text=t("lang"), command=self.toggle_lang).grid(row=0, column=3, padx=(8, 0))
        ttk.Label(top, text=t("ext")).grid(row=1, column=0, sticky="w", pady=(6, 0))
        extf = ttk.Frame(top)
        extf.grid(row=1, column=1, sticky="ew", pady=(6, 0))
        ttk.Entry(extf, textvariable=self.v["extensions"], width=28).pack(side="left", padx=4)
        ttk.Label(extf, text=t("ext_hint"), foreground="#666").pack(side="left")
        sf = ttk.Frame(top)
        sf.grid(row=1, column=2, columnspan=2, sticky="e", pady=(6, 0))
        ttk.Label(sf, text=t("sort")).pack(side="left")
        self.sort_box = ttk.Combobox(sf, state="readonly", width=16,
                                     values=[t("sort_" + s) for s in SORTS])
        self.sort_box.current(SORTS.index(self.v["sort_by"].get()))
        self.sort_box.pack(side="left", padx=4)
        self.sort_box.bind("<<ComboboxSelected>>", lambda e: self.v["sort_by"].set(SORTS[self.sort_box.current()]))
        ttk.Checkbutton(sf, text=t("desc"), variable=self.v["descending"]).pack(side="left")
        top.columnconfigure(1, weight=1)

        modes = ttk.Frame(self.root, padding=(8, 0))
        modes.pack(fill="x")
        for m in MODES:
            ttk.Radiobutton(modes, text=t("mode_" + m), value=m, variable=self.v["mode"],
                            command=self._show_mode).pack(side="left", padx=(0, 12))

        self.mode_area = ttk.Frame(self.root, padding=8)
        self.mode_area.pack(fill="x")
        self.mode_frames = {m: self._mode_frame(m) for m in MODES}
        self._show_mode()

        post = ttk.LabelFrame(self.root, text=t("post"), padding=6)
        post.pack(fill="x", padx=8)
        ttk.Label(post, text=t("case")).pack(side="left")
        self.case_box = ttk.Combobox(post, state="readonly", width=10, values=[t("case_" + c) for c in CASES])
        self.case_box.current(CASES.index(self.v["case_mode"].get()))
        self.case_box.pack(side="left", padx=4)
        self.case_box.bind("<<ComboboxSelected>>", lambda e: self.v["case_mode"].set(CASES[self.case_box.current()]))
        ttk.Checkbutton(post, text=t("trim"), variable=self.v["trim_spaces"]).pack(side="left", padx=6)
        ttk.Checkbutton(post, text=t("collapse"), variable=self.v["collapse_spaces"]).pack(side="left", padx=6)
        ttk.Label(post, text=t("spaces")).pack(side="left", padx=(8, 0))
        self.space_box = ttk.Combobox(post, state="readonly", width=10, values=[t("spaces_" + s) for s in SPACES])
        self.space_box.current(SPACES.index(self.v["space_mode"].get()))
        self.space_box.pack(side="left", padx=4)
        self.space_box.bind("<<ComboboxSelected>>", lambda e: self.v["space_mode"].set(SPACES[self.space_box.current()]))
        ttk.Checkbutton(post, text=t("autofix"), variable=self.v["auto_fix_conflicts"]).pack(side="left", padx=10)

        table = ttk.Frame(self.root, padding=8)
        table.pack(fill="both", expand=True)
        cols = ("old", "new", "status")
        self.tree = ttk.Treeview(table, columns=cols, show="headings", selectmode="browse")
        for c, w in zip(cols, (300, 300, 220)):
            self.tree.heading(c, text=t("col_" + c))
            self.tree.column(c, width=w, anchor="w")
        vsb = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        for st, color in STATUS_COLORS.items():
            self.tree.tag_configure(st, foreground=color)

        bottom = ttk.Frame(self.root, padding=8)
        bottom.pack(fill="x")
        self.status = ttk.Label(bottom, text="")
        self.status.pack(side="left")
        ttk.Button(bottom, text=t("undo"), command=self.undo).pack(side="right", padx=4)
        ttk.Button(bottom, text=t("execute"), command=self.execute).pack(side="right", padx=4)
        ttk.Button(bottom, text=t("refresh"), command=self.refresh).pack(side="right", padx=4)
        ttk.Button(bottom, text=t("load_preset"), command=self.load_preset).pack(side="right", padx=4)
        ttk.Button(bottom, text=t("save_preset"), command=self.save_preset).pack(side="right", padx=4)

    def _mode_frame(self, mode: str) -> ttk.Frame:
        t = self.t
        fr = ttk.Frame(self.mode_area)
        v = self.v

        def lab(text, r, c):
            ttk.Label(fr, text=text).grid(row=r, column=c, sticky="w", padx=(0, 2), pady=2)

        def ent(key, r, c, w=12):
            ttk.Entry(fr, textvariable=v[key], width=w).grid(row=r, column=c, sticky="w", padx=(0, 10), pady=2)

        if mode == "sequence":
            lab(t("prefix"), 0, 0); ent("prefix", 0, 1, 16)
            lab(t("sep"), 0, 2); ent("separator", 0, 3, 4)
            lab(t("start"), 0, 4); ent("start", 0, 5, 6)
            lab(t("step"), 0, 6); ent("step", 0, 7, 6)
            lab(t("padding"), 0, 8); ent("padding", 0, 9, 4)
            ttk.Checkbutton(fr, text=t("keep_original"), variable=v["keep_original"]).grid(row=1, column=0, columnspan=3, sticky="w")
            ttk.Checkbutton(fr, text=t("group"), variable=v["group_by_stem"]).grid(row=1, column=3, columnspan=7, sticky="w")
        elif mode == "replace":
            lab(t("find"), 0, 0); ent("find", 0, 1, 24)
            lab(t("replace"), 0, 2); ent("replace", 0, 3, 24)
            ttk.Checkbutton(fr, text=t("regex"), variable=v["use_regex"]).grid(row=1, column=1, sticky="w")
            ttk.Checkbutton(fr, text=t("case_sensitive"), variable=v["case_sensitive"]).grid(row=1, column=3, sticky="w")
        elif mode == "affix":
            lab(t("add_prefix"), 0, 0); ent("add_prefix", 0, 1, 20)
            lab(t("add_suffix"), 0, 2); ent("add_suffix", 0, 3, 20)
        else:
            lab(t("template"), 0, 0); ent("template", 0, 1, 30)
            ttk.Label(fr, text=t("template_hint"), foreground="#666").grid(row=0, column=2, columnspan=6, sticky="w")
            q = ttk.Frame(fr)
            q.grid(row=1, column=0, columnspan=8, sticky="w", pady=2)
            ttk.Label(q, text=t("quick")).pack(side="left")
            for tpl in QUICK_TEMPLATES:
                ttk.Button(q, text=tpl, width=14, command=lambda s=tpl: v["template"].set(s)).pack(side="left", padx=2)
            lab(t("start"), 2, 0); ent("start", 2, 1, 6)
            ttk.Checkbutton(fr, text=t("group"), variable=v["group_by_stem"]).grid(row=2, column=2, columnspan=6, sticky="w")
        return fr

    def _show_mode(self):
        for fr in self.mode_frames.values():
            fr.pack_forget()
        self.mode_frames[self.v["mode"].get()].pack(fill="x")
        self.refresh()

    def toggle_lang(self):
        self.lang = "en" if self.lang == "zh" else "zh"
        self._suspend = True
        self._build()
        self._suspend = False
        self.refresh()

    # ------------------------------------------------------------- logic
    def browse(self):
        d = filedialog.askdirectory(title=self.t("browse_title"))
        if d:
            self.v["folder"].set(d)

    def options(self) -> RenameOptions:
        v = self.v

        def num(key):
            try:
                return int(v[key].get().strip())
            except ValueError:
                raise RenameError(self.t("int_error").format(field=self.t("field_" + key)))

        return RenameOptions(
            mode=v["mode"].get(), extensions=v["extensions"].get(),
            sort_by=v["sort_by"].get(), descending=v["descending"].get(),
            prefix=v["prefix"].get(), separator=v["separator"].get(),
            start=num("start"), step=num("step"), padding=num("padding"),
            keep_original=v["keep_original"].get(), group_by_stem=v["group_by_stem"].get(),
            find=v["find"].get(), replace=v["replace"].get(),
            use_regex=v["use_regex"].get(), case_sensitive=v["case_sensitive"].get(),
            add_prefix=v["add_prefix"].get(), add_suffix=v["add_suffix"].get(),
            template=v["template"].get(), case_mode=v["case_mode"].get(),
            trim_spaces=v["trim_spaces"].get(), collapse_spaces=v["collapse_spaces"].get(),
            space_mode=v["space_mode"].get(), auto_fix_conflicts=v["auto_fix_conflicts"].get(),
        )

    def refresh(self):
        if self._suspend or not hasattr(self, "tree"):
            return
        self.tree.delete(*self.tree.get_children())
        self.plan = None
        folder = self.v["folder"].get().strip()
        if not folder:
            self.status.config(text=self.t("no_folder"))
            return
        try:
            self.plan = build_plan(folder, self.options())
        except (RenameError, OSError) as exc:
            self.status.config(text=f"{self.t('error')}: {self.err(exc)}")
            return
        for it in self.plan.items:
            label = self.t("st_" + it.status)
            if it.note and it.status in ("conflict", "invalid"):
                label += " - " + self.t(it.note)
            self.tree.insert("", "end", values=(it.old, it.new, label), tags=(it.status,))
        self.status.config(text=self.t("summary").format(
            total=len(self.plan.items), change=self.plan.change_count, bad=len(self.plan.problems)))

    def execute(self):
        self.refresh()
        if self.plan is None:
            messagebox.showwarning(self.t("title"), self.status.cget("text"))
            return
        if self.plan.problems:
            messagebox.showwarning(self.t("title"), self.t("problems"))
            return
        n = self.plan.change_count
        if n == 0:
            messagebox.showinfo(self.t("title"), self.t("nothing"))
            return
        if not messagebox.askyesno(self.t("title"), self.t("confirm").format(n=n)):
            return
        try:
            done = execute_plan(self.plan)
        except (RenameError, OSError) as exc:
            messagebox.showerror(self.t("error"), self.err(exc))
            return
        self.refresh()
        messagebox.showinfo(self.t("title"), self.t("done").format(n=done))

    def undo(self):
        folder = self.v["folder"].get().strip()
        if not folder or not Path(folder).is_dir():
            messagebox.showwarning(self.t("title"), self.t("no_folder"))
            return
        try:
            if not load_history(folder):
                messagebox.showinfo(self.t("title"), self.t("no_undo"))
                return
            n = undo_last_rename(folder)
        except (RenameError, OSError) as exc:
            messagebox.showerror(self.t("error"), self.err(exc))
            return
        self.refresh()
        messagebox.showinfo(self.t("title"), self.t("undone").format(n=n))

    def save_preset(self):
        try:
            opts = self.options()
        except RenameError as exc:
            messagebox.showerror(self.t("error"), self.err(exc))
            return
        p = filedialog.asksaveasfilename(title=self.t("preset_save_title"), defaultextension=".json", filetypes=[("JSON", "*.json")])
        if p:
            try:
                save_preset(p, opts)
            except OSError as exc:
                messagebox.showerror(self.t("error"), self.err(exc))
                return
            messagebox.showinfo(self.t("title"), self.t("preset_saved"))

    def load_preset(self):
        p = filedialog.askopenfilename(title=self.t("preset_load_title"), filetypes=[("JSON", "*.json")])
        if not p:
            return
        try:
            opts = load_preset(p)
        except RenameError as exc:
            messagebox.showerror(self.t("error"), self.err(exc))
            return
        self._suspend = True
        for k, val in opts.to_dict().items():
            if k in self.v:
                self.v[k].set(str(val) if isinstance(self.v[k], tk.StringVar) and not isinstance(val, bool) else val)
        self._suspend = False
        self._build_keep_lang()
        self.refresh()

    def _build_keep_lang(self):
        self._suspend = True
        self._build()
        self._suspend = False


def run_gui() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()

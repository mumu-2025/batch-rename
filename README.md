# batch-rename · 批量重命名工具（Windows / macOS）

**中文** · 一个简单的 Windows 和 macOS 通用工具，把同一个文件夹里多种格式的文件（图片、文档、视频、字幕等）批量改名，始终保留原扩展名。支持序号命名、查找替换（含正则）、添加前后缀、模板命名，同名不同格式可以共用序号，执行前有预览，支持撤销。零第三方依赖，只需 Python 3.10+。Windows 上双击 `start.bat`、macOS 上双击 `start_mac.command` 即可打开，界面可切换中文 / English。

**English** · A simple Windows and macOS tool for batch-renaming files of many formats in the same folder, always keeping each file's original extension. It offers sequence numbering, find & replace (with regex), prefix/suffix, and templates; files with the same name but different formats can share one number; every change is previewed and can be undone. No third-party dependencies, only Python 3.10+. Double-click `start.bat` on Windows or `start_mac.command` on macOS; the interface switches between 中文 and English.

- 中文详细说明 / Chinese guide: [README.zh.md](README.zh.md)
- English guide: [README.en.md](README.en.md)

## 快速开始 / Quick start

1. 下载并解压本仓库 / Download and unzip this repository.
2. Windows：双击 `start.bat`；macOS：双击 `start_mac.command` / Windows: double-click `start.bat`; macOS: double-click `start_mac.command`.
3. 选择文件夹 → 看预览 → 执行重命名 / Choose a folder → check the preview → rename.

项目地址 / Repository: https://github.com/mumu-2025/batch-rename · `git clone https://github.com/mumu-2025/batch-rename.git`

命令行 / Command line: `python -m renamer --folder "D:\photos" --prefix Trip --dry-run`

## 设计参考 / Design inspiration

参考了 / Inspired by [ayoisaiah/f2](https://github.com/ayoisaiah/f2)（冲突检查、自动解决冲突、撤销 / conflict checks, auto-resolution, undo）、PowerRename in [microsoft/PowerToys](https://github.com/microsoft/PowerToys)（预览、正则、大小写 / preview, regex, case）、[shenwei356/brename](https://github.com/shenwei356/brename)（Windows 不区分大小写的冲突检查、撤销、序号 / case-insensitive checks, undo, numbering）、[ismaelgv/rnr](https://github.com/ismaelgv/rnr)（正则与撤销 / regex and undo）、[cyhuajuan/FreeReNamer](https://github.com/cyhuajuan/FreeReNamer) 和 / and [ilgnefz/once_power](https://github.com/ilgnefz/once_power)（中文易用界面 / easy Chinese UI）。本工具把这些优点合成一个简单的 Windows / macOS 多格式工具，并加入「同名不同格式共用序号」。/ This tool combines these strengths into one simple Windows / macOS multi-format tool and adds shared numbering for same-name files of different formats.

## 测试情况 / Verification status

核心逻辑在 Linux 上用 `pytest` 测试全部通过；图形界面在 Linux 虚拟显示中操作过，但**尚未在真实 Windows 电脑和真实 macOS 电脑上测试**。
The core logic passed all `pytest` tests on Linux; the GUI was exercised in a virtual display on Linux, but it has **not yet been tested on a real Windows or a real macOS machine**.

## License

MIT © 2026 mumu-2025

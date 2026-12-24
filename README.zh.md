# 批量重命名工具（Windows / macOS，batch-rename）

一个简单的 Windows 和 macOS 通用小工具：把**同一个文件夹**里的多种格式文件（图片、文档、视频、字幕等）一次批量改名。不需要安装任何第三方库，只要有 Python 3.10 或更高版本（自带 Tkinter）即可。

[English guide](README.en.md) · [概览 / Overview](README.md)

## 功能

- 只处理所选文件夹里的文件，不进入子文件夹；自动跳过撤销记录文件 `.batch_rename_undo.json`。
- 多种格式混在一起也能改，**每个文件原来的扩展名始终保留**（如 `.jpg`、`.png`、`.pdf`、`.docx`、`.mp4`、`.srt`）。
- 扩展名过滤：留空表示全部格式；也可以写 `.jpg, .png, .pdf` 或 `jpg png`。
- 排序：名称（自然排序，`2.jpg` 排在 `10.jpg` 前面）、修改时间、扩展名、大小，可倒序。
- 四种改名方式：
  1. **序号命名**：前缀 + 分隔符 + 补零序号，可设置起始编号、步长、位数，也可以保留原文件名。
  2. **查找替换**：在扩展名前面的文件名里查找替换，支持普通文字或正则表达式，可选择是否区分大小写。
  3. **添加前后缀**：在扩展名前面的文件名上加前缀和/或后缀。
  4. **模板命名**：用占位符自由组合，见下文。
- **同名不同格式共用序号**：例如 `demo.mp4` 和 `demo.srt`、`IMG_001.jpg` 和 `IMG_001.raw` 会得到同一个序号，各自保留扩展名，配对不会被拆散。
- 整理选项：大小写（不变 / 小写 / 大写 / 首字母大写）、去掉首尾空格、合并连续空格、把空格换成 `_` 或 `-`。
- 实时预览表：原文件名、新文件名、状态，用颜色区分「将重命名 / 不变 / 冲突已自动加后缀 / 冲突 / 名称不合法」。
- 可把当前设置保存为 JSON 预设，之后再载入。
- 界面可一键切换 **中文 / English**，默认中文，字体优先使用系统中文字体：Windows 上是微软雅黑，macOS 上是苹方（PingFang SC）。

## 快速开始

项目地址：https://github.com/mumu-2025/batch-rename

    git clone https://github.com/mumu-2025/batch-rename.git

也可以在仓库页面点 Code → Download ZIP 下载并解压。

**Windows**

1. 双击 `start.bat`。
2. 如果电脑上没有 Python 3，窗口会用中英文提示去 https://www.python.org/downloads/ 安装 Python 3.10 或更高版本，安装时请勾选 “Add python.exe to PATH”。

也可以直接运行：`python -m renamer`（打开界面），或 `pythonw -m renamer`（不显示黑色命令行窗口）。

**macOS**

1. 双击 `start_mac.command`。
2. 如果提示没有权限，在「终端」里进入本文件夹，运行 `chmod +x start_mac.command` 后再双击。
3. 如果 macOS 提示「无法打开，因为无法验证开发者」或来自身份不明的开发者，请右键点 `start_mac.command`，选择「打开」，再确认打开。
4. 如果没有 Python 3，请到 https://www.python.org/downloads/macos/ 安装 Python 3.10 或更高版本（官方安装包自带 Tkinter）。如果 Python 是用 Homebrew 安装的，并且提示缺少 Tkinter，请运行 `brew install python-tk`。

也可以在「终端」里进入本文件夹，运行 `python3 -m renamer`。

打开后：点「选择…」选文件夹 → 选改名方式和设置 → 看预览 → 点「执行重命名」并确认数量。

## 改名方式和例子

| 方式 | 设置 | 原文件 | 新文件 |
| --- | --- | --- | --- |
| 序号命名 | 前缀 `Trip`，位数 3 | `a2.jpg`、`a10.jpg` | `Trip_001.jpg`、`Trip_002.jpg` |
| 序号命名 + 共用序号 | 前缀 `Trip`，勾选共用序号 | `b.mp4`、`b.srt` | `Trip_003.mp4`、`Trip_003.srt` |
| 序号命名 + 保留原名 | 不填前缀，勾选保留原文件名 | `photo.jpg` | `001_photo.jpg` |
| 查找替换 | 查找 `old`，替换为 `new` | `IMG_old.jpg` | `IMG_new.jpg` |
| 查找替换（正则） | 查找 `^(\d{4})-(\d{2})-`，替换为 `\2月_` | `2024-01-report.docx` | `01月_report.docx` |
| 添加前后缀 | 前缀 `2026_`，后缀 `_final` | `report.pdf` | `2026_report_final.pdf` |
| 模板命名 | `{n:03}_{name}` | `holiday.jpg` | `001_holiday.jpg` |
| 模板命名 | `{date}_{n:02}` | `a.png`（修改日期 2025-03-04） | `20250304_01.png` |

模板占位符：

- `{name}`：原文件名（不含扩展名）
- `{n}`：序号；`{n:03}`：补零到 3 位
- `{date}`：文件修改日期，格式 YYYYMMDD
- `{today}`：今天的日期，格式 YYYYMMDD
- `{ext}`：原扩展名（不带点），一般不需要写，因为扩展名会自动保留

界面上有四个快捷模板按钮，不用记占位符也能直接点。

## 安全与撤销

- 自动跳过系统文件 `.DS_Store`（macOS）、`Thumbs.db` 和 `desktop.ini`（Windows），不会给它们改名。
- 检查 Windows 和 macOS 都不允许的字符 `< > : " / \ | ? *`、以点或空格结尾、空文件名，以及 Windows 保留名称 `CON`、`PRN`、`AUX`、`NUL`、`COM1`–`COM9`、`LPT1`–`LPT9`。
- 冲突检查不区分大小写（Windows 和 macOS 默认都不区分大小写），并会先统一中文和重音字符的 Unicode 写法（NFC/NFD），所以 macOS 上看起来相同的文件名也能正确发现冲突和配对。包括多个文件改成同一个名字，以及和文件夹里不参与改名的文件或子文件夹重名。默认情况下，只要有冲突或不合法名称就**不执行**。
- 勾选「冲突时自动加 _1、_2」后，重名的文件会自动改成 `名字_1.ext`、`名字_2.ext`。
- 执行前会弹出确认框，显示将要重命名的文件数量。
- 采用两步改名（先改成临时名，再改成最终名），所以 `1.jpg` 和 `2.jpg` 互换名字这类情况也不会互相覆盖或失败。
- 每次执行后，会在该文件夹里保存撤销记录 `.batch_rename_undo.json`（会保留多次记录）。点「撤销上次」可一步步撤回；如果恢复时发现原名已被别的文件占用，会拒绝撤销，不会覆盖。这个记录文件可以在不需要时手动删除。

## 命令行用法

    python -m renamer --folder "D:\照片" --prefix Trip --group-by-stem --dry-run
    python -m renamer --folder "D:\照片" --prefix Trip --group-by-stem -y
    python -m renamer --folder "D:\文档" --mode replace --find old --replace new --ignore-case --dry-run
    python -m renamer --folder "D:\文档" --mode affix --add-prefix 2026_ --ext ".pdf, .docx" -y
    python -m renamer --folder "D:\视频" --mode template --template "{date}_{n:03}" --spaces underscore -y
    python -m renamer --folder "D:\照片" --undo
    python -m renamer --help

`--dry-run` 只预览不改名；`-y` 跳过确认；`--save-preset 文件.json` 和 `--preset 文件.json` 用来保存和载入预设；`--history` 查看撤销记录；`--gui` 打开图形界面。

## 设计参考

这个工具参考了 GitHub 上几个常见的批量重命名开源项目，把它们最实用的优点合进一个简单的 Windows / macOS 多格式工具：

- [ayoisaiah/f2](https://github.com/ayoisaiah/f2)：执行前严格检查冲突、可自动解决冲突、支持撤销。本工具采用了「先预览检查、默认遇冲突不执行、可选自动加 `_1`、`_2`」和撤销记录。
- [microsoft/PowerToys](https://github.com/microsoft/PowerToys) 里的 PowerRename：Windows 上的查找替换、正则、预览和大小写转换。本工具借鉴了它的预览和大小写整理。
- [shenwei356/brename](https://github.com/shenwei356/brename)：注意 Windows 文件系统不区分大小写，并支持撤销上一次操作，以及递增序号。
- [ismaelgv/rnr](https://github.com/ismaelgv/rnr)：正则替换和用记录文件撤销。
- [cyhuajuan/FreeReNamer](https://github.com/cyhuajuan/FreeReNamer)、[ilgnefz/once_power](https://github.com/ilgnefz/once_power)：中文界面、不用写正则也能完成常见改名的易用思路。

在这些基础上，本工具加上了针对多格式的「同名不同格式共用序号」，并保持界面简单、零第三方依赖，Windows 和 macOS 都能用。

## 测试情况（如实说明）

- 核心改名逻辑在 Linux 上用 `pytest` 测试，全部通过，覆盖多格式、扩展名过滤、自然排序、序号、共用序号、查找替换（普通和正则）、前后缀、模板占位符、大小写和空格整理、Windows 非法字符和保留名称、不区分大小写的冲突检查、自动加后缀、互换改名、多次撤销、跳过撤销记录文件和命令行。
- 图形界面在 Linux 的虚拟显示环境中打开并操作过（预览、执行、切换语言、撤销），macOS 启动脚本只在 Linux 上做了语法和缺少 Tkinter 时的提示检查，**还没有在真实的 Windows 电脑和真实的 macOS 电脑上测试过**。
- 运行测试：`python -m pytest`（pytest 需要另外安装，工具本身运行不需要）。

## 许可证

MIT License，见 [LICENSE](LICENSE)。

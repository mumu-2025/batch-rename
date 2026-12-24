#!/bin/bash
# macOS launcher: double-click in Finder to open the batch renamer.
cd "$(dirname "$0")" || exit 1

pause_end() {
    echo
    read -r -p "Press Enter to close / 按回车键关闭..." _
}

if ! command -v python3 >/dev/null 2>&1; then
    echo "[!] Python 3 was not found. Please install Python 3.10 or newer from"
    echo "    https://www.python.org/downloads/macos/ (the official installer includes Tkinter)."
    echo "[!] 没有找到 Python 3。请到 https://www.python.org/downloads/macos/"
    echo "    安装 Python 3.10 或更高版本（官方安装包自带 Tkinter）。"
    pause_end
    exit 1
fi

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "[!] Python 3 was found, but Tkinter (the GUI library) is missing."
    echo "    If you installed Python with Homebrew, run:  brew install python-tk"
    echo "    Or install Python from https://www.python.org/downloads/macos/"
    echo "[!] 找到了 Python 3，但缺少图形界面库 Tkinter。"
    echo "    如果 Python 是用 Homebrew 安装的，请运行：brew install python-tk"
    echo "    或者从 https://www.python.org/downloads/macos/ 安装官方 Python。"
    pause_end
    exit 1
fi

python3 -m renamer
status=$?
if [ $status -ne 0 ]; then
    echo "[!] The program exited with an error (code $status). / 程序出错退出（代码 $status）。"
    pause_end
fi
exit $status

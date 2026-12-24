"""Entry point: ``python -m renamer`` opens the GUI; arguments run the CLI."""
import sys

from .cli import main

if __name__ == "__main__":
    try:
        exit_code = main()
    except ImportError as exc:
        if "tkinter" in str(exc) or getattr(exc, "name", "") in ("tkinter", "_tkinter"):
            print("[!] Tkinter (the GUI library) is missing.", file=sys.stderr)
            print("    Windows: reinstall Python from https://www.python.org/downloads/ with Tcl/Tk.", file=sys.stderr)
            print("    macOS:   brew install python-tk, or install Python from https://www.python.org/downloads/macos/", file=sys.stderr)
            print("[!] 缺少图形界面库 Tkinter。", file=sys.stderr)
            print("    Windows：从 https://www.python.org/downloads/ 重新安装 Python，并勾选 Tcl/Tk。", file=sys.stderr)
            print("    macOS：  运行 brew install python-tk，或从 https://www.python.org/downloads/macos/ 安装官方 Python。", file=sys.stderr)
            exit_code = 1
        else:
            raise
    except Exception as exc:  # e.g. TclError when no display is available
        if type(exc).__name__ == "TclError":
            print(f"[!] Cannot open the window / 无法打开窗口: {exc}", file=sys.stderr)
            exit_code = 1
        else:
            raise
    sys.exit(exit_code)

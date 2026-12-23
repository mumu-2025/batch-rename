@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul

rem Prefer the Python launcher, then pythonw / python on PATH.
where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw -3 -m renamer
    exit /b 0
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw -m renamer
    exit /b 0
)
where python >nul 2>nul
if %errorlevel%==0 (
    python -m renamer
    exit /b %errorlevel%
)

echo.
echo [!] Python 3 was not found. Please install Python 3.10 or newer from
echo     https://www.python.org/downloads/ and tick "Add python.exe to PATH".
echo [!] 没有找到 Python 3。请到 https://www.python.org/downloads/ 安装
echo     Python 3.10 或更高版本，安装时勾选 "Add python.exe to PATH"。
echo.
pause
exit /b 1

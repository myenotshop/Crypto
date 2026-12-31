@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 (
  python.exe -I -B Collect.py
) else (
  py.exe -3 -I -B Collect.py
)
if errorlevel 1 echo Check Python 3.10+ with Tk. Read the error above.
pause

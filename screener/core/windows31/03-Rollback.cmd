@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 (
  python.exe -I -B Update.py --rollback
) else (
  py.exe -3 -I -B Update.py --rollback
)
if errorlevel 1 echo Check Python 3.10+ with Tk. Read the error above.
pause

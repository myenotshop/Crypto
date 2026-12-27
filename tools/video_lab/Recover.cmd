@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0" || goto failed
python.exe -I -B -X utf8 ".\check_bundle.py"
if errorlevel 1 (
    echo Check the extracted ZIP and Python 3.12.
    pause
    exit /b 2
)
if not exist ".\recover.py" goto failed
python.exe -X utf8 -c "import sys,tkinter;sys.exit(sys.version_info<(3,12))"
if errorlevel 1 goto python_error
python.exe -X utf8 ".\recover.py"
if errorlevel 1 goto failed
exit /b 0
:python_error
echo Нужен Python 3.12 с tkinter. Проверьте доступность python.exe.
pause
exit /b 2
:failed
echo Запуск прерван. Проверьте сообщение выше и распакуйте всю папку на локальный диск.
pause
exit /b 2

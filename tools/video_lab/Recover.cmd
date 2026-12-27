@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0" || goto failed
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

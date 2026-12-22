@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "ENVPATH=%LOCALAPPDATA%\DigashLocal\venv"
if exist "%ENVPATH%\Scripts\python.exe" goto ready
py -3 -m venv "%ENVPATH%" 2>nul || python -m venv "%ENVPATH%" || goto need
:ready
set "PY=%ENVPATH%\Scripts\python.exe"
"%PY%" -c "import sys; assert sys.version_info >= (3,10)" || goto need
"%PY%" -c "import playwright.sync_api, tzdata" 2>nul || "%PY%" -m pip install --disable-pip-version-check "playwright>=1.50,<2" tzdata || goto fail
if /i "%~1"=="pilot" goto pilot
"%PY%" -u collect.py %* || goto fail
goto end
:pilot
"%PY%" -u pilot.py || goto fail
goto end
:need
echo Install Python 3.10+ from https://www.python.org/downloads/windows/ and select Add to PATH.
goto end
:fail
echo Check the message above. Previously saved data stays in the data directory.
:end
pause

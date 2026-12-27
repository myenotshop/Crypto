@echo off
setlocal
cd /d "%~dp0" || exit /b 1
python.exe -I -B -X utf8 ".\check_bundle.py"
if errorlevel 1 (
    echo Check the extracted ZIP and Python 3.12.
    pause
    exit /b 2
)
for %%P in (python.exe ffmpeg.exe ffprobe.exe) do (
    where.exe %%P >nul 2>&1
    if errorlevel 1 (
        echo Missing %%P - see README.md
        pause
        exit /b 1
    )
)
python.exe -X utf8 ".\pilot.py" --open --clocks
if errorlevel 1 (
    echo Pilot failed - see README.md
    pause
    exit /b 1
)
pause

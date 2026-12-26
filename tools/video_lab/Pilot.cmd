@echo off
setlocal
cd /d "%~dp0" || exit /b 1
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

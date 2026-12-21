@echo off
rem SCR-001: local screener page. Close this window to stop the server.
rem Execution policy is set for this process only; system settings are not changed.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0tools\scr-001-serve.ps1" %*
if errorlevel 1 pause

@echo off
rem SCR-004: copy screener slice exports from Downloads into the data folder and build the summary.
rem Copies files only; nothing is deleted, no network, system settings are not changed.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0tools\scr-slices-collect.ps1" %*

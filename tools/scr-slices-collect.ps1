# SCR-004 · построить сводку срезов. Основной источник — данные\срезы\live\ (их пишет сам сервер Скринер.cmd);
# запасной — ручные выгрузки из папки «Загрузки» (кнопки на экране): они копируются в данные\срезы\.
# Копирует только файлы scr-slices-*.ndjson(.gz) и последний scr-002-journal*.json. Повторы ключей сводка убирает.
# Ничего не удаляет, в сеть не ходит, системные настройки не меняет.
# Запуск: двойной щелчок по Сводка-срезов.cmd или
#   powershell -NoProfile -ExecutionPolicy RemoteSigned -File tools\scr-slices-collect.ps1 [-Downloads <папка>] [-NoPause]
param(
    [string]$Downloads = '',
    [string]$Dest = '',
    [switch]$NoPause
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$dst = if ($Dest) { $Dest } else { Join-Path $repo 'данные\срезы' }
New-Item -ItemType Directory -Force -Path $dst | Out-Null

if (-not $Downloads) {
    try { $Downloads = (New-Object -ComObject Shell.Application).Namespace('shell:Downloads').Self.Path } catch { }
    if (-not $Downloads) { $Downloads = Join-Path $env:USERPROFILE 'Downloads' }
}
Write-Host "Папка загрузок: $Downloads"

$n = 0
Get-ChildItem -LiteralPath $Downloads -File -Filter 'scr-slices-*' -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '^scr-slices-.*\.ndjson(\.gz)?$' } | ForEach-Object {
        $target = Join-Path $dst $_.Name
        if (-not (Test-Path -LiteralPath $target)) { Copy-Item -LiteralPath $_.FullName -Destination $target; $n++ }
    }
Write-Host "Новых ручных выгрузок скопировано из «Загрузок»: $n"
$liveN = @(Get-ChildItem -LiteralPath (Join-Path $dst 'live') -File -Filter 'scr-slices-*.ndjson' -ErrorAction SilentlyContinue).Count
Write-Host "Файлов дня в данные\срезы\live (автосохранение): $liveN"

$journal = Get-ChildItem -LiteralPath $Downloads -File -Filter 'scr-002-journal*.json' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
$jArg = @()
if ($journal) {
    Copy-Item -LiteralPath $journal.FullName -Destination (Join-Path $dst 'scr-002-journal.json') -Force
    Write-Host "Журнал SCR-002: $($journal.Name) -> данные\срезы\scr-002-journal.json"
}
if (Test-Path -LiteralPath (Join-Path $dst 'scr-002-journal.json')) { $jArg = @('--journal', (Join-Path $dst 'scr-002-journal.json')) }

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py -or $py -like '*WindowsApps*') { $py = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python315\python.exe' }
if (-not (Test-Path -LiteralPath $py)) {
    Write-Host 'Python не найден: файлы скопированы, сводка не построена.'
} elseif (-not (Get-ChildItem -LiteralPath $dst -File -Filter 'scr-slices-*') -and
          -not (Get-ChildItem -LiteralPath (Join-Path $dst 'live') -File -Filter 'scr-slices-*' -ErrorAction SilentlyContinue)) {
    Write-Host 'Нет файлов срезов ни в данные\срезы\live, ни в данные\срезы. Откройте экран через Скринер.cmd в режиме «Открытые данные»: срезы сохранятся сами.'
} else {
    & $py -I (Join-Path $PSScriptRoot 'scr-slices-summary.py') $dst @jArg
    $md = Join-Path $dst 'сводка\сводка.md'
    if (Test-Path -LiteralPath $md) { Write-Host "Готово: $md" }
}
if (-not $NoPause) { Read-Host 'Нажмите Enter, чтобы закрыть окно' | Out-Null }

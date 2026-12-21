# Заглушка участницы диалога для проверки tools/dialog.ps1 без вызова моделей.
# Поведение по раундам: $env:STUB_L / $env:STUB_S, например "disagree,agree,agree".
# Значения: agree, disagree, limit, empty, hang, noitog, crash.
# Каждый полученный промпт сохраняется в $env:STUB_LOG\<who>-<n>.txt.
param([Parameter(Mandatory = $true)][string]$Who)
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $utf8
[Console]::OutputEncoding = $utf8
$prompt = [Console]::In.ReadToEnd()

$round = 0
if ($prompt -match 'Раунд (\d) из 0–2') { $round = [int]$Matches[1] }
$replyId = if ($prompt -match 'Реплика: (\S+)\.') { $Matches[1] } else { '?' }

if ($env:STUB_LOG) {
    New-Item -ItemType Directory -Force -Path $env:STUB_LOG | Out-Null
    $n = @(Get-ChildItem $env:STUB_LOG -Filter "$Who-*.txt").Count + 1
    [IO.File]::WriteAllText((Join-Path $env:STUB_LOG "$Who-$n.txt"), "ACTIVE=$($env:CRYPTO_DIALOG_ACTIVE)`n$prompt", $utf8)
}

$plan = if ($Who -eq 'L') { $env:STUB_L } else { $env:STUB_S }
$steps = @(($plan -split ',') | ForEach-Object { $_.Trim() })
$act = if ($round -lt $steps.Count) { $steps[$round] } else { 'disagree' }

$name = if ($Who -eq 'L') { 'Людочка' } else { 'Светочка' }
switch ($act) {
    'agree'    { [Console]::Out.Write("- $name, ${replyId}: позиция заглушки, раунд $round.`nИТОГ: СОГЛАСНА`n") }
    'disagree' { [Console]::Out.Write("- $name, ${replyId}: возражение заглушки, раунд $round.`nИТОГ: НЕ СОГЛАСНА`n") }
    'noitog'   { [Console]::Out.Write("- ${name}: ответ без итоговой строки.`n") }
    'empty'    { }
    'limit'    { [Console]::Error.Write("You've hit your usage limit. Try again later.`n"); exit 1 }
    'crash'    { exit 3 }
    'hang'     { Start-Sleep -Seconds 120 }
}
exit 0

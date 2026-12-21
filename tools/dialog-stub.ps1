# Заглушка участницы диалога для проверки tools/dialog.ps1 без вызова моделей.
# Поведение по раундам: $env:STUB_L / $env:STUB_S, например "disagree,agree,agree".
# В раунде 0 agree/disagree/credit дают «ИТОГ: ПОЗИЦИЯ».
# Значения: agree[:Rk-X] (по умолчанию R0-L), disagree, credit, payerr, limit, empty, hang, crash,
#           noitog, twoitog, fancy, short, long, editmd.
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
    [IO.File]::WriteAllText((Join-Path $env:STUB_LOG "$Who-$n.txt"), "ACTIVE=$($env:CRYPTO_DIALOG_ACTIVE) CWD=$((Get-Location).Path)`n$prompt", $utf8)
}

$plan = if ($Who -eq 'L') { $env:STUB_L } else { $env:STUB_S }
$steps = @(($plan -split ',') | ForEach-Object { $_.Trim() })
$act = if ($round -lt $steps.Count) { $steps[$round] } else { 'disagree' }
$variant = 'R0-L'
if ($act -match '^agree:(R\d-[LS])$') { $variant = $Matches[1]; $act = 'agree' }

$name = if ($Who -eq 'L') { 'Людочка' } else { 'Светочка' }
$body = "- ${name}, ${replyId}: позиция заглушки, раунд $round, текст для проверки."
$pos = 'ИТОГ: ПОЗИЦИЯ'
function Emit([string]$t) { [Console]::Out.Write($t) }
switch ($act) {
    'agree'    { Emit ($body + "`n" + $(if ($round -eq 0) { $pos } else { "ИТОГ: СОГЛАСНА · ВАРИАНТ: $variant" }) + "`n") }
    'disagree' { Emit ($body + "`n" + $(if ($round -eq 0) { $pos } else { 'ИТОГ: НЕ СОГЛАСНА' }) + "`n") }
    'credit'   { Emit ($body + " Обсуждаем слова credit, billing, quota и payment required как термины.`n" + $(if ($round -eq 0) { $pos } else { 'ИТОГ: НЕ СОГЛАСНА' }) + "`n") }
    'payerr'   { [Console]::Error.Write("Error: 402 Payment Required`n"); Emit ($body + "`n" + $(if ($round -eq 0) { $pos } else { 'ИТОГ: СОГЛАСНА · ВАРИАНТ: R0-L' }) + "`n") }
    'limit'    { [Console]::Error.Write("You've hit your usage limit. Try again later.`n"); exit 1 }
    'crash'    { exit 3 }
    'hang'     { Start-Sleep -Seconds 120 }
    'empty'    { }
    'noitog'   { Emit ($body + "`n") }
    'twoitog'  { Emit ($body + "`nИТОГ: НЕ СОГЛАСНА`nИТОГ: СОГЛАСНА · ВАРИАНТ: R0-L`n") }
    'fancy'    { Emit ($body + "`n***ИТОГ:СОГЛАСНА*`n") }
    'short'    { Emit ($(if ($round -eq 0) { $pos } else { 'ИТОГ: СОГЛАСНА · ВАРИАНТ: R0-L' }) + "`n") }
    'long'     { Emit ((($body + ' ') * 40) + "`n" + $(if ($round -eq 0) { $pos } else { 'ИТОГ: НЕ СОГЛАСНА' }) + "`n") }
    'editmd'   {
        if ($prompt -match 'Протокол: (\S+\.md)' -and $env:STUB_OUTDIR) { Add-Content -LiteralPath (Join-Path $env:STUB_OUTDIR $Matches[1]) -Value 'правка во время ожидания' -Encoding UTF8 }
        Emit ($body + "`n" + $(if ($round -eq 0) { $pos } else { 'ИТОГ: НЕ СОГЛАСНА' }) + "`n")
    }
}
exit 0

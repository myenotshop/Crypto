# Проверка tools/dialog.ps1 на заглушках, без вызова моделей и без расходов.
# Запуск: powershell -NoProfile -ExecutionPolicy Bypass -File tools\test-dialog.ps1
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$dialog = Join-Path $here 'dialog.ps1'
$stub = Join-Path $here 'dialog-stub.ps1'
$ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$root = Join-Path $env:TEMP ("dialog-test-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
$state = Join-Path $root 'state'; $out = Join-Path $root 'out'; $log = Join-Path $root 'log'
New-Item -ItemType Directory -Force -Path $state, $out, $log | Out-Null
$script:fails = 0; $script:passes = 0

function Check([string]$name, [bool]$ok, [string]$detail = '') {
    if ($ok) { $script:passes++; Write-Host "  ok   $name" }
    else { $script:fails++; Write-Host "  FAIL $name $detail" -ForegroundColor Red }
}

function Run-Dialog([string]$topic, [string]$l, [string]$s, [string[]]$extra = @()) {
    $env:STUB_L = $l; $env:STUB_S = $s; $env:STUB_LOG = Join-Path $log $topic
    $args2 = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $dialog, '-Topic', $topic,
        '-Question', 'Тестовый вопрос', '-Mode', 'stub', '-RepoDir', $root, '-OutDir', $out,
        '-StateDir', $state, '-StubAgent', $stub, '-TimeoutSec', '20') + $extra
    & $ps @args2 | Out-Null
    return $LASTEXITCODE
}

function Get-St([string]$topic) { Get-Content -Raw -Encoding UTF8 (Join-Path $state "$topic.json") | ConvertFrom-Json }
function Get-Md([string]$topic) { Get-Content -Raw -Encoding UTF8 (Get-ChildItem $out -Filter "*-диалог-$topic.md").FullName }
function Count-Log([string]$topic, [string]$who) { @(Get-ChildItem (Join-Path $log $topic) -Filter "$who-*.txt" -ErrorAction SilentlyContinue).Count }
function Read-Log([string]$topic, [string]$file) { Get-Content -Raw -Encoding UTF8 (Join-Path (Join-Path $log $topic) $file) }

Write-Host "Папка проверки: $root"

Write-Host 'A. Согласие во втором раунде, оба направления'
$c = Run-Dialog 'a' 'disagree,agree' 'disagree,agree'
$st = Get-St 'a'; $md = Get-Md 'a'
Check 'код 0, статус agreed' ($c -eq 0 -and $st.status -eq 'agreed') "код=$c статус=$($st.status)"
Check '4 вызова, по 2 на каждую' ($st.calls -eq 4 -and (Count-Log 'a' 'L') -eq 2 -and (Count-Log 'a' 'S') -eq 2)
Check 'в протоколе раунды 0 и 1, нет раунда 2' ($md -match '## Раунд 0' -and $md -match '## Раунд 1' -and $md -notmatch '## Раунд 2')
Check 'кириллица дошла до протокола' ($md -match 'Светочка, DLG-\d{8}-a-R1-S')
$s0 = Read-Log 'a' 'S-1.txt'; $s1 = Read-Log 'a' 'S-2.txt'; $l1 = Read-Log 'a' 'L-2.txt'
Check 'раунд 0: Светочка не видит ответ Людочки' ($s0 -notmatch 'R0-L:')
Check 'раунд 1: обе видят одинаковый снимок раунда 0' ($s1 -match 'R0-L:' -and $s1 -match 'R0-S:' -and $l1 -match 'R0-L:' -and $l1 -match 'R0-S:')
Check 'раунд 1: Людочка не видит ответ Светочки за раунд 1' ($l1 -notmatch 'R1-S:')
Check 'дочерний процесс видит признак диалога' ($s0 -match 'ACTIVE=1')

Write-Host 'B. Согласия нет: стоп после 6 вызовов'
$c = Run-Dialog 'b' 'disagree,disagree,disagree' 'disagree,disagree,disagree'
$st = Get-St 'b'
Check 'код 0, статус disagreed, 6 вызовов' ($c -eq 0 -and $st.status -eq 'disagreed' -and $st.calls -eq 6) "код=$c статус=$($st.status) вызовов=$($st.calls)"
Check 'в протоколе три раунда' ((Get-Md 'b') -match '## Раунд 2')
$c = Run-Dialog 'b' 'agree,agree,agree' 'agree,agree,agree'
Check 'повторный запуск закрытого диалога: без вызовов' ($c -eq 0 -and (Count-Log 'b' 'L') -eq 3 -and (Get-St 'b').calls -eq 6)

Write-Host 'C. Лимит: стоп без повтора, продолжение только по -Unblock'
$c = Run-Dialog 'c' 'disagree,limit' 'disagree,agree'
$st = Get-St 'c'
Check 'код 5, blocked, причина — лимит' ($c -eq 5 -and $st.status -eq 'blocked' -and $st.blockReason -match 'лимит') "код=$c причина=$($st.blockReason)"
Check 'неудачный вызов посчитан (3)' ($st.calls -eq 3)
$c = Run-Dialog 'c' 'disagree,agree' 'disagree,agree'
Check 'повторный запуск: снова 5, новых вызовов нет' ($c -eq 5 -and (Get-St 'c').calls -eq 3 -and (Count-Log 'c' 'L') -eq 2)
$c = Run-Dialog 'c' 'disagree,agree' 'disagree,agree' @('-Unblock')
$st = Get-St 'c'
Check 'после -Unblock: согласие, раунд 0 не повторялся' ($c -eq 0 -and $st.status -eq 'agreed' -and $st.calls -eq 5 -and (Count-Log 'c' 'L') -eq 3 -and (Count-Log 'c' 'S') -eq 2) "код=$c вызовов=$($st.calls)"

Write-Host 'D. Дубль запуска'
$lk = [IO.File]::Open((Join-Path $state 'lock'), 'OpenOrCreate', 'ReadWrite', 'None')
$c = Run-Dialog 'd' 'agree' 'agree'
$lk.Dispose()
Check 'второй координатор отказался (код 4), вызовов не было' ($c -eq 4 -and (Count-Log 'd' 'L') -eq 0)

Write-Host 'E. Рекурсия'
$env:CRYPTO_DIALOG_ACTIVE = '1'
$c = Run-Dialog 'e' 'agree' 'agree'
Remove-Item Env:\CRYPTO_DIALOG_ACTIVE
Check 'запуск изнутри диалога отклонён (код 3)' ($c -eq 3 -and (Count-Log 'e' 'L') -eq 0)

Write-Host 'F. Обрыв и продолжение'
$c = Run-Dialog 'f' 'disagree,disagree,disagree' 'disagree,disagree,disagree' @('-StopAfterCalls', '3')
Check 'обрыв после 3 вызовов (код 6)' ($c -eq 6 -and (Get-St 'f').calls -eq 3)
Check 'после обрыва в протоколе только целый раунд 0' ((Get-Md 'f') -match '## Раунд 0' -and (Get-Md 'f') -notmatch '## Раунд 1')
$c = Run-Dialog 'f' 'disagree,disagree,disagree' 'disagree,disagree,disagree'
$st = Get-St 'f'
Check 'продолжение: итого 6 вызовов, без повторов' ($c -eq 0 -and $st.calls -eq 6 -and (Count-Log 'f' 'L') -eq 3 -and (Count-Log 'f' 'S') -eq 3)
$ids = @($st.replies | ForEach-Object { $_.id })
Check 'ID реплик уникальны' (($ids | Select-Object -Unique).Count -eq 6)

Write-Host 'G. Неопределённый результат'
$c = Run-Dialog 'g1' 'hang' 'agree'
Check 'зависание: тайм-аут, blocked (код 5)' ($c -eq 5 -and (Get-St 'g1').blockReason -match 'тайм-аут')
$c = Run-Dialog 'g2' 'disagree,disagree' 'disagree,disagree' @('-StopAfterCalls', '2')
$p = Join-Path $state 'g2.json'
$j = Get-Content -Raw -Encoding UTF8 $p | ConvertFrom-Json
$j.pending = [pscustomobject]@{ who = 'L'; round = 1; id = 'x' }; $j.calls = 3
[IO.File]::WriteAllText($p, (ConvertTo-Json $j -Depth 8), (New-Object Text.UTF8Encoding($false)))
$c = Run-Dialog 'g2' 'agree,agree' 'agree,agree'
Check 'падение посреди вызова: blocked, повтора нет' ($c -eq 5 -and (Get-St 'g2').blockReason -match 'неопределённый' -and (Count-Log 'g2' 'L') -eq 1)
$c = Run-Dialog 'g3' 'noitog' 'agree'
Check 'ответ без строки ИТОГ: blocked' ($c -eq 5 -and (Get-St 'g3').blockReason -match 'неясный')
$c = Run-Dialog 'g4' 'disagree' 'empty'
Check 'пустой ответ: blocked' ($c -eq 5 -and (Get-St 'g4').blockReason -match 'пустой')

Write-Host 'H. Протокол разошёлся с состоянием'
$mdPath = (Get-ChildItem $out -Filter '*-диалог-f.md').FullName
Add-Content -Path $mdPath -Value 'ручная правка' -Encoding UTF8
$c = Run-Dialog 'f' 'agree' 'agree'
Check 'стоп с кодом 7, протокол не перезаписан' ($c -eq 7 -and (Get-Content -Raw -Encoding UTF8 $mdPath) -match 'ручная правка')

Write-Host 'I. Запуск без -RepoDir и -StubAgent (пути по умолчанию)'
$env:STUB_L = 'disagree,agree'; $env:STUB_S = 'disagree,agree'; $env:STUB_LOG = Join-Path $log 'i'
& $ps -NoProfile -ExecutionPolicy Bypass -File $dialog -Topic 'i' -Question 'Тест' -OutDir $out -StateDir $state | Out-Null
Check 'пути по умолчанию работают' ($LASTEXITCODE -eq 0 -and (Get-St 'i').status -eq 'agreed') "код=$LASTEXITCODE"

Write-Host ''
Write-Host "Итого: $script:passes ok, $script:fails FAIL"
Remove-Item -Recurse -Force $root
if ($script:fails -gt 0) { exit 1 } else { exit 0 }

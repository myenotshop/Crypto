# Проверка tools/dialog.ps1 на заглушках, без вызова моделей, без расходов и без настоящего git push.
# Запуск: powershell -NoProfile -ExecutionPolicy Bypass -File tools\test-dialog.ps1
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$dialog = Join-Path $here 'dialog.ps1'
$stub = Join-Path $here 'dialog-stub.ps1'
$ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$root = Join-Path $env:TEMP ("dialog-test-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
$state = Join-Path $root 'state'; $out = Join-Path $root 'out'; $log = Join-Path $root 'log'
New-Item -ItemType Directory -Force -Path $state, $out, $log | Out-Null
$utf8 = New-Object System.Text.UTF8Encoding($false)
$kyivDate = [System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'FLE Standard Time').ToString('yyyy-MM-dd')
$script:fails = 0; $script:passes = 0

function Check([string]$name, [bool]$ok, [string]$detail = '') {
    if ($ok) { $script:passes++; Write-Host "  ok   $name" }
    else { $script:fails++; Write-Host "  FAIL $name $detail" -ForegroundColor Red }
}

# $over: параметры поверх стандартных; значение $null — не передавать параметр
function Run-D([string]$topic, [string]$l, [string]$s, [hashtable]$over = @{}, [string[]]$switches = @()) {
    $env:STUB_L = $l; $env:STUB_S = $s; $env:STUB_LOG = Join-Path $log $topic; $env:STUB_OUTDIR = $out
    $p = [ordered]@{ Topic = $topic; Question = 'Тестовый вопрос'; Mode = 'stub'; RepoDir = $root; OutDir = $out; StateDir = $state; StubAgent = $stub; TimeoutSec = '20' }
    foreach ($k in $over.Keys) { $p[$k] = $over[$k] }
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $dialog)
    foreach ($k in $p.Keys) { if ($null -ne $p[$k]) { $a += "-$k"; $a += [string]$p[$k] } }
    foreach ($sw in $switches) { $a += "-$sw" }
    $ErrorActionPreference = 'Continue'      # сообщения об ошибках дочернего процесса — не исключение
    $o = & $ps @a 2>&1
    $script:lastOut = (@($o) -join "`n")
    return $LASTEXITCODE
}

function StPath([string]$t) { Join-Path $state "$t.json" }
function Get-St([string]$t) { [IO.File]::ReadAllText((StPath $t), $utf8) | ConvertFrom-Json }
function MdPath([string]$t) { Join-Path $out "$kyivDate-диалог-$t.md" }
function Get-Md([string]$t) { [IO.File]::ReadAllText((MdPath $t), $utf8) }
function Count-Log([string]$t, [string]$w) { @(Get-ChildItem (Join-Path $log $t) -Filter "$w-*.txt" -ErrorAction SilentlyContinue).Count }
function Read-Log([string]$t, [string]$f) { [IO.File]::ReadAllText((Join-Path (Join-Path $log $t) $f), $utf8) }
function Hash([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash }

Write-Host "Папка проверки: $root"

Write-Host 'A. Согласие во втором раунде, оба направления'
$c = Run-D 'a' 'disagree,agree' 'disagree,agree'
$st = Get-St 'a'; $md = Get-Md 'a'
Check 'код 0, статус agreed, вариант R0-L' ($c -eq 0 -and $st.status -eq 'agreed' -and $st.agreedVariant -eq 'R0-L') "код=$c статус=$($st.status) $script:lastOut"
Check '4 вызова, по 2 на каждую' ($st.calls -eq 4 -and (Count-Log 'a' 'L') -eq 2 -and (Count-Log 'a' 'S') -eq 2)
Check 'в протоколе раунды 0 и 1, нет раунда 2' ($md -match '## Раунд 0' -and $md -match '## Раунд 1' -and $md -notmatch '## Раунд 2')
Check 'кириллица дошла до протокола' ($md -match 'Светочка, DLG-\d{8}-a-R1-S')
$s0 = Read-Log 'a' 'S-1.txt'; $s1 = Read-Log 'a' 'S-2.txt'; $l1 = Read-Log 'a' 'L-2.txt'
Check 'раунд 0: Светочка не видит ответ Людочки' ($s0 -notmatch 'R0-L:')
Check 'раунд 1: обе видят одинаковый снимок раунда 0' ($s1 -match 'R0-L:' -and $s1 -match 'R0-S:' -and $l1 -match 'R0-L:' -and $l1 -match 'R0-S:')
Check 'раунд 1: Людочка не видит ответ Светочки за раунд 1' ($l1 -notmatch 'R1-S:')
Check 'дочерний процесс видит признак диалога' ($s0 -match 'ACTIVE=1')
Check 'модель работает в пустой папке, не в репозитории' ($s0 -match 'CWD=.*a-work' -and $s0 -notmatch ('CWD=' + [regex]::Escape($root) + '\r?\n'))

Write-Host 'B. Согласия нет: стоп после 6 вызовов'
$c = Run-D 'b' 'disagree,disagree,disagree' 'disagree,disagree,disagree'
$st = Get-St 'b'
Check 'код 0, статус disagreed, 6 вызовов' ($c -eq 0 -and $st.status -eq 'disagreed' -and $st.calls -eq 6) "код=$c статус=$($st.status)"
Check 'в протоколе три раунда' ((Get-Md 'b') -match '## Раунд 2')
$c = Run-D 'b' 'agree,agree,agree' 'agree,agree,agree'
Check 'повторный запуск закрытого диалога: без вызовов' ($c -eq 0 -and (Count-Log 'b' 'L') -eq 3 -and (Get-St 'b').calls -eq 6)

Write-Host 'C. Лимит: стоп без повтора, продолжение только по -Unblock'
$c = Run-D 'c' 'disagree,limit' 'disagree,agree'
$st = Get-St 'c'
Check 'код 5, blocked definite, причина — лимит' ($c -eq 5 -and $st.status -eq 'blocked' -and $st.blockKind -eq 'definite' -and $st.blockReason -match 'лимит') "код=$c причина=$($st.blockReason)"
Check 'неудачный вызов посчитан (3)' ($st.calls -eq 3)
$c = Run-D 'c' 'disagree,agree' 'disagree,agree'
Check 'повторный запуск: снова 5, новых вызовов нет' ($c -eq 5 -and (Get-St 'c').calls -eq 3 -and (Count-Log 'c' 'L') -eq 2)
$c = Run-D 'c' 'disagree,agree' 'disagree,agree' @{} @('RetryUncertain')
Check '-RetryUncertain не снимает определённый отказ' ($c -eq 5 -and (Get-St 'c').calls -eq 3)
$c = Run-D 'c' 'disagree,agree' 'disagree,agree' @{} @('Unblock')
$st = Get-St 'c'
Check 'после -Unblock: согласие, раунд 0 не повторялся' ($c -eq 0 -and $st.status -eq 'agreed' -and $st.calls -eq 5 -and (Count-Log 'c' 'L') -eq 3 -and (Count-Log 'c' 'S') -eq 2) "код=$c вызовов=$($st.calls)"
Check 'след отказа остался в протоколе' ((Get-Md 'c') -match 'R1-L-A1 .* definite: лимит')

Write-Host 'D. Дубль запуска'
$lk = [IO.File]::Open((Join-Path $state 'lock'), 'OpenOrCreate', 'ReadWrite', 'None')
$c = Run-D 'd' 'agree' 'agree'
$lk.Dispose()
Check 'второй координатор отказался (код 4), вызовов не было' ($c -eq 4 -and (Count-Log 'd' 'L') -eq 0)

Write-Host 'E. Рекурсия'
$env:CRYPTO_DIALOG_ACTIVE = '1'
$c = Run-D 'e' 'agree' 'agree'
Remove-Item Env:\CRYPTO_DIALOG_ACTIVE
Check 'запуск изнутри диалога отклонён (код 3)' ($c -eq 3 -and (Count-Log 'e' 'L') -eq 0)

Write-Host 'F. Обрыв и продолжение'
$c = Run-D 'f' 'disagree,disagree,disagree' 'disagree,disagree,disagree' @{ StopAfterCalls = '3' }
Check 'обрыв после 3 вызовов (код 6)' ($c -eq 6 -and (Get-St 'f').calls -eq 3)
Check 'после обрыва в протоколе только целый раунд 0' ((Get-Md 'f') -match '## Раунд 0' -and (Get-Md 'f') -notmatch '## Раунд 1')
$c = Run-D 'f' 'disagree,disagree,disagree' 'disagree,disagree,disagree'
$st = Get-St 'f'
Check 'продолжение: итого 6 вызовов, без повторов' ($c -eq 0 -and $st.calls -eq 6 -and (Count-Log 'f' 'L') -eq 3 -and (Count-Log 'f' 'S') -eq 3)
Check 'ID реплик уникальны' ((@($st.replies | ForEach-Object { $_.id }) | Select-Object -Unique).Count -eq 6)

Write-Host 'G. Неопределённый результат: свой ключ повтора, след попытки сохраняется'
$c = Run-D 'g1' 'hang,agree' 'disagree,agree' @{ TimeoutSec = '5' }
$st = Get-St 'g1'
Check 'зависание: тайм-аут, blocked uncertain (код 5)' ($c -eq 5 -and $st.blockKind -eq 'uncertain' -and $st.blockReason -match 'тайм-аут') "код=$c $($st.blockReason)"
$c = Run-D 'g1' 'disagree,agree' 'disagree,agree' @{ TimeoutSec = '5' } @('Unblock')
Check '-Unblock не повторяет неопределённый вызов' ($c -eq 5 -and (Get-St 'g1').calls -eq 1 -and (Count-Log 'g1' 'L') -eq 1)
$c = Run-D 'g1' 'disagree,agree' 'disagree,agree' @{ TimeoutSec = '5' } @('RetryUncertain')
$st = Get-St 'g1'
$a = @($st.attempts | Where-Object { $_.id -like '*-R0-L-A*' })
Check '-RetryUncertain: повтор и согласие' ($c -eq 0 -and $st.status -eq 'agreed') "код=$c $script:lastOut"
Check 'две попытки R0-L: A1 uncertain, A2 ok' ($a.Count -eq 2 -and $a[0].outcome -eq 'uncertain' -and $a[1].outcome -eq 'ok' -and $a[1].id -like '*-R0-L-A2')
Check 'неудачная попытка видна в протоколе' ((Get-Md 'g1') -match 'R0-L-A1 .* uncertain: тайм-аут')
$c = Run-D 'g2' 'disagree,disagree' 'disagree,disagree' @{ StopAfterCalls = '2' }
$p = StPath 'g2'
$j = [IO.File]::ReadAllText($p, $utf8) | ConvertFrom-Json
$j.pending = [pscustomobject]@{ who = 'L'; round = 1; attempt = 'x-R1-L-A1' }; $j.calls = 3
[IO.File]::WriteAllText($p, (ConvertTo-Json $j -Depth 8), $utf8)
$c = Run-D 'g2' 'agree,agree' 'agree,agree'
$st = Get-St 'g2'
Check 'падение посреди вызова: blocked uncertain, повтора нет' ($c -eq 5 -and $st.blockKind -eq 'uncertain' -and (Count-Log 'g2' 'L') -eq 1)
Check 'попытка падения записана' (@($st.attempts | Where-Object { $_.id -eq 'x-R1-L-A1' -and $_.outcome -eq 'uncertain' }).Count -eq 1)
$c = Run-D 'g3' 'crash' 'agree'
Check 'падение клиента без сигнала оплаты: uncertain' ($c -eq 5 -and (Get-St 'g3').blockKind -eq 'uncertain' -and (Get-St 'g3').blockReason -match 'код выхода 3')

Write-Host 'H. Протокол разошёлся с состоянием'
$mdF = MdPath 'f'
Add-Content -LiteralPath $mdF -Value 'ручная правка' -Encoding UTF8
$h = Hash $mdF
$c = Run-D 'f' 'agree' 'agree'
Check 'стоп с кодом 7, протокол не тронут' ($c -eq 7 -and (Hash $mdF) -eq $h)

Write-Host 'I. Запуск без -RepoDir и -StubAgent'
$c = Run-D 'i' 'disagree,agree' 'disagree,agree' @{ RepoDir = $null; StubAgent = $null }
Check 'пути по умолчанию работают' ($c -eq 0 -and (Get-St 'i').status -eq 'agreed') "код=$c $script:lastOut"

Write-Host '1. Режим и параметры при возобновлении'
$c = Run-D 'm' 'disagree,disagree,disagree' 'disagree,disagree,disagree' @{ StopAfterCalls = '2' }
$h = Hash (StPath 'm'); $hm = Hash (MdPath 'm')
$c = Run-D 'm' 'agree' 'agree' @{ Mode = 'live' }
Check 'stub → live: стоп 8, состояние и протокол не тронуты' ($c -eq 8 -and (Hash (StPath 'm')) -eq $h -and (Hash (MdPath 'm')) -eq $hm -and (Count-Log 'm' 'L') -eq 1) "код=$c"
$c = Run-D 'm' 'agree' 'agree' @{ Question = 'Другой вопрос' }
Check 'другой вопрос: стоп 8' ($c -eq 8 -and (Hash (StPath 'm')) -eq $h)
$c = Run-D 'm' 'agree' 'agree' @{ Context = 'новый контекст' }
Check 'другой контекст: стоп 8' ($c -eq 8)
$c = Run-D 'm' 'agree' 'agree' @{ MaxCalls = '4' }
Check 'другой MaxCalls: стоп 8' ($c -eq 8)
$c = Run-D 'm' 'agree' 'agree' @{ Mode = 'live' } @('Unblock')
Check 'stub → live с -Unblock: тоже стоп 8' ($c -eq 8)
$c = Run-D 'm' 'disagree,disagree,disagree' 'disagree,disagree,disagree' @{ Mode = $null; Question = $null; RepoDir = $null; OutDir = $null }
Check 'без -Mode и -Question: продолжает сохранённый stub' ($c -eq 0 -and (Get-St 'm').status -eq 'disagreed' -and (Get-St 'm').mode -eq 'stub') "код=$c $script:lastOut"
$c = Run-D 'n' 'agree' 'agree' @{ Mode = 'live' }
Check 'новый live без подтверждения владельца: стоп 10, ничего не создано' ($c -eq 10 -and -not (Test-Path (StPath 'n')) -and -not (Test-Path (MdPath 'n')) -and (Count-Log 'n' 'L') -eq 0) "код=$c"
$c = Run-D 'n2' 'disagree,agree' 'disagree,agree' @{ StopAfterCalls = '2' }
$p = StPath 'n2'; $j = [IO.File]::ReadAllText($p, $utf8) | ConvertFrom-Json; $j.mode = 'live'
[IO.File]::WriteAllText($p, (ConvertTo-Json $j -Depth 8), $utf8)
$c = Run-D 'n2' 'agree' 'agree' @{ Mode = $null }
Check 'сохранённый live без -Mode: не уходит в заглушку, стоп 10' ($c -eq 10 -and (Count-Log 'n2' 'L') -eq 1) "код=$c"
$env:OPENAI_API_KEY = 'test-not-a-key'
$c = Run-D 'n3' 'agree' 'agree' @{ Mode = 'live' } @('OwnerConfirmedNoOverage')
Remove-Item Env:\OPENAI_API_KEY
Check 'live при переменной платного API: стоп 10' ($c -eq 10 -and $script:lastOut -match 'OPENAI_API_KEY' -and -not (Test-Path (StPath 'n3')))

Write-Host '2. Расходы и бюджет'
$c = Run-D 'p1' 'disagree,payerr' 'disagree,agree'
Check 'сигнал оплаты при коде 0 и «СОГЛАСНА»: стоп' ($c -eq 5 -and (Get-St 'p1').blockReason -match 'оплата') "код=$c"
$c = Run-D 'p2' 'credit,agree' 'credit,agree'
Check 'слова credit/billing в ответе не блокируют' ($c -eq 0 -and (Get-St 'p2').status -eq 'agreed') "код=$c $script:lastOut"
$c = Run-D 'k0' 'agree' 'agree' @{ MaxCalls = '0' }
Check 'MaxCalls 0 отклонён до создания' ($c -ne 0 -and -not (Test-Path (StPath 'k0')))
$c = Run-D 'k7' 'agree' 'agree' @{ MaxCalls = '7' }
Check 'MaxCalls 7 отклонён до создания' ($c -ne 0 -and -not (Test-Path (StPath 'k7')))
$c = Run-D 'k3' 'disagree,disagree' 'disagree,disagree' @{ MaxCalls = '3' }
$st = Get-St 'k3'
Check 'бюджет при неполной паре — отдельный статус' ($c -eq 0 -and $st.status -eq 'budget' -and $st.blockReason -match 'неполная пара' -and $st.calls -eq 3) "статус=$($st.status) $($st.blockReason)"
$c = Run-D 'k4' 'disagree,limit' 'disagree,disagree' @{ MaxCalls = '4' }
$c = Run-D 'k4' 'disagree,disagree' 'disagree,disagree' @{ MaxCalls = '4' } @('Unblock')
$st = Get-St 'k4'
Check 'отказ + продолжение не выходят за бюджет' ($c -eq 0 -and $st.status -eq 'budget' -and $st.calls -eq 4) "код=$c статус=$($st.status) вызовов=$($st.calls)"
$c = Run-D 'k5' 'disagree,disagree' 'disagree,disagree' @{ StopAfterCalls = '1' }
$p = StPath 'k5'; $j = [IO.File]::ReadAllText($p, $utf8) | ConvertFrom-Json; $j.maxCalls = 7
[IO.File]::WriteAllText($p, (ConvertTo-Json $j -Depth 8), $utf8); $h = Hash $p
$c = Run-D 'k5' 'agree' 'agree' @{ MaxCalls = $null } @('Unblock')
Check 'загруженный maxCalls 7: стоп 9, файл не тронут' ($c -eq 9 -and (Hash $p) -eq $h -and (Count-Log 'k5' 'L') -eq 1) "код=$c"
[IO.File]::WriteAllText($p, '{ испорчено', $utf8); $h = Hash $p
$c = Run-D 'k5' 'agree' 'agree'
Check 'повреждённый JSON: стоп 9, файл не тронут' ($c -eq 9 -and (Hash $p) -eq $h)

Write-Host '3. Сохранность протокола'
$foreign = MdPath 'x'
[IO.File]::WriteAllBytes($foreign, [byte[]](0xEF, 0xBB, 0xBF, 0x41, 0x0D, 0x0A, 0x42))
$h = Hash $foreign
$c = Run-D 'x' 'agree' 'agree'
Check 'чужой файл без JSON: стоп 7, байты те же, состояния нет' ($c -eq 7 -and (Hash $foreign) -eq $h -and -not (Test-Path (StPath 'x'))) "код=$c"
$c = Run-D 'w' 'editmd' 'disagree'
Check 'правка протокола во время ожидания: стоп 7, правка цела' ($c -eq 7 -and (Get-Md 'w') -match 'правка во время ожидания') "код=$c $script:lastOut"

Write-Host '4. Итог и варианты'
$c = Run-D 'v1' 'disagree,twoitog' 'disagree,agree'
Check 'две строки ИТОГ: неясный ответ' ($c -eq 5 -and (Get-St 'v1').blockReason -match 'строк ИТОГ 2')
$c = Run-D 'v2' 'disagree,fancy' 'disagree,agree'
Check '«***ИТОГ:СОГЛАСНА*» не засчитан' ($c -eq 5 -and (Get-St 'v2').blockReason -match 'неясный')
$c = Run-D 'v3' 'disagree,short' 'disagree,agree'
Check 'только строка ИТОГ без содержания: отклонено' ($c -eq 5 -and (Get-St 'v3').blockReason -match 'содержательн')
$c = Run-D 'v4' 'long' 'disagree'
Check 'ответ длиннее 300 слов: отклонено' ($c -eq 5 -and (Get-St 'v4').blockReason -match 'слов')
$c = Run-D 'v5' 'disagree,agree:R0-S,agree' 'disagree,agree:R0-L,agree'
$st = Get-St 'v5'
Check 'разные варианты в раунде 1 → раунд 2 → согласие на R0-L' ($c -eq 0 -and $st.status -eq 'agreed' -and $st.calls -eq 6 -and $st.agreedVariant -eq 'R0-L') "код=$c статус=$($st.status)"
$c = Run-D 'v6' 'disagree,agree:R0-S,agree:R0-S' 'disagree,agree:R0-L,agree:R0-L'
Check 'разные варианты до конца → «нужна сверка»' ($c -eq 0 -and (Get-St 'v6').status -eq 'review' -and (Get-Md 'v6') -match 'нужна сверка')
$c = Run-D 'v7' 'disagree,agree:R1-S' 'disagree,agree'
Check 'вариант из текущего раунда не засчитан' ($c -eq 5 -and (Get-St 'v7').blockReason -match 'нет варианта')
$c = Run-D 'v8' 'disagree' 'empty'
Check 'пустой ответ: blocked' ($c -eq 5 -and (Get-St 'v8').blockReason -match 'пустой')

Write-Host '5. Публикация (имитация git, без настоящего push)'
$fake = Join-Path $root 'fakegit.ps1'
[IO.File]::WriteAllText($fake, @'
$cmd = @(); $i = 0
while ($i -lt $args.Count) { if ($args[$i] -in '-C', '-c') { $i += 2 } else { $cmd += $args[$i]; $i++ } }
$verb = $cmd[0]
Add-Content -LiteralPath $env:FAKEGIT_LOG -Value ($cmd -join ' ') -Encoding UTF8
if ($env:FAKEGIT_FAIL -and $verb -eq $env:FAKEGIT_FAIL) { exit 1 }
switch ($verb) {
  'rev-parse' { Write-Output $env:FAKEGIT_BRANCH; exit 0 }
  'rev-list'  { $done = (Get-Content -LiteralPath $env:FAKEGIT_LOG) -match '^commit'; if ($done) { Write-Output $env:FAKEGIT_AFTER } else { Write-Output $env:FAKEGIT_BEFORE }; exit 0 }
  default     { exit 0 }
}
'@, (New-Object System.Text.UTF8Encoding($true)))
function Run-Pub([string]$t, [string]$branch, [string]$before, [string]$after, [string]$failVerb) {
    $env:FAKEGIT_LOG = Join-Path $root "git-$t.log"; Set-Content -LiteralPath $env:FAKEGIT_LOG -Value '' -Encoding UTF8
    $env:FAKEGIT_BRANCH = $branch; $env:FAKEGIT_BEFORE = $before; $env:FAKEGIT_AFTER = $after; $env:FAKEGIT_FAIL = $failVerb
    $c = Run-D $t 'disagree' 'disagree' @{ MaxCalls = '2'; GitExe = $fake } @('Commit')
    return @{ code = $c; log = (Get-Content -LiteralPath $env:FAKEGIT_LOG) -join "`n" }
}
$r = Run-Pub 'pub1' 'main' '0' '1' ''
Check 'успех: commit и один push' ($r.code -eq 0 -and $r.log -match '(?m)^commit' -and @([regex]::Matches($r.log, '(?m)^push')).Count -eq 1) "код=$($r.code) $script:lastOut"
$r = Run-Pub 'pub2' 'main' '0' '1' 'commit'
Check 'commit не удался: push нет (код 11)' ($r.code -eq 11 -and $r.log -notmatch '(?m)^push')
$r = Run-Pub 'pub3' 'main' '2' '3' ''
Check 'чужие исходящие коммиты: ни commit, ни push' ($r.code -eq 11 -and $r.log -notmatch '(?m)^commit' -and $r.log -notmatch '(?m)^push')
$r = Run-Pub 'pub4' 'coordinator' '0' '1' ''
Check 'не та ветка: ничего не делает' ($r.code -eq 11 -and $r.log -notmatch '(?m)^(add|commit|push)')
$r = Run-Pub 'pub5' 'main' '0' '2' ''
Check 'после коммита к отправке 2: push нет' ($r.code -eq 11 -and $r.log -notmatch '(?m)^push')
$r = Run-Pub 'pub6' 'main' '0' '1' 'pull'
Check 'pull не удался: дальше не идёт' ($r.code -eq 11 -and $r.log -notmatch '(?m)^(commit|push)')
Check 'после отказа публикации состояние сохранено' ((Get-St 'pub2').status -eq 'budget')

Write-Host '6. Доступ и объём'
[IO.File]::WriteAllText((Join-Path $root 'note.md'), 'Сведение для пакета: проверочная строка 42.', $utf8)
New-Item -ItemType Directory -Force -Path (Join-Path $root 'курс-тексты') | Out-Null
[IO.File]::WriteAllText((Join-Path $root 'курс-тексты\a.md'), 'курс', $utf8)
[IO.File]::WriteAllText((Join-Path $root 'big.md'), ('я' * 13000), $utf8)
$c = Run-D 'q1' 'disagree,agree' 'disagree,agree' @{ ContextFiles = 'note.md' }
Check 'пакет сведений попал в запрос' ($c -eq 0 -and (Read-Log 'q1' 'S-1.txt') -match 'проверочная строка 42') "код=$c $script:lastOut"
$c = Run-D 'q2' 'agree' 'agree' @{ ContextFiles = 'курс-тексты\a.md' }
Check 'материалы курса в пакет не берутся (код 2)' ($c -eq 2 -and -not (Test-Path (StPath 'q2')))
$c = Run-D 'q3' 'agree' 'agree' @{ ContextFiles = '..\secret.md' }
Check 'путь вне репозитория (код 2)' ($c -eq 2)
$c = Run-D 'q4' 'agree' 'agree' @{ ContextFiles = 'big.md' }
Check 'пакет больше 12 000 знаков (код 2)' ($c -eq 2)
$c = Run-D 'q5' 'agree' 'agree' @{ Question = ('в' * 1001) }
Check 'вопрос длиннее 1000 знаков (код 2)' ($c -eq 2)
Check 'запрос раунда 0 без пакета короче 3000 знаков' ((Read-Log 'a' 'L-1.txt').Length -lt 3000)

Write-Host ''
Write-Host "Итого: $script:passes ok, $script:fails FAIL"
Remove-Item -Recurse -Force $root
if ($script:fails -gt 0) { exit 1 } else { exit 0 }

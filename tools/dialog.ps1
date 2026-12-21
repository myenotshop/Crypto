<#
.SYNOPSIS
  Координатор диалога Людочка (Codex) <-> Светочка (Claude Code). Резервный режим COM-001, правки R1–R2.

.DESCRIPTION
  Раунды 0–2, не больше 6 вызовов (MaxCalls 1–6, неудачные считаются).
  Раунд 0 — независимые позиции («ИТОГ: ПОЗИЦИЯ»). В раундах 1–2 обе получают одинаковый снимок
  прошлых раундов и отвечают «ИТОГ: СОГЛАСНА · ВАРИАНТ: Rk-X» или «ИТОГ: НЕ СОГЛАСНА».
  Согласие — только если обе выбрали один и тот же вариант.

  Модели запускаются в пустой папке и получают только вопрос, контекст и пакет сведений
  из -ContextFiles (до 12 000 знаков, без материалов курса и разборов, без ссылок и junction).
  Claude — без инструментов (--tools ""), репозиторий ему недоступен.
  Codex — sandbox read-only. ВНИМАНИЕ: пустая рабочая папка сама по себе НЕ ограничивает чтение
  файлов Codex: в read-only он может читать любые файлы, доступные пользователю, и запускать
  команды. Сдерживают только запрет в промпте и признак рекурсии.

  -PreflightOnly — только проверить готовность к live (вход, переменные, настройки), без вызова моделей.

  Любой отказ (лимит, оплата, вход, неясный ответ) — стоп без повтора. Продолжить:
    -Unblock         — после определённого отказа (лимит, неясный ответ);
    -RetryUncertain  — повторить вызов с неопределённым исходом (тайм-аут, обрыв); след старой попытки остаётся.
  Живой режим — только с -Mode live и -OwnerConfirmedNoOverage, после проверки входа по подписке.
  По умолчанию режим stub (заглушка, без расходов).

  Коды выхода: 0 завершён · 2 неверные данные · 3 рекурсия · 4 уже запущен · 5 остановлен (blocked)
  6 проверочный обрыв · 7 протокол изменён или уже существует · 8 запуск не совпадает с сохранённым
  9 состояние повреждено · 10 не пройдена проверка перед live · 11 публикация не удалась.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Topic,
    [string]$Question,
    [string]$Context,
    [string[]]$ContextFiles,
    [ValidateSet('stub', 'live')][string]$Mode,
    [string]$RepoDir,
    [string]$OutDir,
    [string]$StateDir = (Join-Path $env:USERPROFILE '.crypto-dialog'),
    [ValidateRange(1, 6)][int]$MaxCalls = 6,
    [ValidateRange(5, 1800)][int]$TimeoutSec = 600,
    [string]$StubAgent,
    [int]$StopAfterCalls = 0,          # только для проверки обрыва
    [switch]$Unblock,
    [switch]$RetryUncertain,
    [switch]$OwnerConfirmedNoOverage,
    [switch]$Commit,
    [string]$PublishBranch = 'main',
    [string]$GitExe = 'git',
    [switch]$PreflightOnly,
    [string]$ClaudeExe = (Join-Path $env:USERPROFILE '.local\bin\claude.exe'),
    [string]$CodexExe,                 # по умолчанию — из приложения Codex
    [string]$ClaudeSettingsPath = (Join-Path $env:USERPROFILE '.claude\settings.json'),
    [string]$CodexConfigPath = (Join-Path $env:USERPROFILE '.codex\config.toml')
)

$ErrorActionPreference = 'Stop'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$Rounds = 0..2
$Who = @('L', 'S')
$Names = @{ L = 'Людочка'; S = 'Светочка' }
$Full = @{ L = 'Людочка (ChatGPT, через Codex)'; S = 'Светочка (Claude, через Claude Code)' }
$MaxWords = 250; $HardWords = 300
$MaxQuestion = 1000; $MaxContext = 1500; $MaxPacket = 12000; $MaxPrompt = 30000
$Statuses = @('open', 'agreed', 'disagreed', 'budget', 'review', 'blocked')
$BillingPattern = '(?i)usage limit|rate limit|hit your (usage )?limit|limit reached|quota|insufficient[_ ]?(quota|credit|balance|funds)|payment required|billing|credit balance|purchase (more )?credits|not logged in|login required|please log ?in|unauthori[sz]ed|authentication (failed|required|error)|invalid api key'

function Say([string]$m) { Write-Host "[dialog] $m" }
function Stop-Dialog([int]$c, [string]$m) { if ($m) { Say $m }; exit $c }

if ($env:CRYPTO_DIALOG_ACTIVE) { Stop-Dialog 3 'Отказ: координатор вызван изнутри диалога (CRYPTO_DIALOG_ACTIVE).' }

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $StubAgent) { $StubAgent = Join-Path $here 'dialog-stub.ps1' }
$slug = ($Topic.ToLower() -replace '[^\p{L}\p{Nd}]+', '-').Trim('-')
if (-not $slug) { Stop-Dialog 2 'Пустая тема.' }
New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
$statePath = Join-Path $StateDir "$slug.json"

try {
    $lock = [System.IO.File]::Open((Join-Path $StateDir 'lock'), 'OpenOrCreate', 'ReadWrite', 'None')
} catch { Stop-Dialog 4 'Отказ: координатор уже запущен (lock занят).' }

# ---------- состояние ----------
function Save-State($s) {
    $tmp = "$statePath.tmp"
    [System.IO.File]::WriteAllText($tmp, (ConvertTo-Json -InputObject $s -Depth 8), $Utf8)
    if (Test-Path $statePath) { [System.IO.File]::Replace($tmp, $statePath, [NullString]::Value) } else { [System.IO.File]::Move($tmp, $statePath) }
}

function Test-StateValid($s) {
    if (-not $s) { return 'пустое состояние' }
    foreach ($f in 'id', 'slug', 'date', 'mode', 'repoDir', 'outDir', 'question', 'status', 'calls', 'maxCalls') {
        if ($null -eq $s.$f) { return "нет поля $f" }
    }
    if ($s.mode -notin @('stub', 'live')) { return "неверный mode: $($s.mode)" }
    if ($s.status -notin $Statuses) { return "неверный status: $($s.status)" }
    if (-not ($s.maxCalls -is [int] -or $s.maxCalls -is [long]) -or $s.maxCalls -lt 1 -or $s.maxCalls -gt 6) { return "maxCalls вне 1–6: $($s.maxCalls)" }
    if (-not ($s.calls -is [int] -or $s.calls -is [long]) -or $s.calls -lt 0 -or $s.calls -gt $s.maxCalls) { return "calls вне 0–maxCalls: $($s.calls)" }
    if (@($s.replies | Where-Object { $_ }).Count -gt $s.calls) { return 'ответов больше, чем вызовов' }

    # принадлежность теме
    if ($s.slug -ne $slug -or $s.id -notmatch ('^DLG-\d{8}-' + [regex]::Escape($slug) + '$')) { return "диалог $($s.id) не относится к теме $slug" }
    # статус остановки
    if ($null -ne $s.blockKind -and $s.blockKind -notin @('definite', 'uncertain')) { return "неизвестный blockKind: $($s.blockKind)" }
    if ($s.status -eq 'blocked' -and -not $s.blockKind) { return 'blocked без blockKind' }
    if ($s.status -ne 'blocked' -and $s.blockKind) { return "blockKind при статусе $($s.status)" }

    # журнал ответов
    $replies = @($s.replies | Where-Object { $_ })
    $rp = '^' + [regex]::Escape($s.id) + '-R([0-2])-([LS])$'
    $seen = @{}
    foreach ($x in $replies) {
        if ($x.id -notmatch $rp -or [int]$Matches[1] -ne [int]$x.round -or $Matches[2] -ne $x.who) { return "неверный ID ответа: $($x.id)" }
        if ($seen.ContainsKey($x.id)) { return "ответ $($x.id) записан дважды" }
        $seen[$x.id] = 1
        if (-not ([string]$x.text).Trim()) { return "пустой ответ $($x.id)" }
    }
    foreach ($x in $replies) {
        if ($x.round -gt 0 -and -not (Test-RoundDone $s ([int]$x.round - 1))) { return "ответ $($x.id) без завершённого раунда $($x.round - 1)" }
    }

    # журнал попыток: уникальность, принадлежность, соответствие ответам
    $ap = '^' + [regex]::Escape($s.id) + '-R([0-2])-([LS])-A(\d+)$'
    $aseen = @{}; $okIds = @{}
    foreach ($a in @($s.attempts | Where-Object { $_ })) {
        if ($a.id -notmatch $ap) { return "чужой или неверный ID попытки: $($a.id)" }
        if ($aseen.ContainsKey($a.id)) { return "попытка $($a.id) записана дважды" }
        $aseen[$a.id] = 1
        if ($a.outcome -notin @('ok', 'definite', 'uncertain')) { return "неизвестный исход попытки $($a.id): $($a.outcome)" }
        if ($a.outcome -eq 'ok') {
            $rid = $a.id -replace '-A\d+$', ''
            if ($okIds.ContainsKey($rid)) { return "две успешные попытки для $rid" }
            $okIds[$rid] = 1
        }
    }
    foreach ($x in $replies) { if (-not $okIds.ContainsKey($x.id)) { return "ответ $($x.id) без успешной попытки" } }
    foreach ($rid in $okIds.Keys) { if (-not $seen.ContainsKey($rid)) { return "успешная попытка $rid без сохранённого ответа" } }

    # ожидание после обрыва
    $pend = 0
    if ($s.pending) {
        $pend = 1
        if ([string]$s.pending.attempt -notmatch $ap) { return "чужой или неверный ID ожидания: $($s.pending.attempt)" }
        if ([int]$Matches[1] -ne [int]$s.pending.round -or $Matches[2] -ne $s.pending.who) { return 'ожидание не совпадает со своим ID' }
        if ($aseen.ContainsKey($s.pending.attempt)) { return 'ожидание уже записано как попытка' }
        if ($seen.ContainsKey(($s.pending.attempt -replace '-A\d+$', ''))) { return 'ожидание для уже полученного ответа' }
    }
    $nAtt = @($s.attempts | Where-Object { $_ }).Count
    if ($nAtt + $pend -ne $s.calls) { return "счётчик вызовов $($s.calls) не равен попыткам ($nAtt) + ожиданию ($pend)" }
    return $null
}

function Get-Reply($s, [int]$r, [string]$w) {
    foreach ($x in @($s.replies)) { if ($x -and $x.round -eq $r -and $x.who -eq $w) { return $x } }
    return $null
}
function Test-RoundDone($s, [int]$r) { (Get-Reply $s $r 'L') -and (Get-Reply $s $r 'S') }
function Get-MdPath($s) { Join-Path $s.outDir "$($s.date)-диалог-$($s.slug).md" }
function Get-Hash([string]$p) { if (Test-Path -LiteralPath $p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash } else { $null } }

# ---------- протокол ----------
function Write-Md($s, [switch]$CreateNew) {
    $md = Get-MdPath $s
    if (-not $CreateNew -and (Get-Hash $md) -ne $s.mdHash) { throw 'MDCHANGED' }   # сверка перед каждой заменой
    $statusRu = @{ open = 'идёт'; agreed = 'согласие'; disagreed = 'разногласие'; budget = 'бюджет вызовов исчерпан'; review = 'нужна сверка'; blocked = 'остановлен' }[$s.status]
    $sb = New-Object System.Text.StringBuilder
    $add = { param($t) [void]$sb.AppendLine($t) }
    & $add "# Диалог Людочка ↔ Светочка: $($s.topic)"
    & $add ''
    & $add "ID: $($s.id) · Начат: $($s.started) (Киев) · Координатор: tools/dialog.ps1 · Режим: $($s.mode)"
    & $add "Статус: $statusRu · Вызовов: $($s.calls) из $($s.maxCalls) · Последний завершённый шаг: $($s.lastStep)"
    if ($s.blockReason) { & $add "Причина: $($s.blockReason)" }
    & $add ''
    & $add '## Вопрос'
    & $add ''
    & $add $s.question
    if ($s.context) { & $add ''; & $add "Контекст: $($s.context)" }
    if (@($s.contextFiles | Where-Object { $_ }).Count) { & $add ''; & $add ('Пакет сведений: ' + ((@($s.contextFiles) | ForEach-Object { "``$_``" }) -join ', ')) }
    foreach ($r in $Rounds) {
        if (-not (Test-RoundDone $s $r)) { continue }       # раунд раскрывается только целиком
        & $add ''; & $add "## Раунд $r"
        foreach ($w in $Who) {
            $x = Get-Reply $s $r $w
            & $add ''; & $add "### $($Names[$w]) · $($x.id)"; & $add ''; & $add $x.text.Trim()
        }
    }
    $bad = @(@($s.attempts) | Where-Object { $_ -and $_.outcome -ne 'ok' })
    if ($bad.Count) {
        & $add ''; & $add '## Неудачные попытки'; & $add ''
        foreach ($a in $bad) { & $add "- $($a.id) · $($a.time) · $($a.outcome): $($a.reason)" }
    }
    if ($s.status -ne 'open') {
        & $add ''; & $add '## Итог координатора'; & $add ''
        switch ($s.status) {
            'agreed'    { & $add "Обе выбрали вариант **$($s.agreedVariant)** в раунде $($s.lastRound)." }
            'disagreed' { & $add 'Три раунда пройдены, согласия нет. Разногласия и способ проверки — в последних репликах. Обоснованное разногласие — нормальный итог.' }
            'budget'    { & $add 'Бюджет вызовов исчерпан до конца диалога.' }
            'review'    { & $add 'Обе согласны, но выбрали разные варианты. Нужна сверка.' }
            'blocked'   { & $add 'Остановлен без повтора. Продолжение — только по решению владельца (-Unblock или -RetryUncertain).' }
        }
        & $add ''; & $add '**Решает Стас.**'
    }
    New-Item -ItemType Directory -Force -Path $s.outDir | Out-Null
    $bytes = $Utf8.GetBytes($sb.ToString())
    if ($CreateNew) {
        $fs = [System.IO.File]::Open($md, 'CreateNew', 'Write', 'None')   # чужой файл не затирается
        try { $fs.Write($bytes, 0, $bytes.Length) } finally { $fs.Dispose() }
    } else {
        $tmp = "$md.tmp"
        [System.IO.File]::WriteAllBytes($tmp, $bytes)
        [System.IO.File]::Replace($tmp, $md, [NullString]::Value)
    }
    $s.mdHash = Get-Hash $md
}

# ---------- пакет сведений ----------
function Get-Packet([string]$repo, [string[]]$files) {
    $sb = New-Object System.Text.StringBuilder
    $root = [System.IO.Path]::GetFullPath($repo).TrimEnd('\')
    foreach ($f in @($files | Where-Object { $_ })) {
        # 1) нормализуем путь и проверяем принадлежность корню
        try {
            $full = if ([System.IO.Path]::IsPathRooted($f)) { [System.IO.Path]::GetFullPath($f) } else { [System.IO.Path]::GetFullPath((Join-Path $root $f)) }
        } catch { throw "PACKET: неверный путь: $f" }
        if (-not $full.StartsWith($root + '\', [System.StringComparison]::OrdinalIgnoreCase)) { throw "PACKET: путь вне репозитория: $f" }
        # 2) ограничения — к нормализованному пути относительно корня
        $rel = $full.Substring($root.Length + 1)
        $segs = @($rel -split '\\' | Where-Object { $_ })
        if ($segs[0] -match '^(курс-|разборы-|чаты|учебная-база|входящие)') { throw "PACKET: файл не разрешён для пакета: $f" }
        foreach ($seg in $segs) { if ($seg.StartsWith('.')) { throw "PACKET: скрытые папки и файлы не берутся: $f" } }
        if ($rel -notmatch '\.(md|txt)$') { throw "PACKET: только .md и .txt: $f" }
        # 3) без ссылок и junction на всём пути от корня
        $p = $root
        foreach ($seg in $segs) {
            $p = Join-Path $p $seg
            if (Test-Path -LiteralPath $p) {
                if ((Get-Item -LiteralPath $p -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint) { throw "PACKET: ссылка или junction на пути: $f" }
            }
        }
        if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { throw "PACKET: нет файла $f" }
        $rel = $rel -replace '\\', '/'
        [void]$sb.AppendLine("=== $rel ===")
        [void]$sb.AppendLine([System.IO.File]::ReadAllText($full, $Utf8).Trim())
    }
    $t = $sb.ToString()
    if ($t.Length -gt $MaxPacket) { throw "PACKET: пакет $($t.Length) знаков, лимит $MaxPacket" }
    return $t
}

function Build-Prompt($s, [int]$r, [string]$w, [string]$replyId) {
    $other = if ($w -eq 'L') { 'S' } else { 'L' }
    $p = @"
Ты — $($Full[$w]) в проекте Crypto владельца Стаса. Это диалог через локальный координатор.
ID диалога: $($s.id). Раунд $r из 0–2. Реплика: $replyId. Собеседница: $($Names[$other]). Протокол: $(Split-Path (Get-MdPath $s) -Leaf)

Правила:
- Файлов репозитория у тебя нет. Опирайся только на вопрос, контекст и пакет сведений ниже.
- Ничего не запускай, никого не вызывай, координатор не запускай.
- Выводы по курсу Smart Money в период независимого изучения не передавай.
- По-русски, по пунктам, до $MaxWords слов, без лести. Ответ длиннее $HardWords слов будет отклонён.
- Решения принимает владелец; вы готовите позиции.

Вопрос: $($s.question)
"@
    if ($s.context) { $p += "`nКонтекст: $($s.context)`n" }
    if ($s.packet) { $p += "`nПакет сведений:`n$($s.packet)`n" }
    if ($r -eq 0) {
        $p += "`nРаунд 0: изложи свою НЕЗАВИСИМУЮ позицию. Позицию собеседницы ты не видишь.`n"
        $p += "`nПоследней строкой напиши ровно: ИТОГ: ПОЗИЦИЯ`n"
    } else {
        $p += "`nСнимок предыдущих раундов (одинаковый для обеих):`n"
        $ids = @()
        for ($k = 0; $k -lt $r; $k++) {
            foreach ($v in $Who) {
                $x = Get-Reply $s $k $v
                $p += "`n--- R$k-$v · раунд $k · $($Names[$v]) ---`n$($x.text.Trim())`n"
                $ids += "R$k-$v"
            }
        }
        $p += "`nРаунд ${r}: ответь на позицию собеседницы — что принимаешь, с чем не согласна и почему, твоё окончательное предложение.`n"
        $p += "`nПоследней строкой напиши ровно одно из двух (ровно одна строка ИТОГ на весь ответ):`n"
        $p += "ИТОГ: СОГЛАСНА · ВАРИАНТ: <код реплики, предложение которой принимаешь: $($ids -join ', ')>`n"
        $p += "ИТОГ: НЕ СОГЛАСНА`n"
        $p += "Согласие засчитывается, только если обе выберут один и тот же код.`n"
    }
    return $p
}

# ---------- разбор ответа ----------
function Get-Verdict([string]$text, [int]$r, $s) {
    $lines = @($text -split "`r?`n" | ForEach-Object { $_.TrimEnd() } | Where-Object { $_.Trim() })
    if (-not $lines.Count) { return @{ ok = $false; reason = 'пустой ответ' } }
    $itog = @($lines | Where-Object { $_ -cmatch '^\W*ИТОГ\W' })
    if ($itog.Count -ne 1) { return @{ ok = $false; reason = "неясный ответ: строк ИТОГ $($itog.Count), нужна одна" } }
    $last = $lines[-1].Trim()
    if ($last -cnotmatch '^\W*ИТОГ\W') { return @{ ok = $false; reason = 'неясный ответ: ИТОГ не последней строкой' } }
    if ($last.Length -gt 4 -and $last.StartsWith('**') -and $last.EndsWith('**')) { $last = $last.Substring(2, $last.Length - 4) }
    $body = if ($lines.Count -ge 2) { $lines[0..($lines.Count - 2)] -join ' ' } else { '' }
    $words = @($body -split '\s+' | Where-Object { $_ }).Count
    if ($words -lt 5) { return @{ ok = $false; reason = 'неясный ответ: нет содержательной части' } }
    if ($words -gt $HardWords) { return @{ ok = $false; reason = "ответ $words слов, предел $HardWords" } }
    if ($r -eq 0) {
        if ($last -ceq 'ИТОГ: ПОЗИЦИЯ') { return @{ ok = $true; kind = 'position' } }
        return @{ ok = $false; reason = 'неясный ответ: в раунде 0 нужна строка «ИТОГ: ПОЗИЦИЯ»' }
    }
    if ($last -ceq 'ИТОГ: НЕ СОГЛАСНА') { return @{ ok = $true; kind = 'disagree' } }
    if ($last -cmatch '^ИТОГ: СОГЛАСНА · ВАРИАНТ: (R([0-2])-([LS]))$') {
        $v = $Matches[1]; $k = [int]$Matches[2]; $vw = $Matches[3]
        if ($k -ge $r -or -not (Get-Reply $s $k $vw)) { return @{ ok = $false; reason = "неясный ответ: нет варианта $v в прошлых раундах" } }
        return @{ ok = $true; kind = 'agree'; variant = $v }
    }
    return @{ ok = $false; reason = 'неясный ответ: строка ИТОГ не по формату' }
}

# ---------- вызовы ----------
function Invoke-Process([string]$exe, [string]$argLine, [string]$stdin, [string]$workDir, [int]$timeout) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $exe; $psi.Arguments = $argLine; $psi.WorkingDirectory = $workDir
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = $Utf8; $psi.StandardErrorEncoding = $Utf8
    $p = [System.Diagnostics.Process]::Start($psi)
    $outTask = $p.StandardOutput.ReadToEndAsync(); $errTask = $p.StandardError.ReadToEndAsync()
    $bytes = $Utf8.GetBytes($stdin)
    $p.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length); $p.StandardInput.Close()
    if (-not $p.WaitForExit($timeout * 1000)) {
        try { $p.Kill() } catch {}
        return @{ TimedOut = $true; ExitCode = -1; Out = ''; Err = '' }
    }
    $p.WaitForExit()
    return @{ TimedOut = $false; ExitCode = $p.ExitCode; Out = $outTask.Result; Err = $errTask.Result }
}

function Find-Codex {
    if ($CodexExe) { if (Test-Path -LiteralPath $CodexExe) { return $CodexExe } else { return $null } }
    try { $pkg = Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction Stop | Sort-Object Version -Descending | Select-Object -First 1 }
    catch { throw "не удалось найти приложение Codex (Get-AppxPackage: $($_.Exception.GetType().Name))" }
    if (-not $pkg) { return $null }
    $exe = Join-Path $pkg.InstallLocation 'app\resources\codex.exe'
    if (Test-Path $exe) { return $exe } else { return $null }
}

# Переменные окружения, которые переключают клиентов на платный API или другого провайдера
function Get-ProviderVars {
    $bad = @()
    foreach ($e in [Environment]::GetEnvironmentVariables().GetEnumerator()) {
        $n = [string]$e.Key; $v = [string]$e.Value
        if (-not $v) { continue }
        if ($n -match '^ANTHROPIC_' -or $n -match '^AZURE_OPENAI' -or $n -in @('OPENAI_API_KEY', 'OPENAI_BASE_URL', 'OPENAI_API_BASE', 'CODEX_API_KEY', 'AWS_BEARER_TOKEN_BEDROCK')) { $bad += $n }
        elseif ($n -match '^CLAUDE_CODE_USE_' -and $v -notin @('0', 'false')) { $bad += $n }
    }
    return @($bad | Sort-Object)
}

# Значение ключа TOML: строка в "…" или '…' — иначе неоднозначно (вернёт $null)
function Get-TomlValues([string]$text, [string]$key) {
    $body = ($text -split "`r?`n" | Where-Object { $_ -notmatch '^\s*#' }) -join "`n"     # целые строки-комментарии не считаем
    $rx = '(?<![\w-])["'']?' + [regex]::Escape($key) + '["'']?\s*=\s*(?<v>"(?:[^"\\\n]|\\.)*"|''[^''\n]*''|[^\s,}#]*)'
    foreach ($m in [regex]::Matches($body, $rx)) {
        $v = $m.Groups['v'].Value
        if ($v.StartsWith('"""') -or $v.StartsWith("'''")) { ,$null; continue }
        if ($v.Length -ge 2 -and (($v[0] -eq '"' -and $v[-1] -eq '"') -or ($v[0] -eq "'" -and $v[-1] -eq "'"))) {
            $inner = $v.Substring(1, $v.Length - 2)
            if ($v[0] -eq '"' -and $inner.Contains('\')) { ,$null } else { ,$inner }       # экранирование — считаем неоднозначным
        } else { ,$null }                                                                       # без кавычек — неоднозначно
    }
    # неподдерживаемая форма: ключ встречается там, где значение не разобрано, — считаем неоднозначным
    $raw = [regex]::Matches($body, '(?<![\w-])' + [regex]::Escape($key) + '(?![\w-])').Count
    if ($raw -gt [regex]::Matches($body, $rx).Count) { ,$null }
}

function Test-CodexConfig([string]$text) {
    $errs = @()
    foreach ($v in @(Get-TomlValues $text 'model_provider')) {
        if ($null -eq $v) { $errs += 'model_provider задан неоднозначно' } elseif ($v -cne 'openai') { $errs += "model_provider = $v (нужен openai)" }
    }
    foreach ($k in 'preferred_auth_method', 'forced_login_method') {
        foreach ($v in @(Get-TomlValues $text $k)) {
            if ($null -eq $v) { $errs += "$k задан неоднозначно" } elseif ($v -cne 'chatgpt') { $errs += "$k = $v (нужен chatgpt)" }
        }
    }
    if ($text -match '(?m)^\s*\[[^\]\n]*model_providers') { $errs += 'есть раздел [...model_providers...]' }
    if ($text -match '(?<![\w-])["'']?model_providers["'']?\s*[.=]') { $errs += 'есть model_providers' }
    if ($text -match 'OPENAI_API_KEY') { $errs += 'упомянут OPENAI_API_KEY' }
    if ($text -match '(?<![\w-])["'']?env_key["'']?\s*=') { $errs += 'есть env_key' }
    return $errs
}

function Test-LivePreflight {
    try { return @(Test-LivePreflightCore) }
    catch { return @("проверка не выполнена: $($_.Exception.Message)") }     # любая ошибка проверки — отказ с кодом 10
}

function Test-LivePreflightCore {
    $errs = @()
    if (-not $OwnerConfirmedNoOverage) { $errs += 'нет подтверждения владельца, что доплаты выключены (-OwnerConfirmedNoOverage); сам ключ ничего не проверяет в платёжном кабинете' }
    foreach ($n in Get-ProviderVars) { $errs += "задана переменная $n (возможна подмена платным API или провайдером)" }
    # конфликтующие настройки клиентов
    $claudeFiles = @($ClaudeSettingsPath, ($ClaudeSettingsPath -replace 'settings\.json$', 'settings.local.json'),
        (Join-Path $env:ProgramData 'ClaudeCode\managed-settings.json'), (Join-Path $env:ProgramFiles 'ClaudeCode\managed-settings.json'))
    foreach ($f in $claudeFiles | Select-Object -Unique) {
        if ($f -and (Test-Path -LiteralPath $f)) {
            $t = [System.IO.File]::ReadAllText($f, $Utf8)
            if ($t -match '"apiKeyHelper"|ANTHROPIC_|CLAUDE_CODE_USE_|"awsAuthRefresh"|"awsCredentialExport"') { $errs += "Claude: в $f есть настройка ключа API или другого провайдера" }
        }
    }
    if ($CodexConfigPath -and (Test-Path -LiteralPath $CodexConfigPath)) {
        foreach ($m in Test-CodexConfig ([System.IO.File]::ReadAllText($CodexConfigPath, $Utf8))) { $errs += "Codex: в ${CodexConfigPath}: $m" }
    }
    if ($errs.Count -and -not $PreflightOnly) { return $errs }     # без подтверждения клиентов не трогаем
    $t = [Math]::Min($TimeoutSec, 60)
    # Claude: успешное завершение + однозначный вход по подписке
    if (-not (Test-Path -LiteralPath $ClaudeExe)) { $errs += "нет $ClaudeExe" } else {
        $a = Invoke-Process $ClaudeExe 'auth status' '' $env:TEMP $t
        $j = $null
        if (-not $a.TimedOut) { try { $j = $a.Out | ConvertFrom-Json } catch { $j = $null } }
        if ($a.TimedOut) { $errs += 'Claude: auth status не ответил (тайм-аут)' }
        elseif ($a.ExitCode -ne 0) { $errs += "Claude: auth status завершился с кодом $($a.ExitCode)" }
        elseif (-not $j -or $j.loggedIn -ne $true -or $j.authMethod -ne 'claude.ai' -or $j.apiProvider -ne 'firstParty' -or -not $j.subscriptionType) {
            $errs += 'Claude: вход не подтверждён как подписка claude.ai (firstParty)'
        }
    }
    # Codex: успешное завершение + однозначный вход через ChatGPT
    $cx = Find-Codex
    if (-not $cx) { $errs += 'нет codex.exe' } else {
        $c = Invoke-Process $cx 'login status' '' $env:TEMP $t
        $txt = "$($c.Out)`n$($c.Err)"
        if ($c.TimedOut) { $errs += 'Codex: login status не ответил (тайм-аут)' }
        elseif ($c.ExitCode -ne 0) { $errs += "Codex: login status завершился с кодом $($c.ExitCode)" }
        elseif ($txt -notmatch '(?m)^\s*Logged in using ChatGPT\s*$' -or $txt -match '(?i)api key') { $errs += 'Codex: вход не подтверждён как подписка ChatGPT' }
    }
    return $errs
}

function Invoke-Agent($s, [string]$w, [string]$prompt) {
    $work = Join-Path $StateDir "$($s.slug)-work"          # пустая папка: репозиторий моделям не виден
    New-Item -ItemType Directory -Force -Path $work | Out-Null
    if ($s.mode -eq 'stub') {
        $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $r = Invoke-Process $ps "-NoProfile -ExecutionPolicy Bypass -File `"$StubAgent`" -Who $w" $prompt $work $TimeoutSec
        $r.Answer = $r.Out; return $r
    }
    if ($w -eq 'L') {
        $outFile = Join-Path $StateDir "$($s.slug)-codex-out.txt"
        if (Test-Path $outFile) { Remove-Item $outFile -Force }
        $r = Invoke-Process (Find-Codex) "exec -s read-only --ephemeral --skip-git-repo-check -C `"$work`" -o `"$outFile`" -" $prompt $work $TimeoutSec
        $r.Answer = if (Test-Path $outFile) { [System.IO.File]::ReadAllText($outFile, $Utf8) } else { '' }
        return $r
    }
    $r = Invoke-Process $ClaudeExe '-p --restricted --strict-mcp-config --tools "" --permission-prompts none --no-session-persistence --output-format text' $prompt $work $TimeoutSec
    $r.Answer = $r.Out; return $r
}

# Возвращает $null (успех) или @{ kind = 'definite'|'uncertain'; reason }
function Get-Failure($res, $verdict) {
    if ($res.TimedOut) { return @{ kind = 'uncertain'; reason = 'тайм-аут' } }
    if ($res.Err -match $BillingPattern) { return @{ kind = 'definite'; reason = 'лимит, оплата или вход (сигнал клиента)' } }
    if ($res.ExitCode -ne 0) {
        if ($res.Out -match $BillingPattern) { return @{ kind = 'definite'; reason = 'лимит, оплата или вход (сигнал клиента)' } }
        return @{ kind = 'uncertain'; reason = "код выхода $($res.ExitCode)" }
    }
    if (-not $verdict.ok) {
        if ($res.Answer.Length -lt 400 -and $res.Answer -match $BillingPattern) { return @{ kind = 'definite'; reason = 'лимит, оплата или вход (текст клиента)' } }
        return @{ kind = 'definite'; reason = $verdict.reason }
    }
    return $null
}

# ---------- публикация ----------
function Invoke-Git([string[]]$a) {
    $ErrorActionPreference = 'Continue'      # stderr git не должен превращаться в исключение
    $o = & $GitExe -C $script:S.repoDir @a 2>&1
    return @{ code = $LASTEXITCODE; out = (@($o) -join "`n").Trim() }
}
function Publish($s) {
    $md = Get-MdPath $s
    $b = Invoke-Git @('rev-parse', '--abbrev-ref', 'HEAD')
    if ($b.code -ne 0 -or $b.out -ne $PublishBranch) { Stop-Dialog 11 "Публикация отменена: ветка «$($b.out)», ожидалась «$PublishBranch». Протокол остался локально." }
    $st = Invoke-Git @('diff', '--cached', '--quiet')
    if ($st.code -ne 0) { Stop-Dialog 11 'Публикация отменена: в индексе есть чужие изменения.' }
    foreach ($step in @(, @('fetch', '-q', 'origin')) + @(, @('pull', '-q', '--ff-only'))) {
        $g = Invoke-Git $step
        if ($g.code -ne 0) { Stop-Dialog 11 "Публикация отменена: git $($step -join ' ') — код $($g.code)." }
    }
    $ahead = Invoke-Git @('rev-list', '--count', "origin/$PublishBranch..HEAD")
    if ($ahead.code -ne 0 -or $ahead.out -ne '0') { Stop-Dialog 11 "Публикация отменена: есть неотправленные локальные коммиты ($($ahead.out))." }
    $g = Invoke-Git @('add', '--', $md)
    if ($g.code -ne 0) { Stop-Dialog 11 "Публикация отменена: git add — код $($g.code)." }
    $g = Invoke-Git @('-c', 'user.name=myenotshop', '-c', 'user.email=myenotshop@users.noreply.github.com', 'commit', '-q', '-m', "Диалог $($s.id): $($s.status)", '--', $md)
    if ($g.code -ne 0) { Stop-Dialog 11 "Публикация отменена: git commit — код $($g.code)." }
    $ahead = Invoke-Git @('rev-list', '--count', "origin/$PublishBranch..HEAD")
    if ($ahead.code -ne 0 -or $ahead.out -ne '1') { Stop-Dialog 11 "Публикация отменена после коммита: к отправке $($ahead.out) коммитов вместо 1. Push не выполнен." }
    $g = Invoke-Git @('push', '-q', 'origin', "HEAD:$PublishBranch")
    if ($g.code -ne 0) { Stop-Dialog 11 "Push не удался (код $($g.code)). Коммит остался локально." }
    Say "Протокол опубликован в $PublishBranch."
}

function Finish($s, [string]$status, [string]$reason, [string]$kind) {
    $s.status = $status
    $s.blockReason = if ($reason) { $reason } else { $null }
    $s.blockKind = if ($kind) { $kind } else { $null }     # [string]-параметр превращает $null в '' — не сохраняем пустую строку
    Write-Md $s
    Save-State $s
    if ($Commit) { Publish $s }
}

function Add-Attempt($s, [string]$id, [string]$outcome, [string]$reason) {
    $kyiv = [System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'FLE Standard Time')
    $s.attempts = @(@($s.attempts) | Where-Object { $_ }) + [pscustomobject]@{ id = $id; outcome = $outcome; reason = $reason; time = $kyiv.ToString('dd.MM HH:mm:ss') }
}

# ================= основной ход =================
$env:CRYPTO_DIALOG_ACTIVE = '1'
$code = 0
try {
    $S = $null
    if ($PreflightOnly) {
        $pf = @(Test-LivePreflight)
        if ($pf.Count) { Stop-Dialog 10 ("Не готово к live: " + ($pf -join '; ')) }
        Stop-Dialog 0 'Проверка перед live пройдена. Модели не вызывались, состояние не создавалось.'
    }
    if (Test-Path $statePath) {
        try { $S = [System.IO.File]::ReadAllText($statePath, $Utf8) | ConvertFrom-Json } catch { Stop-Dialog 9 "Состояние $statePath не читается. Ничего не меняю." }
        $bad = Test-StateValid $S
        if ($bad) { Stop-Dialog 9 "Состояние повреждено: $bad. Ничего не меняю." }
        $S.replies = @(@($S.replies) | Where-Object { $_ })
        $S.attempts = @(@($S.attempts) | Where-Object { $_ })
        # возобновление: явно переданное должно совпасть с сохранённым
        $diff = @()
        $stored = @{
            Mode = $S.mode; RepoDir = $S.repoDir; OutDir = $S.outDir; Question = $S.question
            Context = [string]$S.context; ContextFiles = (@($S.contextFiles | Where-Object { $_ }) -join '|'); MaxCalls = [string]$S.maxCalls
        }
        foreach ($k in $stored.Keys) {
            if (-not $PSBoundParameters.ContainsKey($k)) { continue }
            $given = $PSBoundParameters[$k]
            if ($k -eq 'ContextFiles') { $given = (@($given | Where-Object { $_ }) -join '|') }
            if ($k -in 'RepoDir', 'OutDir') { $given = [System.IO.Path]::GetFullPath($given) }
            if ([string]$given -ne [string]$stored[$k]) { $diff += $k }
        }
        if ($diff.Count) { Stop-Dialog 8 "Запуск не совпадает с сохранённым диалогом: $($diff -join ', '). Ничего не меняю и не вызываю." }
        if ($S.mode -eq 'live') {
            $pf = @(Test-LivePreflight)
            if ($pf.Count) { Stop-Dialog 10 ("Живой режим не разрешён: " + ($pf -join '; ')) }
        }
        if ((Get-Hash (Get-MdPath $S)) -ne $S.mdHash) { Stop-Dialog 7 "Протокол $(Get-MdPath $S) не совпадает с состоянием. Покажи владельцу; ничего не меняю." }
    } else {
        if (-not $Question) { Stop-Dialog 2 'Новый диалог: нужен -Question.' }
        if ($Question.Length -gt $MaxQuestion) { Stop-Dialog 2 "Вопрос длиннее $MaxQuestion знаков." }
        if ($Context -and $Context.Length -gt $MaxContext) { Stop-Dialog 2 "Контекст длиннее $MaxContext знаков." }
        if (-not $Mode) { $Mode = 'stub' }
        if (-not $RepoDir) { $RepoDir = Split-Path -Parent $here }
        $RepoDir = [System.IO.Path]::GetFullPath($RepoDir)
        if (-not $OutDir) { $OutDir = Join-Path $RepoDir 'обсуждения' }
        $OutDir = [System.IO.Path]::GetFullPath($OutDir)
        try { $packet = Get-Packet $RepoDir $ContextFiles } catch { Stop-Dialog 2 ($_.Exception.Message -replace '^PACKET: ', 'Пакет сведений: ') }
        if ($Mode -eq 'live') {
            $pf = @(Test-LivePreflight)
            if ($pf.Count) { Stop-Dialog 10 ("Живой режим не разрешён: " + ($pf -join '; ')) }
        }
        $kyiv = [System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'FLE Standard Time')
        $S = [pscustomobject]@{
            id = "DLG-$($kyiv.ToString('yyyyMMdd'))-$slug"; slug = $slug; topic = $Topic
            date = $kyiv.ToString('yyyy-MM-dd'); started = $kyiv.ToString('dd.MM.yyyy HH:mm')
            mode = $Mode; repoDir = $RepoDir; outDir = $OutDir
            question = $Question; context = [string]$Context; contextFiles = @($ContextFiles | Where-Object { $_ }); packet = $packet
            status = 'open'; blockReason = $null; blockKind = $null; agreedVariant = $null
            calls = 0; maxCalls = $MaxCalls; lastStep = 'создан'; lastRound = -1
            pending = $null; replies = @(); attempts = @(); mdHash = $null
        }
        if (Test-Path -LiteralPath (Get-MdPath $S)) { Stop-Dialog 7 "Файл $(Get-MdPath $S) уже есть, а состояния нет. Чужой протокол не трогаю." }
        Write-Md $S -CreateNew
        Save-State $S
    }

    # --- снятие остановки: только явным решением ---
    if ($S.status -eq 'blocked') {
        if ($S.blockKind -eq 'uncertain') {
            if (-not $RetryUncertain) { Stop-Dialog 5 "Остановлен с неопределённым исходом: $($S.blockReason). Повтор — только с -RetryUncertain." }
            Say "Владелец разрешил повтор неопределённого вызова: $($S.blockReason)"
        } else {
            if (-not $Unblock) { Stop-Dialog 5 "Остановлен: $($S.blockReason). Продолжение — только с -Unblock." }
            Say "Владелец снял остановку: $($S.blockReason)"
        }
        $S.status = 'open'; $S.blockReason = $null; $S.blockKind = $null; $S.pending = $null
        Write-Md $S
        Save-State $S
    }
    if ($S.status -ne 'open') { Stop-Dialog 0 "Диалог $($S.id) уже завершён: $($S.status). Новых вызовов нет." }
    if ($S.pending) {
        Add-Attempt $S $S.pending.attempt 'uncertain' 'координатор прервался во время вызова'
        $S.pending = $null
        Finish $S 'blocked' 'неопределённый результат прошлого вызова; повтора нет' 'uncertain'
        Stop-Dialog 5 $S.blockReason
    }

    $callsThisRun = 0
    foreach ($r in $Rounds) {
        foreach ($w in $Who) {
            if (Get-Reply $S $r $w) { continue }
            if ($S.calls -ge $S.maxCalls) {
                $other = if ($w -eq 'L') { 'S' } else { 'L' }
                $why = if (Get-Reply $S $r $other) { "неполная пара в раунде $r" } else { "перед раундом $r" }
                Finish $S 'budget' "бюджет вызовов исчерпан: $why" $null
                Stop-Dialog 0 "Бюджет вызовов исчерпан ($why)."
            }
            if ($StopAfterCalls -gt 0 -and $callsThisRun -ge $StopAfterCalls) { Stop-Dialog 6 'Проверочный обрыв.' }

            $replyId = "$($S.id)-R$r-$w"
            $n = @(@($S.attempts) | Where-Object { $_ -and $_.id -like "$replyId-A*" }).Count + 1
            $attempt = "$replyId-A$n"
            $prompt = Build-Prompt $S $r $w $replyId
            if ($prompt.Length -gt $MaxPrompt) { Finish $S 'blocked' "запрос $($prompt.Length) знаков, лимит $MaxPrompt" 'definite'; Stop-Dialog 5 $S.blockReason }
            $S.pending = [pscustomobject]@{ who = $w; round = $r; attempt = $attempt }
            $S.calls = [int]$S.calls + 1
            Save-State $S                                       # отметка «жду ответа» до вызова
            $callsThisRun++
            Say "Вызов $($S.calls)/$($S.maxCalls): $($Names[$w]), раунд $r ($attempt)"

            $res = Invoke-Agent $S $w $prompt
            $verdict = Get-Verdict $res.Answer $r $S
            $fail = Get-Failure $res $verdict
            $S.pending = $null
            if ($fail) {
                Add-Attempt $S $attempt $fail.kind $fail.reason
                Finish $S 'blocked' "$($Names[$w]), раунд ${r}: $($fail.reason)" $fail.kind
                Stop-Dialog 5 "Стоп: $($S.blockReason)"
            }
            Add-Attempt $S $attempt 'ok' ''
            $S.replies = @($S.replies) + [pscustomobject]@{ id = $replyId; round = $r; who = $w; kind = $verdict.kind; variant = $verdict.variant; text = $res.Answer.Trim() }
            $S.lastStep = "$replyId получена"
            Save-State $S                                       # ответ сохранён сразу
        }
        $S.lastRound = $r
        $S.lastStep = "раунд $r завершён"
        Write-Md $S
        Save-State $S
        if ($r -ge 1) {
            $l = Get-Reply $S $r 'L'; $sv = Get-Reply $S $r 'S'
            if ($l.kind -eq 'agree' -and $sv.kind -eq 'agree') {
                if ($l.variant -eq $sv.variant) {
                    $S.agreedVariant = $l.variant
                    Finish $S 'agreed' $null $null
                    Stop-Dialog 0 "Согласие в раунде $r на варианте $($l.variant)."
                }
                if ($r -eq 2) { Finish $S 'review' "обе согласны, но варианты разные: $($l.variant) и $($sv.variant)" $null; Stop-Dialog 0 'Нужна сверка: разные варианты.' }
                Say "Обе согласны, но варианты разные ($($l.variant) / $($sv.variant)) — следующий раунд."
            }
        }
    }
    Finish $S 'disagreed' $null $null
    Say 'Три раунда пройдены, согласия нет.'
} catch {
    if ($_.Exception.Message -eq 'MDCHANGED') { Say 'Стоп: протокол изменён во время работы. Ничего не перезаписываю.'; $code = 7 }
    else { Say "Ошибка: $($_.Exception.Message)"; $code = 1 }
} finally {
    Remove-Item Env:\CRYPTO_DIALOG_ACTIVE -ErrorAction SilentlyContinue
    $lock.Dispose()
}
exit $code

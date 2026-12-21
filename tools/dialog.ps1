<#
.SYNOPSIS
  Координатор диалога Людочка (Codex) <-> Светочка (Claude Code). Резервный режим из COM-001.

.DESCRIPTION
  Раунды 0–2, не больше 6 вызовов (считая неудачные). Раунд 0 — независимые позиции,
  в раундах 1–2 обе получают одинаковый снимок предыдущих раундов. Стоп при согласии обеих,
  по исчерпанию бюджета, лимите, ошибке входа, тайм-ауте или неясном ответе — без повторов.
  Модели только читают репозиторий. Протокол пишет только координатор.
  Техническое состояние — вне репозитория: %USERPROFILE%\.crypto-dialog\.

  По умолчанию режим stub (заглушка, без расходов). Живые вызовы — только с -Mode live.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools\dialog.ps1 -Topic choch -Question "..." -Mode stub -StubAgent tools\dialog-stub.ps1
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Topic,
    [string]$Question,
    [string]$Context = '',
    [ValidateSet('stub', 'live')][string]$Mode = 'stub',
    [string]$RepoDir,
    [string]$OutDir,
    [string]$StateDir = (Join-Path $env:USERPROFILE '.crypto-dialog'),
    [int]$MaxCalls = 6,
    [int]$TimeoutSec = 600,
    [string]$StubAgent,
    [int]$StopAfterCalls = 0,   # только для проверки обрыва
    [switch]$Unblock,           # решение владельца: снять blocked и продолжить
    [switch]$Commit
)

$ErrorActionPreference = 'Stop'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$Rounds = 0..2
$Who = @('L', 'S')
$Names = @{ L = 'Людочка'; S = 'Светочка' }
$Full = @{ L = 'Людочка (ChatGPT, через Codex)'; S = 'Светочка (Claude, через Claude Code)' }

function Say([string]$m) { Write-Host "[dialog] $m" }

# --- защита от рекурсии ---
if ($env:CRYPTO_DIALOG_ACTIVE) { Say 'Отказ: координатор вызван изнутри диалога (CRYPTO_DIALOG_ACTIVE).'; exit 3 }

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $RepoDir) { $RepoDir = Split-Path -Parent $here }
if (-not $StubAgent) { $StubAgent = Join-Path $here 'dialog-stub.ps1' }
if (-not $OutDir) { $OutDir = Join-Path $RepoDir 'обсуждения' }
$slug = ($Topic.ToLower() -replace '[^\p{L}\p{Nd}]+', '-').Trim('-')
if (-not $slug) { Say 'Пустая тема.'; exit 2 }
New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
$statePath = Join-Path $StateDir "$slug.json"

# --- блокировка повторного запуска: файл открыт монопольно, пока процесс жив ---
try {
    $lock = [System.IO.File]::Open((Join-Path $StateDir 'lock'), 'OpenOrCreate', 'ReadWrite', 'None')
} catch {
    Say 'Отказ: координатор уже запущен (lock занят).'; exit 4
}

function Save-State($s) {
    $tmp = "$statePath.tmp"
    [System.IO.File]::WriteAllText($tmp, (ConvertTo-Json -InputObject $s -Depth 8), $Utf8)
    if (Test-Path $statePath) { [System.IO.File]::Replace($tmp, $statePath, [NullString]::Value) } else { [System.IO.File]::Move($tmp, $statePath) }
}

function Get-Reply($s, [int]$r, [string]$w) {
    foreach ($x in @($s.replies)) { if ($x -and $x.round -eq $r -and $x.who -eq $w) { return $x } }
    return $null
}

function Test-RoundDone($s, [int]$r) { (Get-Reply $s $r 'L') -and (Get-Reply $s $r 'S') }

function Test-Agrees([string]$text) {
    $last = ($text -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -Last 1)
    return [bool]($last -and $last.Trim() -match '^\**ИТОГ:\s*СОГЛАСНА\**\s*$')
}

function Test-HasItog([string]$text) {
    $last = ($text -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -Last 1)
    return [bool]($last -and $last.Trim() -match '^\**ИТОГ:\s*(НЕ\s+)?СОГЛАСНА\**\s*$')
}

function Get-MdPath($s) { Join-Path $OutDir "$($s.date)-диалог-$($s.slug).md" }

function Write-Md($s) {
    $sb = New-Object System.Text.StringBuilder
    $statusRu = @{ open = 'идёт'; agreed = 'согласие'; disagreed = 'разногласие'; blocked = 'остановлен' }[$s.status]
    [void]$sb.AppendLine("# Диалог Людочка ↔ Светочка: $($s.topic)")
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine("ID: $($s.id) · Начат: $($s.started) (Киев) · Координатор: tools/dialog.ps1 · Режим: $($s.mode)")
    [void]$sb.AppendLine("Статус: $statusRu · Вызовов: $($s.calls) из $($s.maxCalls) · Последний завершённый шаг: $($s.lastStep)")
    if ($s.blockReason) { [void]$sb.AppendLine("Причина остановки: $($s.blockReason)") }
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Вопрос')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine($s.question)
    if ($s.context) { [void]$sb.AppendLine(''); [void]$sb.AppendLine("Контекст: $($s.context)") }
    foreach ($r in $Rounds) {
        if (-not (Test-RoundDone $s $r)) { continue }   # раунд раскрывается только целиком
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine("## Раунд $r")
        foreach ($w in $Who) {
            $x = Get-Reply $s $r $w
            [void]$sb.AppendLine('')
            [void]$sb.AppendLine("### $($Names[$w]) · $($x.id)")
            [void]$sb.AppendLine('')
            [void]$sb.AppendLine($x.text.Trim())
        }
    }
    if ($s.status -ne 'open') {
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('## Итог координатора')
        [void]$sb.AppendLine('')
        switch ($s.status) {
            'agreed'    { [void]$sb.AppendLine("Обе стороны написали «ИТОГ: СОГЛАСНА» в раунде $($s.lastRound). Согласованные пункты — в последних репликах.") }
            'disagreed' { [void]$sb.AppendLine('Согласия нет. Разногласия и способ их проверки — в последних репликах. Обоснованное разногласие — нормальный итог.') }
            'blocked'   { [void]$sb.AppendLine('Диалог остановлен без автоматического повтора. Продолжить можно только по решению владельца (-Unblock).') }
        }
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('**Решает Стас.**')
    }
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
    $md = Get-MdPath $s
    [System.IO.File]::WriteAllText($md, $sb.ToString(), $Utf8)
    $s.mdHash = (Get-FileHash -Algorithm SHA256 $md).Hash
}

function Build-Prompt($s, [int]$r, [string]$w, [string]$replyId) {
    $other = if ($w -eq 'L') { 'S' } else { 'L' }
    $md = Split-Path (Get-MdPath $s) -Leaf
    $p = @"
Ты — $($Full[$w]) в проекте Crypto владельца Стаса. Это диалог через локальный координатор.
ID диалога: $($s.id). Раунд $r из 0–2. Реплика: $replyId. Собеседница: $($Names[$other]).

Правила:
- Только читай файлы репозитория. Ничего не меняй, ничего не запускай, никого не вызывай, координатор не запускай.
- Не открывай протокол этого диалога (обсуждения/$md) и папку состояния координатора.
- Выводы по курсу Smart Money в период независимого изучения не передавай.
- По-русски, по пунктам, до 250 слов, без лести. Ссылайся на файлы.
- Решения принимает владелец; вы готовите позиции.
Опорные файлы: решения.md, задачи.md, обсуждения/README.md.

Вопрос: $($s.question)
"@
    if ($s.context) { $p += "`nКонтекст: $($s.context)`n" }
    if ($r -eq 0) {
        $p += "`nРаунд 0: изложи свою НЕЗАВИСИМУЮ позицию. Позицию собеседницы ты не видишь.`n"
    } else {
        $p += "`nСнимок предыдущих раундов (одинаковый для обеих):`n"
        for ($k = 0; $k -lt $r; $k++) {
            foreach ($v in $Who) {
                $x = Get-Reply $s $k $v
                $p += "`n--- Раунд $k · $($Names[$v]) ---`n$($x.text.Trim())`n"
            }
        }
        $p += "`nРаунд ${r}: ответь на позицию собеседницы — что принимаешь, с чем не согласна и почему, твоё окончательное предложение.`n"
    }
    $p += "`nПоследней строкой напиши ровно одно из двух: «ИТОГ: СОГЛАСНА» (вопрос решён, с собеседницей согласна) или «ИТОГ: НЕ СОГЛАСНА».`n"
    return $p
}

function Invoke-Process([string]$exe, [string]$argLine, [string]$stdin, [string]$workDir) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $exe
    $psi.Arguments = $argLine
    $psi.WorkingDirectory = $workDir
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = $Utf8
    $psi.StandardErrorEncoding = $Utf8
    $p = [System.Diagnostics.Process]::Start($psi)
    $outTask = $p.StandardOutput.ReadToEndAsync()
    $errTask = $p.StandardError.ReadToEndAsync()
    $bytes = $Utf8.GetBytes($stdin)
    $p.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length)
    $p.StandardInput.Close()
    if (-not $p.WaitForExit($TimeoutSec * 1000)) {
        try { $p.Kill() } catch {}
        return @{ TimedOut = $true; ExitCode = -1; Out = ''; Err = '' }
    }
    $p.WaitForExit()
    return @{ TimedOut = $false; ExitCode = $p.ExitCode; Out = $outTask.Result; Err = $errTask.Result }
}

function Find-Codex {
    $pkg = Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction SilentlyContinue | Sort-Object Version -Descending | Select-Object -First 1
    if (-not $pkg) { throw 'Приложение Codex не найдено.' }
    $exe = Join-Path $pkg.InstallLocation 'app\resources\codex.exe'
    if (-not (Test-Path $exe)) { throw "Нет $exe" }
    return $exe
}

function Invoke-Agent([string]$w, [string]$prompt) {
    if ($Mode -eq 'stub') {
        $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $r = Invoke-Process $ps "-NoProfile -ExecutionPolicy Bypass -File `"$StubAgent`" -Who $w" $prompt $RepoDir
        $r.Answer = $r.Out
        return $r
    }
    if ($w -eq 'L') {
        $outFile = Join-Path $StateDir "$slug-codex-out.txt"
        if (Test-Path $outFile) { Remove-Item $outFile -Force }
        $r = Invoke-Process (Find-Codex) "exec -s read-only --ephemeral -C `"$RepoDir`" -o `"$outFile`" -" $prompt $RepoDir
        $r.Answer = if (Test-Path $outFile) { [System.IO.File]::ReadAllText($outFile, $Utf8) } else { '' }
        return $r
    }
    $claude = Join-Path $env:USERPROFILE '.local\bin\claude.exe'
    $r = Invoke-Process $claude '-p --restricted --strict-mcp-config --tools Read,Grep,Glob --permission-prompts none --no-session-persistence --output-format text' $prompt $RepoDir
    $r.Answer = $r.Out
    return $r
}

function Get-Failure($res) {
    if ($res.TimedOut) { return 'тайм-аут' }
    $all = "$($res.Err)`n$($res.Answer)"
    if ($all -match '(?i)usage limit|rate limit|hit your limit|limit reached|quota|billing|payment|credit|not logged in|log ?in required|unauthori[sz]ed|\b40[13]\b') {
        if ($res.ExitCode -ne 0 -or -not (Test-HasItog $res.Answer)) { return 'лимит, оплата или вход' }
    }
    if ($res.ExitCode -ne 0) { return "код выхода $($res.ExitCode)" }
    if (-not $res.Answer.Trim()) { return 'пустой ответ' }
    if (-not (Test-HasItog $res.Answer)) { return 'неясный ответ: нет строки «ИТОГ: …»' }
    return $null
}

function Finish($s, [string]$status, [string]$reason) {
    $s.status = $status
    if ($reason) { $s.blockReason = $reason }
    Write-Md $s
    Save-State $s
    if ($Commit) {
        $md = Get-MdPath $s
        git -C $RepoDir add -- $md
        git -C $RepoDir -c user.name=myenotshop -c user.email=myenotshop@users.noreply.github.com commit -q -m "Диалог $($s.id): $status" -- $md
        git -C $RepoDir pull -q --ff-only
        git -C $RepoDir push -q
    }
}

$env:CRYPTO_DIALOG_ACTIVE = '1'
$code = 0
try {
    # --- состояние ---
    if (Test-Path $statePath) {
        $s = Get-Content -Raw -Encoding UTF8 $statePath | ConvertFrom-Json
        $s.replies = @($s.replies | Where-Object { $_ })
    } else {
        if (-not $Question) { Say 'Новый диалог: нужен -Question.'; exit 2 }
        $kyiv = [System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'FLE Standard Time')
        $s = [pscustomobject]@{
            id = "DLG-$($kyiv.ToString('yyyyMMdd'))-$slug"; slug = $slug; topic = $Topic
            date = $kyiv.ToString('yyyy-MM-dd'); started = $kyiv.ToString('dd.MM.yyyy HH:mm')
            question = $Question; context = $Context; mode = $Mode
            status = 'open'; blockReason = $null; calls = 0; maxCalls = $MaxCalls
            lastStep = 'создан'; lastRound = -1; pending = $null; replies = @(); mdHash = $null
        }
        Write-Md $s
        Save-State $s
    }

    # --- протокол не должен расходиться с состоянием ---
    $md = Get-MdPath $s
    $actual = if (Test-Path $md) { (Get-FileHash -Algorithm SHA256 $md).Hash } else { $null }
    if ($actual -ne $s.mdHash) {
        Say "Стоп: протокол $md не совпадает с состоянием координатора. Покажи расхождение владельцу; автоматически ничего не делаю."
        exit 7
    }

    if ($Unblock -and $s.status -eq 'blocked') {
        Say "Владелец снял остановку: $($s.blockReason)"
        $s.status = 'open'; $s.blockReason = $null; $s.pending = $null
        Save-State $s
    }
    if ($s.status -ne 'open') {
        Say "Диалог $($s.id) уже завершён: $($s.status). Новых вызовов нет."
        if ($s.status -eq 'blocked') { exit 5 } else { exit 0 }
    }
    if ($s.pending) {
        Finish $s 'blocked' "неопределённый результат прошлого вызова ($($Names[$s.pending.who]), раунд $($s.pending.round)); повтора нет"
        Say $s.blockReason; exit 5
    }

    $callsThisRun = 0
    foreach ($r in $Rounds) {
        foreach ($w in $Who) {
            if (Get-Reply $s $r $w) { continue }
            if ($s.calls -ge $s.maxCalls) { Finish $s 'disagreed' 'бюджет вызовов исчерпан'; Say 'Бюджет вызовов исчерпан.'; exit 0 }
            if ($StopAfterCalls -gt 0 -and $callsThisRun -ge $StopAfterCalls) { Say 'Проверочный обрыв.'; exit 6 }

            $replyId = "$($s.id)-R$r-$w"
            $prompt = Build-Prompt $s $r $w $replyId
            $s.pending = [pscustomobject]@{ who = $w; round = $r; id = $replyId }
            $s.calls = [int]$s.calls + 1
            Save-State $s                       # отметка «жду ответа» до вызова
            $callsThisRun++
            Say "Вызов $($s.calls)/$($s.maxCalls): $($Names[$w]), раунд $r"

            $res = Invoke-Agent $w $prompt
            $fail = Get-Failure $res
            if ($fail) {
                $s.pending = $null
                Finish $s 'blocked' "$($Names[$w]), раунд ${r}: $fail"
                Say "Стоп: $($s.blockReason)"; exit 5
            }
            $s.replies = @($s.replies) + [pscustomobject]@{ id = $replyId; round = $r; who = $w; text = $res.Answer.Trim() }
            $s.pending = $null
            $s.lastStep = "$replyId получена"
            Save-State $s                       # ответ сохранён сразу
        }
        $s.lastRound = $r
        $s.lastStep = "раунд $r завершён"
        Write-Md $s                             # раунд раскрывается обеим сторонам целиком
        Save-State $s
        if ($r -ge 1 -and (Test-Agrees (Get-Reply $s $r 'L').text) -and (Test-Agrees (Get-Reply $s $r 'S').text)) {
            Finish $s 'agreed' $null; Say "Согласие в раунде $r."; exit 0
        }
    }
    Finish $s 'disagreed' $null
    Say 'Три раунда пройдены, согласия нет.'
} finally {
    Remove-Item Env:\CRYPTO_DIALOG_ACTIVE -ErrorAction SilentlyContinue
    $lock.Dispose()
}
exit $code

# SCR-001 · локальный сервер экрана «Активные монеты».
# Отдача статических файлов на http://localhost:<порт>/ (по умолчанию 8001).
# Без ключей, без фонового запуска: закрыть окно — сервер остановлен.
# Запись на диск — ОДНО исключение, разрешённое Стасом 21.12.2026 (SCR-004, вариант А):
#   POST /api/slices дописывает одну запись среза SLICE/0.1 строкой в
#   данные\срезы\live\scr-slices-ГГГГ-ММ-ДД-kyiv.ndjson (день по Киеву по полю key).
#   Только с этого компьютера (localhost), только своя страница (Origin), тело до 200 КБ,
#   повтор того же key не дописывается. Других путей записи нет.
# Запуск: powershell -NoProfile -ExecutionPolicy RemoteSigned -File tools\scr-001-serve.ps1 [-Port 8001] [-NoBrowser]
param(
    [int]$Port = 8001,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'

$repo = Split-Path -Parent $PSScriptRoot
$appDir = [System.IO.Path]::GetFullPath((Join-Path $repo 'screener'))
$fixtureDir = [System.IO.Path]::GetFullPath((Join-Path $repo 'проект'))

# Разрешённые пути: /screener/* -> screener\*, /fixture/SCR-001.json|svg -> проект\SCR-001.*
$fixtures = @{
    '/fixture/SCR-001.json' = (Join-Path $fixtureDir 'SCR-001.json')
    '/fixture/SCR-001.svg'  = (Join-Path $fixtureDir 'SCR-001.svg')
    '/fixture/SCR-001-minutes.json' = (Join-Path $fixtureDir 'SCR-001-minutes.json')
}
# SCR-004: единственная папка, куда сервер может писать
$liveDir = [System.IO.Path]::GetFullPath((Join-Path $repo 'данные\срезы\live'))
$maxBody = 200KB
$kyivTz = $null
foreach ($tzId in @('FLE Standard Time', 'Europe/Kyiv', 'Europe/Kiev')) {
    try { $kyivTz = [System.TimeZoneInfo]::FindSystemTimeZoneById($tzId); break } catch { }
}
$sliceKeys = @{}   # день (ГГГГ-ММ-ДД) -> HashSet ключей, уже записанных в файл дня
$utf8 = New-Object System.Text.UTF8Encoding($false)

$types = @{
    '.html' = 'text/html; charset=utf-8'
    '.js'   = 'text/javascript; charset=utf-8'
    '.css'  = 'text/css; charset=utf-8'
    '.json' = 'application/json; charset=utf-8'
    '.svg'  = 'image/svg+xml'
    '.png'  = 'image/png'
    '.ico'  = 'image/x-icon'
}
$csp = "default-src 'self'; connect-src 'self' https://fapi.binance.com; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'"

function Send-Reply($ctx, [int]$code, [byte[]]$body, [string]$type) {
    $r = $ctx.Response
    $r.StatusCode = $code
    $r.ContentType = $type
    $r.Headers['Cache-Control'] = 'no-store'
    $r.Headers['X-Content-Type-Options'] = 'nosniff'
    $r.Headers['Content-Security-Policy'] = $csp
    $r.ContentLength64 = $body.Length
    $r.OutputStream.Write($body, 0, $body.Length)
    $r.OutputStream.Close()
}

function Send-Json($ctx, [int]$code, $obj) {
    Send-Reply $ctx $code ($utf8.GetBytes(($obj | ConvertTo-Json -Compress))) 'application/json; charset=utf-8'
}

function Get-KyivDay([long]$key) {
    $utc = [System.DateTimeOffset]::FromUnixTimeMilliseconds($key).UtcDateTime
    return [System.TimeZoneInfo]::ConvertTimeFromUtc($utc, $kyivTz).ToString('yyyy-MM-dd')
}

function Get-DayKeys([string]$day, [string]$file) {
    if ($sliceKeys.ContainsKey($day)) { return ,$sliceKeys[$day] }
    $set = New-Object 'System.Collections.Generic.HashSet[long]'
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        foreach ($line in [System.IO.File]::ReadLines($file, $utf8)) {
            $m = [regex]::Match($line, '^\{"v":"SLICE/[^"]*","kind":"[a-z]+","key":(\d+)[,}]')
            if ($m.Success) { [void]$set.Add([long]$m.Groups[1].Value); continue }
            if ($line.Trim().Length -eq 0) { continue }
            try { $o = $line | ConvertFrom-Json; if ($o.key) { [void]$set.Add([long]$o.key) } } catch { }
        }
    }
    $sliceKeys[$day] = $set
    return ,$set
}

# SCR-004 · POST /api/slices: принять одну запись SLICE/0.1 и дописать её в файл дня.
function Save-Slice($ctx) {
    $rq = $ctx.Request
    $origin = $rq.Headers['Origin']
    $okOrigins = @("http://localhost:$Port", "http://127.0.0.1:$Port")
    $hostHdr = $rq.Headers['Host']
    if (-not $rq.IsLocal -or -not ($okOrigins -contains "http://$hostHdr")) {
        Send-Json $ctx 403 @{ ok = $false; error = 'запись принимается только с этого компьютера (localhost)' }; return
    }
    if (-not $origin -or -not ($okOrigins -contains $origin)) {
        Send-Json $ctx 403 @{ ok = $false; error = 'чужой источник запроса (Origin): запись принимается только со страницы скринера' }; return
    }
    if (-not $rq.ContentType -or -not $rq.ContentType.StartsWith('application/json', [System.StringComparison]::OrdinalIgnoreCase)) {
        Send-Json $ctx 415 @{ ok = $false; error = 'ожидается тело application/json' }; return
    }
    if ($rq.ContentLength64 -gt $maxBody) {
        Send-Json $ctx 413 @{ ok = $false; error = "запись больше $($maxBody / 1KB) КБ" }; return
    }
    # чтение с ограничением (на случай тела без длины)
    $ms = New-Object System.IO.MemoryStream
    $buf = New-Object byte[] 65536
    while (($n = $rq.InputStream.Read($buf, 0, $buf.Length)) -gt 0) {
        $ms.Write($buf, 0, $n)
        if ($ms.Length -gt $maxBody) { Send-Json $ctx 413 @{ ok = $false; error = "запись больше $($maxBody / 1KB) КБ" }; return }
    }
    $text = $utf8.GetString($ms.ToArray()).Trim()
    if ($text.Length -eq 0 -or $text.Contains("`n") -or $text.Contains("`r")) {
        Send-Json $ctx 400 @{ ok = $false; error = 'ожидается одна запись JSON в одну строку' }; return
    }
    try { $rec = $text | ConvertFrom-Json } catch { $rec = $null }
    if ($null -eq $rec -or $rec -isnot [System.Management.Automation.PSCustomObject]) {
        Send-Json $ctx 400 @{ ok = $false; error = 'тело не является объектом JSON' }; return
    }
    if ($rec.v -ne 'SLICE/0.1') {
        Send-Json $ctx 400 @{ ok = $false; error = "неизвестный формат v=$($rec.v): ожидается SLICE/0.1" }; return
    }
    $k = $rec.key
    if (-not ($k -is [int] -or $k -is [long] -or $k -is [decimal] -or $k -is [double]) -or $k -le 0 -or $k -ne [math]::Floor($k)) {
        Send-Json $ctx 400 @{ ok = $false; error = 'поле key должно быть целым числом (мс UTC)' }; return
    }
    $key = [long]$k
    if (-not $kyivTz) { Send-Json $ctx 500 @{ ok = $false; error = 'часовой пояс Киева не найден в системе' }; return }
    $day = Get-KyivDay $key
    $name = "scr-slices-$day-kyiv.ndjson"
    $file = Join-Path $liveDir $name
    $set = Get-DayKeys $day $file
    if ($set.Contains($key)) { Send-Json $ctx 200 @{ ok = $true; dup = $true; file = $name }; return }
    if (-not (Test-Path -LiteralPath $liveDir -PathType Container)) { New-Item -ItemType Directory -Force -Path $liveDir | Out-Null }
    # Защита от отключения света: строка сразу сбрасывается на физический диск (Flush(true)),
    # а если прошлая запись оборвалась на середине (нет перевода строки в конце файла),
    # новая начинается с новой строки и не склеивается с обрывком (сводка пропустит только обрывок).
    $fs = New-Object System.IO.FileStream($file, [System.IO.FileMode]::OpenOrCreate, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::Read)
    try {
        $prefix = ''
        if ($fs.Length -gt 0) {
            [void]$fs.Seek(-1, [System.IO.SeekOrigin]::End)
            if ($fs.ReadByte() -ne 10) { $prefix = "`n" }
        }
        [void]$fs.Seek(0, [System.IO.SeekOrigin]::End)
        $bytes = $utf8.GetBytes($prefix + $text + "`n")
        $fs.Write($bytes, 0, $bytes.Length)
        $fs.Flush($true)
    } finally { $fs.Close() }
    [void]$set.Add($key)
    Send-Json $ctx 200 @{ ok = $true; dup = $false; file = $name }
}

function Resolve-Request([string]$path) {
    if ($path -eq '/' -or $path -eq '/screener') { return @{ redirect = '/screener/' } }
    if ($fixtures.ContainsKey($path)) { return @{ file = $fixtures[$path] } }
    if ($path.StartsWith('/screener/')) {
        $rel = $path.Substring('/screener/'.Length)
        if ($rel -eq '') { $rel = 'index.html' }
        $full = [System.IO.Path]::GetFullPath((Join-Path $appDir ($rel -replace '/', '\')))
        if ($full.StartsWith($appDir + '\', [System.StringComparison]::OrdinalIgnoreCase)) { return @{ file = $full } }
    }
    return $null
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$Port/")
try {
    $listener.Start()
} catch {
    Write-Host "Не удалось открыть порт $Port`: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'Возможно, сервер уже запущен в другом окне. Попробуйте -Port 8002.'
    exit 1
}
$url = "http://localhost:$Port/screener/"
Write-Host "SCR-001 · экран «Активные монеты»: $url"
Write-Host 'Тестовые данные открываются без сети. Открытые данные Binance — только по кнопке в странице.'
Write-Host "Срезы (SCR-004) сохраняются на диск: $liveDir"
Write-Host 'Чтобы остановить сервер, закройте это окно или нажмите Ctrl+C.'
if (-not $NoBrowser) { Start-Process $url }

try {
    while ($listener.IsListening) {
        $pending = $listener.BeginGetContext($null, $null)
        while (-not $pending.AsyncWaitHandle.WaitOne(500)) { }
        $ctx = $listener.EndGetContext($pending)
        try {
            $path = [System.Uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath)
            if ($path -eq '/api/slices') {
                if ($ctx.Request.HttpMethod -eq 'POST') { Save-Slice $ctx }
                else { Send-Json $ctx 405 @{ ok = $false; error = 'только POST' } }
                continue
            }
            if ($ctx.Request.HttpMethod -ne 'GET' -and $ctx.Request.HttpMethod -ne 'HEAD') {
                Send-Reply $ctx 405 ([System.Text.Encoding]::UTF8.GetBytes('method not allowed')) 'text/plain; charset=utf-8'
                continue
            }
            $hit = Resolve-Request $path
            if ($hit -and $hit.redirect) {
                $ctx.Response.Redirect($hit.redirect)
                $ctx.Response.Close()
            } elseif ($hit -and (Test-Path -LiteralPath $hit.file -PathType Leaf)) {
                $ext = [System.IO.Path]::GetExtension($hit.file).ToLowerInvariant()
                $type = $types[$ext]
                if (-not $type) { $type = 'application/octet-stream' }
                Send-Reply $ctx 200 ([System.IO.File]::ReadAllBytes($hit.file)) $type
            } else {
                Send-Reply $ctx 404 ([System.Text.Encoding]::UTF8.GetBytes('not found')) 'text/plain; charset=utf-8'
            }
        } catch {
            Write-Host "Ошибка запроса $($ctx.Request.HttpMethod) $($ctx.Request.Url.AbsolutePath): $($_.Exception.Message)" -ForegroundColor Red
            try { Send-Reply $ctx 500 ([System.Text.Encoding]::UTF8.GetBytes('error')) 'text/plain; charset=utf-8' } catch { }
        }
    }
} finally {
    $listener.Stop()
    $listener.Close()
}

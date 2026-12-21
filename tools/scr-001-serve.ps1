# SCR-001 · локальный сервер экрана «Активные монеты».
# Только отдача статических файлов на http://localhost:<порт>/ (по умолчанию 8001).
# Без ключей, без записи на диск, без фонового запуска: закрыть окно — сервер остановлен.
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
Write-Host 'Чтобы остановить сервер, закройте это окно или нажмите Ctrl+C.'
if (-not $NoBrowser) { Start-Process $url }

try {
    while ($listener.IsListening) {
        $pending = $listener.BeginGetContext($null, $null)
        while (-not $pending.AsyncWaitHandle.WaitOne(500)) { }
        $ctx = $listener.EndGetContext($pending)
        try {
            $path = [System.Uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath)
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
            try { Send-Reply $ctx 500 ([System.Text.Encoding]::UTF8.GetBytes('error')) 'text/plain; charset=utf-8' } catch { }
        }
    }
} finally {
    $listener.Stop()
    $listener.Close()
}

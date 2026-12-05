# Нарезка кадров из видео курса по смене картинки.
# Имя кадра = время в лекции: 00-37-17.jpg = 37 мин 17 с.
# Запуск из папки Crypto:   powershell -ExecutionPolicy Bypass -File .\нарезка-кадров.ps1
# Одна лекция:              powershell -ExecutionPolicy Bypass -File .\нарезка-кадров.ps1 -Only "6.2"
# Чувствительность: меньше Порог = больше кадров (0.1), больше = меньше (0.25).
param(
    [string]$Only = "",
    [double]$Порог = 0.1,
    [int]$МаксПауза = 20,   # страховка: кадр не реже чем раз в N секунд
    [string]$Видео = "$PSScriptRoot\курс-видео",
    [string]$Кадры = "$PSScriptRoot\курс-кадры"
)

$ff = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter ffmpeg.exe -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
if (-not $ff) { $ff = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source }
if (-not $ff) { Write-Host "ffmpeg не найден. Установите: winget install Gyan.FFmpeg --source winget"; exit 1 }

$files = Get-ChildItem $Видео -File | Where-Object { $_.Extension -in '.mp4', '.mkv', '.mov', '.webm' }
if ($Only) { $files = $files | Where-Object { $_.BaseName.StartsWith($Only) } }

foreach ($f in $files) {
    $out = Join-Path $Кадры $f.BaseName
    if ((Test-Path $out) -and (Get-ChildItem $out -Filter *.jpg -ErrorAction SilentlyContinue)) {
        Write-Host "Пропуск (кадры уже есть): $($f.BaseName)"; continue
    }
    New-Item -ItemType Directory -Force $out | Out-Null
    $log = Join-Path $out "_ffmpeg.log"
    Write-Host "Режу: $($f.BaseName) ..."
    $args = "-hide_banner -y -i `"$($f.FullName)`" -vf `"select='gt(scene,$Порог)+isnan(prev_selected_t)+gte(t-prev_selected_t,$МаксПауза)',showinfo`" -fps_mode vfr -q:v 3 `"$out\tmp_%05d.jpg`""
    Start-Process -FilePath $ff -ArgumentList $args -NoNewWindow -Wait -RedirectStandardError $log

    $times = Select-String -Path $log -Pattern 'Parsed_showinfo.*pts_time:\s*([\d.]+)' | ForEach-Object { [double]$_.Matches[0].Groups[1].Value }
    $tmp = Get-ChildItem $out -Filter 'tmp_*.jpg' | Sort-Object Name
    for ($i = 0; $i -lt $tmp.Count; $i++) {
        if ($i -ge $times.Count) { break }
        $t = [TimeSpan]::FromSeconds([math]::Floor($times[$i]))
        $name = '{0:00}-{1:00}-{2:00}' -f [math]::Floor($t.TotalHours), $t.Minutes, $t.Seconds
        $dest = Join-Path $out "$name.jpg"; $n = 2
        while (Test-Path $dest) { $dest = Join-Path $out "$name`_$n.jpg"; $n++ }
        Move-Item -LiteralPath $tmp[$i].FullName -Destination $dest
    }
    Remove-Item $log
    Write-Host "  готово: $($tmp.Count) кадров"
}

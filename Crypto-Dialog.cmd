@echo off
setlocal DisableDelayedExpansion
set "PSModulePath=%SystemRoot%\System32\WindowsPowerShell\v1.0\Modules"
set "CRYPTO_STARTER=%~f0"
title Crypto - Dialog
cd /d "%SystemRoot%\System32" || exit /b 1
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -STA -ExecutionPolicy RemoteSigned -Command ^
  "$ErrorActionPreference='Stop';" ^
  "$ru=@{};" ^
  "foreach ($line in [IO.File]::ReadAllLines($env:CRYPTO_STARTER,[Text.Encoding]::UTF8)) { if ($line -match '^::ru ([a-z]+)=(.+)$') { $ru[$Matches[1]]=$Matches[2] } };" ^
  "if ($ru.Count -ne 20) { throw 'Incomplete launcher file.' };" ^
  "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;" ^
  "[Windows.Forms.Application]::EnableVisualStyles();" ^
  "$title=$ru.caption;" ^
  "$repo=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Crypto';" ^
  "$runner=Join-Path $repo 'tools\dialog.ps1';" ^
  "$folder=Join-Path $repo $ru.folder;" ^
  "$state=Join-Path $env:USERPROFILE '.crypto-dialog';" ^
  "function CheckRunner {" ^
  "if (!(Test-Path -LiteralPath $runner -PathType Leaf)) { throw ($ru.missing+' '+$repo) };" ^
  "if ((Get-FileHash -LiteralPath $runner -Algorithm SHA256).Hash -ne 'E3C124095B0043F203B1ED9E0D48B0CB474E0DB3CEA8085D2825AEE8B63D1051') { throw $ru.changed };" ^
  "};" ^
  "function Ask {" ^
  "$f=New-Object Windows.Forms.Form;" ^
  "$f.Text=$title; $f.StartPosition='CenterScreen'; $f.FormBorderStyle='FixedDialog'; $f.MaximizeBox=$false;" ^
  "$f.Font=New-Object Drawing.Font('Segoe UI',10); $f.BackColor=[Drawing.Color]::White;" ^
  "$f.ClientSize=New-Object Drawing.Size(608,392);" ^
  "function Box($kind,$text,$x,$y,$w,$h) {" ^
  "$c=New-Object ('Windows.Forms.'+$kind);" ^
  "$c.SetBounds($x,$y,$w,$h); $c.Text=$text; $f.Controls.Add($c); return $c;" ^
  "};" ^
  "$head=Box Label $ru.header 24 18 554 34;" ^
  "$head.Font=New-Object Drawing.Font('Segoe UI Semibold',15);" ^
  "$info=Box Label $ru.info 24 58 560 43;" ^
  "$q=Box TextBox '' 24 102 560 110;" ^
  "$q.Multiline=$true; $q.ScrollBars='Vertical'; $q.Height=110; $q.AcceptsReturn=$true;" ^
  "$hint=Box Label $ru.hint 24 222 560 44;" ^
  "$ok=Box CheckBox $ru.approval 24 268 560 49;" ^
  "$cancel=Box Button $ru.cancel 24 330 110 40; $cancel.DialogResult='Cancel'; $f.CancelButton=$cancel;" ^
  "$go=Box Button $ru.run 388 330 196 40; $go.Enabled=$false;" ^
  "$go.DialogResult='OK'; $go.FlatStyle='Flat'; $go.BackColor=[Drawing.Color]::FromArgb(15,95,84); $go.ForeColor=[Drawing.Color]::White;" ^
  "$q.Add_TextChanged({$ok.Checked=$false; $ok.Enabled=($q.Text.Trim().Length -gt 0 -and $q.Text.Trim().Length -le 1000); $head.Text=$ru.header+'     '+$q.Text.Trim().Length+' / 1000'});" ^
  "$ok.Enabled=$false; $ok.Add_CheckedChanged({$go.Enabled=$ok.Checked});" ^
  "$f.Add_Shown({$q.Select()}); $f.AutoScaleMode='None'; $g=$f.CreateGraphics(); $scale=$g.DpiX/96; $g.Dispose(); $f.Scale([Drawing.SizeF]::new($scale,$scale));" ^
  "try { if ($f.ShowDialog() -eq 'OK' -and $ok.Checked) { return $q.Text.Trim() } } finally { $f.Dispose() };" ^
  "};" ^
  "function RunOnce {" ^
  "CheckRunner;" ^
  "$question=Ask;" ^
  "if (!$question) { return };" ^
  "if ($question.Length -gt 1000) { throw $ru.long };" ^
  "$key=($question.Trim().ToLowerInvariant() -replace '\s+',' ');" ^
  "$sha=[Security.Cryptography.SHA256]::Create();" ^
  "try { $hex=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($key))).Replace('-','').ToLowerInvariant() } finally { $sha.Dispose() };" ^
  "$topic='manual-'+$hex.Substring(0,20);" ^
  "$file=Join-Path $state ($topic+'.json');" ^
  "$prev=Get-ChildItem -LiteralPath $folder -Filter ($ru.pattern+$topic+'.md') -File | Select-Object -First 1;" ^
  "if ($prev -or (Test-Path -LiteralPath $file)) {" ^
  "Write-Host $ru.duplicate;" ^
  "if ($prev) { ShowReport $prev.FullName } else { throw $ru.previous };" ^
  "return;" ^
  "};" ^
  "Write-Host $ru.checking;" ^
  "CheckRunner;" ^
  "$global:LASTEXITCODE=-1;" ^
  "& $runner -Topic $topic -OwnerConfirmedNoOverage -PreflightOnly;" ^
  "if (!$? -or $global:LASTEXITCODE -ne 0) { throw $ru.failed };" ^
  "if (Test-Path -LiteralPath $file) { throw $ru.collision };" ^
  "CheckRunner;" ^
  "$global:LASTEXITCODE=-1;" ^
  "& $runner -Topic $topic -Question $question -Mode live -MaxCalls 4 -OwnerConfirmedNoOverage;" ^
  "if (!$? -or $global:LASTEXITCODE -ne 0) { throw ($ru.error+' '+$global:LASTEXITCODE+$ru.retry) };" ^
  "$log=Get-ChildItem -LiteralPath $folder -Filter ($ru.pattern+$topic+'.md') -File | Select-Object -First 1;" ^
  "if (!$log) { throw $ru.absent };" ^
  "ShowReport $log.FullName;" ^
  "};" ^
  "function ShowReport($path) {" ^
  "Write-Host $path;" ^
  "& (Join-Path $env:SystemRoot 'System32\notepad.exe') $path;" ^
  "};" ^
  "try { RunOnce } catch { Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 };"
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0

::ru caption=Crypto   /   Людочка + Светочка
::ru folder=обсуждения
::ru missing=Не найден координатор в
::ru changed=Версия координатора изменилась. Нужна повторная сверка.
::ru header=Что обсудить?
::ru info=Один вопрос до 1000 знаков. Укажи нужные факты. Не вставляй пароли и ключи.
::ru hint=Codex и Claude Code получат только твой вопрос. До 4 вызовов. Протокол сохранится на ноутбуке.
::ru approval=Подтверждаю, что лимитов хватает и доплаты отключены у обеих сторон. Разрешаю один диалог.
::ru cancel=Отмена
::ru run=Запустить диалог
::ru long=Сократи вопрос до 1000 знаков.
::ru pattern=*-диалог-
::ru duplicate=Этот вопрос уже запускали. Повторных вызовов нет.
::ru previous=Состояние уже существует. Проверь предыдущий запуск.
::ru checking=Проверяю готовность...
::ru failed=Проверка не прошла. Диалог не запущен.
::ru collision=Вопрос уже взят в работу.
::ru error=Остановка. Код
::ru retry=. Автоповтора нет.
::ru absent=Протокол не найден. Не повторяй запуск.

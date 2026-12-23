@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
chcp 65001 >nul
echo Енот. Разовая проверка Cloud E-12. Для выхода нажмите Ctrl+C.
echo Введите SSH-логин сервера и его IPv4 в формате user@1.2.3.4
echo Это не пароль от панели MiroHost. Пароль вводится только в запросе SSH.
echo При первом подключении сверьте отпечаток ключа с данными провайдера.
if not exist "Enot-Check.sh" goto missing
if not exist "%SystemRoot%\System32\OpenSSH\ssh.exe" goto missing
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; $target=(Read-Host 'SSH user@IPv4').Trim(); if($target -cnotmatch '^[a-zA-Z_][a-zA-Z0-9_.-]{0,31}@([0-9]{1,3}\.){3}[0-9]{1,3}$'){Write-Host 'Expected user@IPv4';exit 3}; $ip=$target.Split('@')[1]; if(([ipaddress]$ip).IPAddressToString -ne $ip){exit 3}; $report='Enot-'+[guid]::NewGuid().ToString('N').Substring(0,10)+'.json'; $exe=Join-Path $env:SystemRoot 'System32\OpenSSH\ssh.exe'; $opts=@('-T','-o','ConnectTimeout=15','-o','StrictHostKeyChecking=ask','-o','ClearAllForwardings=yes','-o','ForwardAgent=no','-o','ForwardX11=no',$target,'bash','-s'); $p=Start-Process -FilePath $exe -NoNewWindow -ArgumentList $opts -RedirectStandardInput 'Enot-Check.sh' -RedirectStandardOutput $report -PassThru -Wait; if($p.ExitCode -in 0,2){$data=Get-Content -LiteralPath $report -Raw | ConvertFrom-Json; if($data.copy_verified -and $data.status){Write-Host $data.status $report; exit $p.ExitCode}}; Write-Host 'No verified report. SSH / test exit code:' $p.ExitCode; exit 1"
if errorlevel 1 goto failed
echo Проверка завершена. Отчёт Enot-*.json в этой папке.
goto end
:failed
echo Есть замечания. Сверьте результат на экране. Не отправляйте пароли.
goto end
:missing
echo Распакуйте весь архив. Нужен клиент Windows OpenSSH.
:end
popd
pause

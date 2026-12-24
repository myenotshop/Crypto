param([int]$Port = 8002)
$u = "http://localhost:$Port/api/slices"
$own = "http://localhost:$Port"
function Post($body, $origin = $own, $ct = 'application/json') {
  $req = [System.Net.HttpWebRequest]::Create($u); $req.Method = 'POST'; $req.ContentType = $ct
  if ($origin) { $req.Headers.Add('Origin', $origin) }
  $b = [Text.Encoding]::UTF8.GetBytes($body); $req.ContentLength = $b.Length
  try { $s = $req.GetRequestStream(); $s.Write($b, 0, $b.Length); $s.Close(); $resp = $req.GetResponse() }
  catch [System.Net.WebException] { $resp = $_.Exception.Response; if (-not $resp) { return "ОБРЫВ: $($_.Exception.Message)" } }
  $sr = New-Object IO.StreamReader($resp.GetResponseStream(), [Text.Encoding]::UTF8); $t = "$([int]$resp.StatusCode) $($sr.ReadToEnd())"; $resp.Close(); $t
}
$k = 946720800000  # 01.01.2000 12:00 Киев — тестовый день, файл удаляется после проверки
$rec = '{"v":"SLICE/0.1","kind":"ok","key":' + $k + ',"T":1,"rows":[["AAAUSDT","active"]],"msg":"проверка"}'
"1 запись:       " + (Post $rec)
"2 повтор:       " + (Post $rec)
$err = '{"v":"SLICE/0.1","kind":"error","key":' + ($k + 1) + ',"at":' + ($k + 1) + ',"T":1,"message":"Нет связи"}'
"3 ошибка:       " + (Post $err)
"4 большое:      " + (Post ('{"v":"SLICE/0.1","key":' + ($k + 2) + ',"pad":"' + ('x' * 210000) + '"}'))
"5 чужой Origin: " + (Post ('{"v":"SLICE/0.1","key":' + ($k + 3) + '}') 'http://evil.example')
"6 без Origin:   " + (Post ('{"v":"SLICE/0.1","key":' + ($k + 3) + '}') $null)
"7 неверный v:   " + (Post ('{"v":"SLICE/9","key":' + ($k + 3) + '}'))
"8 key строка:   " + (Post '{"v":"SLICE/0.1","key":"123"}')
"9 не JSON:      " + (Post 'abc')
"10 text/plain:  " + (Post ('{"v":"SLICE/0.1","key":' + ($k + 3) + '}') $own 'text/plain')
"11 две строки:  " + (Post ('{"v":"SLICE/0.1","key":' + ($k + 3) + '}' + "`n" + '{"v":"SLICE/0.1","key":' + ($k + 4) + '}'))
$g = try { (Invoke-WebRequest $u -UseBasicParsing).StatusCode } catch { [int]$_.Exception.Response.StatusCode }
"12 GET api:     $g"
"13 страница:    " + (Invoke-WebRequest "$own/screener/" -UseBasicParsing).StatusCode
$f = 'D:\Рабочий стол\Crypto\данные\срезы\live\scr-slices-2000-01-01-kyiv.ndjson'
if (Test-Path -LiteralPath $f) { "--- файл дня 2000-01-01:"; Get-Content -LiteralPath $f -Encoding UTF8 }

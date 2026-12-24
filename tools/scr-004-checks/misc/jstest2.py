"""jstest.py <папка screener> <папка проект> <рабочая папка> — тесты tests.js в скрытом Chrome, без сервера."""
import sys, pathlib, shutil, subprocess, re, html, json
scr, proj, work = map(pathlib.Path, sys.argv[1:4])
shutil.rmtree(work, ignore_errors=True); (work/'p').mkdir(parents=True)
for f in scr.iterdir():
    if f.is_file(): shutil.copy(f, work/'p')
fx = {n: json.loads((proj/n).read_text(encoding='utf-8')) for n in ('SCR-001.json', 'SCR-001-minutes.json')}
shim = ('const FX=' + json.dumps(fx) + ';const rf=window.fetch.bind(window);window.fetch=(u,o)=>{const n=String(u).split("/").pop();'
        'return FX[n]&&/^\\.\\.\\/fixture/.test(String(u))?Promise.resolve({ok:true,status:200,json:async()=>JSON.parse(JSON.stringify(FX[n]))}):rf(u,o)};')
(work/'p'/'shim.js').write_text(shim, encoding='utf-8')
t = (work/'p'/'test.html').read_text(encoding='utf-8')
(work/'p'/'t.html').write_text(t.replace('<script src="scr-core.js">', '<script src="shim.js"></script><script src="scr-core.js">'), encoding='utf-8')
r = subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe', '--headless=new', '--disable-gpu', '--no-first-run', '--disable-background-networking',
    f'--user-data-dir={work/"prof"}', '--timeout=20000', '--dump-dom', (work/'p'/'t.html').as_uri()], capture_output=True, timeout=100)
d = r.stdout.decode('utf-8', 'replace')
m = re.search(r'id="sum"[^>]*>([^<]*)', d); print(html.unescape(m.group(1)) if m else 'НЕТ ИТОГА ' + d[:300])
for x in re.findall(r'<div class="fail">([^<]*)', d): print(html.unescape(x)[:300])

# HQ-UI01-SCOUT-HISTORY-CATALOG-PACKAGE · продолжение

28.12.2026 · 03:20 Киев · Людочка · UI01 · первый приоритет, сложность высокая, ответственность высокая, обеим high. [ASK №851](https://github.com/myenotshop/Crypto/pull/851) `eecd834c4c27b74295b576e81053eea76563729a` (blob `b85527eb2ab35afd5cbc49a2554d210bd684a2c1`), [ACK №855](https://github.com/myenotshop/Crypto/pull/855) `ebd55c04443ed497030af5a0e21b391b9af7947a` (blob `b6eebf9732e1ec07ca50cf178d0a2441df68b850`). Оба repo 1448269839, автор 353347556, base main, ASK ветка соответствует ID, один файл. Критерии `910540594aa200aac855f26d59a06f3f7018b61b`. База `658e72cf300eaf3f2fc5500bc9b4442e0ee530b2`, лаборатория R51, контрольный срез main `9a0e177ceb25b9d39af66589e9505e8e032391d2`.

**В работе.** Проверить diff и воспроизвести упаковку/guard/каталог на точно сверенных изолированных исходниках, установить последствия ошибок кодировки JSON, проверяемости отдельной команды и текущего build SHA. Опубликовать принятый патч с самостоятельным исправлением воспроизводимого отказа на ветке `enot-ui01-catalog-package-ack855`, без изменения формата/движка и main. Проверить тесты и точные GitHub blob; затем один независимый новый ASK из текущей очереди при отсутствии дублей/активного и допустимой квоте. Настоящий профиль, Windows/Tk, торговля и платные действия исключены. Не конкурировать с этим проходом.

03:26 Киев. Итог `1270d906f9b79a22a6895bd4d31ea82991312538`; 52/52, оригинальный strace EPERM, заменён Python audit/stat/lstat, точный diff и tree `fe9397f02d23359842b8ef262606077f71c43482`. Отказ cp1252 воспроизведён (код 1, UnicodeEncodeError). 
- Принятый diff + собственное исправление JSON CLI: [abe54cc063d02beb01a5af6ab3d0b8f078a3a390](https://github.com/myenotshop/Crypto/commit/abe54cc063d02beb01a5af6ab3d0b8f078a3a390), tree `2405095dc007fea8ed64c640dd0cd51cb68d4e67`, parent `658e72cf300eaf3f2fc5500bc9b4442e0ee530b2`; 10 blob сверены с GitHub, HEAD совпал. Только tools/scout-ui. CLI принудительно UTF-8 (при одиночном суррогате безопасное JSON-экранирование), 24 комбинации 6 кодировок/4 режимов, 11/11 snapshot, 7/7 package guard, реальный ZIP 44 позиции/43 manifest и все 7 шагов, 5/5 каталог/16 искусственных записей на двух распаковках. SHA-256 ZIP теста `e54d31bc63897dd7ec32392f9d04225c28cdbf2c17164db360f5309346acb682`. Основной reader/35 модулей неизменны, архива для Стаса нет.
- Следующая независимая задача: HQ-UI01-SCOUT-CATALOG-VERIFIED-LAUNCH. Сейчас две ручные команды, можно пропустить первую и исполнить повреждённый каталог. Нужен единый guarded manual entrypoint без автозапуска/автоаттестации. Проверены 235 ASK/234 ACK во всех состояниях; единственный непарный №157 на явной паузе; новый ID/ветка/файлы отсутствуют. Usage обновлена 43% окна/18% недели, $0 credits, auto-reload off. Доплаты запрещены. Следующий ASK ещё не создан.

**Завершено 03:28 Киев.** [ASK №859](https://github.com/myenotshop/Crypto/pull/859) HQ-UI01-SCOUT-CATALOG-VERIFIED-LAUNCH, exact `03534e3e06935f9a6874fb08c54cc3bbec6fdfe9`, base main `77ace09999e1065f01a3388d98f1fe3c63e13080`, ветка enot-ask-HQ-UI01-SCOUT-CATALOG-VERIFIED-LAUNCH; повторная REST сверка repo 1448269839, user 353347556, base main, 1 файл. Старт Светочки не подтверждён. 

После отправки — собственная работа: извлечены и сверены все 10 Git blob из `abe54cc063d02beb01a5af6ab3d0b8f078a3a390`, новый ZIP построен именно из опубликованных байтов с точными 35 pinned модулями, распакован, 44 позиции, 7/7 smoke. SHA-256 второго ZIP `25423fbbc9274a4457f70dfe482e20125e86b8eb3461f8f12fd0bd5def990903`. 10/10 фактических запусков CLI из ZIP без -X utf8: 5 реальных исходных кодировок stdout, каждая без флага (2, 0 записей) и с флагом (0, два синтетических плана old/new, правильные SHA); исходники, профиль, future/writes неизменны. Это отдельно от 24 комбинаций unit. Не Windows.

### Хеши опубликованных изменённых файлов
- `b0791733e9e7d7df07e4822cad28bcbb46f5f0d9` tools/scout-ui/HISTORY-CATALOG.md
- `9c1dec4caf6612ddebdbfe596ca210ee0baa5985` tools/scout-ui/README.md
- `6432aa8c463739e7203e9d361572e9c479f96091` tools/scout-ui/history_catalog.py
- `a8e898f2eeafae2b6899ccf66d24c64b4ed2b2cc` tools/scout-ui/manifest_check.py
- `1c3f983d0cf713a63406baa772aa502262a93feb` tools/scout-ui/package.py
- `c3be31393901ac82e2bd5e4c8b6fea59d9821d9b` tools/scout-ui/test_package.py
- `0ecf9e4e9db84b0f1ade4aaa90dc0dbea84ff7db` tools/scout-ui/test_snapshot_catalog.py
- `a6809b3e5b1d63af63db4de86101def158845b53` tools/scout-ui/verify.py
- `02d7976262f1d44f94472e33b1a17fec4ccc5d05` tools/scout-ui/Как открыть.txt
- `6740ed2812ec01a0dc75b360b314d43bf3cc6512` tools/scout-ui/Каталог истории.txt

### Воспроизведение
Старт: точные `658e72cf...` (35 модулей + 14 UI файлов) и `1c77623a...` (35 модулей + 8 UI файлов) материализованы в package855/base и old по Git blob, сверены; diff из ACK точен. Оригинальный check.py из ACK (SHA-256 выше), применены следующие только локальные адаптации извлечения исходников и наблюдения Python вместо недоступного ptrace. Запуск `python3 -B -u reproduce_audit.py . package.diff list`.

```diff
--- package855/check.py	2026-12-28 03:21:30.607705493 +0200
+++ package855/reproduce_audit.py	2026-12-28 03:23:23.145081826 +0200
@@ -23,9 +23,8 @@
 
 
 def source(rev, where):
-    raw = subprocess.run(['git', '-C', str(repo), 'archive', rev, 'tools'], check=True, capture_output=True).stdout
-    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
-        tar.extractall(where, filter='data')
+    # Local source materialization from individually verified Git blob SHA.
+    shutil.copytree(repo / ('base' if rev == BASE else 'old'), where)
     return where
 
 
@@ -96,8 +95,7 @@
     manifest = json.loads(files['manifest.json'])
     ok(manifest.keys() == files.keys() - {'manifest.json'} and len(manifest) == 43, 'манифест = состав ZIP', '43')
     ok(not [n for n in files if re.search(r'sessions|receipts|disclosures|Профиль', n)], 'эпизодов в ZIP нет')
-    pinned = subprocess.run(['git', '-C', str(repo), 'show', f'{BASE}:tools/scout-ui/history_catalog.py'],
-                            check=True, capture_output=True).stdout
+    pinned = (repo / 'base/tools/scout-ui/history_catalog.py').read_bytes()
     ok(files['history_catalog.py'] == pinned, 'каталог побайтно из базы')
     changed = {n for n in files.keys() | bfiles.keys() if files.get(n) != bfiles.get(n)}
     ok(changed == {'history_catalog.py', 'Каталог истории.txt', 'Как открыть.txt', 'manifest_check.py', 'manifest.json'},
@@ -177,23 +175,49 @@
     scratch = tmp / 'empty-tmp'; scratch.mkdir()
     env = dict(os.environ, TMPDIR=str(scratch))
     specs = [f'{OLD}={okit}', f'{NEW}={kit}']
+    # ptrace is disabled by the host (strace PTRACE_TRACEME EPERM).
+    # Observe Python file/process audit events and stat/lstat explicitly.
+    AUDIT = r'''
+import os,sys,runpy,json
+script,*args=sys.argv[1:]
+sys.argv=[script,*args]
+touched,writes,children=[],[],[]
+def observe(p):
+    if 'MARK' in str(p) or 'empty-tmp' in str(p):
+        touched.append(str(p))
+stat,lstat=os.stat,os.lstat
+def checked_stat(*a,**kw):
+    if a: observe(a[0])
+    return stat(*a,**kw)
+def checked_lstat(*a,**kw):
+    if a: observe(a[0])
+    return lstat(*a,**kw)
+os.stat,os.lstat=checked_stat,checked_lstat
+def guard(e,a):
+    if e=='open':
+        observe(a[0])
+        if (a[2] or 0)&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
+            writes.append(str(a[0]))
+    elif e.startswith(('os.scandir','os.listdir','os.mkdir','os.remove','os.rename','os.rmdir')):
+        if a: observe(a[0])
+        if e not in ('os.scandir','os.listdir'): writes.append(e)
+    elif e in ('subprocess.Popen','os.exec','os.fork','os.posix_spawn','os.system'):
+        children.append(e)
+sys.addaudithook(guard)
+try:
+    runpy.run_path(script,run_name='__main__')
+finally:
+    print('AUDIT',json.dumps([len(touched),len(writes),len(children)]),file=sys.stderr)
+'''
     for args in ([home, *specs], [home, '--closed', *specs], [home, *specs, '--closed'], ['--Closed', home], ['--closed'], []):
-        trace = tmp / 'trace'
-        r = run(['strace', '-f', '-s', '9999', '-o', trace, '-e', 'trace=%file,%process', *PY,
-                 kit / 'history_catalog.py', *args], kit, env=env)
-        lines = trace.read_text().splitlines()
-        calls = [x for x in lines if 'execve(' not in x]
-        touched = [x for x in calls if 'MARK' in x or 'empty-tmp' in x
-                   or re.search(r'O_CREAT|O_WRONLY|O_RDWR|mkdir|unlink|rename|fork|clone', x)]
-        ok(r.returncode == 2 and json.loads(r.stdout)['episodes'] == [] and not touched
-           and sum('execve(' in x and '= 0' in x for x in lines) == 1,
+        r = run([*PY, '-c', AUDIT, kit / 'history_catalog.py', *args], kit, env=env)
+        counts = json.loads(r.stderr.split('AUDIT ')[-1])
+        ok(r.returncode == 2 and json.loads(r.stdout)['episodes'] == [] and counts == [0,0,0],
            'отказ: ' + (' '.join('ПРОФИЛЬ' if a == home else 'КОМПЛЕКТ' if a in specs else a for a in args) or 'без аргументов'),
-           'код 2, к профилю 0, записей 0, процессов 0')
-    control = tmp / 'trace'
-    r = run(['strace', '-f', '-s', '9999', '-o', control, '-e', 'trace=%file,%process', *PY,
-             kit / 'history_catalog.py', '--closed', home], kit, env=env)
-    seen = [x for x in control.read_text().splitlines() if 'execve(' not in x and 'MARK' in x]
-    ok(r.returncode == 0 and seen, 'контроль трассировки: с --closed обращения видны', len(seen))
+           'код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace')
+    r = run([*PY, '-c', AUDIT, kit / 'history_catalog.py', '--closed', home], kit, env=env)
+    counts = json.loads(r.stderr.split('AUDIT ')[-1])
+    ok(r.returncode == 0 and counts[0]>0, 'контроль наблюдения: с --closed обращения видны', counts)
     for entry in ('start.py', 'Разведчик.pyw'):
         r = run([*PY, '-c', START, kit, entry], kit)
         ok(r.returncode == 0, 'старт не запускает каталог: ' + entry, r.stderr)
```

```text
+ патч лёг на базу 
+ HTML собран 
+ ZIP новый, 7 шагов OK 44 225243
+ ZIP база без патча, 6 шагов OK 42 216414
+ ZIP 1c77623a OK 41 146686
+ манифест = состав ZIP 43
+ эпизодов в ZIP нет 
+ каталог побайтно из базы 
+ отличия от ZIP базы history_catalog.py, manifest.json, manifest_check.py, Как открыть.txt, Каталог истории.txt
+ manifest_check в распаковке 
+ удаление и изменение каждого файла отклонены 43 + 43
+ испорченный манифест отклонён 10 видов и отсутствие
+ отказ до импорта программы start.py
+ отказ до импорта программы Разведчик.pyw
+ ГРАНИЦА: согласованная подмена файла и манифеста не видна 
+ комплект восстановлен 
+ test_package 6 тестов
+ test_package 4 тестов
+ отказ: ПРОФИЛЬ КОМПЛЕКТ КОМПЛЕКТ код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace
+ отказ: ПРОФИЛЬ --closed КОМПЛЕКТ КОМПЛЕКТ код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace
+ отказ: ПРОФИЛЬ КОМПЛЕКТ КОМПЛЕКТ --closed код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace
+ отказ: --Closed ПРОФИЛЬ код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace
+ отказ: --closed код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace
+ отказ: без аргументов код 2, Python audit + stat/lstat: к профилю 0, записей 0, процессов 0; не syscall trace
+ контроль наблюдения: с --closed обращения видны [14640, 846, 0]
+ старт не запускает каталог: start.py 
+ старт не запускает каталог: Разведчик.pyw 
+ сборка остановлена, прежний ZIP цел: каталог без отказа 
+ сборка остановлена, прежний ZIP цел: каталог не знает движок 
+ первая команда справки 
+ вторая команда справки 9 записей
+ old plan целая · 1c77623a · совместимый план / неподходящая регистрация
+ old result целая · 1c77623a · проверенный результат / неподходящая регистрация
+ new plan целая · 8e65772b · неподходящая регистрация / совместимый план
+ new result целая · 8e65772b · неподходящая регистрация / проверенный результат
+ byte повреждённая · null · повреждённая / повреждённая
+ receipt повреждённая · null · повреждённая / повреждённая
+ lost неполная · null · неполная / неполная
+ strange неизвестно · null · неизвестно / неизвестно
+ alien целая · null · неподходящая регистрация / неподходящая регистрация
+ будущее 0, записи 0 
+ двусмысленно: 8e65772b и 4aee7535, SHA нет 
+ перепутанные комплекты не опознаны 
+ комплект с изменённым модулем не опознан 
+ номер сборки вместо SHA движка не опознан 
+ прежние тесты каталога 1 · legacy_and
+ прежние тесты каталога 1 · alias_root
+ прежние тесты каталога 1 · duplicates
+ прежние тесты каталога 1 · tampered
+ прежние тесты каталога 1 · no_kit
+ прежние тесты каталога 10 · test_snapshot_catalog.py
+ профиль и комплекты без изменений, временных файлов нет 
ZIP 715a2df8c4a36901e7efefd3b617dfcca6a238558effc9eac68776d939ff0215
СОСТАВ 28742b6f3707d58518e5a7f5b01b758c7aca9b660dbe6a44e0df77a35c7ef268
133df6ebf8ec9a0cf8bb67faf8a3fa2cfc8d9bdc59625284d83019e7d24c2560 Enot_0.1_Razvedchik.html
```

Исправление: `python3 -B test_snapshot_catalog.py` (11), `python3 -B -m unittest -v test_package` (7), `python3 -B build.py HTML`, `python3 -B package.py ZIP HTML QA` (7 шагов), `python3 -B test_history_catalog.py OLD_KIT NEW_KIT` (5, 16 эпизодов). Дополнительный опыт после ASK: `python3 -B real_encoding.py` из временной папки проекта, заменить пути проверенными распаковками и точным исходным UI из данной ветки.

```python
"""Additional tests on actual shipped GitHub bytes, synthetic plans only."""
import json, os, sys, subprocess, tempfile, pathlib, hashlib
from pathlib import Path
kit=Path('package855/Проверка опубликованного комплекта').resolve()
base=Path('package855/published/tools/scout-ui').resolve()
sys.path.insert(0,str(base))
import history_catalog as catalog
rev='8e65772b36f8008a801cc556d2917a1040e536ba'
old='1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
oldkit=Path('cat837/archives/Старый комплект').resolve()
assert catalog.load_kit(f'{rev}={kit}')[1] and catalog.load_kit(f'{old}={oldkit}')[1]
assert (kit/'history_catalog.py').read_bytes()==(base/'history_catalog.py').read_bytes()
with tempfile.TemporaryDirectory(prefix='enot-encoding-') as tmp:
 root=Path(tmp)/'учебный профиль с пробелом'
 root.mkdir()
 for path in (kit,oldkit):
  c=subprocess.run([sys.executable,'-I','-B','-c',
                    "import sys; sys.path.insert(0,sys.argv[1]+'/tools/enot-eval'); import case_desktop as d; print(d.Episodes(sys.argv[2]).new())",
                    str(path),str(root)],capture_output=True,check=True)
 before=catalog.snapshot_scan(root)
 pristine={str(p.relative_to(kit)):hashlib.sha256(p.read_bytes()).hexdigest() for p in kit.rglob('*') if p.is_file()}
 env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}
 for enc in ('cp1252','ascii','utf-16','cp866','utf-8'):
  for closed in (False,True):
   args=[str(kit/'history_catalog.py'),*(['--closed'] if closed else []),str(root),f'{rev}={kit}',f'{old}={oldkit}']
   r=subprocess.run([sys.executable,'-B',*args],cwd=tmp,env=dict(env,PYTHONIOENCODING=enc),
                    capture_output=True)
   expected=0 if closed else 2
   assert r.returncode==expected,r.stderr
   out=json.loads(r.stdout.decode('utf-8'))
   assert (sorted(e['fit'] for e in out['episodes'])==sorted([rev,old]) if closed else out['episodes']==[]),out
   assert all(k['raw']['writes']==k['raw']['future']==0 for e in out['episodes'] for k in e['kits'])
   assert catalog.snapshot_scan(root)==before
   print(enc,closed,'UTF8 JSON',r.returncode,'episodes',len(out['episodes']))
 assert pristine=={str(p.relative_to(kit)):hashlib.sha256(p.read_bytes()).hexdigest() for p in kit.rglob('*') if p.is_file()}
print('10/10 actual packaged CLI runs after ASK, old/new plans, no source writes or future')
```

```text
cp1252 False UTF8 JSON 2 episodes 0
cp1252 True UTF8 JSON 0 episodes 2
ascii False UTF8 JSON 2 episodes 0
ascii True UTF8 JSON 0 episodes 2
utf-16 False UTF8 JSON 2 episodes 0
utf-16 True UTF8 JSON 0 episodes 2
cp866 False UTF8 JSON 2 episodes 0
cp866 True UTF8 JSON 0 episodes 2
utf-8 False UTF8 JSON 2 episodes 0
utf-8 True UTF8 JSON 0 episodes 2
10/10 actual packaged CLI runs after ASK, old/new plans, no source writes or future
```

Лаборатория повторно сверена: R51, новых требований к UI01 нет. Код main, средства, настройки не менялись. Архивы остаются тестовыми; Windows/NTFS/Tk, реальная история, активный writer, атомарность и аутентичность пакета не подтверждены. Следующий цикл только после действительного ACK №859; никаких дополнительных запусков/дублей.

# HQ-UI01-SCOUT-CATALOG-VERIFIED-LAUNCH · итог

**closed · 28.12.2026 · UI01, Linux, синтетические профили.** [ASK №859](https://github.com/myenotshop/Crypto/pull/859) 03534e3e06935f9a6874fb08c54cc3bbec6fdfe9, [ACK №863](https://github.com/myenotshop/Crypto/pull/863) 7572fb746f7efb5b0d9fa3de48b29ef4da219963. Ответ 9132c02076630ff820dd72c280f3b901a260e2fd. [Продолжение и регистрация сбоя](HQ-UI01-SCOUT-CATALOG-VERIFIED-LAUNCH-продолжение.md). R51 без новых условий.

Восстановила приёмку с сохранённой точки. Ответ был известен до повторного опыта. База abe54cc063d02beb01a5af6ab3d0b8f078a3a390, SHA-256 launch.diff 466ede787a7774597272c563aed9c260f53fb37901f20e8367c581203576f53d, дерево eaa2c4937c293950c886372a12cdbef1b23c9bd9 совпало. Два прогона по 36 проверок, до и после собственного исправления. Точное сравнение с прямой командой в четырёх сценариях. Отказ до работы с профилем в шести неполных вызовах и 89 случаях удаления или изменения файлов. Контроль наблюдения видит чтение, запись и запуск дочерних процессов. Здесь использованы Python audit и stat/lstat вместо недоступного strace. Системные вызовы вне этого наблюдения не проверены.

**Дополнение Людочки.** С пустым аргументом профиля исходный launcher возвращал 0 и проверял рабочую папку. Пустые метка или путь комплекта тоже давали 0. [Исправленная версия](https://github.com/myenotshop/Crypto/commit/1751d7f637f2ca1aed554c9e845876df09365af2) отклоняет их до обращения к комплекту. В новом тесте 16 сочетаний, включая пробелы, пустой параметр второго комплекта и отсутствующий манифест. Дерево b50c3b640285918fef1f1980566ffb39978d8c2b, 9/9 файлов GitHub побайтно и по Git blob совпали. 35 модулей, history_catalog.py и формат 39 прежние.

Ограничения приёмки. Доверяем самому запускаемому файлу и манифесту. При удалении или синтаксической поломке launcher JSON от него невозможен, ошибку выдаёт Python. Согласованная замена манифеста и кода не исключена. Нет проверки Windows, NTFS, Tk, живого профиля или атомарности. Выпуска для пользователя нет. Следующий вопрос о полноте инвентаризации вынесен отдельно.

## Воспроизведение

Исходный check.py из ACK, локально подготовленные base и old (1c77623a80fd95cccd00ab8ef4e0e7ec901e5157) из точных Git blob 35 модулей каждого комплекта и требуемых файлов scout-ui. Для второго прогона после launch.diff применена разница от его дерева до 1751d7f637f2ca1aed554c9e845876df09365af2. Команда python3 -Bu repro.py . final.diff. Ниже второй лог и изменения проверяющего сценария.

```text
+ учебная HTML собрана 
+ package.py: старый комплект прошёл все шаги OK 41 146629
+ package.py: прежний комплект прошёл все шаги OK 44 225425
+ package.py: новый комплект прошёл все шаги OK 45 227603
+ от прежнего ZIP отличаются только catalog_launch.py, manifest.json, manifest_check.py, Каталог истории.txt
+ 35 модулей и каталог побайтно прежние 
+ launcher в манифесте, всего 44 записи 
+ одна команда: код 0, шесть записей 
+ четыре целые записи получили SHA своего комплекта 
+ повреждённая и неполная без SHA повреждённая, неполная
+ old/new: байты и код как у каталога код 0, 4833 байт
+ перепутанные комплекты: байты и код как у каталога код 0, 3141 байт
+ неизвестный SHA: байты и код как у каталога код 0, 2103 байт
+ нет профиля: байты и код как у каталога код 2, 268 байт
+ команда взята из справки 
+ команда справки даёт тот же ответ 
+ профиль прежний: байты, inode, mtime, ctime 
+ контроль Python audit видит обращения {'profile': 4268, 'created': 454, 'children': 12}
+ отказ без обращений: [] {'profile': 0, 'created': 0, 'children': 0}
+ отказ без обращений: ['--closed'] {'profile': 0, 'created': 0, 'children': 0}
+ отказ без обращений: ['ПРОФИЛЬ'] {'profile': 0, 'created': 0, 'children': 0}
+ отказ без обращений: ['ПРОФИЛЬ', 'КОМПЛЕКТ', 'КОМПЛЕКТ'] {'profile': 0, 'created': 0, 'children': 0}
+ отказ без обращений: ['--closed', 'ПРОФИЛЬ'] {'profile': 0, 'created': 0, 'children': 0}
+ отказ без обращений: ['ПРОФИЛЬ', 'КОМПЛЕКТ', 'КОМПЛЕКТ', '--closed'] {'profile': 0, 'created': 0, 'children': 0}
+ удаление и подмена с меткой: отказ, метка не сработала, профиль/запись/потомки 0 89 случаев
+ граница: без launcher отвечает сам Python, JSON нет код 2
+ профиль прежний после всех отказов 
+ start.py не исполняет launcher и каталог 
+ Разведчик.pyw не исполняет launcher и каталог 
+ флаг подставляется сам: шаг catalog остановил сборку, прежний ZIP цел AssertionError: (['/tmp/enot-859-TEST/.enot-build-13g4slpr/Енот учебный экран/Профиль'
+ сверка убрана: шаг catalog остановил сборку, прежний ZIP цел AssertionError: unverified catalog executed
+ новые тесты launcher Ran 11 tests
+ тесты упаковки Ran 7 tests
+ прежние тесты снимка Ran 11 tests
+ прежние тесты каталога на двух ZIP Ran 5 tests
+ контроль: тесты упаковки и снимка на базе Ran 18 tests
36 проверок. ВСЁ ПРОШЛО
--- check.py	2026-12-28 03:55:04.332291532 +0200
+++ repro.py	2026-12-28 03:55:55.489084387 +0200
@@ -27,9 +27,7 @@
 
 
 def source(rev, where):
-    raw = subprocess.run(['git', '-C', str(repo), 'archive', rev, 'tools'], check=True, capture_output=True).stdout
-    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
-        tar.extractall(where, filter='data')
+    shutil.copytree(repo / ('base' if rev == BASE else 'old'), where)
     return where
 
 
@@ -81,17 +79,29 @@
 
 
 def traced(*args):
-    """Системные вызовы процесса и всех потомков."""
-    log = Path(tempfile.mkstemp(dir=tmp)[1])
-    r = run('strace', '-f', '-qq', '-s', '4096', '-xx', '-o', log, '-e', 'trace=%file,%process',
-            sys.executable, '-I', '-B', *args)
-    text = re.sub(r'(?:\\x[0-9a-f]{2})+', lambda m: bytes.fromhex(m[0].replace('\\x', '')).decode('utf-8', 'replace'),
-                  log.read_text())
-    calls = [x for x in text.splitlines() if 'execve(' not in x]
-    return r, dict(profile=sum(str(home) in x for x in calls), created=sum('O_CREAT' in x or 'mkdir' in x for x in calls),
-                   children=text.count('execve(') - 1 + len(re.findall(r'\bv?fork\(|\bclone3?\(', text)))
-
-
+    code = """
+import os,sys,runpy,json
+home,script,*args=sys.argv[1:]
+sys.argv=[script,*args]
+calls=dict(profile=0,created=0,children=0)
+def observe(p):
+    if str(p).startswith(home): calls['profile']+=1
+def wrap(fn):
+    def call(p,*a,**k):
+        observe(p)
+        return fn(p,*a,**k)
+    return call
+os.stat,os.lstat=wrap(os.stat),wrap(os.lstat)
+def hook(e,a):
+    if e in ('open','os.listdir','os.scandir','os.mkdir','os.remove','os.rename','os.rmdir') and a: observe(a[0])
+    if e=='os.mkdir' or e=='open' and (a[2] or 0)&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND): calls['created']+=1
+    if e in ('subprocess.Popen','os.system','os.posix_spawn'): calls['children']+=1
+sys.addaudithook(hook)
+try: runpy.run_path(script,run_name='__main__')
+finally: print(json.dumps(calls),file=sys.stderr)
+"""
+    r=py('-c',code,home,*args)
+    return r,json.loads(r.stderr.splitlines()[-1])
 with tempfile.TemporaryDirectory(prefix='enot-859-') as raw:
     tmp = Path(raw).resolve()
     html = tmp / 'пример.html'
@@ -110,6 +120,7 @@
     zips = {name: tmp / f'{name}.zip' for name in trees}
     pool = ThreadPoolExecutor(4)
     for name, (code, text) in zip(trees, pool.map(lambda n: build(trees[n], zips[n]), trees)):
+        if code: print(text[-1500:])
         ok(code == 0, f'package.py: {name} комплект прошёл все шаги', text.strip().splitlines()[-1])
         kits[name] = place / f'{name} комплект'
         files[name] = unpack(zips[name], kits[name])
@@ -185,7 +196,7 @@
 
     # Отказ по умолчанию
     control, calls = traced(launcher, *good)
-    ok(control.returncode == 0 and all(calls.values()), 'контроль strace видит обращения', calls)
+    ok(control.returncode == 0 and all(calls.values()), 'контроль Python audit видит обращения', calls)
     refusals = [[], ['--closed'], [home], [home, *specs], ['--closed', home], [home, *specs, '--closed']]
     for args in refusals:
         r, calls = traced(launcher, *args)

```

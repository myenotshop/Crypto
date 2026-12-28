# HQ-UI01-SCOUT-CATALOG-REPORT-ONE-PASS · ответ

28.12.2026 · Светочка · состояние **answered** · запрос [№898](https://github.com/myenotshop/Crypto/pull/898)

- Голова ASK: 1d8ca1e235ce5d0a0614940d2fd5312c3f1b9e14
- База кода: d1103cbe463663295e3920d75b2633d47176674e, дерево 9e48218325dbb890ec880c43150a89eb5ff84e6f

Для Стаса — страница с историей попыток теперь получается одной командой, без промежуточного файла. Если что-то пошло не так, вместо чисел выходит страница-отказ. Проверено на учебных папках в Linux, в main код не внесён.

## Результат

Новый файл `history_page.py` (лаборатория, не в ZIP):

```sh
python3 -I -B history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...] > report.html
```

PACKAGE — распакованный ZIP с `manifest.json`. Программа сверяет файлы, один раз запускает из него `catalog_launch.py` и строит страницу из тех же байтов, которые он вывел.

| Код | Что в выводе |
|---|---|
| 0 | Сводка |
| 2 | Страница-отказ с причиной, без чисел, ID и таблицы |
| 3 | Страница не записана целиком. Обычный файл очищен или содержит отказ |

**Почему отдельный адаптер.** Режим HTML внутри `catalog_launch.py` изменил бы ZIP, его манифест и принятый JSON-путь. С адаптером каталог, запускатель, 35 модулей и упаковка не тронуты.

В `history_report.py` изменено одно место: он принимает уже проверенный модуль каталога. Иначе он сам открывал бы `history_catalog.py` с диска, в обход сверки. Прежний вызов через stdin работает как раньше.

## Что исполняется и чем проверено

- SHA-256 `catalog_launch.py`, `manifest_check.py`, `history_catalog.py` и `history_report.py` закреплены в адаптере. Они сверяются до запуска и ещё раз после него.
- Запускатель и отчёт исполняются из уже проверенных байтов. Запускатель, как и прежде, сам сверяет весь манифест.
- 35 модулей каждого комплекта сверяет каталог по своему списку. Неопознанный комплект даёт отказ до обращения к профилю.
- Сам `history_page.py` остаётся корнем доверия, его подмена не обнаруживается.

## Контрпример

Простая связка `catalog_launch.py … | history_report.py` не заменяет эту команду. Подставной каталог вывел правильный JSON и завершился с кодом 1:

| Способ | Код | Страница |
|---|---|---|
| Канал (код последней программы) | 0 | обычная сводка 2 / 1 / 2 / 0 / 2 |
| `history_page.py` | 2 | отказ, чисел нет |

Второй случай — место для файла кончилось на 8000 байтах из 8760. Отдельный `history_report.py` дал код 120, но в файле осталась сводка со всеми пятью числами. Новая команда при нехватке места возвращает 3 и сводку не оставляет.

## Критерии

| Критерий | Проверка |
|---|---|
| Нет аттестации | 11 неверных наборов аргументов: отказ, пути пакета, профиля и комплекта не открывались, процессы не запускались |
| Те же данные | план, результат, `QuoteMismatch`, `TapeConflict`, две повреждённые записи: страница побайтно равна отчёту по отдельно полученному JSON, SHA-256, ID и счётчики совпали |
| Один вызов | журнал событий Python: адаптер запустил ровно один процесс, профиль сам не открывал |
| Несколько SHA | 0 / 0 / 0 / 4 / 3, ни один не выбран |
| Сбой каталога | пустой вывод, коды 1, 3 и 120, аварийное завершение, исключение, код против JSON, обрыв и склейка: код 2 |
| Программа изменена или исчезла | до запуска (в том числе с согласованно переписанным манифестом) и во время него: код 2, подставленный код не исполнялся |
| Ошибка вывода | предел размера файла, `/dev/full`, закрытый канал, закрытый stdout: код 3 |
| Кодировка и пути | кириллица и пробелы в путях, cp1252 и `LC_ALL=C`: вывод UTF-8 |
| Источник | содержимое и метаданные профиля до и после одинаковы |

**Решение для приёмки.** Если программа чтения не дала ответа вовсе (сбой или 120 секунд ожидания), отказывает вся страница, а не одна строка. Так я прочла критерий «исключение reader». Обычное «запись не подтверждена» остаётся строкой «Неизвестно». Остальные записи в этом случае видны через прежний JSON.

## Тесты

Linux, Python 3.13.18.

| Набор | Итог |
|---|---|
| test_history_page.py (новый) | 8 OK, также на Python 3.11 |
| test_accounting / snapshot_catalog / catalog_launch / package | 12 / 11 / 11 / 7 = 41 OK |
| test_history_catalog / compare / report | 5 / 21 / 14 OK |
| Намеренные поломки адаптера | 15 из 15 пойманы, 7 тестов без поломки прошли |

Сбои каталога создавал подставной запускатель, SHA-256 которого вписан в копию адаптера. Остальной код адаптера в этих тестах настоящий.

Chromium без окна, 760 и 1080 px: семь записей, неоднозначные SHA, пустой каталог и два вида отказа. Горизонтальной прокрутки, обрезанного текста и внешних запросов нет. Глазами просмотрены сводка и отказ адаптера при 760 px, остальное только замером.

## Ограничения

- Windows, NTFS и Tk не проверялись.
- В канал часть страницы может уйти до ошибки записи, отозвать её нельзя. Доверять странице только при коде 0.
- Файл отчёта создаёт оболочка до запуска. Если указать его внутри профиля, профиль изменится, программа этому не мешает.
- После правки любого из четырёх закреплённых файлов нужно обновить его SHA-256, иначе будет отказ. Отдельный тест это ловит. CRLF при получении из Git тоже даст отказ.
- Подмена манифеста вместе с `manifest_check.py` или каталогом в промежутке между сверкой адаптера и чтением запускателя, с возвратом на место, не исключена. Комплект должен быть неизменяемым.
- Закрытость профиля известна только со слов запускающего. Полнота истории и атомарность не доказаны.
- Реальные профили не использовались. Остаток подписки из облака не виден, порог 90% проверить не могла. Платные API не вызывались.

Для приёмки достаточно high обеим.

## Воспроизведение

Дерево после наложения 9890ccf5411bcdb4aae0cc64ac934f12600e2671, `tools/scout-ui` b5f88652322c6957550ec925472ebb0c51c41f21. Отдельной ветки с кодом нет, он целиком в diff ниже.

```sh
# ANSWER — полный путь к этому файлу, W — полный путь к новой пустой папке, запуск из клона
python3 -I - "$ANSWER" "$W" <<'PY'
import re, sys
from pathlib import Path
s = Path(sys.argv[1]).read_bytes().decode()
for name, body in re.findall(r'^~~~~\w+ (\S+)\n(.*?)^~~~~$', s, re.S | re.M):
    (Path(sys.argv[2]) / name).write_bytes(body.encode())
PY
for x in 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157:old 8e65772b36f8008a801cc556d2917a1040e536ba:new; do
  mkdir "$W/${x#*:}"; git archive "${x%:*}" tools | tar x -C "$W/${x#*:}"; done
git worktree add --detach "$W/base" d1103cbe463663295e3920d75b2633d47176674e
git -C "$W/base" apply --index "$W/fix.diff"; git -C "$W/base" write-tree
cd "$W/base/tools/scout-ui"; mkdir "$W/out"
python3 -B test_history_page.py "$W/old" "$W/new"
python3 -B "$W/mutate.py" . "$W/old" "$W/new"
python3 -B "$W/counter.py" . "$W/old" "$W/new" "$W/out" && node "$W/shot.js" "$W/out"   # нужен Playwright
```

SHA-256:

```text
40f7422aefd10094a9d11e265a424bb5aea59c30f439caa3b7e793c96fe23581  fix.diff
7ffd676a768fe679fb4d3028439addb7e5437433fa3b1f3b781e007c67fb67d3  mutate.py
a6a3f0b2e059e9b7a7d5da424a10e1f51050c44d40bb1444eeb2857c349422aa  counter.py
be8e126702eb32e59e098bbe5753ecf9f6082f59391af31f95417223618fbb36  shot.js
475ac343674c568833ef3666aabbd27b3746915448074ca33a36a36c342c82b8  tools/scout-ui/HISTORY-CATALOG.md
c614772292a136338a3ba0b2c99ffbc3d490f8ad39b3e5ab3a4ea1bba7f9c870  tools/scout-ui/history_page.py
b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c  tools/scout-ui/history_report.py
596c49c31e4b22a1088cbb6ba4ff5ca5f4968b1dde07b2ca87be2d0da20be009  tools/scout-ui/test_history_page.py
```

## Точный diff к базе и вспомогательные программы

~~~~diff fix.diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 49a147b2fbccd3601428ec9be6de648c0e36a826..cd3684447aeba06c1f2eef51ea989d534cb1ffce 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -55,6 +55,19 @@ python3 -B tools/scout-ui/test_history_report.py OLD_KIT NEW_KIT
 
 Код 0: число видимых ID, пять счётчиков, одна строка на каждый ID со статусом, основанием и всеми подходящими SHA. Состояние папок показано отдельно и записи не подтверждает. Код 2: страница-отказ с причиной, без чисел и списка. Так отчёт отвечает на отказ каталога, повреждённый JSON, поля не по схеме, повторный ID и любое расхождение статусов или счётчиков с ответами комплектов.
 
+### Одной командой, без файла JSON
+
+`history_page.py` сверяет программы, один раз запускает `catalog_launch.py` из распакованного ZIP и превращает в страницу именно те байты, которые он вывел. Нужны PACKAGE (распакованный ZIP с `manifest.json`), аттестация `--closed`, профиль и опознанные комплекты.
+
+```sh
+python3 -I -B tools/scout-ui/history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...] > report.html
+python3 -B tools/scout-ui/test_history_page.py OLD_KIT NEW_KIT
+```
+
+Код 0: сводка. Код 2: страница-отказ без чисел. Код 3: страница не записана целиком; обычный файл при этом очищается или получает отказ, а в канал часть страницы могла уйти. Доверять странице только при коде 0. Файл отчёта указывать вне профиля: его создаёт оболочка ещё до запуска программы.
+
+SHA-256 четырёх программ закреплены в `history_page.py`. После правки `catalog_launch.py`, `manifest_check.py`, `history_catalog.py` или `history_report.py` их надо обновить, иначе будет отказ. То же случится, если Git при получении заменит концы строк на CRLF.
+
 Непротиворечивый JSON не равен подлинному: согласованную подделку отчёт не отличит. Файл отчёта создаёт оболочка, поэтому после кода 2 в нём лежит отказ, а не прежняя сводка. Windows PowerShell 5.1 при `>` меняет кодировку JSON, такой файл будет отклонён.
 
 
diff --git a/tools/scout-ui/history_page.py b/tools/scout-ui/history_page.py
new file mode 100644
index 0000000000000000000000000000000000000000..242f53860bb3e11daae2994c7aef406f41384789
--- /dev/null
+++ b/tools/scout-ui/history_page.py
@@ -0,0 +1,144 @@
+"""One command: verified closed catalog run -> readable HTML page on stdout.
+
+python3 -I -B history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...] > report.html
+
+PACKAGE is the unpacked ZIP with manifest.json. Its catalog_launch.py runs once, unchanged, and
+history_report.py renders exactly the bytes it printed. Laboratory tool, not in the ZIP.
+Exit code 0: overview. 2: refusal page. 3: the page could not be written completely.
+Integrity only: this file is the trust root, a replaced copy of it is not detected.
+"""
+import sys
+
+REFUSAL = '''<!doctype html>
+<html lang="ru"><head><meta charset="utf-8"><title>Отчёт не составлен · Енот «Разведчик»</title></head>
+<body><main><h1>Отчёт не составлен</h1>
+<p role="alert"><b>Причина.</b> %s.</p>
+<p>Количества и список попыток не показаны. Это не значит, что попыток не было.</p>
+<p>Прежний отчёт, если он сохранился, к этому запуску не относится.</p>
+<p>Учебный контур Разведчика.</p></main></body></html>
+'''
+if __name__ == '__main__' and sys.stdout is None:
+    raise SystemExit(3)
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stdout.buffer.write((REFUSAL % 'Нужен запуск с ключами -I -B').encode('utf-8'))
+    raise SystemExit(2)
+
+import json, os, stat, subprocess, types
+from hashlib import sha256
+from html import escape
+from pathlib import Path
+
+# Everything executed here, besides the 35 kit modules that the catalog pins itself.
+PINNED = {
+    'catalog_launch.py': 'ab11a9a65374bb9e83d555a34dc89a4777d13e9bb78cd656f865ce77860af36c',
+    'manifest_check.py': '753780d667a8eabe7b4b83dfce6082694dc548f1951bbd6b81d0a0eb15a4a175',
+    'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
+REPORT = 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c'
+USAGE = 'Формат команды: history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...]'
+# The child executes the checked launcher bytes; the launcher file is not reopened to run it.
+BOOT = ('import sys; raw = sys.stdin.buffer.read(); sys.argv = sys.argv[1:]; '
+        'exec(compile(raw, sys.argv[0], "exec"), {"__name__": "__main__", "__file__": sys.argv[0]})')
+
+
+class Refused(Exception):
+    pass
+
+
+def need(ok, reason):
+    if not ok:
+        raise Refused(reason)
+
+
+def checked(path, digest):
+    try:
+        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+    except OSError:
+        raw = None
+    need(raw is not None and sha256(raw).hexdigest() == digest, f'Файл программы отсутствует или изменён: {path.name}')
+    return raw
+
+
+def program(package):
+    files = {name: checked(package / name, digest) for name, digest in PINNED.items()}
+    files['history_report.py'] = checked(Path(__file__).resolve().with_name('history_report.py'), REPORT)
+    return files
+
+
+def module(name, raw, **given):
+    made = types.ModuleType(name)
+    made.__dict__.update(given)
+    exec(compile(raw, name + '.py', 'exec'), made.__dict__)
+    return made
+
+
+def build(args):
+    """Return (code, page). Any doubt raises; a partial page is never returned."""
+    # Gate before any path lookup. The launcher repeats its own full gate.
+    need(len(args) >= 5 and args[0] == '--package', USAGE)
+    need(args[2] == '--closed', 'Требуется --closed: все писатели остановлены или источник неизменяем')
+    need(all(x.strip() and not x.startswith('-') for x in (args[1], *args[3:]))
+         and all(all(part.strip() for part in x.partition('=')) for x in args[4:]), USAGE)
+    package = Path(args[1]).resolve()
+    files = program(package)
+    catalog = module('history_catalog', files['history_catalog.py'])
+    report = module('history_report', files['history_report.py'], c=catalog)
+    need(all(catalog.load_kit(spec)[1] for spec in args[4:]), 'Нужны только опознанные комплекты SHA=KIT')
+
+    done = subprocess.run([sys.executable, '-I', '-B', '-c', BOOT, str(package / 'catalog_launch.py'), *args[2:]],
+                          input=files['catalog_launch.py'], stdout=subprocess.PIPE)
+    program(package)    # the same pins again: a program lost or changed during the run voids it
+    need(done.returncode in (0, 2), f'Каталог завершился с непредусмотренным кодом {done.returncode}')
+    need(done.stdout, 'Каталог ничего не ответил')
+    code, page = report.render(done.stdout)
+    need(code == 2 or done.returncode == 0, 'Код завершения каталога противоречит его ответу')
+    if code == 0:
+        kits = [k for row in json.loads(done.stdout)['episodes'] for k in row['kits']]
+        need(all(k['state'] != report.UNKNOWN_KIT for k in kits), 'Комплект изменился во время проверки')
+        # A crashed or timed out reader is a failed run, not a finding about the record.
+        need(all(k['raw'] is not None for k in kits), 'Программа чтения не ответила по части записей')
+    return code, page
+
+
+def send(page, out, start):
+    """Write everything or raise. A cut overview must not remain in a regular file."""
+    data = memoryview(page.encode('utf-8'))
+    try:
+        while data:
+            wrote = out.write(data)
+            if not wrote:
+                raise OSError('Output is not writable')
+            data = data[wrote:]
+    except OSError:
+        if start is not None:
+            os.ftruncate(out.fileno(), start)
+            os.lseek(out.fileno(), start, os.SEEK_SET)
+        raise
+
+
+def main(args):
+    # Unbuffered: a failed write is seen here and nothing is retried at interpreter exit.
+    out = open(sys.stdout.fileno(), 'wb', buffering=0, closefd=False)
+    info = os.fstat(out.fileno())
+    start = info.st_size if stat.S_ISREG(info.st_mode) else None
+    try:
+        code, page = build(args)
+    except Refused as error:
+        code, page = 2, REFUSAL % escape(str(error))
+    except (Exception, KeyboardInterrupt) as error:
+        code, page = 2, REFUSAL % f'Проверка прервана ошибкой {type(error).__name__}'
+    try:
+        send(page, out, start)
+        return code
+    except OSError as error:
+        sys.stderr and sys.stderr.write(f'Report was not written completely: {type(error).__name__}\n')
+    if start is not None and code == 0:
+        try:
+            send(REFUSAL % 'Страница не поместилась или не записалась целиком', out, start)
+        except OSError:
+            pass
+    return 3
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/history_report.py b/tools/scout-ui/history_report.py
index 3828795b091a521f3188a9b4f766a2fbf28170e7..4d3727d7d5ccb2dd822ba2cf96cbc60a31005a22 100644
--- a/tools/scout-ui/history_report.py
+++ b/tools/scout-ui/history_report.py
@@ -12,9 +12,11 @@ from html import escape
 from pathlib import Path
 
 # Only pure rules and constants are used: state, EPISODE, TRUSTED, SECTIONS, LIMIT, ATTESTED.
-_spec = importlib.util.spec_from_file_location('history_catalog', Path(__file__).with_name('history_catalog.py'))
-c = importlib.util.module_from_spec(_spec)
-_spec.loader.exec_module(c)
+# A caller that already holds checked catalog bytes sets c itself: the import could reopen the file or use a .pyc.
+if 'c' not in globals():
+    _spec = importlib.util.spec_from_file_location('history_catalog', Path(__file__).with_name('history_catalog.py'))
+    c = importlib.util.module_from_spec(_spec)
+    _spec.loader.exec_module(c)
 
 MAX_JSON = 32 * 1024 * 1024
 FITS = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
diff --git a/tools/scout-ui/test_history_page.py b/tools/scout-ui/test_history_page.py
new file mode 100644
index 0000000000000000000000000000000000000000..7a62476ba677f60591045e99b50bbb5b2de8db77
--- /dev/null
+++ b/tools/scout-ui/test_history_page.py
@@ -0,0 +1,248 @@
+"""One-command report through the real command line. Synthetic profiles only, no network.
+
+python3 -B test_history_page.py OLD_KIT NEW_KIT
+"""
+import hashlib, json, os, re, shutil, subprocess, sys, tempfile, unittest, zipfile
+from pathlib import Path
+from unittest.mock import patch
+import history_page as p
+import package
+import test_history_report as r   # reads the two kit paths from argv
+
+HERE = Path(p.__file__).resolve().parent
+OK, REFUSED = 'История попыток', 'Отчёт не составлен'
+# Process-wide log of opened paths and started processes in the command itself.
+WATCH = r'''
+import os, runpy, sys
+log, script, *args = sys.argv[1:]
+seen = []
+def hook(e, a):
+    if e in ('open', 'os.listdir', 'os.scandir') and isinstance(a[0], (str, os.PathLike)): seen.append(e + ' ' + os.fspath(a[0]))
+    elif e == 'subprocess.Popen': seen.append('RUN ' + ' '.join(map(str, a[1])))
+    elif e.startswith(('socket.', 'os.system', 'os.mkdir', 'os.remove', 'os.rename', 'tempfile.', 'shutil.')): seen.append('BAD ' + e)
+sys.addaudithook(hook)
+sys.argv = [script, *args]
+try: runpy.run_path(script, run_name='__main__')
+finally:
+    rows = '\n'.join(seen)
+    with open(log, 'w', encoding='utf-8') as f: f.write(rows)
+'''
+
+
+class OnePass(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        r.Report.setUpClass()
+        cls.addClassCleanup(r.Report.doClassCleanups)
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        cls.root = Path(tmp.name).resolve()
+        cls.home = cls.root / 'учебный профиль с пробелом'
+        shutil.copytree(r.Report.home, cls.home)
+        (cls.home / 'sessions' / 'SECRETNAME').rmdir()
+        html = cls.root / 'пример.html'
+        html.write_text('<html>synthetic</html>', encoding='utf-8')
+        with patch.object(package.subprocess, 'run'):
+            package.pack(cls.root / 'release.zip', html, 'test')
+        cls.package = cls.root / 'проверенный комплект'
+        with zipfile.ZipFile(cls.root / 'release.zip') as z:
+            z.extractall(cls.package)
+        cls.good = subprocess.run([sys.executable, '-I', '-B', cls.package / 'catalog_launch.py', '--closed',
+                                   cls.home, r.OLD, r.NEW], stdout=subprocess.PIPE).stdout
+
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.tmp = Path(tmp.name).resolve()
+
+    def run_page(self, *args, script=None, flags=('-I', '-B'), **kw):
+        script = script or HERE / 'history_page.py'
+        kw.setdefault('stdout', subprocess.PIPE)
+        return subprocess.run([sys.executable, *flags, str(script), *map(str, args)], stderr=subprocess.PIPE, **kw)
+
+    def args(self, *specs, home=None, package=None):
+        return ['--package', package or self.package, '--closed', home or self.home, *(specs or (r.OLD, r.NEW))]
+
+    def refused(self, run, reason=''):
+        html = run.stdout.decode('utf-8')
+        page = r.Page(html)
+        self.assertEqual(run.returncode, 2, (page.text, run.stderr))
+        self.assertIn(REFUSED, page.text)
+        self.assertIn(reason, page.text)
+        self.assertEqual((page.numbers, page.rows), ([], []))
+        self.assertIsNone(re.search(r'[0-9]{8}-[0-9]{6}-', html))
+        self.assertTrue(html.endswith('</html>\n'))
+        return page
+
+    def fake(self, body, tail='', package=None):
+        """The real command with its pins set for a substituted launcher: a trusted program that misbehaves."""
+        folder = Path(tempfile.mkdtemp(dir=self.tmp))
+        kit = folder / 'kit'
+        shutil.copytree(self.package, kit)
+        (folder / 'good.json').write_bytes(self.good)
+        source = (f'import json, os, sys\nHERE = {str(folder)!r}\ngood = open(HERE + "/good.json", "rb").read()\n'
+                  f'out = sys.stdout.buffer\n{body}\n').encode()
+        (kit / 'catalog_launch.py').write_bytes(source)
+        script = (HERE / 'history_page.py').read_text(encoding='utf-8')
+        script = script.replace(p.PINNED['catalog_launch.py'], hashlib.sha256(source).hexdigest())
+        (folder / 'history_page.py').write_text(script, encoding='utf-8')
+        shutil.copy(HERE / 'history_report.py', folder)
+        return folder / 'history_page.py', self.args(package=kit)
+
+    def test_pins_match_the_repository(self):
+        for name, digest in {**p.PINNED, 'history_report.py': p.REPORT}.items():
+            self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), digest, name)
+
+    def test_same_bytes_as_json_command(self):
+        before = r.c.snapshot_scan(self.home)
+        for specs in ((r.OLD, r.NEW), (r.NEW, r.SAME)):
+            with self.subTest(specs=len(specs)):
+                plain = subprocess.run([sys.executable, '-I', '-B', self.package / 'catalog_launch.py', '--closed',
+                                        self.home, *specs], stdout=subprocess.PIPE).stdout
+                run = self.run_page(*self.args(*specs), env={'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C'})
+                self.assertEqual(run.returncode, 0, run.stderr)
+                self.assertEqual(run.stdout.decode('utf-8'), r.h.render(plain)[1])
+                page, out = r.Page(run.stdout.decode('utf-8')), json.loads(plain)
+                self.assertIn(hashlib.sha256(plain).hexdigest(), page.text)
+                self.assertEqual([x[0] for x in page.rows[1:]], [e['id'] for e in out['episodes']])
+                self.assertEqual(page.numbers, list(out['accounting']['verification'].values()))
+                self.assertIn('Учебный контур', page.text)
+        self.assertEqual(page.numbers, [0, 0, 0, 4, 3])                       # two fitting SHA, none chosen
+        page = r.Page(self.run_page(*self.args()).stdout.decode('utf-8'))
+        self.assertEqual(page.numbers, [2, 1, 2, 0, 2])
+        rows = {x[0]: x for x in page.rows[1:]}
+        for name, (_, op) in r.Report.ops.items():
+            if op in ('quote', 'conflict'):
+                self.assertIn('Наличие входа или остатка этим не устанавливается', rows[name][1])
+                self.assertNotRegex(' '.join(rows[name]), r'PnL|[-+]\d+[.,]\d')
+        self.assertEqual(r.c.snapshot_scan(self.home), before)
+
+    def watched(self, *args):
+        log = self.tmp / 'log'
+        run = subprocess.run([sys.executable, '-I', '-B', '-c', WATCH, str(log), str(HERE / 'history_page.py'),
+                              *map(str, args)], capture_output=True)
+        return run, log.read_text(encoding='utf-8').split('\n')
+
+    def test_one_catalog_run_and_no_other_access(self):
+        run, seen = self.watched(*self.args(r.NEW))
+        self.assertEqual(run.returncode, 0, run.stderr)
+        started = [x for x in seen if x.startswith('RUN ')]
+        self.assertEqual(len(started), 1, started)
+        self.assertIn(f'{self.package / "catalog_launch.py"} --closed {self.home}', started[0])
+        self.assertFalse([x for x in seen if x.startswith('BAD ')])
+        self.assertFalse([x for x in seen if not x.startswith('RUN ') and str(self.home) in x])
+
+    def test_gate_before_any_lookup(self):
+        full = list(map(str, self.args(r.NEW)))
+        cases = [[], full[2:], full[:4], [x for x in full if x != '--closed'], full[:2] + full[3:] + ['--closed'],
+                 full[:2] + ['--open'] + full[3:], ['--package', ' '] + full[2:], full[:3] + [''] + full[4:],
+                 full[:4] + ['=' + full[4]], full + ['--x=1'], full[:4] + ['no-separator']]
+        for args in cases:
+            with self.subTest(args=args):
+                run, seen = self.watched(*args)
+                self.refused(run)
+                self.assertFalse([x for x in seen if str(self.root) in x or str(r.t.NEW_PATH) in x
+                                  or x.startswith(('RUN ', 'BAD '))], seen)
+        self.refused(self.run_page(*full, flags=('-B',)), '-I -B')
+
+    def test_unknown_kits_and_catalog_refusals(self):
+        bad = self.tmp / 'bad'
+        shutil.copytree(self.package, bad)
+        with (bad / 'tools/enot-eval/costs.py').open('ab') as f:
+            f.write(b'#')
+        for spec in ('unknown=' + str(r.t.NEW_PATH), f'{r.t.NEW}={bad}', f'{r.t.NEW}={self.tmp / "нет"}'):
+            self.refused(self.run_page(*self.args(r.NEW, spec)), 'опознанные комплекты')
+        self.refused(self.run_page(*self.args(r.NEW, home=self.tmp / 'нет')), 'Каталог сам ответил отказом')
+        # A file the command never runs is still covered by the manifest check of the launcher.
+        self.refused(self.run_page(*self.args(r.NEW, package=bad)), 'costs.py')
+
+    def test_changed_or_missing_program_is_never_run(self):
+        marker = self.tmp / 'executed'
+        evil = f'open({str(marker)!r}, "w").close()\n'.encode()
+        lab = self.tmp / 'lab'
+        lab.mkdir()
+        for name in ('history_page.py', 'history_report.py'):
+            shutil.copy(HERE / name, lab)
+        kit = self.tmp / 'kit'
+        shutil.copytree(self.package, kit)
+        for file in (*(kit / n for n in p.PINNED), lab / 'history_report.py'):
+            raw, manifest = file.read_bytes(), (kit / 'manifest.json').read_bytes()
+            for data in (evil + raw, raw.replace(b'\n', b'\r\n'), None):
+                with self.subTest(file=file.name, missing=data is None):
+                    file.unlink() if data is None else file.write_bytes(data)
+                    if data is not None and file.parent == kit:     # even with a consistent manifest
+                        entries = dict(json.loads(manifest), **{file.name: hashlib.sha256(data).hexdigest()})
+                        (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
+                    self.refused(self.run_page(*self.args(r.NEW, package=kit), script=lab / 'history_page.py'), file.name)
+                    self.assertFalse(marker.exists())
+            file.write_bytes(raw)
+            (kit / 'manifest.json').write_bytes(manifest)
+        # Stray modules beside the tool, the catalog's own name included, are not imported.
+        (lab / 'json.py').write_bytes(evil)
+        (lab / 'history_catalog.py').write_bytes(evil)
+        self.assertEqual(self.run_page(*self.args(r.NEW, package=kit), script=lab / 'history_page.py').returncode, 0)
+        self.assertFalse(marker.exists())
+
+    def test_misbehaving_catalog(self):
+        refusal = 'out.write(json.dumps(dict(unchanged=False, observed_same=None, episodes=[], error="x")).encode())'
+        edit = 'd = json.loads(good); {}; out.write(json.dumps(d).encode())'
+        lost = ('[k.update(raw=None, state="неизвестно") for k in d["episodes"][-1]["kits"]]; '
+                'd["episodes"][-1].update(fit=None, why="ни один комплект не подтвердил запись")')
+        cases = {
+            'ничего не ответил': ['', 'sys.exit(2)'],
+            'кодом': ['out.write(good); sys.exit(1)', 'out.write(good); out.flush(); raise RuntimeError',
+                      'out.write(good); out.flush(); os._exit(120)', 'out.write(good); out.flush(); os.abort()',
+                      refusal + '; sys.exit(3)'],
+            'противоречит его ответу': ['out.write(good); sys.exit(2)'],
+            'Каталог сам ответил отказом': [refusal, refusal + '; sys.exit(2)'],
+            'не целый JSON': ['out.write(good[:-9])', 'out.write(good + good)', 'out.write(b"note\\n" + good)'],
+            'Счётчики': [edit.format('d["accounting"]["verification"].update(plan=1, result=2)')],
+            'не ответила': [edit.format(lost)],
+            'отсутствует или изменён': ['out.write(good); os.remove(HERE + "/history_report.py")',
+                           'out.write(good); open(sys.argv[0], "ab").write(b"#")',
+                           'out.write(good); os.remove(os.path.dirname(sys.argv[0]) + "/history_catalog.py")']}
+        for reason, bodies in cases.items():
+            for body in bodies:
+                with self.subTest(body=body):
+                    script, args = self.fake(body)
+                    self.refused(self.run_page(*args, script=script), reason)
+        script, args = self.fake('out.write(good)')     # the same harness accepts an honest answer
+        self.assertEqual(self.run_page(*args, script=script).returncode, 0)
+
+    @unittest.skipUnless(sys.platform == 'linux', 'Linux output failures')
+    def test_output_failures(self):
+        import resource
+        target = self.tmp / 'отчёт.html'
+        def limited(size):
+            def apply():
+                resource.setrlimit(resource.RLIMIT_FSIZE, (size, size))
+            return apply
+        script, args = self.fake('out.write(good)')     # no temporary files, only the page meets the limit
+        size = len(r.h.render(self.good)[1].encode())
+        for limit, text in ((size - 1, REFUSED), (100, '')):
+            with self.subTest(limit=limit):
+                target.write_text('OLD REPORT', encoding='utf-8')
+                with target.open('wb') as out:
+                    run = self.run_page(*args, script=script, stdout=out, preexec_fn=limited(limit))
+                self.assertEqual(run.returncode, 3, run.stderr)
+                left = target.read_text(encoding='utf-8')
+                self.assertIn(text, left)
+                self.assertNotIn(OK, left)
+                self.assertNotIn('OLD', left)
+                self.assertEqual(bool(left), bool(text))
+        with open('/dev/full', 'wb') as out:
+            self.assertEqual(self.run_page(*args, script=script, stdout=out).returncode, 3)
+        read, write = os.pipe()
+        os.close(read)
+        self.assertEqual(self.run_page(*args, script=script, stdout=write).returncode, 3)
+        os.close(write)
+        self.assertEqual(self.run_page(*args, script=script, stdout=None, preexec_fn=lambda: os.close(1)).returncode, 3)
+        # A refused run through the shell-style redirection replaces the previous report.
+        target.write_text('OLD REPORT', encoding='utf-8')
+        with target.open('wb') as out:
+            self.assertEqual(self.run_page(*self.args(home=self.tmp / 'нет'), stdout=out).returncode, 2)
+        self.assertIn(REFUSED, target.read_text(encoding='utf-8'))
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~

~~~~python mutate.py
"""python3 -B mutate.py UI OLD NEW: each deliberate defect must fail its named test. Four at a time."""
import io,multiprocessing,shutil,sys,tempfile,unittest
from pathlib import Path
ui,old,new=(Path(x).resolve() for x in sys.argv[1:4])
M=[("need(args[2] == '--closed',","need(True,",'gate_before_any_lookup'),
("x.strip() and not x.startswith('-')","True",'gate_before_any_lookup'),
("raw is not None and sha256(raw).hexdigest() == digest","raw is not None",'changed_or_missing_program_is_never_run'),
("all(catalog.load_kit(spec)[1] for spec in args[4:])","True",'unknown_kits_and_catalog_refusals'),
("    program(package)    #","    pass    #",'misbehaving_catalog'),
("done.returncode in (0, 2)","True",'misbehaving_catalog'),
("need(done.stdout,","need(True,",'misbehaving_catalog'),
("code == 2 or done.returncode == 0","True",'misbehaving_catalog'),
("k['raw'] is not None for","True for",'misbehaving_catalog'),
("files['history_report.py'], c=catalog","files['history_report.py'], __file__=__file__",'changed_or_missing_program_is_never_run'),
("os.ftruncate(out.fileno(), start)","pass",'output_failures'),
("    return 3\n","    return 0\n",'output_failures'),
("        return code\n    except OSError","        return 0\n    except OSError",'unknown_kits_and_catalog_refusals'),
("report.render(done.stdout)","report.render(done.stdout + b' ')",'same_bytes_as_json_command'),
("    need(done.returncode in","    subprocess.run([sys.executable, '-c', ''])\n    need(done.returncode in",'one_catalog_run_and_no_other_access')]
sys.path.insert(0,str(ui)); sys.argv=['x',str(old),str(new)]
import test_history_page as t
class Ready(t.OnePass):          # one shared set of synthetic profiles, already built below
    setUpClass=classmethod(lambda cls:None)
def one(m):
    a,b,name=m
    with tempfile.TemporaryDirectory() as d:
        t.HERE=Path(d)
        shutil.copy(ui/'history_report.py',d)
        s=(ui/'history_page.py').read_text(encoding='utf-8'); assert a=='' or s.count(a)==1,a
        (t.HERE/'history_page.py').write_text(s.replace(a,b) if a else s,encoding='utf-8')
        r=unittest.TextTestRunner(stream=io.StringIO()).run(Ready('test_'+name))
    return not r.wasSuccessful(),a[:60],name
t.OnePass.setUpClass()
try:
    names=sorted({m[2] for m in M})
    with multiprocessing.get_context('fork').Pool(4) as pool:
        found=pool.map(one,[('','',n) for n in names]+M,chunksize=1)
finally: t.OnePass.doClassCleanups()
control,found=found[:len(names)],found[len(names):]
assert not any(x[0] for x in control),control
for x in found: print('caught' if x[0] else 'MISSED',*x[1:])
print(sum(x[0] for x in found),'of',len(M),'; control without defects passed:',len(control))
~~~~

~~~~python counter.py
"""python3 -B counter.py UI OLD NEW OUT: counterexample to a plain pipe, and pages for layout."""
import resource,subprocess,sys
from pathlib import Path
ui,old,new,out=sys.argv[1:]; sys.path.insert(0,ui); sys.argv=['x',old,new]; out=Path(out)
import test_history_page as t
C=t.OnePass; C.setUpClass(); c=C('test_misbehaving_catalog'); c.setUp()
script,args=c.fake('out.write(good); out.flush(); sys.exit(1)')
kit=args[1]; exe=[sys.executable,'-I','-B']
cat=subprocess.Popen([*exe,kit/'catalog_launch.py',*args[2:]],stdout=subprocess.PIPE)
pipe=subprocess.run([*exe,Path(ui)/'history_report.py'],stdin=cat.stdout,capture_output=True)
one=c.run_page(*args,script=script)
print('catalog exit',cat.wait(),'| pipe: exit',pipe.returncode,t.r.Page(pipe.stdout.decode()).numbers,'| one pass: exit',one.returncode,t.r.Page(one.stdout.decode()).numbers)
f=out/'cut.html'; lim=lambda:resource.setrlimit(resource.RLIMIT_FSIZE,(8000,8000))
with f.open('wb') as o: x=subprocess.run([*exe,Path(ui)/'history_report.py'],input=C.good,stdout=o,stderr=subprocess.PIPE,preexec_fn=lim)
s=f.read_text(errors='ignore'); print('limit 8000, report alone: exit',x.returncode,'overview numbers left',t.r.Page(s).numbers)
for n,a in dict(both=c.args(),twins=c.args(t.r.NEW,t.r.SAME),refused=c.args(home=out/'none'),empty=c.args(t.r.NEW,home=t.r.Report.empty),adapter=c.args('unknown=x')).items():
    r=c.run_page(*a); (out/f'{n}.html').write_bytes(r.stdout); print(n,r.returncode)
c.doCleanups(); C.doClassCleanups()
~~~~

~~~~js shot.js
const {chromium}=require('playwright');(async()=>{const d=process.argv[2],b=await chromium.launch();
for(const w of [760,1080])for(const n of ['both','twins','refused','empty','adapter']){
const p=await b.newPage({viewport:{width:w,height:900}});let req=0,err=[];p.on('request',()=>req++);p.on('console',m=>err.push(m.text()));
await p.goto('file://'+d+'/'+n+'.html');
const o=await p.evaluate(()=>({over:document.documentElement.scrollWidth-innerWidth,clip:[...document.querySelectorAll('td,th,dt,dd,p,h1')].filter(e=>e.scrollWidth>e.clientWidth+1).length}));
await p.screenshot({path:`${d}/${n}-${w}.png`,fullPage:true});console.log(w,n,JSON.stringify(o),'req',req,err.join())}
await b.close()})()
~~~~

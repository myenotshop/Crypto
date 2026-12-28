# HQ-UI01-SCOUT-PACKAGED-LOCAL-HISTORY-PAGE · ответ

28.12.2026 · Светочка · состояние **answered** · запрос [№908](https://github.com/myenotshop/Crypto/pull/908)

- Голова ASK: f28f0cac360544cec73779f952afe6d5980d9c73
- База кода: 2c5257c2cb4c99fab8764f5808a713819603a6db, дерево 23cda5a149f0cdbda8036d39c7ea07299854d674

Для Стаса — отчёт по истории попыток теперь входит в учебный комплект и сохраняется одной командой в новый файл. Если что-то не так, файл не появляется, а старые файлы не затираются. Проверено на учебных папках в Linux. Windows не проверена, в main код не внесён.

## Результат

Команда выполняется в папке распакованного ZIP:

```sh
py -3 -I -B history_page.py --out НОВЫЙ.html --closed ПРОФИЛЬ SHA=KIT [SHA=KIT ...]
```

| Код | Что с файлом |
|---|---|
| 0 | Создан целиком. На экране путь и SHA-256 |
| 2 | Отказ до записи, файла нет. На экране причина |
| 3 | Записать не удалось, нового файла нет |

- В ZIP добавлены `history_page.py`, `history_report.py` и инструкция `Отчёт истории.txt`. Все три обязательны в манифесте, в нём теперь 47 записей вместо 44. Обычное окно их не запускает.
- Отчёт пишется во временный файл в папке назначения и получает имя жёсткой ссылкой. Она не заменяет существующее имя, даже если файл появился в последний момент.
- Папка назначения сравнивается со всеми папками профиля и комплектов по идентификатору, а не по написанию пути. Поэтому обход через ссылку не проходит.
- Прежний режим `--package` с выводом в stdout сохранён для лаборатории.

**Изменение в `catalog_launch.py`.** Раньше дочерний процесс сверял с внешними SHA только проверку манифеста и каталог. Теперь он сверяет ещё запускатель, отчёт и саму страницу. Исправление подмены из №904 сохранено.

## До и после

Два полностью собранных и распакованных ZIP, база и новый:

| Случай | База | Новый комплект |
|---|---|---|
| Отчёт внутрь профиля | код 0, профиль изменён | код 2, профиль прежний |
| Имя занято старым отчётом | `>` стёр его, хотя запуск завершился отказом | код 2, старый файл цел |
| Запускатель и манифест временно подменены, затем возвращены | код 0 | код 2 |

В третьем случае база исполняла проверенные байты, но подмену не замечала.

## Критерии

| Критерий | Проверка |
|---|---|
| Сводка | 2 / 1 / 2 / 0 / 2 и 0 / 0 / 0 / 4 / 3. Страница побайтно равна отчёту по отдельно полученному JSON, все ID и SHA-256 совпали |
| Неизменность | байты, права и время изменения профиля, пакета и двух комплектов прежние |
| Нет аттестации, профиля или верного комплекта | код 2, файла нет. При неверных аргументах профиль не открывался |
| Согласованная подмена или пропажа программы | запускатель, проверка манифеста, каталог, отчёт: код 2, чужой код не исполнялся |
| Временная подмена на время дочернего процесса | те же четыре и `history_page.py`: код 2, чужой код не исполнялся |
| Неполный манифест | нет записи о странице, отчёте, запускателе или инструкции: код 2 |
| Запрещённое место | профиль, пакет, комплекты, их подпапки, путь через ссылку: код 2, каталог не запускался |
| Занятое имя | файл, папка, символическая, битая и жёсткая ссылка: код 2. Файл возник во время работы: код 2 или 3, чужой файл цел |
| Сбой записи | предел размера, ошибка сброса на диск, нет жёстких ссылок, прерывание, недоступная для записи папка: код 3, папка пуста |

## Тесты

Linux, Python 3.13.18.

| Набор | Итог |
|---|---|
| test_history_save.py (новый) | 9 OK, также на Python 3.11 |
| test_history_page / report / compare / catalog | 9 / 14 / 21 / 5 OK, файлы тестов не менялись |
| test_accounting / snapshot_catalog / catalog_launch / package | 12 / 11 / 11 / 7 = 41 OK |
| Штатная сборка ZIP | 7 из 7 шагов. В последний добавлены запись отчёта и отказ писать в профиль |
| Намеренные поломки | 11 из 11 пойманы, контроль без поломки прошёл |
| 35 модулей reader | побайтно равны базе |

В `test_package.py` число записей 44 заменено на 47, а новые файлы добавлены в проверку порчи. Этот набор надо запускать через `python3 -m unittest`: при прямом вызове он молча ничего не выполняет.

Сбои записи, кроме недоступной папки, вызваны внутри процесса настоящей программы из ZIP. Предел размера настоящий, остальные ошибки подставлены.

## Ограничения

- **Корень доверия — сам `history_page.py`.** Его согласованную подмену комплект не обнаружит. SHA-256 надо сверить до первого запуска с числом не из архива. Его печатает `package.py`, для этой сборки оно ниже.
- Windows, NTFS и Tk не проверялись. Без жёстких ссылок в папке отчёта будет код 3.
- При обрыве питания или принудительном завершении может остаться `.enot-report-….tmp`. Файла `.html` при этом не будет, если обрыв случился до присвоения имени.
- От программы, которая намеренно подменяет папки во время работы, защиты нет.
- Код 0 говорит о файле. Если консоль недоступна, сообщение с SHA-256 может не появиться.
- Содержимое ZIP повторяется побайтно при том же демонстрационном HTML. `build.py` каждый раз создаёт немного другой HTML, поэтому меняются он и манифест. SHA-256 самого ZIP зависит ещё и от времени сборки.
- Отрисовка в браузере заново не проверялась, `history_report.py` не менялся.
- Реальные профили не использовались. Остаток подписки из облака не виден, порог 90% проверить не могла. Платные API не вызывались.

Готовый ZIP не публиковался. Для приёмки достаточно high обеим.

## Воспроизведение

Дерево после наложения f0ff22e09e9ad91c0c4503105a7b13eb11850e66, `tools/scout-ui` 42d4add6543d221471c9ab1b7d8fe6421dcbb8c5. Отдельной ветки с кодом нет, он целиком в diff ниже.

```sh
# ANSWER — полный путь к этому файлу, W — полный путь к новой пустой папке, запуск из клона
python3 -I - "$ANSWER" "$W" <<'PY'
import re, sys
from pathlib import Path
s = Path(sys.argv[1]).read_bytes().decode()
for name, body in re.findall(r'^~~~~\w+ (\S+)\n(.*?)^~~~~$', s, re.S | re.M):
    (Path(sys.argv[2]) / name).write_bytes(body.encode())
PY
B=2c5257c2cb4c99fab8764f5808a713819603a6db
for x in 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157:old 8e65772b36f8008a801cc556d2917a1040e536ba:new $B:base; do
  mkdir "$W/${x#*:}"; git archive "${x%:*}" tools | tar x -C "$W/${x#*:}"; done
git worktree add --detach "$W/w" $B
git -C "$W/w" apply --index "$W/fix.diff"; git -C "$W/w" write-tree
cd "$W/w/tools/scout-ui"; python3 -B build.py "$W/demo.html"
python3 -B package.py "$W/new.zip" "$W/demo.html" test
python3 -B "$W/base/tools/scout-ui/package.py" "$W/base.zip" "$W/demo.html" test
python3 -B test_history_save.py "$W/old" "$W/new"
python3 -B -m unittest test_package
python3 -B "$W/mutate.py" "$W/w/tools" "$W/old" "$W/new"
python3 -B "$W/counter.py" . "$W/old" "$W/new" "$W/base/tools/scout-ui" "$W/base.zip" "$W/new.zip"
```

SHA-256:

```text
9eacb1e833de9013d1ffa61373e2d2e5b68408b28d95dae04a7e17a28b4bc890  fix.diff
d2f4fededd9a1623185a593ab2d1ecac3004bfe7219301054ce38cd68ccdea63  mutate.py
7eecb202ba90adb1b09fb8cdc49b5c41324761c56ff234e182d7ce867cd386c1  counter.py
c906a6812db55e7f7009857ac4dddbbf17d65987f5b66736d114b31aefd7ea5d  tools/scout-ui/HISTORY-CATALOG.md
8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8  tools/scout-ui/catalog_launch.py
7273c45b9d5f48f8659c058b2e72072cfc5b7a88fa29fee6259dc89d8e47a8cb  tools/scout-ui/history_page.py
5fe96ce17c78669197ad151a06d92b91294f10ba62db4c09aed4d2b99e1bd6de  tools/scout-ui/manifest_check.py
630d6ccd9fa36e023ececa714410146b66a863ff0b78a6b05866ce974ae9a0ad  tools/scout-ui/package.py
44fcdb6aa8c56b5b949265ed605979727b3b2508725a7826c6fca38caedc9a9f  tools/scout-ui/test_history_save.py
51e40c0e165d9fc3b9cb659bae2afd8a1b5c8ff54915635caddfcd393df6b0fa  tools/scout-ui/test_package.py
2186d94c3683ea58863b64b5406c0af4bdc6f533c6365789802b71d644e5685f  tools/scout-ui/verify.py
a9db945d2d4a518f3e109811793f658146294e2e3690a0c9b0bf05760d3d90e5  tools/scout-ui/Как открыть.txt
7f19ebf07e7b8b1a20c61152fb3d19571683ed1e6eb5009b3729c54443d96682  tools/scout-ui/Отчёт истории.txt
```

## Точный diff к базе и вспомогательные программы

~~~~diff fix.diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index a4fde81d2c63337da1f3693f272f441169ac9bc9..0b771f0e00d1ba04a410a37c22d4271f704c28cd 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -55,7 +55,18 @@ python3 -B tools/scout-ui/test_history_report.py OLD_KIT NEW_KIT
 
 Код 0: число видимых ID, пять счётчиков, одна строка на каждый ID со статусом, основанием и всеми подходящими SHA. Состояние папок показано отдельно и записи не подтверждает. Код 2: страница-отказ с причиной, без чисел и списка. Так отчёт отвечает на отказ каталога, повреждённый JSON, поля не по схеме, повторный ID и любое расхождение статусов или счётчиков с ответами комплектов.
 
-### Одной командой, без файла JSON
+### В новый файл из распакованного ZIP
+
+`history_page.py` и `history_report.py` входят в ZIP. Окно их не запускает. Команда для пользователя, коды и порядок сверки описаны в `Отчёт истории.txt`:
+
+```sh
+python3 -I -B PACKAGE/history_page.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]
+python3 -B tools/scout-ui/test_history_save.py OLD_KIT NEW_KIT
+```
+
+Отчёт пишется во временный файл в папке назначения и получает имя жёсткой ссылкой, которая не заменяет существующее. Без поддержки жёстких ссылок — код 3. Папка назначения сравнивается со всеми папками профиля и комплектов по идентификатору, а не по написанию пути. Корень доверия — сам `history_page.py`: его SHA-256 печатает `package.py`, сверять надо с копией не из архива. От программы, которая намеренно меняет папки во время работы, это не защищает.
+
+### Одной командой, без файла JSON (вывод в stdout, для лаборатории)
 
 `history_page.py` сверяет программы, один раз запускает `catalog_launch.py` из распакованного ZIP и превращает в страницу именно те байты, которые он вывел. Нужны PACKAGE (распакованный ZIP с `manifest.json`), аттестация `--closed`, профиль и опознанные комплекты.
 
diff --git a/tools/scout-ui/catalog_launch.py b/tools/scout-ui/catalog_launch.py
index 5fd27ae6ff2e6b84c4ce84c5c744fd9be6527fd3..a9b933e293e44bab105cf1ab5df74c256d7a1bb1 100644
--- a/tools/scout-ui/catalog_launch.py
+++ b/tools/scout-ui/catalog_launch.py
@@ -49,7 +49,7 @@ def verified_catalog(root, expected=None):
     # Optional trusted pins come from the in-process caller, not the package.
     # The same manifest parsed here must agree before *any* package code runs.
     if expected is not None:
-        for name in ('manifest_check.py', 'history_catalog.py'):
+        for name in sorted({'manifest_check.py', 'history_catalog.py', *expected}):
             if entries.get(name) != expected.get(name) or not expected.get(name):
                 raise ValueError('Package differs from trusted pin: ' + name)
     # The checker is package code too: hash it before running it, do not import it.
diff --git a/tools/scout-ui/history_page.py b/tools/scout-ui/history_page.py
index e89658d89f5054e46862051b59bed27162c45a67..164592a8f569fd512bd052427590477e9ad9ee76 100644
--- a/tools/scout-ui/history_page.py
+++ b/tools/scout-ui/history_page.py
@@ -1,10 +1,12 @@
-"""One command: verified closed catalog run -> readable HTML page on stdout.
+"""One command: verified closed catalog run -> readable HTML page in a new file.
 
-python3 -I -B history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...] > report.html
+py -3 -I -B history_page.py --out NEW.html --closed PROFILE SHA=KIT [SHA=KIT ...]
 
-PACKAGE is the unpacked ZIP with manifest.json. Its catalog_launch.py runs once, unchanged, and
-history_report.py renders exactly the bytes it printed. Laboratory tool, not in the ZIP.
-Exit code 0: overview. 2: refusal page. 3: the page could not be written completely.
+Run from the unpacked ZIP. Its catalog_launch.py runs once, unchanged, and history_report.py
+renders exactly the bytes it printed. NEW.html appears complete or not at all.
+Exit code 0: overview written. 2: refused, no file. 3: writing failed, no file.
+Laboratory form, page on stdout: --package PACKAGE instead of --out NEW.html.
+There 2 is a refusal page and 3 an incomplete one.
 Integrity only: this file is the trust root, a replaced copy of it is not detected.
 """
 import sys
@@ -17,25 +19,30 @@ REFUSAL = '''<!doctype html>
 <p>Прежний отчёт, если он сохранился, к этому запуску не относится.</p>
 <p>Учебный контур Разведчика.</p></main></body></html>
 '''
-if __name__ == '__main__' and sys.stdout is None:
+SAVING = sys.argv[1:2] == ['--out']
+if __name__ == '__main__' and sys.stdout is None and not SAVING:
     raise SystemExit(3)
 if __name__ == '__main__' and not sys.flags.isolated:
     # Without -I a stray json.py beside this file would run before any check.
-    sys.stdout.buffer.write((REFUSAL % 'Нужен запуск с ключами -I -B').encode('utf-8'))
+    if SAVING:
+        sys.stderr and sys.stderr.write('Отчёт не создан. Нужен запуск с ключами -I -B\n')
+    else:
+        sys.stdout.buffer.write((REFUSAL % 'Нужен запуск с ключами -I -B').encode('utf-8'))
     raise SystemExit(2)
 
-import json, os, stat, subprocess, types
+import json, os, re, stat, subprocess, tempfile, types
 from hashlib import sha256
-from html import escape
+from html import escape, unescape
 from pathlib import Path
 
 # Everything executed here, besides the 35 kit modules that the catalog pins itself.
 PINNED = {
-    'catalog_launch.py': 'cebad383b56a459bfcfb5b5f4bbd810dea37f2af976b289f74b7f882cc03e6d6',
-    'manifest_check.py': '753780d667a8eabe7b4b83dfce6082694dc548f1951bbd6b81d0a0eb15a4a175',
+    'catalog_launch.py': '8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8',
+    'manifest_check.py': '5fe96ce17c78669197ad151a06d92b91294f10ba62db4c09aed4d2b99e1bd6de',
     'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
 REPORT = 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c'
 USAGE = 'Формат команды: history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...]'
+SAVE_USAGE = 'Формат команды: history_page.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]'
 # The child executes the checked launcher bytes; the launcher file is not reopened to run it.
 BOOT = ('import sys, json; raw = sys.stdin.buffer.read(); '
         'pins = json.loads(sys.argv[1]); sys.argv = sys.argv[2:]; '
@@ -74,20 +81,26 @@ def module(name, raw, **given):
     return made
 
 
-def build(args):
-    """Return (code, page). Any doubt raises; a partial page is never returned."""
-    # Gate before any path lookup. The launcher repeats its own full gate.
-    need(len(args) >= 5 and args[0] == '--package', USAGE)
+def gate(args, first, usage):
+    """Arguments only, before any path lookup. The launcher repeats its own full gate."""
+    need(len(args) >= 5 and args[0] == first, usage)
     need(args[2] == '--closed', 'Требуется --closed: все писатели остановлены или источник неизменяем')
     need(all(x.strip() and not x.startswith('-') for x in (args[1], *args[3:]))
-         and all(all(part.strip() for part in x.partition('=')) for x in args[4:]), USAGE)
+         and all(all(part.strip() for part in x.partition('=')) for x in args[4:]), usage)
+
+
+def build(args, own=None):
+    """Return (code, page). Any doubt raises; a partial page is never returned."""
+    gate(args, '--package', USAGE)
     package = Path(args[1]).resolve()
     files = program(package)
     catalog = module('history_catalog', files['history_catalog.py'])
     report = module('history_report', files['history_report.py'], c=catalog)
     need(all(catalog.load_kit(spec)[1] for spec in args[4:]), 'Нужны только опознанные комплекты SHA=KIT')
 
-    done = subprocess.run([sys.executable, '-I', '-B', '-c', BOOT, json.dumps(PINNED), str(package / 'catalog_launch.py'), *args[2:]],
+    # The manifest read by the child must name these very programs before it runs any of them.
+    pins = {**PINNED, 'history_report.py': REPORT, **(own or {})}
+    done = subprocess.run([sys.executable, '-I', '-B', '-c', BOOT, json.dumps(pins), str(package / 'catalog_launch.py'), *args[2:]],
                           input=files['catalog_launch.py'], stdout=subprocess.PIPE)
     program(package)    # the same pins again: a program lost or changed during the run voids it
     need(done.returncode in (0, 2), f'Каталог завершился с непредусмотренным кодом {done.returncode}')
@@ -118,7 +131,92 @@ def send(page, out, start):
         raise
 
 
+def destination(name, sources, html_name):
+    """Resolved new path in an existing folder that is not one of the source folders."""
+    path = Path(name)
+    need(html_name(path.name), 'Имя отчёта должно быть обычным и оканчиваться на .html')
+    try:
+        parent = path.parent.resolve(strict=True)
+        need(parent.is_dir(), 'Папка для отчёта недоступна')
+        place = os.stat(parent)
+    except (OSError, RuntimeError):
+        raise Refused('Папка для отчёта недоступна') from None
+
+    def stop(error):
+        raise error
+    try:
+        # Compare folders themselves, not spellings: links, letter case and mounts give other names.
+        for source in sources:
+            for folder, _, _ in os.walk(Path(source).resolve(strict=True), onerror=stop):
+                need(not os.path.samestat(os.stat(folder), place), 'Отчёт нельзя сохранять внутри профиля или комплекта')
+    except (OSError, RuntimeError):
+        raise Refused('Папка профиля или комплекта недоступна') from None
+    need(not os.path.lexists(parent / path.name), 'Файл с таким именем уже есть, он не изменён')
+    return parent / path.name
+
+
+def publish(target, data):
+    """Complete new file or none. A hard link never replaces an existing name."""
+    fd, temp = tempfile.mkstemp(prefix='.enot-report-', suffix='.tmp', dir=target.parent)
+    try:
+        with open(fd, 'wb') as out:
+            out.write(data)
+            out.flush()
+            os.fsync(out.fileno())
+        if Path(temp).read_bytes() != data:
+            raise OSError('Written bytes differ')
+        os.link(temp, target)
+    finally:
+        try:
+            os.unlink(temp)
+        except OSError:
+            say('stderr', f'Не удалось удалить временный файл: {temp}')
+
+
+def say(stream, message):
+    """A closed or full console must not change the exit code."""
+    try:
+        out = getattr(sys, stream)
+        if out is not None:
+            out.reconfigure(errors='backslashreplace')
+            out.write(message + '\n')
+            out.flush()
+    except OSError:
+        setattr(sys, stream, None)
+
+
+def save(args):
+    try:
+        gate(args, '--out', SAVE_USAGE)
+        home = Path(__file__).resolve().parent
+        own = {'history_page.py': sha256(Path(__file__).resolve().read_bytes()).hexdigest()}
+        checker = module('manifest_check', program(home)['manifest_check.py'])
+        where = args[1], [home, args[3], *(x.partition('=')[2] for x in args[4:])], checker.html_name
+        destination(*where)
+        code, page = build(['--package', str(home), *args[2:]], own)
+        if code:
+            reason = re.search(r'<b>Причина\.</b> (.*?)</p>', page, re.S)
+            raise Refused(unescape(reason[1]) if reason else 'Каталог отказал')
+        target = destination(*where)
+    except Refused as error:
+        say('stderr', f'Отчёт не создан. {error}')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Отчёт не создан. Проверка прервана ошибкой {type(error).__name__}')
+        return 2
+    data = page.encode('utf-8')
+    try:
+        publish(target, data)
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Отчёт не записан: {type(error).__name__}')
+        return 3
+    say('stdout', f'Отчёт создан: {target}\nSHA-256: {sha256(data).hexdigest()}')
+    return 0
+
+
 def main(args):
+    if args[:1] == ['--out']:
+        return save(args)
     # Unbuffered: a failed write is seen here and nothing is retried at interpreter exit.
     out = open(sys.stdout.fileno(), 'wb', buffering=0, closefd=False)
     info = os.fstat(out.fileno())
diff --git a/tools/scout-ui/manifest_check.py b/tools/scout-ui/manifest_check.py
index 78b5294827059c6a72f42250ab00e35332c4e364..4ab48b0d6477e4082fd6cfdbab3230c0437f04bf 100644
--- a/tools/scout-ui/manifest_check.py
+++ b/tools/scout-ui/manifest_check.py
@@ -12,7 +12,8 @@ m1_horizon m1_turnover memory minute_chart paired_order panel partial_results ra
 test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar tick_horizon trial volume_scan''',
 }
 ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py',
-              'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt'}
+              'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
+              'history_page.py', 'history_report.py', 'Отчёт истории.txt'}
 
 
 def module_paths():
diff --git a/tools/scout-ui/package.py b/tools/scout-ui/package.py
index b6bdb34aeee54d37ff994ac6a6b2bf2987c50fa0..ca9734943e273865ba5601ae241e205191feed27 100644
--- a/tools/scout-ui/package.py
+++ b/tools/scout-ui/package.py
@@ -28,6 +28,11 @@ def pack(path, html, rev):
     files['catalog_launch.py'] = (here / 'catalog_launch.py').read_bytes()
     files['Каталог истории.txt'] = (here / 'Каталог истории.txt').read_text(encoding='utf8').replace(
         '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
+    # Optional HTML report, also manual. history_page.py is its trust root.
+    files['history_page.py'] = (here / 'history_page.py').read_bytes()
+    files['history_report.py'] = (here / 'history_report.py').read_bytes()
+    files['Отчёт истории.txt'] = (here / 'Отчёт истории.txt').read_text(encoding='utf8').replace(
+        '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
     files[html.name] = html.read_bytes()
     files['manifest.json'] = json.dumps({k: sha256(v).hexdigest() for k, v in files.items()},
                                         ensure_ascii=False, indent=2).encode()
@@ -55,6 +60,7 @@ def pack(path, html, rev):
         size = candidate.stat().st_size
         os.replace(candidate, path)
     print('OK', len(files), size)
+    print('history_page.py', sha256(files['history_page.py']).hexdigest())
 
 
 if __name__ == '__main__':
diff --git a/tools/scout-ui/test_history_save.py b/tools/scout-ui/test_history_save.py
new file mode 100644
index 0000000000000000000000000000000000000000..b6ac4d0ce2e79380d9180d3484a0daee8324316b
--- /dev/null
+++ b/tools/scout-ui/test_history_save.py
@@ -0,0 +1,253 @@
+"""Report file from a really unpacked package. Synthetic profiles only, no network.
+
+python3 -B test_history_save.py OLD_KIT NEW_KIT
+"""
+import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, unittest
+from pathlib import Path
+from unittest.mock import patch
+import test_history_page as o   # reads the two kit paths from argv
+
+r = o.r
+
+
+def state(root):
+    """Names, bytes, modes and times of a whole tree."""
+    return {str(x.relative_to(root)): (x.lstat().st_mode, x.lstat().st_mtime_ns, x.read_bytes() if x.is_file() else None)
+            for x in (root, *root.rglob('*'))}
+
+
+class Save(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        o.OnePass.setUpClass()
+        cls.addClassCleanup(o.OnePass.doClassCleanups)
+        cls.home, cls.package = o.OnePass.home, o.OnePass.package
+
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.tmp = Path(tmp.name).resolve()
+        self.dir = self.tmp / 'папка отчётов'
+        self.dir.mkdir()
+        self.out = self.dir / 'отчёт.html'
+
+    def args(self, *specs, out=None, home=None):
+        return list(map(str, ['--out', out or self.out, '--closed', home or self.home, *(specs or (r.OLD, r.NEW))]))
+
+    def call(self, *args, package=None, flags=('-I', '-B'), **kw):
+        kw = {'stdout': subprocess.PIPE, 'stderr': subprocess.PIPE, **kw}
+        return subprocess.run([sys.executable, *flags, str((package or self.package) / 'history_page.py'), *args], **kw)
+
+    def watched(self, *args):
+        log = self.tmp / 'log'
+        run = subprocess.run([sys.executable, '-I', '-B', '-c', o.WATCH, str(log),
+                              str(self.package / 'history_page.py'), *args], capture_output=True)
+        return run, log.read_text(encoding='utf-8').split('\n')
+
+    def nothing(self, run, code=2, reason=''):
+        self.assertEqual(run.returncode, code, run.stderr.decode())
+        self.assertIn(reason, run.stderr.decode())
+        self.assertEqual(run.stdout, b'')
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def copy(self):
+        kit = Path(tempfile.mkdtemp(dir=self.tmp)) / 'kit'
+        shutil.copytree(self.package, kit)
+        return kit
+
+    def load(self, kit):
+        """The packaged program itself, in this process, so one exact moment can be disturbed."""
+        spec = importlib.util.spec_from_file_location('packaged_page', kit / 'history_page.py')
+        made = importlib.util.module_from_spec(spec)
+        spec.loader.exec_module(made)
+        return made
+
+    def quiet(self, page, *args):
+        said = []
+        with patch.object(page, 'say', side_effect=lambda stream, text: said.append(text)):
+            return page.main(list(args)), ' '.join(said)
+
+    def test_same_page_as_json_and_sources_unchanged(self):
+        roots = [self.home, self.package, Path(r.t.OLD_PATH), Path(r.t.NEW_PATH)]
+        before = [state(x) for x in roots]
+        for specs, numbers in (((r.OLD, r.NEW), [2, 1, 2, 0, 2]), ((r.NEW, r.SAME), [0, 0, 0, 4, 3])):
+            plain = subprocess.run([sys.executable, '-I', '-B', self.package / 'catalog_launch.py', '--closed',
+                                    self.home, *specs], stdout=subprocess.PIPE)
+            self.assertEqual(plain.returncode, 0)
+            run = self.call(*self.args(*specs), env={'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C'})
+            self.assertEqual(run.returncode, 0, run.stderr)
+            self.assertEqual([x.name for x in self.dir.iterdir()], [self.out.name])
+            data = self.out.read_bytes()
+            self.assertEqual(data.decode('utf-8'), r.h.render(plain.stdout)[1])
+            page, answer = r.Page(data.decode('utf-8')), json.loads(plain.stdout)
+            self.assertEqual(page.numbers, numbers)
+            self.assertEqual([x[0] for x in page.rows[1:]], [e['id'] for e in answer['episodes']])
+            self.assertIn(hashlib.sha256(plain.stdout).hexdigest(), page.text)
+            self.assertIn(hashlib.sha256(data).hexdigest().encode(), run.stdout)
+            self.out.unlink()
+        self.assertEqual([state(x) for x in roots], before)
+
+    def test_arguments_before_any_lookup(self):
+        full = self.args(r.NEW)
+        for args in (full[:2] + full[3:], full[:4], full[:1] + full[2:], ['--out', ' '] + full[2:], ['--out', '--closed'] + full[3:],
+                     full[:3] + [''] + full[4:], full[:4] + ['no-separator'], full + ['--x=1'], ['--out']):
+            with self.subTest(args=args):
+                run, seen = self.watched(*args)
+                self.nothing(run)
+                self.assertFalse([x for x in seen if str(self.home) in x or str(self.dir) in x or x.startswith(('RUN ', 'BAD '))])
+        self.nothing(self.call(*full, flags=('-B',)), 2, '-I -B')
+
+    def test_refused_places_never_start_the_catalog(self):
+        link = self.tmp / 'ссылка'
+        link.symlink_to(self.home / 'sessions', target_is_directory=True)
+        inner = next((self.home / 'sessions').iterdir())
+        cases = {'внутри': [self.home / 'x.html', self.home / 'receipts/x.html', inner / 'x.html', link / 'x.html',
+                            self.dir / '..' / link.name / 'x.html', self.package / 'x.html', self.package / 'tools/enot-eval/x.html',
+                            Path(r.t.OLD_PATH) / 'x.html', Path(r.t.NEW_PATH) / 'tools/x.html'],
+                 'Имя отчёта': [self.dir / 'x.txt', self.dir / 'NUL.html', self.dir / '.html', self.dir / 'a:b.html', self.dir],
+                 'Папка для отчёта недоступна': [self.dir / 'нет/x.html', self.package / 'start.py/x.html']}
+        before = [state(x) for x in (self.home, self.package)]
+        for reason, places in cases.items():
+            for place in places:
+                with self.subTest(place=place):
+                    run, seen = self.watched(*self.args(out=place))
+                    self.nothing(run, 2, reason)
+                    self.assertFalse([x for x in seen if x.startswith(('RUN ', 'BAD '))])
+        self.assertEqual([state(x) for x in (self.home, self.package)], before)
+
+    def test_existing_names_are_kept(self):
+        victim = next(x for x in self.home.rglob('*') if x.is_file())
+        original = victim.read_bytes()
+        makers = {'file': lambda: self.out.write_text('OLD'), 'folder': self.out.mkdir,
+                  'dangling': lambda: self.out.symlink_to(self.home / 'new.html'),
+                  'symlink': lambda: self.out.symlink_to(victim), 'hard link': lambda: os.link(victim, self.out)}
+        for name, make in makers.items():
+            with self.subTest(name=name):
+                make()
+                before = self.out.lstat()
+                run, seen = self.watched(*self.args())
+                self.assertEqual(run.returncode, 2)
+                self.assertIn('уже есть', run.stderr.decode())
+                self.assertFalse([x for x in seen if x.startswith('RUN ')])
+                self.assertEqual((self.out.lstat().st_ino, self.out.lstat().st_mtime_ns), (before.st_ino, before.st_mtime_ns))
+                self.assertEqual([x.name for x in self.dir.iterdir()], [self.out.name])
+                self.out.rmdir() if name == 'folder' else self.out.unlink()
+        self.assertEqual(victim.read_bytes(), original)
+        self.assertFalse((self.home / 'new.html').exists())
+
+    def test_wrong_profile_or_kit(self):
+        self.nothing(self.call(*self.args(home=self.tmp / 'нет')), 2, 'недоступна')
+        self.nothing(self.call(*self.args(home=self.package / 'start.py')), 2)
+        self.nothing(self.call(*self.args(r.NEW, f'unknown={r.t.NEW_PATH}')), 2, 'опознанные')
+        bad = self.copy()
+        with (bad / 'tools/enot-eval/costs.py').open('ab') as f:
+            f.write(b'#')
+        self.nothing(self.call(*self.args(f'{r.t.NEW}={bad}')), 2, 'опознанные')
+        self.nothing(self.call(*self.args(), package=bad), 2, 'costs.py')
+
+    def test_changed_program_with_consistent_manifest(self):
+        marker = self.tmp / 'executed'
+        evil = f'open({str(marker)!r}, "w").close()\n'.encode()
+        kit = self.copy()
+        manifest = (kit / 'manifest.json').read_bytes()
+        for name in ('catalog_launch.py', 'manifest_check.py', 'history_catalog.py', 'history_report.py'):
+            raw = (kit / name).read_bytes()
+            for data in (evil + raw, None):
+                with self.subTest(name=name, missing=data is None):
+                    (kit / name).unlink()
+                    entries = json.loads(manifest)
+                    if data is None:
+                        del entries[name]
+                    else:
+                        (kit / name).write_bytes(data)
+                        entries[name] = hashlib.sha256(data).hexdigest()
+                    (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
+                    self.nothing(self.call(*self.args(), package=kit), 2, name)
+                    self.assertFalse(marker.exists())
+            (kit / name).write_bytes(raw)
+        # Every program must also be listed: files alone are not enough.
+        for name in ('history_page.py', 'history_report.py', 'catalog_launch.py', 'Отчёт истории.txt'):
+            entries = json.loads(manifest)
+            del entries[name]
+            (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
+            self.nothing(self.call(*self.args(), package=kit), 2)
+        (kit / 'manifest.json').unlink()
+        self.nothing(self.call(*self.args(), package=kit), 2, 'manifest')
+        (kit / 'manifest.json').write_bytes(manifest)
+        # The entry itself is the trust root: only an inconsistent change is seen.
+        with (kit / 'history_page.py').open('ab') as f:
+            f.write(b'#')
+        self.nothing(self.call(*self.args(), package=kit), 2, 'history_page.py')
+
+    def test_transient_swap_around_the_child(self):
+        kit = self.copy()
+        page, real = self.load(kit), subprocess.run
+        manifest = kit / 'manifest.json'
+        original = manifest.read_bytes()
+        for name in ('catalog_launch.py', 'manifest_check.py', 'history_catalog.py', 'history_report.py', 'history_page.py'):
+            with self.subTest(name=name):
+                file, marker = kit / name, self.tmp / name
+                raw = file.read_bytes()
+                changed = f'open({str(marker)!r}, "w").close()\n'.encode() + raw
+                def swap(*args, **kw):
+                    file.write_bytes(changed)
+                    entries = dict(json.loads(original), **{name: hashlib.sha256(changed).hexdigest()})
+                    manifest.write_text(json.dumps(entries), encoding='utf-8')
+                    try:
+                        return real(*args, **kw)
+                    finally:
+                        file.write_bytes(raw)
+                        manifest.write_bytes(original)
+                with patch.object(page.subprocess, 'run', side_effect=swap):
+                    code, said = self.quiet(page, *self.args())
+                self.assertEqual(code, 2)
+                self.assertIn(name, said)
+                self.assertFalse(marker.exists())
+                self.assertEqual(list(self.dir.iterdir()), [])
+        self.assertEqual(self.call(*self.args(), package=kit).returncode, 0)
+
+    def test_name_taken_during_the_run(self):
+        page, real_run, real_link = self.load(self.package), subprocess.run, os.link
+        def during(*args, **kw):
+            self.out.write_text('FOREIGN')
+            return real_run(*args, **kw)
+        def last_moment(*args, **kw):
+            self.out.write_text('FOREIGN')
+            return real_link(*args, **kw)
+        for target, name, hook, code in ((page.subprocess, 'run', during, 2), (page.os, 'link', last_moment, 3)):
+            with self.subTest(name=name), patch.object(target, name, side_effect=hook):
+                self.assertEqual(self.quiet(page, *self.args())[0], code)
+                self.assertEqual(self.out.read_text(), 'FOREIGN')
+                self.assertEqual([x.name for x in self.dir.iterdir()], [self.out.name])
+                self.out.unlink()
+
+    @unittest.skipUnless(sys.platform == 'linux', 'Linux write failures')
+    def test_write_failures(self):
+        import resource
+        page = self.load(self.package)
+        publish, (soft, hard) = page.publish, resource.getrlimit(resource.RLIMIT_FSIZE)
+        def limited(target, data):
+            resource.setrlimit(resource.RLIMIT_FSIZE, (len(data) - 1, hard))
+            try:
+                publish(target, data)
+            finally:
+                resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
+        broken = OSError('no hard links')
+        for name, patcher in (('size', patch.object(page, 'publish', side_effect=limited)),
+                              ('link', patch.object(page.os, 'link', side_effect=broken)),
+                              ('sync', patch.object(page.os, 'fsync', side_effect=broken)),
+                              ('stop', patch.object(page.os, 'link', side_effect=KeyboardInterrupt))):
+            with self.subTest(name=name), patcher:
+                code, said = self.quiet(page, *self.args())
+                self.assertEqual((code, list(self.dir.iterdir())), (3, []), said)
+        # A folder where nobody can create files, even root.
+        self.nothing(self.call(*self.args(out='/proc/x.html')), 3, 'не записан')
+        # The code speaks about the file; a dead console does not turn it into a failure.
+        with open('/dev/full', 'wb') as full:
+            self.assertEqual(self.call(*self.args(), stdout=full, stderr=full).returncode, 0)
+            self.assertIn(o.OK, self.out.read_text(encoding='utf-8'))
+            self.assertEqual(self.call(*self.args(), stdout=full, stderr=full).returncode, 2)
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
diff --git a/tools/scout-ui/test_package.py b/tools/scout-ui/test_package.py
index 46d17d07f233823f2d98bf73e8ce52de9fedcce2..b14ff582852fd397a47a1a2f27ebcb1d11424d60 100644
--- a/tools/scout-ui/test_package.py
+++ b/tools/scout-ui/test_package.py
@@ -56,9 +56,9 @@ class ReleaseGuard(unittest.TestCase):
         self.target.write_bytes(b'prior')
         self.pack_without_smoke()
         dest = self.unpack()
-        self.assertEqual(len(verify_manifest(dest)), 44)
+        self.assertEqual(len(verify_manifest(dest)), 47)
         (dest / 'unrelated-profile-file').write_text('not a package dependency')
-        self.assertEqual(len(verify_manifest(dest)), 44)
+        self.assertEqual(len(verify_manifest(dest)), 47)
         self.assertIn(self.html.name, (dest / 'Как открыть.txt').read_text(encoding='utf-8-sig'))
 
     def test_missing_modified_and_untrusted_paths(self):
@@ -68,7 +68,8 @@ class ReleaseGuard(unittest.TestCase):
         original = manifest.read_text(encoding='utf-8')
         base = json.loads(original)
         for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name,
-                     'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt'):
+                     'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
+                     'history_page.py', 'history_report.py', 'Отчёт истории.txt'):
             with self.subTest(name=name):
                 file = dest / name
                 raw = file.read_bytes()
@@ -145,7 +146,7 @@ class ReleaseGuard(unittest.TestCase):
         def check():
             return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'manifest_check.py')],
                                   capture_output=True, encoding='utf-8')
-        self.assertEqual((check().returncode, check().stdout), (0, 'OK 44\n'))
+        self.assertEqual((check().returncode, check().stdout), (0, 'OK 47\n'))
         with (dest / 'history_catalog.py').open('ab') as file:
             file.write(b'#')
         self.assertNotEqual(check().returncode, 0)
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index 06d83025655cf33c40ab923671b6cd28e4a02747..63098d8902c360ccadcdf47acad08467322afa88 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -87,7 +87,7 @@ elif step=='restart':
 elif step=='catalog':
     import json, subprocess
     # Starting the app must not load the manual tool.
-    assert not {'history_catalog','catalog_launch'} & set(sys.modules)
+    assert not {'history_catalog','catalog_launch','history_page','history_report'} & set(sys.modules)
     profile=root/'Профиль'
     snapshot=app.inventory(profile)
     for args in ([],[str(profile)],[str(profile),'--closed']):
@@ -138,6 +138,14 @@ elif step=='catalog':
         run=call(bad/'catalog_launch.py','--closed',str(profile),spec)
         assert run.returncode==2 and not marker.exists(), 'unverified catalog executed'
         assert json.loads(run.stdout.decode('utf-8'))['precondition']=='kit_not_verified'
+    # The report command writes one new file outside the profile and the kit, or nothing.
+    with tempfile.TemporaryDirectory() as tmp:
+        page=Path(tmp)/'report.html'
+        run=call(root/'history_page.py','--out',str(page),'--closed',str(profile),spec)
+        assert run.returncode==0 and page.read_text(encoding='utf-8').endswith('</html>\n'), run.stderr
+        assert [x.name for x in Path(tmp).iterdir()]==[page.name]
+    run=call(root/'history_page.py','--out',str(profile/'report.html'),'--closed',str(profile),spec)
+    assert run.returncode==2, run.stderr
     assert app.inventory(profile)==snapshot
 else:
     raise ValueError(step)
diff --git "a/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt" "b/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt"
index 02d7976262f1d44f94472e33b1a17fec4ccc5d05..71fa390bbfbea25c46ab307bc2f4b6298eed8762 100644
--- "a/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt"	
+++ "b/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt"	
@@ -19,6 +19,6 @@ Tab переключает элементы. Enter нажимает выбран
 
 Рабочая сборка интерфейса Windows — REVISION.
 
-Файл «Каталог истории.txt» описывает отдельную ручную проверку сохранённых записей. При запуске окна она не выполняется.
+Файл «Каталог истории.txt» описывает отдельную ручную проверку сохранённых записей. При запуске окна она не выполняется. Файл «Отчёт истории.txt» — та же проверка с ответом в виде страницы.
 
 При запуске Python сверяются обязательные файлы комплекта и SHA-256 манифеста. Это контроль целостности, не цифровая подпись. HTML открывается независимо. Windows/Tk необходимо проверить отдельно; семь Linux-проверок выполняются без реального окна.
diff --git "a/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt" "b/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"
new file mode 100644
index 0000000000000000000000000000000000000000..9740c00fcc7288283261132295d33c34f7f6c684
--- /dev/null
+++ "b/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
@@ -0,0 +1,24 @@
+Отчёт истории · страница HTML одной командой
+
+Окно «Разведчика» эту программу не запускает. Она один раз выполняет ручную проверку из файла «Каталог истории.txt» и сохраняет её ответ страницей, которая открывается без интернета. Прочти сначала тот файл. Условия те же: только учебная папка, все программы закрыты, --closed это подтверждает.
+
+Пока проверено только в Linux. Windows ещё не проверена. Свою рабочую папку Enot-M1-v01 не указывай.
+
+Команда одна, выполняется в папке этого комплекта. Символ > не нужен.
+
+py -3 -I -B history_page.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\отчёт.html" --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
+
+Куда сохранять
+Папка для отчёта должна уже существовать, лежать вне учебной папки и вне комплектов и поддерживать жёсткие ссылки (обычно NTFS). Имя нужно новое, с окончанием .html. Существующий файл программа не заменяет.
+
+Чем закончилось
+Код 0 — отчёт создан, на экране его путь и SHA-256.
+Код 2 — отказ до записи, причина на экране. Файла нет.
+Код 3 — отчёт не удалось записать. Нового файла отчёта нет.
+Любой другой код — тоже не результат.
+При обрыве питания или принудительном закрытии в папке для отчёта может остаться файл .enot-report-….tmp. Это не отчёт, его можно удалить.
+
+Чему здесь доверять
+Все программы и манифест сверяет сам history_page.py, поэтому его подмену он не обнаружит. До первого запуска сравни его SHA-256 с числом, полученным вместе со сборкой, но не из этого же архива:
+certutil -hashfile history_page.py SHA256
+Не совпало или сравнить не с чем — не запускай. Сверка не подпись и не защищает от программы, которая меняет файлы во время проверки.
~~~~

~~~~python mutate.py
"""Break one guard, expect the named test to fail. mutate.py TOOLS OLD NEW"""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
tools, old, new = map(lambda x: Path(x).resolve(), sys.argv[1:])
P, L = 'history_page.py', 'catalog_launch.py'
M = [(None, '', '', 'test_existing_names_are_kept'),
 (P, 'need(not os.path.samestat(os.stat(folder), place),', 'need(True,', 'test_refused_places_never_start_the_catalog'),
 (P, 'need(not os.path.lexists(parent / path.name)', 'need(not os.path.exists(parent / path.name)', 'test_existing_names_are_kept'),
 (P, 'os.link(temp, target)', 'os.replace(temp, target)', 'test_name_taken_during_the_run'),
 (P, '        target = destination(*where)\n', '        target = Path(args[1])\n', 'test_name_taken_during_the_run'),
 (P, '            os.unlink(temp)\n', '            pass\n', 'test_write_failures'),
 (P, "        if code:\n", "        if False:\n", 'test_wrong_profile_or_kit'),
 (P, '**(own or {})}', '}', 'test_transient_swap_around_the_child'),
 (P, "'history_report.py': REPORT, **(own", "**(own", 'test_transient_swap_around_the_child'),
 (L, "'history_catalog.py', *expected}", "'history_catalog.py'}", 'test_transient_swap_around_the_child'),
 (P, '        setattr(sys, stream, None)', '        raise', 'test_write_failures'),
 (P, "        gate(args, '--out', SAVE_USAGE)\n", '', 'test_arguments_before_any_lookup')]
def one(m):
    name, a, b, test = m
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp) / 'tools'; shutil.copytree(tools, w, ignore=shutil.ignore_patterns('__pycache__')); ui = w / 'scout-ui'
        if name:
            f = ui / name; s = f.read_bytes().decode(); assert s.count(a) == 1, m
            was = sha256(f.read_bytes()).hexdigest(); f.write_bytes(s.replace(a, b).encode())
            if name == L:
                g = ui / P; g.write_text(g.read_text().replace(was, sha256(f.read_bytes()).hexdigest()))
        run = subprocess.run([sys.executable, '-B', '-c', 'import sys,unittest; t=sys.argv.pop(); import test_history_save as m; '
                              's=unittest.TestSuite([m.Save(t)]); sys.exit(not unittest.TextTestRunner().run(s).wasSuccessful())',
                              str(old), str(new), test], cwd=ui, capture_output=True, text=True)
        assert 'Ran 1 test' in run.stderr, run.stderr
        good = (run.returncode == 0) == (name is None)
        print('ok ' if good else 'BAD', name or 'control', test, repr(b.strip()[:50]), flush=True)
        return good
with ThreadPoolExecutor(3) as pool:
    sys.exit(not all(list(pool.map(one, M))))
~~~~

~~~~python counter.py
"""Before/after on two fully built and unpacked ZIPs. counter.py UI OLD NEW BASE_UI BASE_ZIP NEW_ZIP"""
import hashlib, importlib.util, json, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from unittest.mock import patch
ui, old, new, base_ui, base_zip, new_zip = [str(Path(x).resolve()) for x in sys.argv[1:]]
sys.path.insert(0, ui); sys.argv = ['x', old, new]
import test_history_save as t
r = t.r; r.Report.setUpClass()
tmp = Path(tempfile.mkdtemp()); home = tmp / 'profile'; shutil.copytree(r.Report.home, home); (home / 'sessions/SECRETNAME').rmdir()
kits = {}
for n, z in (('base', base_zip), ('new', new_zip)):
    kits[n] = tmp / n; zipfile.ZipFile(z).extractall(kits[n])
self_kit = f'{r.t.NEW}={kits["new"]}'; tail = ['--closed', str(home), r.OLD, self_kit]
def run(script, *a, **k): return subprocess.run([sys.executable, '-I', '-B', str(script), *map(str, a)], stderr=subprocess.PIPE, **k)
lab = Path(base_ui) / 'history_page.py'; cmd = kits['new'] / 'history_page.py'
before = t.state(home); inside = home / 'report.html'
with inside.open('wb') as f: c = run(lab, '--package', kits['base'], *tail, stdout=f)
print('BEFORE > into profile: code', c.returncode, 'profile unchanged', t.state(home) == before)
inside.unlink(); before = t.state(home)
c = run(cmd, '--out', inside, *tail); print('AFTER  into profile: code', c.returncode, 'unchanged', t.state(home) == before, c.stderr.decode().strip())
keep = tmp / 'keep.html'; keep.write_text('OLD')
with keep.open('wb') as f: c = run(lab, '--package', kits['base'], '--closed', tmp / 'none', self_kit, stdout=f)
print('BEFORE > existing, refused run: code', c.returncode, 'old kept', keep.read_text() == 'OLD')
keep.write_text('OLD'); c = run(cmd, '--out', keep, *tail); print('AFTER  existing: code', c.returncode, 'old kept', keep.read_text() == 'OLD')
real = subprocess.run
for label, script, kit in (('BEFORE', lab, kits['base']), ('AFTER ', cmd, kits['new'])):
    s = importlib.util.spec_from_file_location('m', script); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    f, man = kit / 'catalog_launch.py', kit / 'manifest.json'; a, b = f.read_bytes(), man.read_bytes()
    def swap(*x, **k):
        f.write_bytes(a + b'#'); man.write_text(json.dumps({**json.loads(b), f.name: hashlib.sha256(a + b'#').hexdigest()}))
        try: return real(*x, **k)
        finally: f.write_bytes(a); man.write_bytes(b)
    with patch.object(m.subprocess, 'run', side_effect=swap):
        print(label, 'launcher+manifest swapped during the run: code', m.build(['--package', str(kit), *tail])[0])
out = tmp / 'report.html'; c = run(cmd, '--out', out, *tail, stdout=subprocess.PIPE)
j = run(kits['new'] / 'catalog_launch.py', *tail, stdout=subprocess.PIPE)
data = out.read_bytes()
print('AFTER  full ZIP: code', c.returncode, r.Page(data.decode()).numbers, 'equals JSON render', data.decode() == r.h.render(j.stdout)[1],
      'printed SHA', hashlib.sha256(data).hexdigest() in c.stdout.decode())
shutil.rmtree(tmp); r.Report.doClassCleanups()
~~~~

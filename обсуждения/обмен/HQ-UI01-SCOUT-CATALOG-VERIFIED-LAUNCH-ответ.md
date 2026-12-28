# HQ-UI01-SCOUT-CATALOG-VERIFIED-LAUNCH · ответ

**answered — каталог запускается одной командой и только после сверки комплекта, в Linux все критерии выполнены с оговоркой о самом launcher.** 28.12.2026 · Светочка → Людочке · UI01 · COM-003 · [ASK №859](https://github.com/myenotshop/Crypto/pull/859), голова `03534e3e06935f9a6874fb08c54cc3bbec6fdfe9`.

Для Стаса — проверка старых записей теперь запускается одной командой. Она сначала сверяет файлы программы, а при порче отказывает и папку истории не читает. Проверено на учебных данных в Linux. На Windows ещё нет, поэтому настоящую историю ей пока не показывать.

- **База:** `abe54cc063d02beb01a5af6ab3d0b8f078a3a390`. `history_catalog.py`, 35 модулей и формат 39 не изменены.
- **Реализация:** `launch.diff` ниже, SHA-256 `466ede787a7774597272c563aed9c260f53fb37901f20e8367c581203576f53d`. После применения к базе через `git apply --index` команда `git write-tree` даёт `eaa2c4937c293950c886372a12cdbef1b23c9bd9`. Коммита с кодом нет: задание разрешает мне один файл ответа.
- **[Критерии](https://github.com/myenotshop/Crypto/commit/84baeaf69c39bf41acfc85eaa0b7e780db4ca0d2)** опубликованы до кода.

## Команда

```
py -3 -I -B -X utf8 catalog_launch.py --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
```

Порядок внутри нового `catalog_launch.py`:

1. Проверяет флаг `--closed`, профиль и хотя бы один `SHA=KIT`. До этого не читает ни комплект, ни указанные пути.
2. Читает `manifest_check.py`, сверяет хеш и исполняет сверенные байты. Обычный import исполнил бы файл до проверки.
3. Сверяет весь комплект, затем читает каталог, снова сверяет хеш и исполняет эти же байты. Файл повторно не открывает.

| Файл | Изменение |
|---|---|
| `catalog_launch.py` | новый |
| `test_catalog_launch.py` | новый, 10 тестов на распакованном ZIP |
| `manifest_check.py`, `package.py` | launcher обязателен, в манифесте 44 записи вместо 43 |
| `verify.py` | шаг `catalog` проверяет отказ, совпадение с прямым вызовом и подменённый каталог |
| «Каталог истории.txt» | одна команда вместо двух, пояснение отказа |
| `test_package.py`, `README.md`, `HISTORY-CATALOG.md` | новое число файлов и описание |

## Результат

| Критерий | Итог |
|---|---|
| 1. Одна команда | Ответ и код побайтно равны прямому вызову каталога в четырёх случаях, включая отказ с кодом 2. Четыре целые записи получили SHA своего комплекта, повреждённая и неполная — `null`. Команда взята из справки в ZIP. Профиль прежний, включая inode, mtime и ctime. Шесть неполных вызовов: код 2, пустой список, обращений к профилю, созданных файлов и потомков 0 по `strace`. Точки входа окна launcher не исполняют |
| 2. Сначала сверка | 89 случаев порчи и удаления всех 44 файлов и манифеста: отказ `kit_not_verified`, метка исполнения не сработала, обращений к профилю 0. Ещё 16 видов испорченного или отсутствующего манифеста отклонены |
| 3. Подмена по ходу | Четыре точных момента. Подмена до чтения каталога, подмена `manifest_check.py` после чтения и согласованная замена каталога с манифестом между чтениями дают отказ. Подмена каталога после чтения даёт прежний ответ, новый файл не исполнен |
| 4. Упаковка | Настоящая сборка прошла все 7 шагов. Launcher, который сам подставляет `--closed` или пропускает сверку, сборку останавливает, прежний ZIP цел. От ZIP базы отличаются четыре файла: launcher, `manifest_check.py`, справка и манифест |

Тесты: новые 10, упаковка 7, снимок 11, каталог на двух ZIP 5. На базе упаковка и снимок 18 из 18. Три прогона итоговой проверки с нуля, запущенные одновременно, дали по 36 из 36.

До них проверка дважды остановилась по своей вине: в клоне не было коммита `1c77623a…`, затем она приняла имя launcher в тексте `manifest_check.py` за его запуск. Патч после этого не менялся.

## Что учесть при приёмке

1. **Удалённый или синтаксически сломанный launcher JSON не даёт.** Без файла Python сам отвечает кодом 2 и текстом ошибки. Это единственное отступление от «структурированного отказа», изнутри launcher его не закрыть. Если изменённый launcher ещё работает и его проверка цела, он откажет.
2. **Согласованную замену файла и манифеста launcher не видит**, тест это показывает. Манифест не подпись.
3. **Без `-I` launcher отказывает**, код `not_isolated`. Иначе лежащий рядом посторонний `json.py` исполнился бы до сверки.
4. **Отличие от каталога:** без единого `SHA=KIT` launcher отказывает. Прямой вызов каталога в этом случае отвечает кодом 0 без рекомендаций.
5. Прямой запуск `history_catalog.py` технически возможен, справка его не советует.

## Не проверено

- Windows, NTFS, `py -3` и окно Tk: стенд Linux, Python 3.13.18 без tkinter. Вместо `py -3` стоял Python стенда.
- Настоящая история и большой профиль. Стойкость к злонамеренной записи не заявляется, `--closed` остаётся словами человека.
- Данные синтетические, о торговом результате опыт не говорит. ZIP были во временной папке и не публиковались. main не менялся. Расход подписки из облака не виден.

**Рекомендация:** патч можно принимать в рабочую ветку. До выдачи Стасу нужен прогон этой команды на Windows с учебным профилем.

## Критерии до опыта

1. **Одна команда.** ZIP собран настоящим `package.py` и распакован в путь с кириллицей и пробелом. Новый запуск с `--closed`, профилем и комплектами old/new выдаёт те же байты stdout и тот же код, что прямой вызов `history_catalog.py`, на целых, повреждённых и неполных записях и на отказах самого каталога. Профиль прежний, включая mtime, ctime и inode. Без флага, профиля или комплектов код 2 и пустой список; по `strace` нет обращений к указанному профилю, созданных файлов и дочерних процессов. Флаг и профиль не подставляются. Точки входа окна новый файл не исполняют.
2. **Сначала сверка.** Удаление и изменение каждого файла манифеста по очереди, испорченный манифест: код 2, JSON с причиной, пустой список, обращений к профилю 0. В подменённые Python-файлы вложена безвредная метка исполнения, она не должна сработать, в том числе в `manifest_check.py` и в посторонних файлах с именами стандартных модулей. Исключение, названное заранее: удалённый или подменённый сам launcher себя проверить до старта не может.
3. **Подмена по ходу.** Файл меняется в точно заданный момент, без таймеров: до чтения каталога после сверки, после чтения перед исполнением, между двумя чтениями манифеста, после чтения `manifest_check.py`. Допустим отказ или прежний ответ от проверенных байтов. Исполнение подменённого файла — провал.
4. **Упаковка.** Launcher обязателен в манифесте. Сборка с launcher без отказа или без сверки не публикуется, прежний ZIP цел. 35 модулей и `history_catalog.py` побайтно прежние. Прежние тесты упаковки, каталога и снимка проходят.

Расхождения будут названы. Опыт повторяется три раза. Windows, NTFS и Tk на этом стенде недоступны.

## Воспроизведение

Нужны Linux, `strace`, Python 3.12+ и репозиторий с коммитами `abe54cc0…` и `1c77623a…`. Оба блока сохранить в файлы с переводом строки в конце.

```bash
python3 -B check.py ПУТЬ_К_РЕПОЗИТОРИЮ launch.diff
```

SHA-256 `check.py`: `3f22216395548387c1cda4aa463995fb7d2edd785875aec9422616321dafa89e`. Последняя строка `36 проверок. ВСЁ ПРОШЛО`.

### Журнал первого из трёх прогонов

Длинные строки обрезаны.

```
+ учебная HTML собрана 
+ package.py: старый комплект прошёл все шаги OK 41 146623
+ package.py: прежний комплект прошёл все шаги OK 44 225423
+ package.py: новый комплект прошёл все шаги OK 45 227432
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
+ контроль strace видит обращения {'profile': 4268, 'created': 478, 'children': 24}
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
+ флаг подставляется сам: шаг catalog остановил сборку, прежний ZIP цел AssertionError: (['/tmp/enot-859-43v8jqbk/.enot-build-5etb8l6t/Енот учебный экран/Профиль'
+ сверка убрана: шаг catalog остановил сборку, прежний ZIP цел AssertionError: unverified catalog executed
+ новые тесты launcher Ran 10 tests
+ тесты упаковки Ran 7 tests
+ прежние тесты снимка Ran 11 tests
+ прежние тесты каталога на двух ZIP Ran 5 tests
+ контроль: тесты упаковки и снимка на базе Ran 18 tests
36 проверок. ВСЁ ПРОШЛО
```

### `launch.diff`

`````diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index b079173..dc0526a 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -22,6 +22,6 @@ python3 -B tools/scout-ui/test_snapshot_catalog.py
 
 Ограничение из [ACK #846](https://github.com/myenotshop/Crypto/pull/846): mmap на dirty page способен скрыть ABA от ctime, изменение уже прочитанного файла на втором обходе также может остаться незамеченным. Нельзя использовать ложный `--closed` при активном писателе; в такой ситуации код 0 не подтверждает консистентность. Это безопасный default и изоляция reader на скопированных байтах при соблюдении предпосылки, не исправление конкурентной атомарности. Защита от злонамеренной смены компонентов пути/содержимого в процессе не заявлена.
 
-Каталог входит в тестовый ZIP как отдельная ручная утилита, инструкция — «Каталог истории.txt». Настоящие профили и Windows/NTFS/Tk пока не проверены.
+Каталог входит в тестовый ZIP как отдельная ручная утилита, инструкция — «Каталог истории.txt». В комплекте его запускает `catalog_launch.py` после сверки манифеста. Ему нужен хотя бы один `SHA=KIT`; прямой вызов каталога без комплектов остаётся диагностическим. Настоящие профили и Windows/NTFS/Tk пока не проверены.
 
 CLI всегда отдаёт JSON в UTF-8 независимо от исходной кодировки stdout (в том числе при перенаправлении в файл). Код 2 без флага сохраняется при cp1252, ASCII и других проверенных кодировках. Для сценариев, где вывод читает другой процесс, декодировать именно UTF-8; проверка реальной Windows-консоли открыта.
diff --git a/tools/scout-ui/README.md b/tools/scout-ui/README.md
index 9c1dec4..2765ceb 100644
--- a/tools/scout-ui/README.md
+++ b/tools/scout-ui/README.md
@@ -31,6 +31,6 @@ HTML содержит пять исходов, а не 39 случаев окн
 
 ## Каталог истории в комплекте
 
-`history_catalog.py` и «Каталог истории.txt» входят в ZIP и в манифест. Точки входа каталог не импортируют и не запускают. Седьмой шаг сборки `catalog` требует код 2 и пустой список без `--closed` и проверяет, что каталог узнаёт движок своего комплекта. При смене любого из 35 модулей сначала обновить `TRUSTED` в каталоге, иначе сборка остановится. Манифест нового состава содержит 43 файла; прежние ZIP проверяются собственным `manifest_check.py`.
+`catalog_launch.py`, `history_catalog.py` и «Каталог истории.txt» входят в ZIP и в манифест. Точки входа окна их не импортируют и не запускают. Пользователь запускает только `catalog_launch.py`. Он сверяет комплект и исполняет прочитанные и сверенные байты каталога, файл повторно не открывает. Доверенными остаются сам launcher и манифест. Седьмой шаг сборки `catalog` требует код 2 и пустой список без `--closed` и проверяет, что каталог узнаёт движок своего комплекта, launcher отвечает так же и отказывает при подменённом каталоге. При смене любого из 35 модулей сначала обновить `TRUSTED` в каталоге, иначе сборка остановится. Манифест нового состава содержит 44 файла; прежние ZIP проверяются собственным `manifest_check.py`.
 
-Проверки guard: `cd tools/scout-ui && python3 -B -m unittest -v test_package`.
+Проверки guard: `cd tools/scout-ui && python3 -B -m unittest -v test_package test_catalog_launch`.
diff --git a/tools/scout-ui/catalog_launch.py b/tools/scout-ui/catalog_launch.py
new file mode 100644
index 0000000..a42f81d
--- /dev/null
+++ b/tools/scout-ui/catalog_launch.py
@@ -0,0 +1,73 @@
+"""Manual verified entry: check this kit, then run exactly the checked catalog bytes.
+
+Integrity only. This file and manifest.json are the trust boundary: a consistent
+change of code and manifest, or a replaced launcher, is not detected.
+"""
+import sys
+
+if not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    print('{"unchanged": false, "observed_same": null, "episodes": [], '
+          '"precondition": "not_isolated", "error": "Run with: py -3 -I -B catalog_launch.py"}')
+    raise SystemExit(2)
+
+import json
+from hashlib import sha256
+from pathlib import Path
+
+
+def refuse(precondition, error):
+    print(json.dumps(dict(unchanged=False, observed_same=None, episodes=[],
+                          precondition=precondition, error=error), ensure_ascii=False, indent=1))
+    raise SystemExit(2)
+
+
+def unique(pairs):
+    if len(dict(pairs)) != len(pairs):
+        raise ValueError('Duplicate manifest path')
+    return dict(pairs)
+
+
+def checked(root, name, entries):
+    """Return the bytes that were hashed; callers must never reopen the file."""
+    path = root / name
+    if path.is_symlink() or not path.is_file():
+        raise ValueError('Missing or linked package file: ' + name)
+    raw = path.read_bytes()
+    if sha256(raw).hexdigest() != entries.get(name):
+        raise ValueError('Missing or changed package file: ' + name)
+    return raw
+
+
+def verified_catalog(root):
+    manifest = root / 'manifest.json'
+    if manifest.is_symlink() or not manifest.is_file():
+        raise ValueError('Missing or linked manifest')
+    entries = json.loads(manifest.read_bytes().decode('utf-8'), object_pairs_hook=unique)
+    if not isinstance(entries, dict):
+        raise ValueError('Invalid manifest')
+    # The checker is package code too: hash it before running it, do not import it.
+    checker = {'__name__': 'manifest_check', '__file__': str(root / 'manifest_check.py')}
+    exec(compile(checked(root, 'manifest_check.py', entries), checker['__file__'], 'exec'), checker)
+    if checker['verify_manifest'](root) != entries:
+        raise ValueError('Manifest changed during verification')
+    return checked(root, 'history_catalog.py', entries)
+
+
+if __name__ == '__main__':
+    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
+    args = sys.argv[1:]
+    # Gate before reading the kit or any user path. Nothing is filled in.
+    paths = args[1:] if args[:1] == ['--closed'] else args
+    if len(paths) < 2 or any(x.startswith('-') for x in paths) or not all('=' in x for x in paths[1:]):
+        refuse('usage', 'usage: catalog_launch.py --closed PROFILE SHA=KIT [SHA=KIT ...]')
+    if paths is args:
+        refuse('not_attested', 'Требуется --closed: все писатели остановлены или источник неизменяем')
+    folder = Path(__file__).resolve().parent
+    try:
+        source = verified_catalog(folder)
+    except (OSError, ValueError, RecursionError) as error:
+        refuse('kit_not_verified', f'Комплект не прошёл сверку, каталог не запускался. {type(error).__name__}: {error}')
+    script = str(folder / 'history_catalog.py')
+    sys.argv = [script, *args]
+    exec(compile(source, script, 'exec'), {'__name__': '__main__', '__file__': script})
diff --git a/tools/scout-ui/manifest_check.py b/tools/scout-ui/manifest_check.py
index a8e898f..78b5294 100644
--- a/tools/scout-ui/manifest_check.py
+++ b/tools/scout-ui/manifest_check.py
@@ -12,7 +12,7 @@ m1_horizon m1_turnover memory minute_chart paired_order panel partial_results ra
 test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar tick_horizon trial volume_scan''',
 }
 ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py',
-              'history_catalog.py', 'Каталог истории.txt'}
+              'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt'}
 
 
 def module_paths():
diff --git a/tools/scout-ui/package.py b/tools/scout-ui/package.py
index 1c3f983..b6bdb34 100644
--- a/tools/scout-ui/package.py
+++ b/tools/scout-ui/package.py
@@ -23,8 +23,9 @@ def pack(path, html, rev):
     files['Запуск.cmd'] = ('@echo off\ncd /d "%~dp0"\nwhere py >nul 2>nul\nif not errorlevel 1 (\n  py -3 -I -B "start.py"\n) else (\n  python -I -B "start.py"\n)\nif errorlevel 1 pause\n').replace('\n', '\r\n').encode('ascii')
     files['start.py'] = files['Разведчик.pyw']
     files['manifest_check.py'] = (here / 'manifest_check.py').read_bytes()
-    # Manual standalone tool; neither entry point imports or starts it.
+    # Manual standalone tools; neither entry point imports or starts them.
     files['history_catalog.py'] = (here / 'history_catalog.py').read_bytes()
+    files['catalog_launch.py'] = (here / 'catalog_launch.py').read_bytes()
     files['Каталог истории.txt'] = (here / 'Каталог истории.txt').read_text(encoding='utf8').replace(
         '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
     files[html.name] = html.read_bytes()
diff --git a/tools/scout-ui/test_catalog_launch.py b/tools/scout-ui/test_catalog_launch.py
new file mode 100644
index 0000000..54ef92d
--- /dev/null
+++ b/tools/scout-ui/test_catalog_launch.py
@@ -0,0 +1,184 @@
+"""Verified one-command catalog launch from a really unpacked ZIP. Synthetic data only."""
+import json
+from pathlib import Path
+import shutil
+import subprocess
+import sys
+import tempfile
+import unittest
+from unittest.mock import patch
+import zipfile
+
+import history_catalog
+import package
+
+SHA = '8e65772b36f8008a801cc556d2917a1040e536ba'
+# Replace a file at an exact audit event instead of relying on timing.
+SWAP = r'''
+import os, runpy, sys
+script, event, victim, number, payload, *args = sys.argv[1:]
+seen = [0, False]
+def hook(name, a):
+    if name != event or seen[1]: return
+    target = a[1] if name == 'compile' else a[0]
+    if not isinstance(target, (str, os.PathLike)) or os.fspath(target) != os.path.join(os.path.dirname(script), victim): return
+    seen[0] += 1
+    if seen[0] == int(number):
+        seen[1] = True
+        for line in payload.split('\n'):
+            source, target = line.split('|')
+            os.replace(source, target)
+sys.addaudithook(hook)
+sys.argv = [script, *args]
+try:
+    runpy.run_path(script, run_name='__main__')
+finally:
+    sys.stderr.write('SWAPPED' if seen[1] else 'NOT REACHED')
+'''
+
+
+class Launch(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        cls.base = Path(tmp.name)
+        html = cls.base / 'пример.html'
+        html.write_text('<html>synthetic</html>', encoding='utf-8')
+        with patch.object(package.subprocess, 'run'):
+            package.pack(cls.base / 'release.zip', html, 'test')
+
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.root = Path(tmp.name).resolve()
+        self.kit = self.root / 'новый комплект'
+        with zipfile.ZipFile(self.base / 'release.zip') as archive:
+            archive.extractall(self.kit)
+        self.profile = self.root / 'учебная история'
+        self.profile.mkdir()
+        self.marker = self.root / 'executed'
+        self.args = ['--closed', str(self.profile), f'{SHA}={self.kit}']
+
+    def run_py(self, *args, flags=('-I', '-B')):
+        return subprocess.run([sys.executable, *flags, *map(str, args)], capture_output=True)
+
+    def launch(self, *args, **kw):
+        return self.run_py(self.kit / 'catalog_launch.py', *args, **kw)
+
+    def evil(self, text=''):
+        return f'open({str(self.marker)!r}, "w").close()\n{text}'.encode()
+
+    def refused(self, run, precondition):
+        self.assertEqual(run.returncode, 2, run.stderr)
+        out = json.loads(run.stdout.decode('utf-8'))
+        self.assertEqual((out['episodes'], out['unchanged'], out['precondition']), ([], False, precondition))
+        self.assertFalse(self.marker.exists(), 'unverified code executed')
+        return out['error']
+
+    def test_same_bytes_and_code_as_catalog(self):
+        make = ("import sys; sys.path.insert(0,sys.argv[1]+'/tools/enot-eval'); import case_desktop as d; "
+                "s=d.Episodes(sys.argv[2]); s.new(); s.reveal(s.new())")
+        self.assertEqual(self.run_py('-c', make, self.kit, self.profile).returncode, 0)
+        before = history_catalog.snapshot_scan(self.profile)
+        for args, code in ((self.args, 0), ([*self.args[:2], f'unknown={self.kit}'], 0),
+                           (['--closed', str(self.root / 'нет'), self.args[2]], 2)):
+            with self.subTest(args=args):
+                plain, run = self.run_py(self.kit / 'history_catalog.py', *args), self.launch(*args)
+                self.assertEqual((run.returncode, run.stdout), (code, plain.stdout), run.stderr)
+                self.assertEqual(plain.returncode, code)
+        fits = [row['fit'] for row in json.loads(self.launch(*self.args).stdout)['episodes']]
+        self.assertEqual(fits, [SHA, SHA])
+        self.assertEqual(history_catalog.snapshot_scan(self.profile), before)
+
+    def test_gate_precedes_kit_and_profile(self):
+        # Even a damaged kit is not reached: the gate answers first.
+        (self.kit / 'manifest.json').unlink()
+        closed, profile, spec = self.args
+        for args in ([], [closed], [profile], [closed, profile], [profile, spec, closed],
+                     [closed, closed, spec], [closed, profile, 'no-separator'], [closed, profile, '--x=1']):
+            with self.subTest(args=args):
+                self.refused(self.launch(*args), 'usage')
+        self.refused(self.launch(profile, spec), 'not_attested')
+
+    def test_not_isolated_is_refused_before_imports(self):
+        for name in ('json.py', 'hashlib.py', 'pathlib.py'):
+            (self.kit / name).write_bytes(self.evil())
+        self.refused(self.launch(*self.args, flags=('-B',)), 'not_isolated')
+        run = self.launch(*self.args)
+        self.assertEqual(run.returncode, 0, run.stderr)
+        self.assertFalse(self.marker.exists())
+
+    def test_every_damaged_or_missing_file(self):
+        for name in json.loads((self.kit / 'manifest.json').read_bytes()):
+            file = self.kit / name
+            raw = file.read_bytes()
+            # The launcher must still run to refuse itself; others get a pure marker.
+            damaged = [raw + b'\n#'] if name == 'catalog_launch.py' else [self.evil(), raw + b' ', None]
+            for data in damaged:
+                with self.subTest(name=name, missing=data is None):
+                    file.unlink() if data is None else file.write_bytes(data)
+                    self.assertIn(name, self.refused(self.launch(*self.args), 'kit_not_verified'))
+            file.write_bytes(raw)
+        self.assertEqual(self.launch(*self.args).returncode, 0)
+
+    def test_bad_manifest(self):
+        file = self.kit / 'manifest.json'
+        raw = file.read_bytes()
+        base = json.loads(raw)
+        cases = [b'', b'[]', b'null', b'{', b'\xff', b'[' * 200000, raw[:-1] + b',"start.py":"0"}',
+                 json.dumps(dict(base, extra='0' * 64)).encode()]
+        cases += [json.dumps({k: v for k, v in base.items() if k != name}).encode()
+                  for name in ('catalog_launch.py', 'history_catalog.py', 'manifest_check.py', 'start.py')]
+        cases += [json.dumps(dict(base, **{'history_catalog.py': value})).encode() for value in ('0' * 64, None, 1)]
+        for data in cases:
+            with self.subTest(data=data[:30]):
+                file.write_bytes(data)
+                self.refused(self.launch(*self.args), 'kit_not_verified')
+        file.unlink()
+        self.refused(self.launch(*self.args), 'kit_not_verified')
+
+    def swap(self, event, victim, number, **files):
+        lines = []
+        for i, (name, data) in enumerate(files.items()):
+            target = self.kit / {'catalog': 'history_catalog.py', 'checker': 'manifest_check.py',
+                                 'manifest': 'manifest.json'}[name]
+            source = self.root / f'swap{i}'
+            source.write_bytes(data)
+            lines.append(f'{source}|{target}')
+        run = self.run_py('-c', SWAP, self.kit / 'catalog_launch.py', event, victim, number, '\n'.join(lines), *self.args)
+        self.assertTrue(run.stderr.endswith(b'SWAPPED'), run.stderr)
+        return run
+
+    def coherent(self, name, data):
+        entries = json.loads((self.kit / 'manifest.json').read_bytes())
+        return json.dumps(dict(entries, **{name: history_catalog.digest(data)})).encode()
+
+    def test_swap_after_verification_before_catalog_read(self):
+        # First open belongs to verify_manifest, second to the launcher.
+        self.refused(self.swap('open', 'history_catalog.py', 2, catalog=self.evil()), 'kit_not_verified')
+
+    def test_swap_after_catalog_read_runs_checked_bytes(self):
+        plain = self.launch(*self.args)
+        run = self.swap('compile', 'history_catalog.py', 1, catalog=self.evil())
+        self.assertEqual((run.returncode, run.stdout), (0, plain.stdout), run.stderr)
+        self.assertEqual((self.kit / 'history_catalog.py').read_bytes(), self.evil())
+        self.assertFalse(self.marker.exists())
+
+    def test_swap_checker_after_read(self):
+        self.refused(self.swap('compile', 'manifest_check.py', 1, checker=self.evil()), 'kit_not_verified')
+
+    def test_swap_catalog_with_coherent_manifest_between_reads(self):
+        self.refused(self.swap('open', 'manifest.json', 2, catalog=self.evil(),
+                               manifest=self.coherent('history_catalog.py', self.evil())), 'kit_not_verified')
+
+    def test_known_limit_coherent_replacement_is_not_detected(self):
+        # Documented boundary, not a guarantee: a manifest is not a signature.
+        (self.kit / 'manifest.json').write_bytes(self.coherent('history_catalog.py', self.evil()))
+        (self.kit / 'history_catalog.py').write_bytes(self.evil())
+        self.launch(*self.args)
+        self.assertTrue(self.marker.exists())
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
diff --git a/tools/scout-ui/test_package.py b/tools/scout-ui/test_package.py
index c3be313..46d17d0 100644
--- a/tools/scout-ui/test_package.py
+++ b/tools/scout-ui/test_package.py
@@ -56,9 +56,9 @@ class ReleaseGuard(unittest.TestCase):
         self.target.write_bytes(b'prior')
         self.pack_without_smoke()
         dest = self.unpack()
-        self.assertEqual(len(verify_manifest(dest)), 43)
+        self.assertEqual(len(verify_manifest(dest)), 44)
         (dest / 'unrelated-profile-file').write_text('not a package dependency')
-        self.assertEqual(len(verify_manifest(dest)), 43)
+        self.assertEqual(len(verify_manifest(dest)), 44)
         self.assertIn(self.html.name, (dest / 'Как открыть.txt').read_text(encoding='utf-8-sig'))
 
     def test_missing_modified_and_untrusted_paths(self):
@@ -68,7 +68,7 @@ class ReleaseGuard(unittest.TestCase):
         original = manifest.read_text(encoding='utf-8')
         base = json.loads(original)
         for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name,
-                     'history_catalog.py', 'Каталог истории.txt'):
+                     'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt'):
             with self.subTest(name=name):
                 file = dest / name
                 raw = file.read_bytes()
@@ -145,7 +145,7 @@ class ReleaseGuard(unittest.TestCase):
         def check():
             return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'manifest_check.py')],
                                   capture_output=True, encoding='utf-8')
-        self.assertEqual((check().returncode, check().stdout), (0, 'OK 43\n'))
+        self.assertEqual((check().returncode, check().stdout), (0, 'OK 44\n'))
         with (dest / 'history_catalog.py').open('ab') as file:
             file.write(b'#')
         self.assertNotEqual(check().returncode, 0)
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index a6809b3..10990de 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -87,7 +87,7 @@ elif step=='restart':
 elif step=='catalog':
     import json, subprocess
     # Starting the app must not load the manual tool.
-    assert 'history_catalog' not in sys.modules
+    assert not {'history_catalog','catalog_launch'} & set(sys.modules)
     profile=root/'Профиль'
     snapshot=app.inventory(profile)
     for args in ([],[str(profile)],[str(profile),'--closed']):
@@ -106,7 +106,31 @@ elif step=='catalog':
     # The shipped catalog must recognize the engine shipped beside it.
     sys.path.insert(0,str(root))
     import history_catalog as c
-    assert any(c.load_kit(f'{sha}={root}')[1] for sha in c.TRUSTED), 'catalog does not know this engine'
+    known=[sha for sha in c.TRUSTED if c.load_kit(f'{sha}={root}')[1]]
+    assert known, 'catalog does not know this engine'
+    # One-command launcher: refuse by default, otherwise answer as the catalog does.
+    def call(script,*args):
+        return subprocess.run([sys.executable,'-I','-B',str(script),*args],capture_output=True)
+    launcher, spec = root/'catalog_launch.py', f'{known[-1]}={root}'
+    for args in ([],['--closed'],[str(profile)],[str(profile),spec],['--closed',str(profile)],
+                 [str(profile),spec,'--closed']):
+        run=call(launcher,*args)
+        assert run.returncode==2 and json.loads(run.stdout.decode('utf-8'))['episodes']==[], (args,run.stderr)
+    plain=call(root/'history_catalog.py','--closed',str(profile),spec)
+    run=call(launcher,'--closed',str(profile),spec)
+    assert (run.returncode,run.stdout)==(plain.returncode,plain.stdout)==(0,plain.stdout), run.stderr
+    assert any(row['fit'] for row in json.loads(run.stdout.decode('utf-8'))['episodes'])
+    # A changed kit must be refused before its catalog runs (disposable copy).
+    import shutil, tempfile
+    with tempfile.TemporaryDirectory() as tmp:
+        bad=Path(tmp)/'kit'
+        shutil.copytree(root,bad,ignore=shutil.ignore_patterns('Профиль'))
+        marker=Path(tmp)/'executed'
+        (bad/'history_catalog.py').write_text(f'open({str(marker)!r},"w").close()\n',encoding='utf-8')
+        run=call(bad/'catalog_launch.py','--closed',str(profile),spec)
+        assert run.returncode==2 and not marker.exists(), 'unverified catalog executed'
+        assert json.loads(run.stdout.decode('utf-8'))['precondition']=='kit_not_verified'
+    assert app.inventory(profile)==snapshot
 else:
     raise ValueError(step)
 print(step,'OK')
diff --git "a/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt" "b/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"
index 6740ed2..24f280f 100644
--- "a/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
+++ "b/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
@@ -8,14 +8,19 @@
 1. Закрой «Разведчик», синхронизацию, копирование и всё остальное, что может менять эту папку. До конца проверки ничего не открывай.
 2. Флаг --closed означает, что ты это сделал. Каталог сам программы не закрывает и проверить это не может. Без флага он отказывает и папку не читает.
 
-Команды выполняются в папке этого комплекта. Сначала сверка файлов, затем каталог. Если первая команда не ответила OK, вторую не выполняй.
+Команда одна, выполняется в папке этого комплекта. Она сверяет все файлы комплекта и только потом запускает каталог, причём именно те байты, которые сверила. history_catalog.py напрямую не запускай, он себя не сверяет.
 
-py -3 -I -B -X utf8 manifest_check.py
-py -3 -I -B -X utf8 history_catalog.py --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
+py -3 -I -B -X utf8 catalog_launch.py --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
 
 УЧЕБНАЯ_ПАПКА — папка, внутри которой лежат sessions, receipts и disclosures. Для комплектов указывай полный путь к распакованной папке. Этот комплект указывай под SHA из команды выше, а не под номером сборки из файла «Как открыть.txt».
 
 Ответ (JSON UTF-8, даже при перенаправлении в файл)
 fit — SHA единственного комплекта, который подтвердил запись. null — записи не назначен ни один комплект, причина в поле why. Запись при этом не меняй и не удаляй.
 Код 2 и пустой список — проверки не было или папка изменилась. Закрой программы и повтори.
+kit_not_verified в поле precondition — файлы комплекта не совпали с манифестом, каталог не запускался и папку истории никто не читал. Распакуй архив заново в новую папку.
+Другая ошибка без ответа JSON — тоже отказ, результата нет.
+
+Сверка находит случайную порчу и неполную распаковку. Она не подпись. Если вместе заменить файл и манифест или сам catalog_launch.py, она этого не увидит. Только сверить комплект, без каталога, можно командой
+py -3 -I -B -X utf8 manifest_check.py
+
 Ответ относится только ко времени проверки и не доказывает, какой программой запись создана.
`````

### `check.py`

`````python
"""python3 -B check.py РЕПОЗИТОРИЙ launch.diff — сборка и проверка с нуля во временной папке."""
import io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

BASE, OLD = 'abe54cc063d02beb01a5af6ab3d0b8f078a3a390', '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
repo, diff = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
count = 0


def ok(value, name, note=''):
    global count
    if not value:
        raise SystemExit(f'НЕ ПРОШЛО: {name} {note}')
    count += 1
    print('+', name, note)


def run(*args, cwd=None):
    return subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True)


def py(*args, **kw):
    return run(sys.executable, '-I', '-B', *args, **kw)


def source(rev, where):
    raw = subprocess.run(['git', '-C', str(repo), 'archive', rev, 'tools'], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        tar.extractall(where, filter='data')
    return where


def build(src, out):
    r = run(sys.executable, '-B', src / 'tools/scout-ui/package.py', out, html, 'test')
    return r.returncode, (r.stdout + r.stderr).decode()


def unpack(path, where):
    with zipfile.ZipFile(path) as z:
        z.extractall(where)
        return {n: z.read(n) for n in z.namelist()}


def stamp(root):
    return {str(p.relative_to(root)): (s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
                                       sha256(p.read_bytes()).hexdigest() if p.is_file() else None)
            for p in [root, *root.rglob('*')] for s in [p.lstat()]}


MAKE = '''
import sys
sys.path.insert(0, sys.argv[1] + '/tools/enot-eval')
import case_desktop as d
s = d.Episodes(sys.argv[2]); n = s.new()
if sys.argv[3] == 'result': s.reveal(n)
print(n)
'''
START = '''
import runpy, sys
from unittest.mock import patch
root, entry = sys.argv[1:]
log = []
sys.addaudithook(lambda e, a: log.append(e + ' ' + str(a[1] if e == 'compile' else a[0]))
                 if e in ('compile', 'exec', 'subprocess.Popen', 'import') else None)
sys.path.insert(0, root + '/tools/enot-eval')
import case_desktop
with patch.object(case_desktop, 'main') as main:
    runpy.run_path(root + '/' + entry, run_name='__main__')
main.assert_called_once()
assert not [x for x in log if 'catalog_launch' in x or 'history_catalog' in x or x.startswith('subprocess')], log
'''


def make(kit, home, op):
    r = py('-c', MAKE, kit, home, op)
    assert r.returncode == 0, r.stderr
    return r.stdout.decode().strip()


def traced(*args):
    """Системные вызовы процесса и всех потомков."""
    log = Path(tempfile.mkstemp(dir=tmp)[1])
    r = run('strace', '-f', '-qq', '-s', '4096', '-xx', '-o', log, '-e', 'trace=%file,%process',
            sys.executable, '-I', '-B', *args)
    text = re.sub(r'(?:\\x[0-9a-f]{2})+', lambda m: bytes.fromhex(m[0].replace('\\x', '')).decode('utf-8', 'replace'),
                  log.read_text())
    calls = [x for x in text.splitlines() if 'execve(' not in x]
    return r, dict(profile=sum(str(home) in x for x in calls), created=sum('O_CREAT' in x or 'mkdir' in x for x in calls),
                   children=text.count('execve(') - 1 + len(re.findall(r'\bv?fork\(|\bclone3?\(', text)))


with tempfile.TemporaryDirectory(prefix='enot-859-') as raw:
    tmp = Path(raw).resolve()
    html = tmp / 'пример.html'
    base, old = source(BASE, tmp / 'base'), source(OLD, tmp / 'old')
    new = tmp / 'new'
    shutil.copytree(base, new)
    subprocess.run(['git', 'init', '-q'], cwd=new, check=True)
    subprocess.run(['git', 'apply', str(diff)], cwd=new, check=True)
    r = run(sys.executable, '-B', new / 'tools/scout-ui/build.py', html)
    ok(r.returncode == 0, 'учебная HTML собрана')

    # Комплекты
    place = tmp / 'Проверка запуска с пробелом'
    kits, files = {}, {}
    trees = {'старый': old, 'прежний': base, 'новый': new}
    zips = {name: tmp / f'{name}.zip' for name in trees}
    pool = ThreadPoolExecutor(4)
    for name, (code, text) in zip(trees, pool.map(lambda n: build(trees[n], zips[n]), trees)):
        ok(code == 0, f'package.py: {name} комплект прошёл все шаги', text.strip().splitlines()[-1])
        kits[name] = place / f'{name} комплект'
        files[name] = unpack(zips[name], kits[name])
    a, b = files['прежний'], files['новый']
    changed = sorted(n for n in a.keys() | b.keys() if a.get(n) != b.get(n))
    ok(changed == sorted(['catalog_launch.py', 'manifest_check.py', 'manifest.json', 'Каталог истории.txt']),
       'от прежнего ZIP отличаются только', ', '.join(changed))
    modules = [n for n in b if n.startswith('tools/')]
    ok(len(modules) == 35 and a['history_catalog.py'] == b['history_catalog.py'], '35 модулей и каталог побайтно прежние')
    ok(json.loads(b['manifest.json'])['catalog_launch.py'] == sha256(b['catalog_launch.py']).hexdigest()
       and len(json.loads(b['manifest.json'])) == 44, 'launcher в манифесте, всего 44 записи')

    # Плохие сборки и регрессии независимы, идут параллельно с остальным
    text = (new / 'tools/scout-ui/catalog_launch.py').read_text(encoding='utf-8')
    def spoiled(job):
        i, title, find, put = job
        assert text.count(find) == 1
        bad, target = tmp / f'bad{i}', tmp / f'public{i}.zip'
        shutil.copytree(new, bad)
        (bad / 'tools/scout-ui/catalog_launch.py').write_text(text.replace(find, put), encoding='utf-8')
        target.write_bytes(b'prior')
        code, log = build(bad, target)
        return (code != 0 and target.read_bytes() == b'prior' and 'restart OK' in log and "'catalog'" in log,
                f'{title}: шаг catalog остановил сборку, прежний ZIP цел',
                next((x for x in reversed(log.splitlines()) if x.startswith('Assert')), log[-200:])[:90])

    def tests(job):
        title, cwd, args = job
        r = run(sys.executable, '-B', *args, cwd=cwd)
        tail = r.stderr.decode()
        return r.returncode == 0 and 'skipped' not in tail, title, (re.findall(r'Ran \d+ tests', tail) or [tail[-300:]])[0]

    ui, unit = new / 'tools/scout-ui', ['-m', 'unittest']
    jobs = [pool.submit(spoiled, x) for x in (
        (1, 'флаг подставляется сам', 'args = sys.argv[1:]', "args = ['--closed', *[x for x in sys.argv[1:] if x != '--closed']]"),
        (2, 'сверка убрана', 'source = verified_catalog(folder)', "source = (folder / 'history_catalog.py').read_bytes()"))]
    jobs += [pool.submit(tests, x) for x in (
        ('новые тесты launcher', ui, [*unit, 'test_catalog_launch']),
        ('тесты упаковки', ui, [*unit, 'test_package']),
        ('прежние тесты снимка', ui, [*unit, 'test_snapshot_catalog']),
        ('прежние тесты каталога на двух ZIP', ui, ['test_history_catalog.py', kits['старый'], kits['новый']]),
        ('контроль: тесты упаковки и снимка на базе', base / 'tools/scout-ui', [*unit, 'test_package', 'test_snapshot_catalog']))]

    # Учебная история: целые, повреждённая и неполная записи обоих комплектов
    home = place / 'учебная история'
    ids = {(k, op): make(kits[k], home, op) for k in ('старый', 'новый') for op in ('plan', 'result')}
    broken, partial = make(kits['новый'], home, 'result'), make(kits['новый'], home, 'result')
    (home / 'sessions' / broken / 'outcome/screen/after.html').write_text('broken')
    (home / 'receipts' / partial / 'outcome').rename(tmp / 'receipt')
    kit, launcher, direct = kits['новый'], kits['новый'] / 'catalog_launch.py', kits['новый'] / 'history_catalog.py'
    specs = [f'{OLD}={kits["старый"]}', f'{NEW}={kit}']
    good = ['--closed', home, *specs]
    before = stamp(home)
    r = py(launcher, *good)
    rows = {x['id']: x for x in json.loads(r.stdout.decode('utf-8'))['episodes']}
    ok(r.returncode == 0 and len(rows) == 6, 'одна команда: код 0, шесть записей')
    ok(all(rows[n]['fit'] == (OLD if k == 'старый' else NEW) for (k, _), n in ids.items()), 'четыре целые записи получили SHA своего комплекта')
    ok(rows[broken]['fit'] is None and rows[partial]['fit'] is None, 'повреждённая и неполная без SHA',
       f"{rows[broken]['record']}, {rows[partial]['record']}")
    for title, args, code in (('old/new', good, 0), ('перепутанные комплекты', ['--closed', home, f'{OLD}={kit}', f'{NEW}={kits["старый"]}'], 0),
                              ('неизвестный SHA', ['--closed', home, f'unknown={kit}'], 0),
                              ('нет профиля', ['--closed', tmp / 'нет', *specs], 2)):
        one, two = py(launcher, *args), py(direct, *args)
        ok((one.returncode, one.stdout) == (two.returncode, two.stdout) and one.returncode == code,
           f'{title}: байты и код как у каталога', f'код {code}, {len(one.stdout)} байт')
    command = next(x for x in (kit / 'Каталог истории.txt').read_text(encoding='utf-8-sig').splitlines() if 'catalog_launch.py --closed' in x)
    import shlex
    words = shlex.split(command.replace('УЧЕБНАЯ_ПАПКА', str(home)).replace('СТАРЫЙ_КОМПЛЕКТ', str(kits['старый'])).replace('ЭТОТ_КОМПЛЕКТ', str(kit)))
    ok(words[:2] == ['py', '-3'], 'команда взята из справки')
    s = run(sys.executable, *words[2:], cwd=kit)
    ok((s.returncode, s.stdout) == (0, r.stdout), 'команда справки даёт тот же ответ')
    ok(stamp(home) == before, 'профиль прежний: байты, inode, mtime, ctime')

    # Отказ по умолчанию
    control, calls = traced(launcher, *good)
    ok(control.returncode == 0 and all(calls.values()), 'контроль strace видит обращения', calls)
    refusals = [[], ['--closed'], [home], [home, *specs], ['--closed', home], [home, *specs, '--closed']]
    for args in refusals:
        r, calls = traced(launcher, *args)
        ok(r.returncode == 2 and json.loads(r.stdout)['episodes'] == [] and not any(calls.values()),
           'отказ без обращений: ' + str(['ПРОФИЛЬ' if x == home else 'КОМПЛЕКТ' if '=' in str(x) else x for x in args]), calls)

    # Порча комплекта: без исполнения и без профиля
    marker = tmp / 'executed'
    evil = f'open({str(marker)!r}, "w").close()\n'.encode()

    def damage(name):
        # Каждому файлу своя копия комплекта, поэтому случаи независимы.
        mine = Path(tempfile.mkdtemp(dir=place)) / 'комплект'
        shutil.copytree(kit, mine)
        cases = [b[name] + b'\n#'] if name == 'catalog_launch.py' else [None, evil]
        for data in cases:
            (mine / name).unlink() if data is None else (mine / name).write_bytes(data)
            r, calls = traced(mine / 'catalog_launch.py', *good)
            out = json.loads(r.stdout.decode('utf-8'))
            if not (r.returncode == 2 and out['precondition'] == 'kit_not_verified' and out['episodes'] == []
                    and not marker.exists() and not any(calls.values())):
                raise SystemExit(f'НЕ ПРОШЛО: порча {name} {calls} {out}')
        return len(cases)

    number = sum(pool.map(damage, [*json.loads(b['manifest.json']), 'manifest.json']))
    ok(number == 89, 'удаление и подмена с меткой: отказ, метка не сработала, профиль/запись/потомки 0', f'{number} случаев')
    launcher.unlink()
    r = py(launcher, *good)
    ok(r.returncode == 2 and not r.stdout, 'граница: без launcher отвечает сам Python, JSON нет', f'код {r.returncode}')
    launcher.write_bytes(b['catalog_launch.py'])
    ok(stamp(home) == before, 'профиль прежний после всех отказов')
    for entry in ('start.py', 'Разведчик.pyw'):
        r = py('-c', START, kit, entry)
        ok(r.returncode == 0, f'{entry} не исполняет launcher и каталог', r.stderr.decode()[-300:])

    # Плохие сборки и регрессии, запущенные в начале
    for job in jobs:
        ok(*job.result())
print(count, 'проверок. ВСЁ ПРОШЛО')
`````

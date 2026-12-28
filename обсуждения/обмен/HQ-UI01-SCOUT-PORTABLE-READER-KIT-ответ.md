# HQ-UI01-SCOUT-PORTABLE-READER-KIT · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №969](https://github.com/myenotshop/Crypto/pull/969), автор myenotshop, head `956011e11e0e14f4fe00a907cf35cc2f747830fa`.
- Рабочая база: `9fd9f9180133fedb927819899827c5748714d38d`, дерево `e7939d5c4665502d9eff6874d1a630a5035730d8` (сверено).
- Дерево после diff: `f793ae785d9abaf2c2eb34d4fc53dfc0b3a8077c`.

Для Стаса — старую версию программы чтения теперь можно передать одним ZIP и указать в окне отчёта, без git и всей рабочей базы. На учебных данных в Linux отчёт с двумя распакованными архивами вышел с верными суммами. На настоящей Windows и на рынке не проверяли.

## Что появилось

`tools/scout-ui/reader_kit.py`, отдельная утилита разработчика:

~~~sh
python3 -I -B tools/scout-ui/reader_kit.py --sha SHA --source ПАПКА --out НОВЫЙ.zip
~~~

- **SHA** только полный и из действующего `TRUSTED`. Для `4aee7535…` и `8e65772b…` утилита называет двойника с теми же байтами, но оставляет SHA, указанный человеком.
- **Источник.** Открываются только 35 известных файлов, их код не выполняется. Байты и сведения о файлах сверяются до и после сборки.
- **Архив:** 35 файлов по прежним путям, `READER-KIT.json` (SHA, отпечатки, двойники, оговорка о происхождении) и `Как использовать.txt`. Пути компьютера внутрь не попадают.
- **До публикации** архив распаковывается во временную папку, проверяются CRC, состав, все байты и `load_kit` по выбранному SHA.
- **Назначение.** Отказ для существующего имени, пути через ссылку и места внутри источника, любого комплекта или рабочей базы.
- **Коды:** 0 — записан, 2 — отказ, 3 — запись не удалась или не подтверждена.

В основной ZIP утилита не входит, окно её не запускает. Прежний код, `TRUSTED`, состав 35 файлов, расчёт, writer и диалог не менялись. Изменена только инструкция `HISTORY-CATALOG.md`.

## Архивы

Одинаковый выбор даёт одинаковые байты, поэтому SHA-256 можно сверить у себя. Сами архивы не приложены. Сборка каждого заняла около 0,06 с.

| SHA комплекта | Отпечаток 35 файлов | SHA-256 архива |
|---|---|---|
| `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157` | `e2ff8e14fc408a32a22affeea558ac4d318190dd60f4a918855f0d53d22947f0` | `42937d2b38d793cf143c99b49f4b91622e207e13ec73b592d27a570eec3744eb` |
| `8e65772b36f8008a801cc556d2917a1040e536ba` | `10d66c27f6b41da0104080e991deaf45bbf5e135fa17b8134b1c2dfc74e4df39` | `0be3239f215eea4fcacdd53a5fc5219402a2553ce367a1acfcdce0a11d04c284` |
| `4aee75359d90ca00f182d3037f091897ee05bd15` | тот же `10d66c27…` | `4e6be757562d966be4e9759b0f2273204429b36bcf6fdaa75df6b2def667c928` |

## Сквозной проход

Основной ZIP собран штатными `build.py` и `package.py` (семь шагов OK, 52 файла) и распакован. Комплекты чтения взяты только из новых архивов. Отчёт сохранён командой `history_cost_report.py --out` из этого ZIP. Цифры ниже — счёт `local`: вход → выход, комиссии, итог.

| ID учебной записи | Чем записана | Старый + текущий SHA | Добавлен двойник |
|---|---|---|---|
| `20261228-061133-8e21ce5a58` | старый | результат, 60 → 68, 1+1, итог 6 | то же |
| `20261228-061134-83e3de7307` | текущий | результат, 60 → 68, 1+1, итог 6 | неоднозначно, без денег |
| `20261228-061134-159b4ea20f` | текущий | план | неоднозначно |
| `20261228-061134-ebb3f0e916` | старый | результат, `local` неизвестен | то же |
| `20261228-061135-de5f920376` | текущий | отказ | неоднозначно |

Счётчики план / результат / отказ / неоднозначно / неизвестно: 1/3/1/0/0 за 2,3 с и 0/2/0/3/0 за 3,4 с. Ручная сверка: 68 − 60 − 1 − 1 = 6. Имена, байты, права и время изменения профиля, основного комплекта и трёх комплектов чтения не изменились.

## Проверки

Linux 6.18 x86_64, Python 3.13.18.

- **Новый `test_reader_kit.py`: 19 тестов OK, 8,5 с.** Три SHA, посторонние и «личные» файлы рядом, неизвестный и чужой SHA, подменённый, удалённый и ссылочный файл, изменение источника во время сборки (также с возвратом тех же байтов), все отказы назначения, повреждённый архив, сбой публикации, имя, занятое в последний момент.
- **Чувствительность:** 18 намеренных ошибок, по одной на отдельной копии. Первый прогон пропустил две, сведения о файлах при чтении и повтор записи в ZIP. Добавлены два теста, повторный прогон поймал все 18.
- **Прежние 13 наборов OK:** catalog 5, report 14, compare 21, page 9, save 11, money 17, cost_report 15, cost_save 14, cost_dialog 18, package 7, catalog_launch 11, accounting 12, snapshot_catalog 11. На Python 3.13 без Tk два оконных теста пропущены. На Python 3.12.3 с Tk под Xvfb прошли все 18.
- Псевдоним папки без ссылки (как bind mount) проверен подставным ответом системы, не настоящим монтированием.

## Ограничения

- **Windows.** NTFS, `py`, распаковка Проводником и системные диалоги не проверены. Git с `core.autocrlf=true` меняет концы строк, такой источник получает отказ (воспроизведено в Linux через `git archive`). Нужен `git -c core.autocrlf=false archive`, команда есть в инструкции.
- Публикация использует жёсткую ссылку, как и отчёты. Где файловая система их не поддерживает, ожидается код 3, архива не будет.
- Источник сверяется в отдельные моменты, это не атомарная защита.
- Архив и `READER-KIT.json` не доказывают происхождение. Подмену самого `reader_kit.py` утилита не обнаружит. SHA-256 файла в этом diff: `a9738eb629f000d312918826cc000cf3191f8b4d0a7038ed09dea24a17b606de`.
- Если источник содержит больше 25 000 объектов, будет отказ: действует прежний предел проверки папок.
- Профиль учебный. Это не готовый продукт и не проверка рынка. Расход квоты из запуска не виден. Новых ASK, доплат, сделок и слияний не было.

## Воспроизведение

Ниже полный diff от точной базы. SHA-256 `r.patch`: `8f617c7542577ebe1cf827699a2c4061c5edd5d003e13a3ac3da66dddde7e6c1`.

~~~sh
git worktree add --detach ../reader-kit 9fd9f9180133fedb927819899827c5748714d38d
sed -n '/^~~~~~~diff$/,/^~~~~~~$/p' "обсуждения/обмен/HQ-UI01-SCOUT-PORTABLE-READER-KIT-ответ.md" | sed '1d;$d' > r.patch
sha256sum r.patch && git -C ../reader-kit apply "$PWD/r.patch"
# OLD_KIT и NEW_KIT: git archive SHA tools/enot-eval tools/brain02, распакованный в отдельную папку
cd ../reader-kit/tools/scout-ui && python3 -B test_reader_kit.py OLD_KIT NEW_KIT
~~~

~~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 4d1d816..aae12c2 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -136,3 +136,22 @@ python3 -B tools/scout-ui/test_history_cost_dialog.py OLD_KIT NEW_KIT
 Проверки окна пропускаются, если нет Tk или экрана. В Linux: `xvfb-run -a python3.12 -B …` с пакетом `python3-tk`.
 
 При принятом изменении профиля, комплекта или назначения окно сбрасывает не только галочку, но и статус прежнего запуска: прежний файл не меняется и не выдаётся за новый результат. Если рабочий поток не удалось запустить, процесс отчёта не стартует, выбор и закрытие окна вновь доступны, для повтора требуется новое подтверждение. Это не отмена уже запущенного процесса.
+
+## Переносимый комплект чтения
+
+`reader_kit.py` — утилита разработчика: складывает 35 файлов одной известной сборки в новый ZIP, чтобы для окна отчёта не требовались ручной git и вся рабочая база. В основной ZIP она не входит, окна её не запускают.
+
+```sh
+python3 -I -B tools/scout-ui/reader_kit.py --sha SHA --source ПАПКА --out НОВЫЙ.zip
+python3 -B tools/scout-ui/test_reader_kit.py OLD_KIT NEW_KIT
+```
+
+`ПАПКА` — git worktree или распакованный `git archive` этой сборки. SHA указывает человек, полностью и только из списка каталога; у сборок с одинаковыми байтами утилита называет двойника, но сама его не выбирает. Код из папки не выполняется, другие файлы не открываются. Архив сначала распаковывается во временную папку и опознаётся там, затем источник сверяется ещё раз. Место внутри источника, комплекта, рабочей базы или через ссылку отклоняется, готовый файл не заменяется. Коды: 0 — архив записан, 2 — отказ, 3 — запись не удалась или не подтверждена.
+
+`READER-KIT.json` в архиве описывает выбор и байты, происхождение он не доказывает. Источник проверяется в отдельные моменты, это не атомарная защита. Один и тот же выбор даёт те же байты архива. Корень доверия — сам `reader_kit.py`: в нём закреплён SHA-256 `history_page.py`, после его правки обновить.
+
+В Windows Git с `core.autocrlf=true` заменяет концы строк, и такая папка отклоняется. Источник без замены:
+
+```sh
+git -c core.autocrlf=false archive -o SOURCE.tar SHA tools/enot-eval tools/brain02
+```
diff --git a/tools/scout-ui/reader_kit.py b/tools/scout-ui/reader_kit.py
new file mode 100644
index 0000000..bce076e
--- /dev/null
+++ b/tools/scout-ui/reader_kit.py
@@ -0,0 +1,189 @@
+"""Developer tool: put the 35 reader files of one known build into a new portable ZIP.
+
+py -3 -I -B tools/scout-ui/reader_kit.py --sha SHA --source FOLDER --out NEW.zip
+
+FOLDER holds tools/enot-eval and tools/brain02 of that build (git worktree or git archive). Only the
+35 names are opened there, nothing from it is executed. NEW.zip appears complete or not at all.
+Exit code 0: archive written. 2: refused, no archive. 3: writing failed or was not confirmed.
+The SHA is a choice of the caller: builds with equal reader bytes cannot be told apart.
+Integrity only: this file is the trust root, a replaced copy of it is not detected.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Архив не создан. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import io, json, os, stat, tempfile, types, zipfile
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+PAGE = '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad'       # it pins the catalog and publishes
+KEYS = ('--sha', '--source', '--out')
+USAGE = 'Формат команды: reader_kit.py --sha SHA --source ПАПКА --out НОВЫЙ.zip'
+MANIFEST, GUIDE = 'READER-KIT.json', 'Как использовать.txt'
+NOTE = 'Сверка байтов, не доказательство происхождения. SHA выбран человеком при сборке.'
+TEXT = '''Комплект программы чтения для отчётов «Разведчика». Сам по себе он ничего не запускает.
+
+SHA комплекта:
+{sha}
+
+1. Распакуйте архив целиком в новую отдельную папку, не внутрь профиля или другого комплекта.
+2. Откройте «Отчёт расходов.cmd» в основном комплекте «Разведчика».
+3. В строке с этим точным SHA нажмите «Папка…» и укажите распакованную папку.
+   В ней сразу должна быть видна папка tools.
+{twins}
+Файлы внутри не меняйте, иначе папка не подойдёт.
+{note}
+'''
+TWINS = '''
+Те же байты у других известных SHA:
+{names}
+По папке их не различить. Берите SHA, указанный выше, если нет причины выбрать другой.
+Если выбрать оба, подходящие записи останутся неоднозначными, без денег.
+'''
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
+def trusted():
+    """The already checked programs of this folder: publisher, name rule and reader catalog."""
+    path = HERE / 'history_page.py'
+    try:
+        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+    except OSError:
+        raw = None
+    need(raw is not None and sha256(raw).hexdigest() == PAGE, f'Файл программы отсутствует или изменён: {path.name}')
+    page = types.ModuleType('history_page')
+    page.__file__ = str(path)
+    exec(compile(raw, str(path), 'exec'), page.__dict__)
+    page.Refused = Refused
+    files = page.program(HERE)
+    return (page, page.module('history_catalog', files['history_catalog.py']),
+            page.module('manifest_check', files['manifest_check.py']))
+
+
+def observe(catalog, sha, source):
+    """Checked bytes plus file identities, so that a change with a return is noticed as well."""
+    try:
+        before = [catalog.identity(os.lstat(source / name)) for name in catalog.FILES]
+        data = catalog.load_kit(f'{sha}={source}')[1]
+        after = [catalog.identity(os.lstat(source / name)) for name in catalog.FILES]
+    except OSError:
+        data = None
+    need(data is not None and set(data) == set(catalog.FILES), 'Файлы источника не соответствуют выбранному SHA')
+    need(before == after, 'Источник изменился во время чтения')
+    return data, after
+
+
+def place(page, catalog, checker, name, source):
+    """New name in a real folder outside every reader kit, package and working copy."""
+    path = Path(name)
+    need(path.name.endswith('.zip') and checker.html_name(path.name[:-4] + '.html'),
+         'Имя архива должно быть обычным и оканчиваться на .zip')
+    try:
+        parent = catalog.checked_root(path.parent)
+    except (OSError, ValueError):
+        raise Refused('Папка для архива недоступна или путь к ней проходит через ссылку') from None
+    need(not any(p == source or os.path.lexists(p / 'tools/enot-eval') for p in (parent, *parent.parents)),
+         'Архив нельзя сохранять внутри источника, комплекта или рабочей базы')
+    # Folder identities as well: another path to a source folder is still the source.
+    return page.destination(str(parent / path.name), [source, HERE], lambda _: True)
+
+
+def contents(catalog, sha, data):
+    twins = [x for x, digest in catalog.TRUSTED.items() if x != sha and digest == catalog.TRUSTED[sha]]
+    manifest = dict(format='enot-scout-reader-kit/1', reader=sha, reader_digest=catalog.TRUSTED[sha],
+                    same_bytes=twins, note=NOTE, files={name: catalog.digest(data[name]) for name in catalog.FILES})
+    text = TEXT.format(sha=sha, note=NOTE, twins=TWINS.format(names='\n'.join(twins)) if twins else '')
+    return twins, {**data, MANIFEST: (json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode(),
+                   GUIDE: text.replace('\n', '\r\n').encode('utf-8-sig')}
+
+
+def pack(files):
+    """Stored, with fixed times and modes: the same choice gives the same archive bytes everywhere."""
+    out = io.BytesIO()
+    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
+        for name, raw in files.items():
+            info = zipfile.ZipInfo(name)
+            info.create_system, info.external_attr = 3, (stat.S_IFREG | 0o644) << 16
+            z.writestr(info, raw)
+    return out.getvalue()
+
+
+def prove(catalog, sha, archive, files, temp_root):
+    """Unpack into a disposable folder and use it the way the report will."""
+    with tempfile.TemporaryDirectory(prefix='enot-reader-', dir=temp_root) as tmp:
+        kit = Path(tmp).resolve() / 'kit'
+        with zipfile.ZipFile(io.BytesIO(archive)) as z:
+            names = z.namelist()
+            need(len(names) == len(files) and set(names) == set(files) and z.testzip() is None,
+                 'Состав архива или CRC не совпали')
+            z.extractall(kit)
+        found = {p.relative_to(kit).as_posix(): p.read_bytes() for p in kit.rglob('*') if not p.is_dir()}
+        need(found == files, 'Содержимое после распаковки отличается')
+        need(catalog.load_kit(f'{sha}={kit}')[1] == {name: files[name] for name in catalog.FILES},
+             'Распакованный комплект не опознан')
+
+
+def confirmed(target, archive):
+    try:
+        return stat.S_ISREG(os.lstat(target).st_mode) and target.read_bytes() == archive
+    except OSError:
+        return False
+
+
+def main(args):
+    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
+    try:
+        given = dict(zip(args[::2], args[1::2]))
+        need(len(args) == 6 and set(given) == set(KEYS)
+             and all(x.strip() and not x.startswith('-') for x in given.values()), USAGE)
+        page, catalog, checker = trusted()
+        say = page.say
+        sha = given['--sha']
+        need(sha in catalog.TRUSTED, 'Неизвестный SHA комплекта, нужен один из полных известных SHA')
+        try:
+            source = catalog.checked_root(given['--source'])
+        except (OSError, ValueError):
+            raise Refused('Папка источника недоступна или путь к ней проходит через ссылку') from None
+        where = page, catalog, checker, given['--out'], source
+        place(*where)
+        data, seen = observe(catalog, sha, source)
+        twins, files = contents(catalog, sha, data)
+        archive = pack(files)
+        prove(catalog, sha, archive, files, catalog.temp_workspace(source))
+        need(observe(catalog, sha, source) == (data, seen), 'Источник изменился во время сборки')
+        target = place(*where)
+    except Refused as error:
+        say('stderr', f'Архив не создан. {error}')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Архив не создан. Проверка прервана ошибкой {type(error).__name__}')
+        return 2
+    try:
+        page.publish(target, archive)
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Архив не записан: {type(error).__name__}')
+        return 3
+    if not confirmed(target, archive):
+        say('stderr', f'Архив не подтверждён: по этому пути другие байты. Не используйте его: {target}')
+        return 3
+    say('stdout', f'Архив создан: {target}\nSHA-256: {sha256(archive).hexdigest()}\n'
+                  f'Комплект: {sha}\nОтпечаток 35 файлов: {catalog.TRUSTED[sha]}')
+    for twin in twins:
+        say('stdout', f'Те же байты у SHA {twin}. По файлам их не различить, выбран указанный вами.')
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_reader_kit.py b/tools/scout-ui/test_reader_kit.py
new file mode 100644
index 0000000..95674d2
--- /dev/null
+++ b/tools/scout-ui/test_reader_kit.py
@@ -0,0 +1,365 @@
+"""Portable reader kit: the archive, its refusals, then the packaged report on really unpacked kits.
+
+python3 -B test_reader_kit.py OLD_KIT NEW_KIT
+Synthetic profiles only, no network.
+"""
+import hashlib, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, unittest, warnings, zipfile
+from pathlib import Path
+from unittest.mock import patch
+ARGV = sys.argv[:]
+import test_history_cost_dialog as d    # reads the two kit paths from argv
+import history_catalog as catalog
+import manifest_check
+
+OLD, NEW, SAME, state = d.OLD, d.NEW, d.SAME, d.state
+TOOL = Path(__file__).resolve().with_name('reader_kit.py')
+DIGEST = {OLD: 'e2ff8e14fc408a32a22affeea558ac4d318190dd60f4a918855f0d53d22947f0',
+          NEW: '10d66c27f6b41da0104080e991deaf45bbf5e135fa17b8134b1c2dfc74e4df39'}
+DIGEST[SAME] = DIGEST[NEW]
+EXTRA = {'READER-KIT.json', 'Как использовать.txt'}
+WATCH = r'''
+import os, runpy, sys
+log, script, *args = sys.argv[1:]
+seen = []
+def hook(e, a):
+    if e == 'open' and isinstance(a[0], (str, os.PathLike)): seen.append('open ' + os.fspath(a[0]))
+    elif e == 'exec': seen.append('exec ' + a[0].co_filename)
+    elif e.startswith(('socket.', 'subprocess.', 'os.system', 'os.exec', 'os.posix_spawn', 'os.fork')): seen.append('BAD ' + e)
+sys.addaudithook(hook)
+sys.argv = [script, *args]
+try: runpy.run_path(script, run_name='__main__')
+finally:
+    rows = '\n'.join(seen)
+    with open(log, 'w', encoding='utf-8') as f: f.write(rows)
+'''
+
+
+def sha(raw):
+    return hashlib.sha256(raw).hexdigest()
+
+
+class Kit(unittest.TestCase):
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.tmp = Path(tmp.name).resolve()
+        self.dir = self.tmp / 'новая папка'
+        self.dir.mkdir()
+        self.out = self.dir / 'комплект чтения.zip'
+        self.source = {x: Path(d.t.KITS[NEW if x == SAME else x]).resolve() for x in (OLD, NEW, SAME)}
+
+    def args(self, build=OLD, source=None, out=None):
+        return list(map(str, ['--sha', build, '--source', source or self.source[build], '--out', out or self.out]))
+
+    def call(self, *args, flags=('-I', '-B'), tool=TOOL, **kw):
+        return subprocess.run([sys.executable, *flags, str(tool), *args], capture_output=True, **kw)
+
+    def copy(self, build=OLD):
+        made = Path(tempfile.mkdtemp(dir=self.tmp)) / 'источник'
+        shutil.copytree(self.source[build], made)
+        return made
+
+    def load(self):
+        """The tool in this process, so one exact moment can be disturbed."""
+        spec = importlib.util.spec_from_file_location('reader_kit', TOOL)
+        made = importlib.util.module_from_spec(spec)
+        spec.loader.exec_module(made)
+        page, cat, checker = made.trusted()
+        made.said = []
+        page.say = lambda stream, text: made.said.append((stream, text))
+        made.trusted = lambda: (page, cat, checker)
+        return made, page, cat
+
+    def refused(self, run, reason, code=2, left=()):
+        self.assertEqual(run.returncode, code, run.stderr.decode())
+        self.assertIn(reason, run.stderr.decode())
+        self.assertEqual(run.stdout, b'')
+        self.assertEqual(sorted(self.dir.iterdir()), sorted(left))
+
+
+class Archive(Kit):
+    def test_known_builds(self):
+        before = {x: state(self.source[x]) for x in (OLD, NEW)}
+        body = {}
+        for build in (OLD, NEW, SAME):
+            with self.subTest(build):
+                out = self.dir / f'{build}.zip'
+                run = self.call(*self.args(build, out=out))
+                self.assertEqual((run.returncode, run.stderr), (0, b''))
+                raw, said = out.read_bytes(), run.stdout.decode()
+                for part in (str(out), f'SHA-256: {sha(raw)}\n', f'Комплект: {build}\n', DIGEST[build]):
+                    self.assertIn(part, said)
+                with zipfile.ZipFile(out) as z:
+                    self.assertIsNone(z.testzip())
+                    self.assertEqual(len(z.namelist()), 37)
+                    self.assertEqual(set(z.namelist()), set(catalog.FILES) | EXTRA)
+                    files = {x: z.read(x) for x in z.namelist()}
+                for name in catalog.FILES:
+                    self.assertEqual(files[name], (self.source[build] / name).read_bytes())
+                info, guide = json.loads(files['READER-KIT.json']), files['Как использовать.txt'].decode('utf-8-sig')
+                other = {NEW: [SAME], SAME: [NEW], OLD: []}[build]
+                self.assertEqual((info['reader'], info['reader_digest'], info['same_bytes']), (build, DIGEST[build], other))
+                self.assertEqual(info['files'], {x: sha(files[x]) for x in catalog.FILES})
+                self.assertIn('не доказательство происхождения', info['note'])
+                self.assertIn(build, guide)
+                for text in (said, guide):
+                    self.assertEqual([x in text for x in (OLD, NEW, SAME)], [x in (build, *other) for x in (OLD, NEW, SAME)])
+                self.assertNotIn(str(self.source[build]), files['READER-KIT.json'].decode() + guide)
+                body[build] = files
+        # Equal reader bytes, but the choice of the caller stays visible.
+        self.assertEqual({x: body[NEW][x] for x in catalog.FILES}, {x: body[SAME][x] for x in catalog.FILES})
+        self.assertNotEqual(body[NEW]['READER-KIT.json'], body[SAME]['READER-KIT.json'])
+        self.assertEqual({x: state(self.source[x]) for x in (OLD, NEW)}, before)
+
+    def test_same_choice_gives_same_bytes(self):
+        for name in ('a.zip', 'b.zip'):
+            self.assertEqual(self.call(*self.args(out=self.dir / name)).returncode, 0)
+        self.assertEqual((self.dir / 'a.zip').read_bytes(), (self.dir / 'b.zip').read_bytes())
+
+    def test_neighbours_are_neither_read_nor_packed_nor_run(self):
+        source = self.copy()
+        marker = self.tmp / 'executed'
+        bad = f'open({str(marker)!r}, "w").close()\n'
+        for name in ('.env', 'ключи.txt', 'json.py', 'zipfile.py', 'tools/enot-eval/личное.py', 'tools/enot-eval/__init__.py',
+                     'tools/scout-ui/history_catalog.py', 'sessions/20261228-000000-aaaaaaaaaa/plan'):
+            (source / name).parent.mkdir(parents=True, exist_ok=True)
+            (source / name).write_text(bad + '# SECRET')
+        before, log = state(source), self.tmp / 'log'
+        run = subprocess.run([sys.executable, '-I', '-B', '-c', WATCH, str(log), str(TOOL), *self.args(source=source)],
+                             capture_output=True, cwd=source)
+        self.assertEqual(run.returncode, 0, run.stderr)
+        seen = log.read_text(encoding='utf-8').split('\n')
+        opened = {x[5:] for x in seen if x.startswith('open ') and str(source) in x}
+        self.assertEqual(opened, {str(source / x) for x in catalog.FILES})
+        self.assertFalse([x for x in seen if x.startswith('BAD ') or x.startswith('exec ') and str(source) in x])
+        self.assertFalse(marker.exists())
+        self.assertNotIn(b'SECRET', self.out.read_bytes())
+        self.assertNotIn(str(source).encode(), self.out.read_bytes())
+        self.assertEqual(state(source), before)
+
+    def test_developer_tool_only(self):
+        self.assertNotIn(TOOL.name, manifest_check.ROOT_FILES)
+        self.assertNotIn(TOOL.stem, TOOL.with_name('package.py').read_text(encoding='utf-8'))
+
+
+class Refusals(Kit):
+    def test_arguments(self):
+        full = self.args()
+        for args in ([], full[:4], full + ['--force', 'x'], full[:4] + full[:2], ['--sha', ' '] + full[2:],
+                     full[:3] + ['--out'] + full[4:], ['--SHA'] + full[1:]):
+            with self.subTest(args=args):
+                self.refused(self.call(*args), 'Формат команды')
+        self.refused(self.call(*full, flags=('-B',)), '-I -B')
+
+    def test_sha(self):
+        for build in ('f' * 40, OLD[:12], OLD.upper(), OLD + ' ', f'{OLD}={self.source[OLD]}', 'main'):
+            with self.subTest(build):
+                self.refused(self.call(*self.args(build, source=self.source[OLD])), 'Неизвестный SHA')
+        for build, other in ((OLD, NEW), (NEW, OLD), (SAME, OLD)):
+            self.refused(self.call(*self.args(build, source=self.source[other])), 'не соответствуют')
+
+    def test_source(self):
+        name = 'tools/enot-eval/costs.py'
+        def spoil(kit): (kit / name).write_bytes((kit / name).read_bytes() + b' ')
+        def lose(kit): (kit / name).unlink()
+        def folder(kit): lose(kit), (kit / name).mkdir()
+        def link(kit): lose(kit), (kit / name).symlink_to(self.source[OLD] / name)
+        def part(kit): shutil.rmtree(kit / 'tools/brain02'), (kit / 'tools/brain02').symlink_to(self.source[OLD] / 'tools/brain02')
+        for change in (spoil, lose, folder, link, part):
+            with self.subTest(change.__name__):
+                kit = self.copy()
+                change(kit)
+                self.refused(self.call(*self.args(source=kit)), 'не соответствуют')
+        whole = self.tmp / 'ссылка'
+        whole.symlink_to(self.source[OLD])
+        for bad in (whole, self.tmp / 'нет', self.source[OLD] / name):
+            self.refused(self.call(*self.args(source=bad)), 'источника недоступна')
+
+    def test_destination(self):
+        source, other = self.copy(), self.copy(NEW)
+        outside = self.tmp / 'вне'
+        outside.mkdir()
+        old = self.dir / 'старый.zip'
+        old.write_bytes(b'OLD')
+        dangling, live, through = (self.dir / x for x in ('пустая.zip', 'живая.zip', 'папка'))
+        dangling.symlink_to(self.tmp / 'цель.zip')
+        live.symlink_to(old)
+        through.symlink_to(outside)
+        left = [old, dangling, live, through]
+        roots = [source, other, TOOL.parent]
+        before = [state(x) for x in roots]
+        for out, reason in ((old, 'уже есть'), (dangling, 'уже есть'), (live, 'уже есть'), (through / 'x.zip', 'ссылку'),
+                            (source / 'x.zip', 'внутри'), (source / 'tools/brain02/x.zip', 'внутри'),
+                            (self.dir / '..' / source.relative_to(self.tmp) / 'x.zip', 'внутри'),
+                            (other / 'tools/x.zip', 'внутри'), (TOOL.parent / 'x.zip', 'внутри'),
+                            (self.dir / 'нет/x.zip', 'недоступна'), (self.dir / 'x.html', 'Имя'), (self.dir / '.zip', 'Имя'),
+                            (self.dir / 'NUL.zip', 'Имя'), (self.dir / 'a:b.zip', 'Имя')):
+            with self.subTest(out=out):
+                self.refused(self.call(*self.args(source=source, out=out)), reason, left=left)
+        self.assertEqual(old.read_bytes(), b'OLD')
+        self.assertEqual(list(outside.iterdir()), [])
+        self.assertFalse((self.tmp / 'цель.zip').exists())
+        self.assertEqual([state(x) for x in roots], before)
+
+    def test_same_folder_by_another_name(self):
+        """A bind mount has a different path and no link; only folder identity shows it."""
+        tool, page, cat = self.load()
+        source, real = self.copy(), os.stat
+        inside = real(source / 'tools/brain02')
+        with patch.object(os, 'stat', lambda p, *a, **kw: inside if str(p) == str(self.dir) else real(p, *a, **kw)):
+            self.assertEqual(tool.main(self.args(source=source)), 2)
+        self.assertIn('внутри', tool.said[0][1])
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_changed_program(self):
+        for name in ('history_page.py', 'history_catalog.py', 'manifest_check.py'):
+            with self.subTest(name):
+                home = Path(tempfile.mkdtemp(dir=self.tmp))
+                for x in TOOL.parent.iterdir():
+                    if x.is_file():
+                        shutil.copy(x, home)
+                marker = home / 'executed'
+                (home / name).write_bytes(f'open({str(marker)!r}, "w").close()\n'.encode() + (home / name).read_bytes())
+                self.refused(self.call(*self.args(), tool=home / TOOL.name), name)
+                self.assertFalse(marker.exists())
+
+
+class Moments(Kit):
+    def test_source_changes_during_the_build(self):
+        name = 'tools/enot-eval/costs.py'
+        def spoil(p): p.write_bytes(p.read_bytes() + b' ')
+        def back(p):                    # the same bytes again: only the file identity tells
+            raw = p.read_bytes()
+            p.unlink()
+            p.write_bytes(raw)
+        for change, reason in ((spoil, 'не соответствуют'), (back, 'изменился'), (Path.unlink, 'не соответствуют')):
+            with self.subTest(change.__name__):
+                tool, page, cat = self.load()
+                source, prove = self.copy(), tool.prove
+                tool.prove = lambda *a: (prove(*a), change(source / name))
+                self.assertEqual(tool.main(self.args(source=source)), 2)
+                self.assertIn(reason, tool.said[0][1])
+                self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_source_replaced_during_one_reading(self):
+        tool, page, cat = self.load()
+        source, load = self.copy(), cat.load_kit
+        def replaced(spec):
+            data, path = load(spec), source / 'tools/enot-eval/costs.py'
+            raw = path.read_bytes()
+            path.unlink()
+            path.write_bytes(raw)
+            return data
+        cat.load_kit = replaced
+        self.assertEqual(tool.main(self.args(source=source)), 2)
+        self.assertIn('во время чтения', tool.said[0][1])
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_repeated_entry(self):
+        tool, page, cat = self.load()
+        pack = tool.pack
+        def twice(files):
+            raw = io.BytesIO(pack(files))
+            with zipfile.ZipFile(raw, 'a') as z, warnings.catch_warnings():
+                warnings.simplefilter('ignore')
+                z.writestr('READER-KIT.json', files['READER-KIT.json'])
+            return raw.getvalue()
+        tool.pack = twice
+        self.assertEqual(tool.main(self.args()), 2)
+        self.assertIn('Состав архива', tool.said[0][1])
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_damaged_archive_is_not_published(self):
+        def swap(raw): return raw.replace(b'def ', b'dex ', 1)      # CRC no longer agrees
+        def cut(raw): return raw[:-30]
+        for damage in (swap, cut):
+            with self.subTest(damage.__name__):
+                tool, page, cat = self.load()
+                pack = tool.pack
+                tool.pack = lambda files: damage(pack(files))
+                self.assertEqual(tool.main(self.args()), 2)
+                self.assertEqual(list(self.dir.iterdir()), [])
+        for label, edit in (('extra', lambda f: {**f, 'лишний.txt': b'x'}), ('less', lambda f: dict(list(f.items())[1:])),
+                            ('other', lambda f: {**f, 'tools/enot-eval/costs.py': b'#'})):
+            with self.subTest(label):
+                tool, page, cat = self.load()
+                pack = tool.pack
+                tool.pack = lambda files: pack(edit(files))
+                self.assertEqual(tool.main(self.args()), 2)
+                self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_publication_fails(self):
+        for name in ('link', 'fsync'):
+            for error in (OSError('disk'), KeyboardInterrupt()):
+                with self.subTest(name=name, error=error):
+                    tool, page, cat = self.load()
+                    with patch.object(os, name, side_effect=error):
+                        self.assertEqual(tool.main(self.args()), 3)
+                    self.assertEqual(tool.said, [('stderr', f'Архив не записан: {type(error).__name__}')])
+                    self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_name_taken_at_the_last_moment(self):
+        tool, page, cat = self.load()
+        real = os.link
+        def late(a, b):
+            Path(b).write_bytes(b'OTHER')
+            real(a, b)
+        with patch.object(os, 'link', late):
+            self.assertEqual(tool.main(self.args()), 3)
+        self.assertEqual(self.out.read_bytes(), b'OTHER')
+        self.assertEqual(list(self.dir.iterdir()), [self.out])
+
+    def test_replaced_after_publication(self):
+        tool, page, cat = self.load()
+        publish = page.publish
+        page.publish = lambda target, raw: (publish(target, raw), target.write_bytes(b'OTHER'))
+        self.assertEqual(tool.main(self.args()), 3)
+        self.assertEqual([x for x, _ in tool.said], ['stderr'])
+        self.assertIn('не подтверждён', tool.said[0][1])
+
+
+class Used(d.Base):
+    """Mixed profile, portable ZIP and both readers taken only from the archives of this tool."""
+    @classmethod
+    def setUpClass(cls):
+        super().setUpClass()
+        for build, source in list(cls.kits.items()):
+            out = cls.root / f'reader {build[:4]}.zip'
+            subprocess.run([sys.executable, '-I', '-B', str(TOOL), '--sha', build, '--source', str(source), '--out', str(out)],
+                           check=True, capture_output=True)
+            cls.kits[build] = cls.root / f'распакованный {build[:4]}'
+            with zipfile.ZipFile(out) as z:
+                z.extractall(cls.kits[build])
+
+    def test_report_from_unpacked_kits(self):
+        roots = [self.home, self.package, *self.kits.values()]
+        before = [state(x) for x in roots]
+        first, second = self.ids            # written by OLD and by NEW
+        money = ['60', '68', '8', '1', '1', '2', '6']
+        for builds, counts, known in (((OLD, NEW), [0, 2, 0, 0, 0], {first, second}), ((NEW,), [0, 1, 0, 0, 1], {second}),
+                                      ((OLD,), [0, 1, 0, 0, 1], {first}), ((OLD, NEW, SAME), [0, 1, 0, 1, 0], {first})):
+            with self.subTest(builds=len(builds), first=builds[0][:4]):
+                run = subprocess.run([sys.executable, '-I', '-B', str(self.package / 'history_cost_report.py'), '--out', str(self.out),
+                                      '--closed', str(self.home), *(f'{x}={self.kits[x]}' for x in builds)], capture_output=True)
+                self.assertEqual(run.returncode, 0, run.stderr.decode())
+                page = d.k.Page(self.out.read_text(encoding='utf-8'))
+                self.assertEqual((page.counts, set(page.rows)), (counts, {first, second}))
+                for name, (kind, cells, _) in page.rows.items():
+                    if name in known:
+                        self.assertEqual((kind, cells[1][2:]), ('result', money))
+                    else:
+                        self.assertEqual((kind, cells), ('ambiguous' if SAME in builds else 'unconfirmed', None))
+                self.out.unlink()
+        self.assertEqual([state(x) for x in roots], before)
+
+    def test_dialog_logic_takes_the_unpacked_kits(self):
+        status = self.go(self.filled())
+        self.assertEqual(status, f'Отчёт создан.\n{self.out}\nSHA-256: {sha(self.out.read_bytes())}')
+        c = self.d.Controller(self.release, d.Ask(str(self.kits[OLD])))
+        with self.assertRaises(self.d.Refused):
+            c.add_kit(NEW)
+
+
+if __name__ == '__main__':
+    sys.argv[:] = ARGV[:1] + ARGV[3:]
+    unittest.main(verbosity=2)
~~~~~~

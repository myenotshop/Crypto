# HQ-UI01-SCOUT-ISOLATED-FRESH-PROFILE · ответ Светочки

Состояние: **answered**. 28.12.2026. Кандидат, не выпуск.

- Запрос: [ASK №1039](https://github.com/myenotshop/Crypto/pull/1039), head `fee2d6796998602db5e49a62faaede59a4968b8f`.
- База: `1e3386397348b465672d0c2d51e99a2f8c10c538`, дерево `ed3da51b081116629ad57e3db48f1525524b84f4`.
- Дерево после diff: `a61df867b9050ab2289e3f7c0ea97859ce0e98ac`. SHA-256 diff: `8345cf0092a7c7ec1355980672de987b11d2d3a4d76f6a23885aca3911c8bd04`.

Для Стаса — чистую тренировку можно открыть в отдельной папке и вернуться к ней после перезапуска. Основной журнал и переносной пример при этом не читаются и не меняются. Проверено в Linux на придуманных данных. Само окно и Windows не проверялись.

## Что сделано

Добавлены `tools/scout-ui/training_start.py` и тест к нему. Движок, программы чтения и сборщики не изменены. Выводы Людочки о новой проверке не читались.

Порядок запуска: «новая» или «прежняя» → папка → согласие с точным путём на экране → окно. Папки по умолчанию нет, прошлый путь не запоминается. Отмена или отказ завершают программу, обычный профиль вместо тренировки не открывается.

Папка тренировки содержит отметку `ENOT-TRAINING.json`, `История` (профиль движка) и `Temp`. Отметка привязана к пути. Без верной отметки папку даже не просматривают. До и после каждого действия окна папка проверяется снова.

## Что нашлось

1. **Раскрытие пишет не только в профиль.** `trial.py:473` берёт системную временную папку. Если `TMPDIR` указывает внутрь основного профиля или образца, раскрытие тренировки пишет туда временную папку. Теперь на время каждого действия используется `Temp` самой тренировки.
2. **Кнопка «Сверить эпизод с другой копией» читает любую указанную папку**, в том числе основную. В окне тренировки она отключена.
3. **Проверка junction в движке не работает на Python 3.10 и 3.11**: `Path.is_junction` появился в 3.12, а комплект обещает 3.10+. Новый запуск проверяет атрибут Windows через `history_catalog.py`. Сам движок не исправлялся.
4. Сообщения окна называют папку `Enot-M1-v01`. В тренировке подставляется имя её папки.

## Проверки

Linux x86_64, без Tk.

```sh
python3 -I -B tools/scout-ui/sample_kit.py --kit 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157 OLD --kit 8e65772b36f8008a801cc556d2917a1040e536ba NEW --out SAMPLE
cd tools/scout-ui && ENOT_SAMPLE=SAMPLE ENOT_READER=NEW python3 -B -m unittest -v test_training_start
```

- **Зелёный:** 23 из 23 тестов на Python 3.11, 3.12 и 3.13.
- **Красный:** до исправления с временной папкой падал тест записи вне профиля. Второй новый тест, с `TMPDIR` внутри профиля, тогда падал из-за ошибки в самом тесте. После её исправления он падает при возврате системной папки.
- **Наивный вариант** `Episodes(выбранная папка)` без проверок проваливает 18 тестов.
- **19 из 19 намеренных поломок** обнаружены, включая наивный вариант.

| Сценарий | Результат |
|---|---|
| Пять отдельных процессов: создание → план → повторное чтение → раскрытие → повторное чтение | тот же ID и отпечаток плана, итоги +6, −7, 0. Последнее чтение ничего не записало |
| План до раскрытия | функции исхода заменены на ошибку и не вызваны, папок исхода нет |
| Семь видов отмены | код 1, окна нет, на диске ничего не изменилось |
| Основной профиль, образец, reader, архивный корень, папка программы: совпадение и вложение внутрь | код 2 |
| Защищённая папка внутри выбранной | код 2 |
| Символьные ссылки, основной профиль как ссылка, bind mount, иные написания имени, `..`, сетевой путь | код 2 |
| Отметка изменена, перенесена, подменена ссылкой или подложена в копию профиля или образца | код 2 |
| Папка подменена после согласия или при открытом окне | отказ, чужие записи не читались |

После каждого теста сверялись байты, inode и времена основного профиля, образца, reader и архивного корня. Изменений нет. При отказах журнал обращений Python не показал открытия, просмотра или записи внутри них. Само наличие имён проверяется.

Отдельно собран пакет через `package.py`, запуск положен рядом с распакованной программой. Манифест принят (51 файл), создание и возврат работают, каталог опознал запись как «проверенный результат» без расхождений.

## Ограничения

- **Не проверены:** Windows, NTFS, настоящие junction, короткие имена 8.3, диалоги и окно Tk. Junction только имитирован атрибутом. Из класса окна без Tk проверены подстановка имени и отключённая сверка.
- **Образец №996 создан заново**, SHA-256 `SAMPLE.json` `1db197a763510977d58e29e7f25a587a2832e9722df903da73ae227d3bf4d552`. Отпечатки сценария и контрпримера совпали с принятыми. Принятого экземпляра `f652608e…` и ZIP `65051ea8…` у меня нет.
- **Архивный корень без известных признаков** распознаётся, только если передан в `protect`. Из окна этого сделать нельзя. Корни набора, комплекта, образца и программ узнаются по их файлам.
- Перемещённая или скопированная тренировка не откроется: отметка привязана к пути. Диски через `subst` и сетевые диски, вероятно, тоже получат отказ.
- Эпизод, вручную скопированный в `История`, от своего не отличить.
- Это проверки до и после действия, не блокировка. От враждебной одновременной записи и двух окон сразу не защищает.
- Прерванное создание оставляет папку без верной отметки. Программа её не примет и не удалит.

## Что решить при приёмке

Запуск не включён в сборку. Если положить его в `main` из комплекта №1029, `--check-unpacked` откажет из-за лишнего файла. Нужен новый состав комплекта со своими SHA. Движок закреплён в `training_start.py` по 35 модулям, при его смене pin нужно обновить.

| Файл | SHA-256 |
|---|---|
| `training_start.py` | `86502d0165ec8db30ebca258d6e048969155653247cc639362642eb5a9070b2e` |
| `test_training_start.py` | `4f57b4d965053f71a846cc805a383ea92413af7f9a46ff2abc7964f73657dbe2` |

## Кандидат

Извлечь: `sed -n '/^```diff$/,/^```$/p' ОТВЕТ.md | sed '1d;$d' > c.diff`, затем `git apply --index c.diff` на базе.

```diff
diff --git a/tools/scout-ui/test_training_start.py b/tools/scout-ui/test_training_start.py
new file mode 100644
index 0000000..849196c
--- /dev/null
+++ b/tools/scout-ui/test_training_start.py
@@ -0,0 +1,445 @@
+"""ENOT_SAMPLE=folder made by sample_kit.py [ENOT_READER=folder] python3 -B -m unittest -v test_training_start
+
+Synthetic data only. HOME is a temporary folder; its Enot-M1-v01 is made here by the engine itself.
+"""
+import json, os, shutil, subprocess, sys, tempfile, unittest
+from hashlib import sha256
+from pathlib import Path
+from unittest.mock import patch
+
+HERE = Path(__file__).resolve().parent
+sys.path.insert(0, str(HERE))
+import training_start as t
+
+app = t.engine()
+SAMPLE, READER = (os.environ.get(x) for x in ('ENOT_SAMPLE', 'ENOT_READER'))
+EVENTS = []         # every path that Python opens, lists, creates or removes while a test records
+LIVE = [False]
+
+
+def hook(event, args):
+    if LIVE[0] and (event == 'open' or event.startswith(('os.', 'shutil.', 'tempfile.'))):
+        EVENTS.append((event, [os.fsdecode(a) for a in args[:2] if isinstance(a, (str, bytes, os.PathLike))]))
+
+
+sys.addaudithook(hook)
+
+
+def tree(folder):
+    """Names, bytes, kind, inode, times: also shows a file that was rewritten with the same bytes."""
+    rows = []
+    for p in (folder, *sorted(folder.rglob('*'))):
+        s = p.lstat()
+        rows.append([str(p), s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
+                     sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else None])
+    return sha256(json.dumps(rows).encode()).hexdigest()
+
+
+class Person:
+    def __init__(self, action, folder=None, agree=True, during=None):
+        self.answers, self.shown, self.said, self.during = (action, folder, agree), [], [], during
+    def action(self): return self.answers[0]
+    def folder(self, action): return None if self.answers[1] is None else str(self.answers[1])
+    def agree(self, text):
+        self.said.append(text)
+        self.during and self.during()
+        return self.answers[2]
+    def show(self, app, store, path): self.shown.append((store, path))
+    def refuse(self, text): self.said.append(text)
+
+
+class Base(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        cls.tmp = tempfile.TemporaryDirectory()
+        cls.top = Path(cls.tmp.name).resolve()
+        cls.home = cls.top / 'user'
+        cls.main = cls.home / 'Enot-M1-v01'
+        cls.home.mkdir()
+        own = app.Episodes(cls.main)
+        cls.foreign = own.new()
+        own.reveal(cls.foreign)
+        cls.sample = cls.top / 'sample'
+        cls.reader = cls.top / 'reader'
+        shutil.copytree(SAMPLE, cls.sample)
+        shutil.copytree(READER, cls.reader)
+        cls.archive = cls.top / 'archive'       # an archive root that carries no sign of its own
+        (cls.archive / 'inner').mkdir(parents=True)
+        (cls.archive / 'kit.zip').write_bytes(b'not a real archive')
+        cls.fixed = (cls.main, cls.sample, cls.reader, cls.archive)
+        cls.env = patch.dict(os.environ, HOME=str(cls.home), USERPROFILE=str(cls.home))
+        cls.env.start()
+
+    @classmethod
+    def tearDownClass(cls):
+        cls.env.stop()
+        cls.tmp.cleanup()
+
+    def setUp(self):
+        self.before = [tree(x) for x in self.fixed]
+        self.work = Path(tempfile.mkdtemp(dir=self.top))
+
+    def tearDown(self):
+        self.assertEqual([tree(x) for x in self.fixed], self.before, 'main, sample, reader or archive changed')
+
+    def run_as(self, person):
+        EVENTS.clear()
+        LIVE[0] = True
+        try:
+            with patch('sys.stderr'):
+                code = t.main(person, protect=[self.archive])
+        finally:
+            LIVE[0] = False
+        return code
+
+    def refused(self, action, folder, text=None):
+        """Refused, no window, nothing listed or read in it (nor in protected folders), nothing written."""
+        person, there = Person(action, folder), os.path.lexists(str(folder)) if '\0' not in str(folder) else False
+        self.assertEqual(self.run_as(person), 2, folder)
+        self.assertFalse(person.shown)
+        if text:
+            self.assertIn(text, person.said[-1])
+        self.assertEqual(os.path.lexists(str(folder)) if '\0' not in str(folder) else False, there)
+        self.untouched()
+        return person
+
+    def untouched(self, *extra):
+        for event, paths in EVENTS:
+            for p in paths:
+                p = Path(os.path.realpath(p))
+                for x in (*self.fixed, *extra):
+                    self.assertFalse(p == x or x in p.parents, (event, str(p)))
+            self.assertNotIn(event, ('os.mkdir', 'os.rename', 'os.remove', 'os.link', 'os.symlink', 'os.rmdir'))
+
+    def made(self, name='t'):
+        person = Person('new', self.work / name)
+        self.assertEqual(self.run_as(person), 0, person.said)
+        return person.shown[0]
+
+
+class Path_(Base):
+    def test_whole_path_in_separate_processes(self):
+        script = r'''
+import sys, json
+sys.path.insert(0, sys.argv[1])
+import training_start as t
+from unittest.mock import patch
+step, folder, name = sys.argv[2:]
+future = AssertionError('future touched')
+class P:
+    def action(self): return 'new' if step == 'create' else 'open'
+    def folder(self, a): return folder
+    def agree(self, text): return folder in text
+    def refuse(self, text): print(text)
+    def show(self, app, s, path):
+        global out
+        if step == 'create':
+            out = s.names()
+        elif step == 'plan':
+            with patch.object(app.case, 'reveal', side_effect=future), patch.object(app.case, '_world', side_effect=future):
+                n = s.new(); pin, result, _, report = s.read(n)
+            out = [n, pin, result, report, s.names()]
+        elif step == 'again':
+            with patch.object(app.case, 'reveal', side_effect=future):
+                pin, result, _, report = s.read(name)
+            out = [name, pin, result, [report['single_case']['values'][r]['net'] for r in ('local', 'A', 'B')] if report else None, s.names()]
+        else:
+            pin = s.read(name)[0]; out = s.reveal(name, expected_pin=pin)
+out = None
+code = t.main(P())
+print(json.dumps([code, out]))
+'''
+        folder = self.work / 'Моя тренировка'
+        def go(step, name='-'):
+            done = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(HERE), step, str(folder), name],
+                                  capture_output=True, text=True, cwd=self.work)
+            self.assertEqual(done.returncode, 0, done.stderr)
+            code, out = json.loads(done.stdout.splitlines()[-1])
+            self.assertEqual(code, 0, done.stdout)
+            return out
+        self.assertEqual(go('create'), [])
+        name, pin, result, report, names = go('plan')
+        self.assertEqual((result, report, names), (None, None, [name]))
+        history = folder / t.HISTORY
+        self.assertFalse((history / 'sessions' / name / 'outcome').exists() or (history / 'disclosures').exists())
+        self.assertEqual(go('again', name), [name, pin, None, None, [name]])
+        got = go('reveal', name)
+        still = tree(folder)
+        self.assertEqual(go('again', name), [name, pin, got, [6, -7, 0], [name]])
+        self.assertEqual(tree(folder), still, 'a second reading wrote something')
+        self.assertNotEqual(name, self.foreign)
+
+    def test_writes_stay_inside_and_nothing_foreign_is_read(self):
+        store, path = self.made()
+        EVENTS.clear()
+        LIVE[0] = True
+        try:
+            name = store.new()
+            store.reveal(name)
+            store.read(name)
+        finally:
+            LIVE[0] = False
+        seen = 0
+        for event, paths in EVENTS:
+            for p in map(Path, paths):
+                self.assertFalse(any(p == x or x in p.parents for x in self.fixed), (event, p))
+                if event in ('os.mkdir', 'os.rename', 'os.link', 'os.remove', 'os.rmdir') and p.is_absolute():
+                    seen += 1       # relative names come from cleanup by folder descriptor
+                    self.assertIn(path, p.parents, event)
+        self.assertGreater(seen, 10)
+
+    def test_system_temp_inside_the_usual_folder(self):
+        """The engine's reveal asks for a temporary folder without naming a place, so the system one is used."""
+        for place in (self.main / 'sessions', self.sample):
+            with patch.object(tempfile, 'tempdir', None), patch.dict(os.environ, dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), str(place))):
+                store, path = self.made('t-' + place.name)
+                store.reveal(store.new())
+                self.assertIsNone(tempfile.tempdir)
+        self.assertEqual([tree(x) for x in self.fixed], self.before)
+        self.assertEqual(list((path / t.TEMP).iterdir()), [])
+
+    def test_the_usual_folder_need_not_exist_and_is_not_created(self):
+        empty = self.work / 'other'
+        empty.mkdir()
+        with patch.dict(os.environ, HOME=str(empty), USERPROFILE=str(empty)):
+            store, _ = self.made()
+            store.new()
+            self.refused('new', empty / 'Enot-M1-v01', 'основная')
+        self.assertEqual(list(empty.iterdir()), [])
+
+
+class Cancel(Base):
+    def test_every_cancel(self):
+        _, old = self.made('old')
+        kept = tree(self.work)
+        for person in (Person(None), Person('new'), Person('open'), Person('new', self.work / 'x', None),
+                       Person('new', self.work / 'x', False), Person('open', old, False), Person('open', old, 'yes')):
+            self.assertEqual(self.run_as(person), 1)
+            self.assertFalse(person.shown)
+            self.untouched()
+        self.assertEqual(tree(self.work), kept)
+
+    def test_agreement_names_the_exact_folder(self):
+        person = Person('new', self.work / 'x', False)
+        self.run_as(person)
+        self.assertIn(str(self.work / 'x'), person.said[0])
+
+    def test_never_starts_the_usual_program(self):
+        with patch.object(app, 'main', side_effect=AssertionError('fallback')):
+            self.refused('open', self.main)
+            self.assertEqual(self.run_as(Person(None)), 1)
+
+
+class Wrong(Base):
+    def test_protected_roots_and_inside_them(self):
+        roots = [self.main, self.sample, self.sample / 'Учебная история', self.sample / 'Контрпример', self.reader, self.archive, HERE]
+        for root in roots:
+            for action, folder in (('new', root), ('open', root), ('new', root / 'новая'), ('open', root / 'sessions')):
+                with self.subTest(action=action, folder=str(folder)):
+                    self.refused(action, folder)
+
+    def test_protected_root_inside_the_chosen_folder(self):
+        for folder in (self.home, self.top):
+            for action in ('new', 'open'):
+                self.refused(action, folder)
+        # A valid training folder that later came to hold a protected one, at any depth.
+        _, path = self.made()
+        deep = path / t.HISTORY / 'sessions' / 'x'
+        deep.mkdir(parents=True)
+        with patch.dict(os.environ, HOME=str(deep), USERPROFILE=str(deep)):
+            self.refused('open', path, 'вложена')
+        with patch.object(self, 'archive', deep):
+            self.refused('open', path, 'вложена')
+
+    def test_names_that_mean_the_usual_folder(self):
+        for name in ('enot-m1-V01', 'Enot-M1-v01.', 'Enot-M1-v01 ', 'Ｅnot-M1-v01', 'x:y', 'x.'):
+            self.refused('new', self.work / name)
+        for name in ('', ' ', 'relative', '/', '//host/share/x', '\\\\host\\share', 'a\0b', f'{self.work}/../x'):
+            self.refused('new', name)
+            self.refused('open', name)
+
+    def test_links(self):
+        _, path = self.made()
+        for n, target in enumerate((self.main, self.sample, self.reader, path, self.work)):
+            link = self.work / f'link{n}'
+            link.symlink_to(target)
+            self.refused('open', link)
+            self.refused('new', link)
+            self.refused('new', link / 'x')
+        dangling = self.work / 'dangling'
+        dangling.symlink_to(self.work / 'nothing')
+        self.refused('new', dangling)
+
+    def test_usual_folder_that_is_a_link(self):
+        store, path = self.made()
+        for target, choice, action in ((path, path, 'open'), (path / t.HISTORY, path, 'open'),
+                                       (self.work / 'real', self.work / 'real' / 'x', 'new'), (self.work / 'real', self.work / 'real', 'new')):
+            home = Path(tempfile.mkdtemp(dir=self.work))
+            if target.name == 'real' and choice != target:
+                target.mkdir()
+            elif target.name == 'real':
+                target.rmdir()
+            (home / 'Enot-M1-v01').symlink_to(target)
+            with patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home)):
+                self.refused(action, choice, 'вложена')
+
+    def test_junction_flag_on_old_python(self):
+        """Simulated: Path.is_junction is absent before 3.12, only the attribute of lstat tells."""
+        _, path = self.made()
+        real = Path.lstat
+        class Reparse:
+            def __init__(self, st): self.st = st
+            def __getattr__(self, k): return 0x400 if k == 'st_file_attributes' else getattr(self.st, k)
+        for bad in (path, path.parent, path / t.HISTORY, path / t.TEMP, path / t.MARK):
+            with patch.object(Path, 'lstat', lambda p, bad=bad: Reparse(real(p)) if p == bad else real(p)):
+                self.refused('open', path)
+
+    def test_same_folder_under_another_name(self):
+        """A bind mount has no link flag at all. Needs root on Linux."""
+        alias = self.work / 'alias'
+        alias.mkdir()
+        if subprocess.run(['mount', '--bind', str(self.archive), str(alias)], capture_output=True).returncode:
+            self.skipTest('no right to mount')
+        try:
+            self.refused('new', alias / 'x', 'вложена')
+            self.refused('new', alias / 'inner' / 'x', 'вложена')
+        finally:
+            subprocess.run(['umount', str(alias)], check=True)
+
+    def test_marks(self):
+        store, path = self.made()
+        store.new()
+        plain = self.work / 'plain'
+        plain.mkdir()
+        (plain / 'письмо.txt').write_text('x')
+        self.refused('open', plain, 'нет отметки')
+        self.assertFalse([e for e in EVENTS if e[0] in ('os.listdir', 'os.scandir') and str(plain) in e[1]], 'unmarked folder was listed')
+        moved = self.work / 'copy'
+        shutil.copytree(path, moved)
+        self.refused('open', moved, 'перенесена')
+        good = (path / t.MARK).read_bytes()
+        for raw in (b'', b'{}', good + b' ', good.replace(b'true', b'false'), good * 9, good.replace(b'"id": "', b'"id": "g')):
+            (path / t.MARK).write_bytes(raw)
+            self.refused('open', path, 'тметка')
+        (path / t.MARK).unlink()
+        spare = self.work / 'mark'
+        spare.write_bytes(good)
+        for make in (os.symlink, os.link):
+            make(spare, path / t.MARK)
+            self.refused('open', path, 'подменена')
+            (path / t.MARK).unlink()
+        (path / t.MARK).write_bytes(good)
+        self.assertEqual(self.run_as(Person('open', path)), 0)
+
+    def test_mark_planted_into_the_usual_folder_and_the_sample(self):
+        for source in (self.main, self.sample):
+            copy = self.work / source.name.replace('Enot-M1-v01', 'renamed')
+            shutil.copytree(source, copy)
+            (copy / t.MARK).write_bytes(t.seal(copy, 'a' * 32))
+            (copy / t.HISTORY).mkdir()
+            self.refused('open', copy)
+
+    def test_foreign_content_and_nested_training(self):
+        _, path = self.made()
+        self.refused('new', path)
+        self.refused('new', path / 'x', 'другая тренировка')
+        self.refused('new', path / t.HISTORY / 'x', 'другая тренировка')
+        for bad in (path / 'x', path / t.HISTORY / 'x', path / t.HISTORY / 'sessions'):
+            bad.write_text('x')
+            self.refused('open', path)
+            bad.unlink()
+            bad.symlink_to(self.main / 'sessions')
+            self.refused('open', path)
+            bad.unlink()
+        (path / t.HISTORY / 'desktop.ini').write_text('x')
+        (path / t.HISTORY / '.receipt-left').mkdir()
+        self.assertEqual(self.run_as(Person('open', path)), 0)
+
+    def test_unfinished_creation_is_not_accepted(self):
+        folder = self.work / 'x'
+        with patch('os.fsync', side_effect=OSError('disk')), patch.object(t, 'seal', return_value=b'half'):
+            person = Person('new', folder)
+            self.assertEqual(self.run_as(person), 2)
+        self.assertFalse(person.shown)
+        self.refused('open', folder)
+        self.refused('new', folder)
+
+
+class Swap(Base):
+    def test_between_agreement_and_creation(self):
+        for n, make in enumerate((lambda p: p.mkdir(), lambda p: p.symlink_to(self.main), lambda p: p.write_text('x'))):
+            path = self.work / str(n)
+            person = Person('new', path, during=lambda: make(path))
+            self.assertEqual(self.run_as(person), 2)
+            self.assertFalse(person.shown)
+
+    def test_while_the_window_is_open(self):
+        for part in ('', t.TEMP, t.HISTORY, t.HISTORY + '/sessions'):
+            for target in (self.main, self.main / 'sessions', self.sample / 'Учебная история'):
+                with self.subTest(part=part, target=str(target)):
+                    store, path = self.made(f'{part.count("/")}{len(part)}{target.name}')
+                    name = store.new()
+                    victim = path / part if part else path
+                    victim.rename(self.work / f'away-{victim.name}-{os.urandom(3).hex()}')
+                    victim.symlink_to(target)
+                    EVENTS.clear()
+                    LIVE[0] = True
+                    try:
+                        for action in (store.names, store.new, lambda: store.read(name), lambda: store.read(self.foreign), lambda: store.reveal(name)):
+                            self.assertRaises(ValueError, action)
+                    finally:
+                        LIVE[0] = False
+                    self.untouched()
+
+    def test_replaced_during_a_reading(self):
+        store, path = self.made()
+        name = store.new()
+        view = app.case.view
+        def swap(*a, **k):
+            out = view(*a, **k)
+            if not (path / 'x').exists():
+                (path / 'x').write_text('x')
+            return out
+        with patch.object(app.case, 'view', swap):
+            self.assertRaises(ValueError, store.read, name)
+
+    def test_changed_program(self):
+        root = self.work / 'kit'
+        shutil.copytree(HERE.parent, root / 'tools', ignore=shutil.ignore_patterns('__pycache__'))
+        def run():
+            code = ('import sys; sys.path.insert(0, sys.argv[1]); import training_start as t\n'
+                    'class P:\n def action(s): print("asked")\nraise SystemExit(t.main(P()))')
+            return subprocess.run([sys.executable, '-I', '-B', '-c', code, str(root / 'tools/scout-ui')], capture_output=True, text=True)
+        self.assertEqual((run().returncode, run().stdout), (1, 'asked\n'))
+        for name in ('enot-eval/case_desktop.py', 'brain02/journal.py', 'scout-ui/history_catalog.py', 'scout-ui/manifest_check.py'):
+            path = root / 'tools' / name
+            raw = path.read_bytes()
+            path.write_bytes(raw + b'\n')
+            done = run()
+            self.assertEqual((done.returncode, done.stdout), (2, ''), name)
+            path.write_bytes(raw)
+
+
+class Screen(Base):
+    def test_words_and_comparison(self):
+        """The window class without Tk: only the two methods that differ from the original."""
+        _, path = self.made()
+        made = object.__new__(t.window(app, path))
+        words = []
+        class Label:
+            def pack(self, **k): pass
+        with patch.object(app.Window, 'label', lambda self, parent, value, *a, **k: words.append(value) or Label()), \
+             patch.object(app.Window, 'clear', lambda self: None):
+            made.body = None
+            app.Window.error(made, index=True)
+            EVENTS.clear()
+            LIVE[0] = True
+            made.compare_copy('x', 'y', 'z')
+            LIVE[0] = False
+        self.assertIn(path.name, words[1])
+        self.assertNotIn('Enot-M1-v01', ' '.join(words))
+        self.assertEqual(EVENTS, [])
+
+
+if __name__ == '__main__':
+    unittest.main()
diff --git a/tools/scout-ui/training_start.py b/tools/scout-ui/training_start.py
new file mode 100644
index 0000000..8da7824
--- /dev/null
+++ b/tools/scout-ui/training_start.py
@@ -0,0 +1,310 @@
+"""Isolated start of the writing window: a separate training profile, never the usual one.
+
+py -3 -I -B training_start.py            asks everything, nothing is guessed or remembered
+
+A profile is a folder made here: ENOT-TRAINING.json, «История», the home of the engine's own Episodes, and Temp.
+The engine's reveal uses the system temporary folder, which may lie anywhere; here it is always the profile's Temp.
+A folder without a valid mark is refused before anything inside it is listed or read. There is no default folder
+and no fallback: any cancel or refusal ends the program without opening the window.
+The engine is not changed. Its bytes are pinned below; another engine needs another copy of this file.
+Exit code 0: the window was shown. 1: cancelled by the person. 2: refused.
+Not a defence against a hostile concurrent writer: the folder is checked around each action, not locked.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Тренировка не открыта. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import json, os, re, tempfile, types, unicodedata, uuid
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+PINNED = {'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
+          'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
+ENGINE = 'c0d2e925d0c8dfe9ea95052560dd6fc4c431e5ac3116b0c0b700f8b87f34ffde'     # every module of the main package
+FORMAT, MARK, HISTORY, TEMP, USUAL = 'enot-scout-training/1', 'ENOT-TRAINING.json', 'История', 'Temp', 'Enot-M1-v01'
+SECTIONS = {'sessions', 'receipts', 'disclosures'}
+SYSTEM = {'desktop.ini', 'thumbs.db', '.ds_store'}
+# What a folder or any folder above it must not contain. Only presence is looked at, never contents.
+SIGNS = {'sessions': 'записи Енота', 'receipts': 'записи Енота', 'disclosures': 'записи Енота',
+         'SAMPLE.json': 'учебный образец', 'HANDOFF.json': 'распакованный комплект', 'BUNDLE.json': 'распакованный набор',
+         'tools/enot-eval': 'программа или комплект чтения', 'tools/brain02': 'программа или комплект чтения'}
+AGREE = '''УЧЕБНАЯ ТРЕНИРОВКА. Все цены придуманы, сделок нет.
+
+{what}
+{path}
+
+Программа будет записывать планы и раскрытые исходы только сюда.
+Основная папка Enot-M1-v01 и переносной образец не читаются и не меняются.
+Продолжить?'''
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
+def load(name):
+    path = HERE / name
+    raw = path.read_bytes() if path.is_file() and not path.is_symlink() else b''
+    need(sha256(raw).hexdigest() == PINNED[name], f'Файл программы отсутствует или изменён: {name}')
+    made = types.ModuleType(name[:-3])
+    made.__file__ = str(path)
+    exec(compile(raw, made.__file__, 'exec'), made.__dict__)
+    return made
+
+
+def engine():
+    """The unchanged engine beside this file (package) or in the repository."""
+    sys.dont_write_bytecode = True
+    names = sorted(load('manifest_check.py').module_paths())
+    root = next((x for x in (HERE, HERE.parent.parent) if (x / 'tools/enot-eval/case_desktop.py').is_file()), None)
+    need(root, 'Рядом нет программы «Разведчик»')
+    try:
+        rows = [[x, sha256((root / x).read_bytes()).hexdigest()] for x in names]
+    except OSError:
+        rows = None
+    need(sha256(json.dumps(rows).encode()).hexdigest() == ENGINE, 'Файлы «Разведчика» отсутствуют или другой версии')
+    sys.path.insert(0, str(root / 'tools' / 'enot-eval'))
+    import case_desktop
+    need(Path(case_desktop.__file__).resolve() == (root / 'tools/enot-eval/case_desktop.py').resolve(), 'Загружена другая программа')
+    return case_desktop
+
+
+def usual():
+    try:
+        return Path.home().absolute() / USUAL
+    except RuntimeError:
+        raise Refused('Не удалось определить основную папку, поэтому отделить от неё тренировку нельзя') from None
+
+
+def overlap(a, b):
+    """Same folder or one inside the other, by name after links and by identity (another name of one folder)."""
+    a, b = (Path(os.path.normcase(os.path.realpath(x))) for x in (a, b))
+    if a == b or a in b.parents or b in a.parents:
+        return True
+    def ids(path):
+        out = []
+        for p in (path, *path.parents):
+            try:
+                st = p.stat()
+                out.append((st.st_dev, st.st_ino))
+            except FileNotFoundError:
+                out.append(None)
+        return out
+    x, y = ids(a), ids(b)
+    return x[0] is not None and x[0] in y or y[0] is not None and y[0] in x
+
+
+def seal(path, number):
+    """Bound to its place, so a mark copied into another folder does not turn that folder into a training one."""
+    place = sha256(os.path.normcase(str(path)).encode()).hexdigest()
+    return (json.dumps(dict(format=FORMAT, synthetic=True, id=number, place=place), indent=1) + '\n').encode()
+
+
+class Gate:
+    """Judges one named folder. Opens nothing outside it and nothing inside before its mark is accepted."""
+    def __init__(self, protect=()):
+        self.catalog = load('history_catalog.py')
+        self.protect = [Path(x) for x in protect]
+
+    def real(self, path):
+        try:
+            found = self.catalog.checked_root(path)
+        except (OSError, ValueError):
+            raise Refused('Папка недоступна или путь к ней проходит через ссылку') from None
+        need(os.path.normcase(str(found)) == os.path.normcase(str(path)), 'Нужен прямой полный путь, без ссылок и сокращённых имён')
+        return found
+
+    def outside(self, name):
+        """Rules for a new and for an existing profile alike."""
+        need(isinstance(name, str) and name.strip() and '\0' not in name and not name.startswith(('//', '\\\\')), 'Нужен полный путь на этом компьютере')
+        path = Path(name)
+        need(path.is_absolute() and '..' not in path.parts and len(path.parts) > 1, 'Нужен полный путь на этом компьютере')
+        for part in path.parts[1:]:
+            need(part[-1] not in '. ' and ':' not in part, 'В пути есть имя, которое Windows понимает иначе')
+            need(unicodedata.normalize('NFKC', part).casefold() != USUAL.casefold(), f'Это основная папка {USUAL} или место внутри неё')
+        self.real(path.parent)
+        try:
+            for own in (usual(), HERE, *self.protect):
+                need(not overlap(path, own), 'Папка совпадает с основной, программой или архивной либо вложена')
+            for p in (path, *path.parents):
+                for sign, what in SIGNS.items():
+                    need(not os.path.lexists(p / sign), f'Здесь или выше уже лежит {what}')
+            for p in path.parents:
+                need(not os.path.lexists(p / MARK), 'Здесь или выше уже лежит другая тренировка')
+        except OSError:
+            raise Refused('Не удалось проверить соседние папки') from None
+        return path
+
+    def vacant(self, name):
+        path = self.outside(name)
+        need(not os.path.lexists(path), 'По этому пути уже что-то есть. Для новой тренировки нужно новое имя')
+        return path
+
+    def existing(self, name):
+        """Returns (path, state). State must stay the same while the window is open."""
+        path = self.real(self.outside(name))
+        mark, home = path / MARK, path / HISTORY
+        try:
+            need(os.path.lexists(mark), 'Это не папка тренировки: нет отметки. Содержимое не читалось')
+            st = mark.lstat()
+            need(not self.catalog.linked(mark) and mark.is_file() and st.st_nlink == 1 and st.st_size < 1000, 'Отметка тренировки подменена')
+            raw = mark.read_bytes()
+            found = re.search(rb'"id": "([0-9a-f]{32})"', raw)
+            need(found and raw == seal(path, found[1].decode()), 'Отметка тренировки изменена или перенесена из другой папки')
+            self.real(home)
+            self.real(path / TEMP)
+            for folder, known in ((path, {MARK, HISTORY, TEMP}), (home, SECTIONS)):
+                for item in folder.iterdir():
+                    leftover = folder == home and item.name.startswith(('.probe-', '.receipt-')) and item.is_dir()
+                    need(not self.catalog.linked(item) and (item.name in known or leftover or item.name.lower() in SYSTEM and item.is_file()),
+                         'В папке тренировки есть посторонний файл или ссылка')
+                    need(item.name not in SECTIONS or item.is_dir(), 'Вместо раздела тренировки лежит файл')
+            state = (raw, *((x.stat().st_dev, x.stat().st_ino) for x in (path, home, path / TEMP)))
+        except OSError:
+            raise Refused('Папка тренировки недоступна') from None
+        return path, state
+
+    def create(self, path):
+        """Exclusive. The mark goes last: an interrupted folder is never accepted and never cleaned up here."""
+        path = self.vacant(str(path))
+        try:
+            path.mkdir()
+            self.real(path)
+            (path / HISTORY).mkdir()
+            (path / TEMP).mkdir()
+            with (path / MARK).open('xb') as f:
+                f.write(seal(path, uuid.uuid4().hex))
+                f.flush()
+                os.fsync(f.fileno())
+        except OSError as error:
+            raise Refused(f'Тренировка не создана: {type(error).__name__}. Выберите другое новое имя') from None
+        return self.existing(str(path))
+
+
+def store(app, gate, path, state):
+    """The engine's own Episodes with the gate before and after every action."""
+    def same():
+        try:
+            ok = gate.existing(str(path)) == (path, state)
+        except Refused as error:
+            raise ValueError(str(error)) from None      # the window hides the result on ValueError
+        if not ok:
+            raise ValueError('Training folder was replaced')
+
+    class Training(app.Episodes):
+        def names(self):
+            return around(super().names)
+        def new(self):
+            return around(super().new)
+        def read(self, name):
+            return around(super().read, name)
+        def reveal(self, name, *, expected_pin=None):
+            return around(super().reveal, name, expected_pin=expected_pin)
+
+    def around(action, *args, **named):
+        same()
+        keep, tempfile.tempdir = tempfile.tempdir, str(path / TEMP)
+        try:
+            return action(*args, **named)
+        finally:
+            tempfile.tempdir = keep
+            same()
+    return Training(path / HISTORY)
+
+
+def window(app, path):
+    """The same window; only its words about the usual folder and the comparison with another folder differ."""
+    class Window(app.Window):
+        def __init__(self, root, store):
+            super().__init__(root, store)
+            root.title(f'Енот v0.1 «Разведчик»  /  ТРЕНИРОВКА  /  {path}')
+
+        def label(self, parent, value, *args, **named):
+            return super().label(parent, value.replace(USUAL, path.name) if isinstance(value, str) else value, *args, **named)
+
+        def compare_copy(self, name, pin, result):
+            # The original asks for any folder and reads it, the usual one included.
+            self.clear()
+            self.label(self.body, 'В тренировке сверка с другой папкой отключена. Другие записи не читались.').pack(pady=20)
+    return Window
+
+
+class Ask:
+    """Plain Tk dialogs. Every closed dialog is a cancel."""
+    def __init__(self):
+        import tkinter
+        self.root = tkinter.Tk()
+        self.root.withdraw()
+
+    def action(self):
+        from tkinter import messagebox
+        got = messagebox.askyesnocancel('Енот · тренировка', 'Создать новую тренировку?\n\nДа — новая папка.\nНет — вернуться к прежней.',
+                                        default='cancel', parent=self.root)
+        return {True: 'new', False: 'open'}.get(got)
+
+    def folder(self, action):
+        from tkinter import filedialog, simpledialog
+        title = 'Где создать папку тренировки' if action == 'new' else 'Выберите папку прежней тренировки'
+        got = filedialog.askdirectory(title=title, mustexist=True, parent=self.root)
+        if not got or action != 'new':
+            return got or None
+        name = simpledialog.askstring('Енот · тренировка', 'Имя новой папки', initialvalue='Enot-Training', parent=self.root)
+        if not name:
+            return None
+        need(not set(name) & set('/\\:*?"<>|'), 'Нужно обычное имя новой папки')
+        return str(Path(got) / name)
+
+    def agree(self, text):
+        from tkinter import messagebox
+        return messagebox.askokcancel('Енот · тренировка', text, default='cancel', parent=self.root)
+
+    def show(self, app, store, path):
+        self.root.deiconify()
+        window(app, path)(self.root, store)
+        self.root.mainloop()
+
+    def refuse(self, text):
+        from tkinter import messagebox
+        messagebox.showerror('Енот · тренировка', text, parent=self.root)
+
+
+def main(ask=None, protect=()):
+    say = lambda text: sys.stderr and sys.stderr.write(text + '\n')
+    try:
+        app, gate = engine(), Gate(protect)
+        ask = ask or Ask()
+        action = ask.action()
+        name = ask.folder(action) if action in ('new', 'open') else None
+        if name is None:
+            say('Отменено. Ничего не создано и не открыто.')
+            return 1
+        path, state = (gate.vacant(name), None) if action == 'new' else gate.existing(name)
+        what = 'Будет создана новая папка:' if action == 'new' else 'Будет открыта прежняя тренировка:'
+        if ask.agree(AGREE.format(what=what, path=path)) is not True:
+            say('Отменено. Ничего не создано и не открыто.')
+            return 1
+        if action == 'new':
+            path, state = gate.create(path)
+        ask.show(app, store(app, gate, path, state), path)
+        return 0
+    except (Exception, KeyboardInterrupt) as error:
+        text = f'Тренировка не открыта. {error if isinstance(error, Refused) else "Прервано ошибкой " + type(error).__name__}'
+        say(text)
+        try:
+            ask and ask.refuse(text)
+        except Exception:
+            pass
+        return 2
+
+
+if __name__ == '__main__':
+    raise SystemExit(main())
```

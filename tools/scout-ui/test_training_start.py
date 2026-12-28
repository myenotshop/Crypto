"""ENOT_SAMPLE=folder made by sample_kit.py [ENOT_READER=folder] python3 -B -m unittest -v test_training_start

Synthetic data only. HOME is a temporary folder; its Enot-M1-v01 is made here by the engine itself.
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training_start as t

app = t.engine()
SAMPLE, READER = (os.environ.get(x) for x in ('ENOT_SAMPLE', 'ENOT_READER'))
EVENTS = []         # every path that Python opens, lists, creates or removes while a test records
LIVE = [False]


def hook(event, args):
    if LIVE[0] and (event == 'open' or event.startswith(('os.', 'shutil.', 'tempfile.'))):
        EVENTS.append((event, [os.fsdecode(a) for a in args[:2] if isinstance(a, (str, bytes, os.PathLike))]))


sys.addaudithook(hook)


def tree(folder):
    """Names, bytes, kind, inode, times: also shows a file that was rewritten with the same bytes."""
    rows = []
    for p in (folder, *sorted(folder.rglob('*'))):
        s = p.lstat()
        rows.append([str(p), s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
                     sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else None])
    return sha256(json.dumps(rows).encode()).hexdigest()


class Person:
    def __init__(self, action, folder=None, agree=True, during=None):
        self.answers, self.shown, self.said, self.during = (action, folder, agree), [], [], during
    def action(self): return self.answers[0]
    def folder(self, action): return None if self.answers[1] is None else str(self.answers[1])
    def agree(self, text):
        self.said.append(text)
        self.during and self.during()
        return self.answers[2]
    def show(self, app, store, path): self.shown.append((store, path))
    def refuse(self, text): self.said.append(text)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.tmp.name).resolve()
        cls.home = cls.top / 'user'
        cls.main = cls.home / 'Enot-M1-v01'
        cls.home.mkdir()
        own = app.Episodes(cls.main)
        cls.foreign = own.new()
        own.reveal(cls.foreign)
        cls.sample = cls.top / 'sample'
        cls.reader = cls.top / 'reader'
        shutil.copytree(SAMPLE, cls.sample)
        shutil.copytree(READER, cls.reader)
        cls.archive = cls.top / 'archive'       # an archive root that carries no sign of its own
        (cls.archive / 'inner').mkdir(parents=True)
        (cls.archive / 'kit.zip').write_bytes(b'not a real archive')
        cls.fixed = (cls.main, cls.sample, cls.reader, cls.archive)
        cls.env = patch.dict(os.environ, HOME=str(cls.home), USERPROFILE=str(cls.home))
        cls.env.start()

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.before = [tree(x) for x in self.fixed]
        self.work = Path(tempfile.mkdtemp(dir=self.top))

    def tearDown(self):
        self.assertEqual([tree(x) for x in self.fixed], self.before, 'main, sample, reader or archive changed')

    def run_as(self, person):
        EVENTS.clear()
        LIVE[0] = True
        try:
            with patch('sys.stderr'):
                code = t.main(person, protect=[self.archive])
        finally:
            LIVE[0] = False
        return code

    def refused(self, action, folder, text=None):
        """Refused, no window, nothing listed or read in it (nor in protected folders), nothing written."""
        person, there = Person(action, folder), os.path.lexists(str(folder)) if '\0' not in str(folder) else False
        self.assertEqual(self.run_as(person), 2, folder)
        self.assertFalse(person.shown)
        if text:
            self.assertIn(text, person.said[-1])
        self.assertEqual(os.path.lexists(str(folder)) if '\0' not in str(folder) else False, there)
        self.untouched()
        return person

    def untouched(self, *extra):
        for event, paths in EVENTS:
            for p in paths:
                p = Path(os.path.realpath(p))
                for x in (*self.fixed, *extra):
                    self.assertFalse(p == x or x in p.parents, (event, str(p)))
            self.assertNotIn(event, ('os.mkdir', 'os.rename', 'os.remove', 'os.link', 'os.symlink', 'os.rmdir'))

    def made(self, name='t'):
        person = Person('new', self.work / name)
        self.assertEqual(self.run_as(person), 0, person.said)
        return person.shown[0]


class Path_(Base):
    def test_whole_path_in_separate_processes(self):
        script = r'''
import sys, json
sys.path.insert(0, sys.argv[1])
import training_start as t
from unittest.mock import patch
step, folder, name = sys.argv[2:]
future = AssertionError('future touched')
class P:
    def action(self): return 'new' if step == 'create' else 'open'
    def folder(self, a): return folder
    def agree(self, text): return folder in text
    def refuse(self, text): print(text)
    def show(self, app, s, path):
        global out
        if step == 'create':
            out = s.names()
        elif step == 'plan':
            with patch.object(app.case, 'reveal', side_effect=future), patch.object(app.case, '_world', side_effect=future):
                n = s.new(); pin, result, _, report = s.read(n)
            out = [n, pin, result, report, s.names()]
        elif step == 'again':
            with patch.object(app.case, 'reveal', side_effect=future):
                pin, result, _, report = s.read(name)
            out = [name, pin, result, [report['single_case']['values'][r]['net'] for r in ('local', 'A', 'B')] if report else None, s.names()]
        else:
            pin = s.read(name)[0]; out = s.reveal(name, expected_pin=pin)
out = None
code = t.main(P())
print(json.dumps([code, out]))
'''
        folder = self.work / 'Моя тренировка'
        def go(step, name='-'):
            done = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(HERE), step, str(folder), name],
                                  capture_output=True, text=True, cwd=self.work)
            self.assertEqual(done.returncode, 0, done.stderr)
            code, out = json.loads(done.stdout.splitlines()[-1])
            self.assertEqual(code, 0, done.stdout)
            return out
        self.assertEqual(go('create'), [])
        name, pin, result, report, names = go('plan')
        self.assertEqual((result, report, names), (None, None, [name]))
        history = folder / t.HISTORY
        self.assertFalse((history / 'sessions' / name / 'outcome').exists() or (history / 'disclosures').exists())
        self.assertEqual(go('again', name), [name, pin, None, None, [name]])
        got = go('reveal', name)
        still = tree(folder)
        self.assertEqual(go('again', name), [name, pin, got, [6, -7, 0], [name]])
        self.assertEqual(tree(folder), still, 'a second reading wrote something')
        self.assertNotEqual(name, self.foreign)

    def test_writes_stay_inside_and_nothing_foreign_is_read(self):
        store, path = self.made()
        EVENTS.clear()
        LIVE[0] = True
        try:
            name = store.new()
            store.reveal(name)
            store.read(name)
        finally:
            LIVE[0] = False
        seen = 0
        for event, paths in EVENTS:
            for p in map(Path, paths):
                self.assertFalse(any(p == x or x in p.parents for x in self.fixed), (event, p))
                if event in ('os.mkdir', 'os.rename', 'os.link', 'os.remove', 'os.rmdir') and p.is_absolute():
                    seen += 1       # relative names come from cleanup by folder descriptor
                    self.assertIn(path, p.parents, event)
        self.assertGreater(seen, 10)

    def test_system_temp_inside_the_usual_folder(self):
        """The engine's reveal asks for a temporary folder without naming a place, so the system one is used."""
        for place in (self.main / 'sessions', self.sample):
            with patch.object(tempfile, 'tempdir', None), patch.dict(os.environ, dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), str(place))):
                store, path = self.made('t-' + place.name)
                store.reveal(store.new())
                self.assertIsNone(tempfile.tempdir)
        self.assertEqual([tree(x) for x in self.fixed], self.before)
        self.assertEqual(list((path / t.TEMP).iterdir()), [])

    def test_the_usual_folder_need_not_exist_and_is_not_created(self):
        empty = self.work / 'other'
        empty.mkdir()
        with patch.dict(os.environ, HOME=str(empty), USERPROFILE=str(empty)):
            store, _ = self.made()
            store.new()
            self.refused('new', empty / 'Enot-M1-v01', 'основная')
        self.assertEqual(list(empty.iterdir()), [])


class Cancel(Base):
    def test_every_cancel(self):
        _, old = self.made('old')
        kept = tree(self.work)
        for person in (Person(None), Person('new'), Person('open'), Person('new', self.work / 'x', None),
                       Person('new', self.work / 'x', False), Person('open', old, False), Person('open', old, 'yes')):
            self.assertEqual(self.run_as(person), 1)
            self.assertFalse(person.shown)
            self.untouched()
        self.assertEqual(tree(self.work), kept)

    def test_agreement_names_the_exact_folder(self):
        person = Person('new', self.work / 'x', False)
        self.run_as(person)
        self.assertIn(str(self.work / 'x'), person.said[0])

    def test_never_starts_the_usual_program(self):
        with patch.object(app, 'main', side_effect=AssertionError('fallback')):
            self.refused('open', self.main)
            self.assertEqual(self.run_as(Person(None)), 1)


class Wrong(Base):
    def test_protected_roots_and_inside_them(self):
        roots = [self.main, self.sample, self.sample / 'Учебная история', self.sample / 'Контрпример', self.reader, self.archive, HERE]
        for root in roots:
            for action, folder in (('new', root), ('open', root), ('new', root / 'новая'), ('open', root / 'sessions')):
                with self.subTest(action=action, folder=str(folder)):
                    self.refused(action, folder)

    def test_protected_root_inside_the_chosen_folder(self):
        for folder in (self.home, self.top):
            for action in ('new', 'open'):
                self.refused(action, folder)
        # A valid training folder that later came to hold a protected one, at any depth.
        _, path = self.made()
        deep = path / t.HISTORY / 'sessions' / 'x'
        deep.mkdir(parents=True)
        with patch.dict(os.environ, HOME=str(deep), USERPROFILE=str(deep)):
            self.refused('open', path, 'вложена')
        with patch.object(self, 'archive', deep):
            self.refused('open', path, 'вложена')

    def test_names_that_mean_the_usual_folder(self):
        for name in ('enot-m1-V01', 'Enot-M1-v01.', 'Enot-M1-v01 ', 'Ｅnot-M1-v01', 'x:y', 'x.'):
            self.refused('new', self.work / name)
        for name in ('', ' ', 'relative', '/', '//host/share/x', '\\\\host\\share', 'a\0b', f'{self.work}/../x'):
            self.refused('new', name)
            self.refused('open', name)

    def test_links(self):
        _, path = self.made()
        for n, target in enumerate((self.main, self.sample, self.reader, path, self.work)):
            link = self.work / f'link{n}'
            link.symlink_to(target)
            self.refused('open', link)
            self.refused('new', link)
            self.refused('new', link / 'x')
        dangling = self.work / 'dangling'
        dangling.symlink_to(self.work / 'nothing')
        self.refused('new', dangling)

    def test_usual_folder_that_is_a_link(self):
        store, path = self.made()
        for target, choice, action in ((path, path, 'open'), (path / t.HISTORY, path, 'open'),
                                       (self.work / 'real', self.work / 'real' / 'x', 'new'), (self.work / 'real', self.work / 'real', 'new')):
            home = Path(tempfile.mkdtemp(dir=self.work))
            if target.name == 'real' and choice != target:
                target.mkdir()
            elif target.name == 'real':
                target.rmdir()
            (home / 'Enot-M1-v01').symlink_to(target)
            with patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home)):
                self.refused(action, choice, 'вложена')

    def test_junction_flag_on_old_python(self):
        """Simulated: Path.is_junction is absent before 3.12, only the attribute of lstat tells."""
        _, path = self.made()
        real = Path.lstat
        class Reparse:
            def __init__(self, st): self.st = st
            def __getattr__(self, k): return 0x400 if k == 'st_file_attributes' else getattr(self.st, k)
        for bad in (path, path.parent, path / t.HISTORY, path / t.TEMP, path / t.MARK):
            with patch.object(Path, 'lstat', lambda p, bad=bad: Reparse(real(p)) if p == bad else real(p)):
                self.refused('open', path)

    def test_same_folder_under_another_name(self):
        """A bind mount has no link flag at all. Needs root on Linux."""
        alias = self.work / 'alias'
        alias.mkdir()
        if subprocess.run(['mount', '--bind', str(self.archive), str(alias)], capture_output=True).returncode:
            self.skipTest('no right to mount')
        try:
            self.refused('new', alias / 'x', 'вложена')
            self.refused('new', alias / 'inner' / 'x', 'вложена')
        finally:
            subprocess.run(['umount', str(alias)], check=True)

    def test_marks(self):
        store, path = self.made()
        store.new()
        plain = self.work / 'plain'
        plain.mkdir()
        (plain / 'письмо.txt').write_text('x')
        self.refused('open', plain, 'нет отметки')
        self.assertFalse([e for e in EVENTS if e[0] in ('os.listdir', 'os.scandir') and str(plain) in e[1]], 'unmarked folder was listed')
        moved = self.work / 'copy'
        shutil.copytree(path, moved)
        self.refused('open', moved, 'перенесена')
        good = (path / t.MARK).read_bytes()
        for raw in (b'', b'{}', good + b' ', good.replace(b'true', b'false'), good * 9, good.replace(b'"id": "', b'"id": "g')):
            (path / t.MARK).write_bytes(raw)
            self.refused('open', path, 'тметка')
        (path / t.MARK).unlink()
        spare = self.work / 'mark'
        spare.write_bytes(good)
        for make in (os.symlink, os.link):
            make(spare, path / t.MARK)
            self.refused('open', path, 'подменена')
            (path / t.MARK).unlink()
        (path / t.MARK).write_bytes(good)
        self.assertEqual(self.run_as(Person('open', path)), 0)

    def test_mark_planted_into_the_usual_folder_and_the_sample(self):
        for source in (self.main, self.sample):
            copy = self.work / source.name.replace('Enot-M1-v01', 'renamed')
            shutil.copytree(source, copy)
            (copy / t.MARK).write_bytes(t.seal(copy, 'a' * 32))
            (copy / t.HISTORY).mkdir()
            self.refused('open', copy)

    def test_foreign_content_and_nested_training(self):
        _, path = self.made()
        self.refused('new', path)
        self.refused('new', path / 'x', 'другая тренировка')
        self.refused('new', path / t.HISTORY / 'x', 'другая тренировка')
        for bad in (path / 'x', path / t.HISTORY / 'x', path / t.HISTORY / 'sessions'):
            bad.write_text('x')
            self.refused('open', path)
            bad.unlink()
            bad.symlink_to(self.main / 'sessions')
            self.refused('open', path)
            bad.unlink()
        (path / t.HISTORY / 'desktop.ini').write_text('x')
        (path / t.HISTORY / '.receipt-left').mkdir()
        self.assertEqual(self.run_as(Person('open', path)), 0)

    def test_unfinished_creation_is_not_accepted(self):
        folder = self.work / 'x'
        with patch('os.fsync', side_effect=OSError('disk')), patch.object(t, 'seal', return_value=b'half'):
            person = Person('new', folder)
            self.assertEqual(self.run_as(person), 2)
        self.assertFalse(person.shown)
        self.refused('open', folder)
        self.refused('new', folder)


class Swap(Base):
    def test_between_agreement_and_creation(self):
        for n, make in enumerate((lambda p: p.mkdir(), lambda p: p.symlink_to(self.main), lambda p: p.write_text('x'))):
            path = self.work / str(n)
            person = Person('new', path, during=lambda: make(path))
            self.assertEqual(self.run_as(person), 2)
            self.assertFalse(person.shown)

    def test_while_the_window_is_open(self):
        for part in ('', t.TEMP, t.HISTORY, t.HISTORY + '/sessions'):
            for target in (self.main, self.main / 'sessions', self.sample / 'Учебная история'):
                with self.subTest(part=part, target=str(target)):
                    store, path = self.made(f'{part.count("/")}{len(part)}{target.name}')
                    name = store.new()
                    victim = path / part if part else path
                    victim.rename(self.work / f'away-{victim.name}-{os.urandom(3).hex()}')
                    victim.symlink_to(target)
                    EVENTS.clear()
                    LIVE[0] = True
                    try:
                        for action in (store.names, store.new, lambda: store.read(name), lambda: store.read(self.foreign), lambda: store.reveal(name)):
                            self.assertRaises(ValueError, action)
                    finally:
                        LIVE[0] = False
                    self.untouched()

    def test_replaced_during_a_reading(self):
        store, path = self.made()
        name = store.new()
        view = app.case.view
        def swap(*a, **k):
            out = view(*a, **k)
            if not (path / 'x').exists():
                (path / 'x').write_text('x')
            return out
        with patch.object(app.case, 'view', swap):
            self.assertRaises(ValueError, store.read, name)

    def test_changed_program(self):
        root = self.work / 'kit'
        shutil.copytree(HERE.parent, root / 'tools', ignore=shutil.ignore_patterns('__pycache__'))
        def run():
            code = ('import sys; sys.path.insert(0, sys.argv[1]); import training_start as t\n'
                    'class P:\n def action(s): print("asked")\nraise SystemExit(t.main(P()))')
            return subprocess.run([sys.executable, '-I', '-B', '-c', code, str(root / 'tools/scout-ui')], capture_output=True, text=True)
        self.assertEqual((run().returncode, run().stdout), (1, 'asked\n'))
        for name in ('enot-eval/case_desktop.py', 'brain02/journal.py', 'scout-ui/history_catalog.py', 'scout-ui/manifest_check.py'):
            path = root / 'tools' / name
            raw = path.read_bytes()
            path.write_bytes(raw + b'\n')
            done = run()
            self.assertEqual((done.returncode, done.stdout), (2, ''), name)
            path.write_bytes(raw)


class Screen(Base):
    def test_words_and_comparison(self):
        """The window class without Tk: only the two methods that differ from the original."""
        _, path = self.made()
        made = object.__new__(t.window(app, path))
        words = []
        class Label:
            def pack(self, **k): pass
        with patch.object(app.Window, 'label', lambda self, parent, value, *a, **k: words.append(value) or Label()), \
             patch.object(app.Window, 'clear', lambda self: None):
            made.body = None
            app.Window.error(made, index=True)
            EVENTS.clear()
            LIVE[0] = True
            made.compare_copy('x', 'y', 'z')
            LIVE[0] = False
        self.assertIn(path.name, words[1])
        self.assertNotIn('Enot-M1-v01', ' '.join(words))
        self.assertEqual(EVENTS, [])


class DeepBoundary(Base):
    def test_existing_replaced_during_consent_never_shows_window(self):
        _, path = self.made()
        old = self.work / 'old'
        def replace():
            path.rename(old)
            shutil.copytree(old, path)   # identical valid seal, different directory identities
        person = Person('open', path, during=replace)
        self.assertEqual(self.run_as(person), 2)
        self.assertFalse(person.shown)

    def test_foreign_receipt_hardlink_refused_before_open_or_read(self):
        store, path = self.made()
        name = store.new()
        alias = path / t.HISTORY / 'receipts' / name / 'plan'
        alias.unlink()
        foreign = self.main / 'receipts' / self.foreign / 'plan'
        os.link(foreign, alias)
        self.assertEqual(alias.stat().st_ino, foreign.stat().st_ino)
        # The deliberate setup added a link; measure from this state.
        self.before = [tree(x) for x in self.fixed]
        EVENTS.clear()
        LIVE[0] = True
        try:
            with self.assertRaises(ValueError):
                store.read(name)
        finally:
            LIVE[0] = False
        self.assertFalse(any(event == 'open' and str(alias) in args for event,args in EVENTS),
                         'engine opened a hardlink to the foreign receipt before refusing')
        person = Person('open', path)
        self.assertEqual(self.run_as(person), 2)
        self.assertFalse(person.shown)

    def test_nested_link_never_displays_or_lists_foreign_episode(self):
        store, path = self.made()
        name = store.new()
        alias = path / t.HISTORY / 'sessions' / name / 'plan' / 'foreign'
        alias.symlink_to(self.main / 'sessions', target_is_directory=True)
        person = Person('open', path)
        self.assertEqual(self.run_as(person), 2)
        self.assertFalse(person.shown)
        self.assertFalse(any(event in ('os.listdir','os.scandir') and str(alias) in args
                             for event,args in EVENTS))
        with self.assertRaises(ValueError):
            store.names()

    def test_recovery_internal_hardlinks_are_not_foreign(self):
        store, path = self.made()
        name = store.new()
        original = path / t.HISTORY / 'receipts' / name / 'plan'
        leftover = path / t.HISTORY / '.receipt-left'
        leftover.mkdir()
        os.link(original, leftover / 'receipt')
        person = Person('open', path)
        self.assertEqual(self.run_as(person), 0, person.said)
        self.assertEqual(store.names(), [name])
        self.assertIsNone(store.read(name)[1])


if __name__ == '__main__':
    unittest.main()

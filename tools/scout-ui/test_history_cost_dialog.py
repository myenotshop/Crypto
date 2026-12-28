"""The cost report window: decisions with mocked dialogs, then the real command from a really unpacked ZIP.

python3 -B test_history_cost_dialog.py OLD_KIT NEW_KIT
Synthetic profiles only, no network. The Window tests need Tk and a display, otherwise they are skipped.
"""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
import test_history_cost_report as k    # reads the two kit paths from argv
import package

t = k.t
OLD, NEW, SAME = t.OLD, t.NEW, t.SAME
CALLS = subprocess.run


def state(root):
    """Names, bytes, modes and times of a whole tree."""
    return {str(x.relative_to(root)): (x.lstat().st_mode, x.lstat().st_mtime_ns, x.read_bytes() if x.is_file() else None)
            for x in (root, *root.rglob('*'))}


class Ask:
    """Scripted dialogs. An unexpected dialog fails the test."""
    def __init__(self, *answers):
        self.answers, self.seen = list(answers), []

    def next(self, text):
        self.seen.append(text)
        return self.answers.pop(0)

    folder = confirm = error = next

    def new_file(self, title=''):
        return self.next('new file')


def tk_works():
    try:
        import tkinter
        tkinter.Tk().destroy()
        return True
    except Exception:
        return False


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = cls.root = Path(tmp.name).resolve()
        html = root / 'пример.html'
        html.write_text('<html>synthetic</html>', encoding='utf-8')
        with patch.object(package.subprocess, 'run'):
            package.pack(root / 'release.zip', html, 'test')
        cls.package = root / 'проверенный комплект'
        with zipfile.ZipFile(root / 'release.zip') as z:
            z.extractall(cls.package)
        # Two attempts written by two different readers, in a path with a space and Cyrillic.
        cls.home = root / 'учебный профиль'
        cls.ids = [t.make(sha, root / sha, 'normal/demo') for sha in (OLD, NEW)]
        for sha in (OLD, NEW):
            shutil.copytree(root / sha, cls.home, dirs_exist_ok=True)
        cls.kits = {sha: root / f'комплект чтения {sha[:4]}' for sha in (OLD, NEW)}
        for sha, path in cls.kits.items():
            shutil.copytree(t.KITS[sha], path)
        cls.kits[SAME] = cls.kits[NEW]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.dir = self.tmp / 'папка отчётов'
        self.dir.mkdir()
        self.out = self.dir / 'расходы.html'
        self.d, self.release = self.load(self.package)

    def load(self, kit):
        spec = importlib.util.spec_from_file_location('packaged_dialog', kit / 'history_cost_dialog.py')
        made = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(made)
        return made, made.Release(kit)

    def copy(self):
        kit = Path(tempfile.mkdtemp(dir=self.tmp)) / 'kit'
        shutil.copytree(self.package, kit)
        return kit

    def filled(self, *shas, home=None, out=None, closed=True, release=None):
        c = self.d.Controller(release or self.release, Ask())
        def give(action, *answers, args=()):
            c.ask.answers = list(answers)
            action(*args)
            self.assertEqual(c.ask.answers, [])
        give(c.choose_profile, str(home or self.home), True)
        for sha in shas or (OLD, NEW):
            give(c.add_kit, str(self.kits[sha]), True, args=(sha,))
        give(c.choose_out, str(out or self.out))
        if closed:
            c.attest(True)
        return c

    def go(self, c):
        job = c.begin()
        self.assertIsNotNone(job)
        c.finish(c.work(job))
        return c.status

    def failed(self, status, reason='', files=()):
        self.assertTrue(status.startswith('Успех не подтверждён.'), status)
        self.assertIn(reason, status)
        self.assertNotIn('SHA-256:', status)
        self.assertEqual(sorted(self.dir.iterdir()), sorted(files))


class Decisions(Base):
    def refuse(self, action, reason, *args):
        with self.assertRaisesRegex(self.d.Refused, reason):
            action(*args)

    def test_nothing_starts_by_default_or_after_cancel(self):
        before = [state(x) for x in (self.home, self.package, self.kits[NEW])]
        with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
            c = self.d.Controller(self.release, Ask())
            self.assertFalse(c.closed)
            c.attest(True)
            self.assertIsNone(c.begin())
            for empty in ('', ()):          # both are what Tk returns for a cancel
                c.ask.answers = [empty] * 3
                c.choose_profile(), c.add_kit(NEW), c.choose_out()
            c.ask.answers = [str(self.home), False, str(self.kits[NEW]), False]
            c.choose_profile(), c.add_kit(NEW)
            self.assertEqual((c.profile, c.kits, c.out), (None, {}, None))
            c = self.filled(closed=False)
            self.assertFalse(c.closed)
            self.assertIsNone(c.begin())
            c.attest(True)
            c.attest(False)
            self.assertIsNone(c.begin())
        self.assertEqual(list(self.dir.iterdir()), [])
        self.assertEqual([state(x) for x in (self.home, self.package, self.kits[NEW])], before)

    def test_each_part_is_required(self):
        for part, empty in (('profile', None), ('kits', {}), ('out', None), ('closed', False)):
            with self.subTest(part):
                c = self.filled()
                setattr(c, part, empty)
                self.assertIsNone(c.begin())

    def test_any_change_removes_the_attestation(self):
        for label, change, answers in (
                ('profile', lambda c: c.choose_profile(), [str(self.home), True]),
                ('add', lambda c: c.add_kit(OLD), [str(self.kits[OLD]), True]),
                ('drop', lambda c: c.drop_kit(NEW), []),
                ('out', lambda c: c.choose_out(), [str(self.dir / 'другой.html')])):
            with self.subTest(label):
                c = self.filled(NEW)
                self.assertTrue(c.closed)
                c.ask.answers = answers
                change(c)
                self.assertFalse(c.closed)
                self.assertIsNone(c.begin())

    def test_result_belongs_only_to_previous_selection(self):
        # Simulate a valid receipt; it remains true for the old job, not a new selection.
        for label, change, answers in (
                ('profile', lambda c: c.choose_profile(), [str(self.home), True]),
                ('add', lambda c: c.add_kit(OLD), [str(self.kits[OLD]), True]),
                ('drop', lambda c: c.drop_kit(NEW), []),
                ('out', lambda c: c.choose_out(), [str(self.dir / 'другой.html')])):
            with self.subTest(label):
                self.out.unlink(missing_ok=True)
                c = self.filled(NEW)
                with self.answer():
                    self.assertTrue(self.go(c).startswith('Отчёт создан.'))
                previous = c.status
                c.ask.answers = answers
                change(c)
                self.assertFalse(c.closed)
                # Do not present a prior report as the outcome of the edited selection.
                self.assertNotIn('SHA-256:', c.status)
                self.assertIn('ещё не создавался', c.status)
                self.assertNotEqual(c.status, previous)
                self.assertEqual(self.out.read_bytes(), b'PAGE')
                self.out.unlink()

    def test_worker_start_failure_does_not_lock_window(self):
        # Real controller, real Window.launch method, headless widgets.
        from types import SimpleNamespace
        c = self.filled()
        show = []
        root = SimpleNamespace(after=lambda *a: self.fail('poll was scheduled without a worker'))
        w = SimpleNamespace(c=c, show=lambda: show.append((c.busy, c.closed, c.status)), root=root)
        with patch.object(threading.Thread, 'start', side_effect=RuntimeError("can't start new thread")), \
                patch.object(subprocess, 'run', side_effect=AssertionError('started')):
            self.d.Window.launch(w)
        self.assertFalse(c.busy or c.closed)
        self.assertFalse(c.ready())
        self.assertIn('Успех не подтверждён', c.status)
        self.assertEqual(len(show), 2)
        self.assertFalse(self.out.exists())
        # Retry needs new explicit attestation.
        c.attest(True)
        self.assertTrue(c.ready())

    def test_kits(self):
        c = self.d.Controller(self.release, Ask())
        self.assertEqual(set(self.release.catalog.TRUSTED), {OLD, NEW, SAME})
        for sha in ('f' * 40, NEW[:12], NEW.upper(), ''):
            self.refuse(c.add_kit, 'Неизвестный', sha)
        self.assertEqual(c.ask.seen, [])
        # A wrong folder is refused by its bytes, whatever its name says.
        misnamed = self.tmp / NEW
        shutil.copytree(self.kits[OLD], misnamed)
        for folder in (misnamed, self.tmp):
            c.ask.answers = [str(folder)]
            self.refuse(c.add_kit, 'не соответствуют', NEW)
        for bad in ('relative', str(self.tmp / 'нет')):
            c.ask.answers = [bad]
            self.refuse(c.add_kit, 'полным путём', NEW)
        self.assertEqual(c.kits, {})
        # The exact SHA and path are shown before they are used; no ambiguity for the old reader.
        c.ask = Ask(str(self.kits[OLD]), True)
        c.add_kit(OLD)
        self.assertIn(OLD, c.ask.seen[1])
        self.assertIn(str(self.kits[OLD]), c.ask.seen[1])
        self.assertNotIn('Неоднозначность', c.ask.seen[1])
        self.refuse(c.add_kit, 'уже выбрана', OLD)
        # Two SHA with equal bytes: said for the first one, and again when both are taken.
        c.ask = Ask(str(self.kits[NEW]), True, str(self.kits[NEW]), True)
        c.add_kit(NEW), c.add_kit(SAME)
        self.assertIn(SAME, c.ask.seen[1])
        self.assertNotIn('останутся в отчёте неоднозначными', c.ask.seen[1])
        self.assertIn(NEW, c.ask.seen[3])
        self.assertIn('останутся в отчёте неоднозначными', c.ask.seen[3])
        self.assertEqual(list(c.kits), [OLD, NEW, SAME])

    def test_output_places(self):
        c = self.filled(NEW)
        old = self.dir / 'старый.html'
        old.write_text('OLD')
        kept = c.out
        for name, reason in ((old, 'уже есть'), (self.home / 'x.html', 'внутри'), (self.home / 'sessions/x.html', 'внутри'),
                             (self.package / 'x.html', 'внутри'), (self.kits[NEW] / 'tools/x.html', 'внутри'),
                             (self.dir / 'нет/x.html', 'недоступна'), (self.dir / 'x.txt', 'Имя'),
                             (self.dir / 'NUL.html', 'Имя'), ('x.html', 'полный путь')):
            with self.subTest(name=name):
                c.ask.answers = [str(name)]
                self.refuse(c.choose_out, reason)
                self.assertEqual(c.out, kept)
        self.assertEqual(old.read_text(), 'OLD')

    def test_second_click_and_changes_while_busy(self):
        c = self.filled()
        job = c.begin()
        self.assertIsNone(c.begin())
        for action in (c.choose_profile, c.choose_out, lambda: c.add_kit(SAME), lambda: c.drop_kit(NEW), lambda: c.attest(True)):
            self.refuse(action, 'создаётся')
        with patch.object(subprocess, 'run', side_effect=OSError):
            c.finish(c.work(job))
        self.assertFalse(c.closed)          # a second run needs a new attestation
        self.assertIsNone(c.begin())
        c.attest(True)
        self.assertIsNotNone(c.begin())

    def answer(self, code=0, out=None, err='', write=b'PAGE'):
        """A child that lies in one chosen way."""
        def run(args, **kw):
            self.started = args, kw
            if write is not None:
                self.out.write_bytes(write)
            good = f'Отчёт создан: {self.out}\nSHA-256: {hashlib.sha256(b"PAGE").hexdigest()}\n'
            return subprocess.CompletedProcess(args, code, (good if out is None else out).encode(), err.encode())
        return patch.object(subprocess, 'run', run)

    def test_exact_command(self):
        c = self.filled()
        with self.answer():
            self.assertTrue(self.go(c).startswith('Отчёт создан.'))
        args, options = self.started
        self.assertEqual(args, [sys.executable, '-I', '-B', str(self.package / 'history_cost_report.py'),
                                '--out', str(self.out), '--closed', str(self.home),
                                f'{OLD}={self.kits[OLD]}', f'{NEW}={self.kits[NEW]}'])
        self.assertNotIn('shell', options)

    def test_only_an_exact_receipt_is_success(self):
        page = hashlib.sha256(b'PAGE').hexdigest()
        first = f'Отчёт создан: {self.out}\n'
        for label, kw, reason in (
                ('code 2', dict(code=2, write=None, err='причина'), 'код 2. причина'),
                ('code 3', dict(code=3, write=None), 'код 3'),
                ('code 1', dict(code=1, write=None), 'Непредусмотренный код 1'),
                ('signal', dict(code=-9, write=None), 'Непредусмотренный код -9'),
                ('code 2 with a file and a good receipt', dict(code=2), 'не подтверждён, не считайте'),
                ('code 0, no file', dict(write=None), 'файла нет'),
                ('code 0, other bytes', dict(write=b'OTHER'), 'другой'),
                ('code 0, silent', dict(out=''), 'не по форме'),
                ('no digest', dict(out=first), 'не по форме'),
                ('short digest', dict(out=first + f'SHA-256: {page[:-1]}'), 'не по форме'),
                ('extra line', dict(out=first + f'SHA-256: {page}\nещё'), 'не по форме'),
                ('other path', dict(out=f'Отчёт создан: {self.out}x\nSHA-256: {page}'), 'не по форме')):
            with self.subTest(label), self.answer(**kw):
                self.failed(self.go(self.filled()), reason, [self.out] if kw.get('write', 1) is not None else [])
                self.out.unlink(missing_ok=True)

    def test_exception_old_file_and_link(self):
        for error in (OSError('x'), subprocess.TimeoutExpired('x', 1), ValueError('x')):
            with self.subTest(error=error), patch.object(subprocess, 'run', side_effect=error):
                self.failed(self.go(self.filled()), type(error).__name__)
        c = self.filled()
        self.out.write_bytes(b'PAGE')       # appears after the choice: never started, never accepted
        with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
            self.failed(self.go(c), 'запуска не было', [self.out])
        self.out.unlink()
        other = self.tmp / 'other'
        other.write_bytes(b'PAGE')
        with self.answer(write=None):
            c = self.filled()
            real = subprocess.run
            def link(args, **kw):
                self.out.symlink_to(other)
                return real(args, **kw)
            with patch.object(subprocess, 'run', link):
                self.failed(self.go(c), 'файла нет', [self.out])

    def test_changed_package(self):
        marker = self.tmp / 'executed'
        def spoil(kit, name, both):
            raw = f'open({str(marker)!r}, "w").close()\n'.encode() + (kit / name).read_bytes()
            (kit / name).write_bytes(raw)
            if both:
                entries = json.loads((kit / 'manifest.json').read_bytes())
                entries[name] = hashlib.sha256(raw).hexdigest()
                (kit / 'manifest.json').write_text(json.dumps(entries, ensure_ascii=False), encoding='utf-8')
        # A manifest that agrees with the changed code proves nothing: the pins decide.
        for name in ('history_cost_report.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py', 'history_money.py'):
            for both in (False, True):
                with self.subTest(name=name, both=both):
                    kit = self.copy()
                    spoil(kit, name, both)
                    with self.assertRaises(self.d.Refused):
                        self.d.Release(kit)
        # The same after the window has opened, before the click and during the run.
        for name in ('history_cost_report.py', 'start.py'):
            kit = self.copy()
            release = self.d.Release(kit)
            c = self.filled(release=release)
            spoil(kit, name, True)
            with self.subTest(name=name, when='before'), patch.object(subprocess, 'run', side_effect=AssertionError('started')):
                self.failed(self.go(c), 'Комплект')
            kit = self.copy()
            c = self.filled(release=self.d.Release(kit))
            with self.subTest(name=name, when='during'), self.answer():
                inner = subprocess.run
                with patch.object(subprocess, 'run', lambda a, **kw: (spoil(kit, name, True), inner(a, **kw))[1]):
                    self.failed(self.go(c), 'Комплект', [self.out])
            self.out.unlink()
        self.assertFalse(marker.exists())


class RealCommand(Base):
    def test_success_from_zip(self):
        roots = [self.home, self.package, self.kits[OLD], self.kits[NEW]]
        before = [state(x) for x in roots]
        # OLD+NEW: two proven results. With SAME the new record fits two SHA and is shown as ambiguous.
        for shas, counts in (((OLD, NEW), [0, 2, 0, 0, 0]), ((OLD, NEW, SAME), [0, 1, 0, 1, 0])):
            with self.subTest(shas=len(shas)):
                status = self.go(self.filled(*shas))
                data = self.out.read_bytes()
                self.assertEqual(status, f'Отчёт создан.\n{self.out}\nSHA-256: {hashlib.sha256(data).hexdigest()}')
                page = k.Page(data.decode('utf-8'))
                self.assertEqual((page.counts, set(page.rows)), (counts, set(self.ids)))
                self.assertEqual(page.rows[self.ids[0]][1][1][2:], ['60', '68', '8', '1', '1', '2', '6'])
                self.assertEqual(list(self.dir.iterdir()), [self.out])
                self.out.unlink()
        self.assertEqual([state(x) for x in roots], before)

    def test_real_refusals(self):
        c = self.filled()                   # code 2: the reader folder changed after it was confirmed
        kit = self.tmp / 'reader'
        shutil.copytree(self.kits[NEW], kit)
        c.kits[NEW] = str(kit)
        (kit / 'tools/enot-eval/costs.py').write_bytes(b'#')
        self.failed(self.go(c), 'код 2')
        c = self.filled()
        c.out = str(self.home / 'x.html')   # past the early check: the command still refuses
        self.failed(self.go(c), 'внутри профиля')
        self.assertFalse((self.home / 'x.html').exists())
        if os.path.isdir('/proc'):
            c = self.filled()
            c.out = '/proc/x.html'
            self.failed(self.go(c), 'код 3')

    def test_source_changes_during_the_run(self):
        home = self.tmp / 'профиль'
        shutil.copytree(self.home, home)
        c = self.filled(home=home)
        stop = threading.Event()
        def writer():
            n = 0
            while not stop.is_set():
                n += 1
                (home / 'sessions' / self.ids[0] / 'late').write_text(str(n))
                time.sleep(.002)
        thread = threading.Thread(target=writer)
        thread.start()
        try:
            self.failed(self.go(c), 'код 2')
        finally:
            stop.set()
            thread.join()

    def test_entry(self):
        script = 'history_cost_dialog.py'
        kit, marker = self.copy(), self.tmp / 'executed'
        (kit / 'locale.py').write_text(f'open({str(marker)!r}, "w").close()\n')
        env = {x: v for x, v in os.environ.items() if x != 'DISPLAY'}
        run = CALLS([sys.executable, '-B', str(kit / script)], capture_output=True, env=env)
        self.assertEqual((run.returncode, marker.exists()), (2, False))
        self.assertIn('-I -B', run.stderr.decode())
        run = CALLS([sys.executable, '-I', '-B', str(self.package / script)], capture_output=True, env=env)
        self.assertEqual(run.returncode, 2)
        self.assertIn('Tk недоступен', run.stderr.decode())
        (kit / 'start.py').write_bytes(b'#')
        run = CALLS([sys.executable, '-I', '-B', str(kit / script)], capture_output=True, env=env)
        self.assertEqual(run.returncode, 2)
        self.assertIn('Комплект не прошёл сверку', run.stderr.decode())
        cmd = (self.package / 'Отчёт расходов.cmd').read_bytes()
        self.assertEqual(cmd.count(b'-3 -I -B "history_cost_dialog.py"'), 1)
        self.assertNotIn(b'start.py', cmd)
        for name in ('start.py', 'Разведчик.pyw', 'tools/enot-eval/case_desktop.py'):
            self.assertNotIn(b'history_cost_dialog', (self.package / name).read_bytes())


@unittest.skipUnless(tk_works(), 'no Tk or display')
class RealWindow(Base):
    def open(self, *answers):
        import tkinter
        root = tkinter.Tk()
        self.addCleanup(lambda: root.destroy() if self.alive(root) else None)
        return root, self.d.Window(root, self.release, Ask(*answers))

    def alive(self, root):
        try:
            return bool(root.winfo_exists())
        except Exception:
            return False

    def test_clicks(self):
        root, w = self.open(str(self.home), True, str(self.kits[OLD]), True, str(self.kits[NEW]), True, str(self.out))
        on = lambda x: x.instate(['!disabled'])
        said = lambda: w.status.get('1.0', 'end').strip()
        self.assertFalse(on(w.start) or w.closed.get())
        w.controls[0].invoke()
        w.kits[OLD][0].invoke(), w.kits[NEW][0].invoke()
        w.controls[1].invoke()
        self.assertEqual(w.ask.answers, [])
        self.assertIn(str(self.kits[NEW]), w.kits[NEW][2]['text'])
        self.assertFalse(on(w.start))
        w.check.invoke()
        self.assertTrue(on(w.start))
        w.kits[OLD][1].invoke()             # a changed choice removes the tick
        self.assertFalse(on(w.start) or w.closed.get())
        w.ask.answers = [str(self.kits[OLD]), True]
        w.kits[OLD][0].invoke()
        w.check.invoke()
        started = []
        def once(*a, **kw):
            started.append(a) if a[0][3].endswith('history_cost_report.py') else None
            return CALLS(*a, **kw)
        with patch.object(subprocess, 'run', once):
            w.start.invoke()
            w.start.invoke()
            w.launch()
            self.assertFalse(on(w.start) or on(w.check) or on(w.controls[0]) or on(w.kits[OLD][1]))
            w.ask.answers = [None]
            w.close()                       # refused while running
            self.assertIn('Дождитесь', w.ask.seen[-1])
            end = time.monotonic() + 60
            while w.c.busy and time.monotonic() < end:
                root.update()
                time.sleep(.01)
        self.assertEqual(len(started), 1)
        self.assertEqual(said(), f'Отчёт создан.\n{self.out}\nSHA-256: {hashlib.sha256(self.out.read_bytes()).hexdigest()}')
        self.assertFalse(on(w.start) or w.closed.get())
        if os.environ.get('ENOT_SHOT'):
            root.update()
            CALLS(['import', '-window', 'root', os.environ['ENOT_SHOT']])
        w.close()
        self.assertFalse(self.alive(root))

    def test_refusal_is_shown(self):
        self.out.write_text('OLD')
        root, w = self.open(str(self.out), None)
        w.controls[1].invoke()
        self.assertIn('уже есть', w.ask.seen[-1])
        self.assertIn('Отчёт ещё не создавался', w.status.get('1.0', 'end'))
        self.assertEqual(self.out.read_text(), 'OLD')


if __name__ == '__main__':
    sys.argv[:] = ARGV[:1] + ARGV[3:]
    unittest.main(verbosity=2)

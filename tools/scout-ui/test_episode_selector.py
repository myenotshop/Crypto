"""The «Просмотр эпизода» tab: one exact ID of a confirmed report, its plan and its saved outcome.

python3 -B test_episode_selector.py OLD_KIT NEW_KIT [unittest names]
A really unpacked ZIP and real readers on the synthetic sample. No network, no Tk: the window runs on fake widgets.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, types, unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
sys.argv[:] = ARGV[:3]
import test_history_cost_dialog as base     # reads the two kit paths from argv
import episode_view as v

OLD, NEW, SAME, Ask, state, CALLS = base.OLD, base.NEW, base.SAME, base.Ask, base.state, base.CALLS
# By hand from the fixture's prices: exit - entry - 2 fees. None is unknown, not zero.
TOTALS = {2: (68-60-2, 65-70-2, 0), 3: (53-60-2, 82-70-2, 0), 5: (None, 65-70-2, 0)}
LEAKS = ('чистыми</strong>', 'Итог неизвестен', 'class="good"', 'class="bad"', 'Зачислено', 'SHA-256 экрана исхода')
# The real episode_view.py, but its reader number N never answers.
SLOW = '''import subprocess, sys
real, calls = subprocess.run, []
def run(cmd, *a, **k):
    calls.append(cmd)
    if len(calls) == %d:
        raise subprocess.TimeoutExpired(cmd, 120)
    return real(cmd, *a, **k)
subprocess.run = run
path = sys.argv[1]
sys.argv = sys.argv[1:]
exec(compile(open(path, 'rb').read(), path, 'exec'), {'__name__': '__main__', '__file__': path})
'''


def shown(page):
    return tuple(None if x == 'Итог неизвестен' else int(x.split()[0])
                 for x in re.findall(r'<p class="\w*"><strong>(.*?)</strong></p>', page))


def is_view(args):
    return args[3].endswith('episode_view.py')


class Base(base.Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sample = cls.root / 'образец'
        done = CALLS([sys.executable, '-I', '-B', str(Path(v.__file__).with_name('sample_kit.py')), '--kit', OLD, str(cls.kits[OLD]),
                      '--kit', NEW, str(cls.kits[NEW]), '--out', str(cls.sample)], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        info = json.loads((cls.sample / 'SAMPLE.json').read_text('utf-8'))
        cls.names = {x['n']: x['id'] for x in info['attempts']}
        cls.history, cls.counter = cls.sample / 'Учебная история', cls.sample / 'Контрпример'
        cls.counter_id = info['counterexample']['id']
        cls.reports = {}
        cls.was = [state(x) for x in (cls.sample, cls.package, cls.kits[OLD], cls.kits[NEW])]

    @classmethod
    def tearDownClass(cls):
        assert cls.was == [state(x) for x in (cls.sample, cls.package, cls.kits[OLD], cls.kits[NEW])], 'A source changed'

    def reported(self, *shas, home=None, release=None):
        """A controller right after a real successful report."""
        c = self.filled(*shas, home=home or self.history, release=release)
        self.assertTrue(self.go(c).startswith('Отчёт создан.'), c.status)
        self.out.unlink()
        return c

    def save(self, c, name, phase, out=None, tick=True):
        """Pick, tick, press, wait. Return the new path."""
        out = out or self.dir / 'экран.html'
        c.pick(name)
        if tick:
            c.attest(True)
        c.ask.answers = [str(out)]
        job = c.begin_view(phase)
        self.assertIsNotNone(job)
        self.assertTrue(c.busy)
        c.finish_view(c.work_view(job))
        self.assertFalse(c.busy or c.closed)
        return out

    def good(self, c, name, phase):
        out = self.save(c, name, phase)
        self.assertTrue(c.view.startswith('Экран '), c.view)
        self.assertEqual(list(self.dir.iterdir()), [out])
        raw = out.read_bytes()
        self.assertIn(sha256(raw).hexdigest(), c.view)
        out.unlink()
        return raw.decode()

    def bad(self, c, name, phase, reason):
        self.save(c, name, phase)
        self.failed(c.view, reason)                 # no file and no digest
        self.assertNotRegex(c.view, r'[+−-]\d+ чистыми')

    def refuse(self, action, reason, *args):
        with self.assertRaisesRegex(self.d.Refused, reason):
            action(*args)


class Saved(Base):
    def test_every_attempt(self):
        c = self.reported()
        self.assertEqual(list(c.listed.rows), list(self.names.values()))
        self.assertIsNone(c.picked)
        for n, name in self.names.items():
            for phase in ('plan', 'outcome'):
                with self.subTest(n=n, phase=phase):
                    if n == 4:
                        self.bad(c, name, phase, 'проверенный отказ (QuoteMismatch)')
                        continue
                    if (n, phase) == (1, 'outcome'):
                        self.bad(c, name, phase, 'исход ещё не раскрыт')
                        continue
                    page = self.good(c, name, phase)
                    a, b = page.index(v.BEGIN), page.index(v.END) + len(v.END)
                    file = 'before.html' if phase == 'plan' else 'after.html'
                    kept = (self.history / 'sessions' / name / phase / 'screen' / file).read_bytes()
                    self.assertEqual((page[:a] + page[b:]).encode(), kept)
                    self.assertEqual(shown(page), TOTALS[n] if phase == 'outcome' else ())
                    plan = (self.history / 'sessions' / name / 'plan/screen/before.html').read_bytes()
                    for part in (name, OLD if n < 3 else NEW, sha256(kept).hexdigest(), sha256(plan).hexdigest()):
                        self.assertIn(part, c.view)
                    if phase == 'plan':
                        for leak in LEAKS:
                            self.assertNotIn(leak, page + c.view)
        self.assertNotIn('Traceback', c.view)

    def test_interrupted_disclosure(self):
        c = self.reported(home=self.counter)
        for phase in ('plan', 'outcome'):
            self.bad(c, self.counter_id, phase, 'раскрытие прервано')

    def test_versions(self):
        for kits, old, new in (((NEW,), None, NEW), ((OLD, SAME), OLD, SAME), ((OLD, NEW, SAME), OLD, 'twins')):
            c = self.reported(*kits)
            for n, who in ((2, old), (3, new)):
                for phase in ('plan', 'outcome'):
                    with self.subTest(kits=len(kits), n=n, phase=phase):
                        if who in self.kits:
                            self.good(c, self.names[n], phase)
                            self.assertIn(f'Версия программы: {who}', c.view)
                        else:
                            self.bad(c, self.names[n], phase, 'сразу несколько' if who else 'не подтвердили')

    def test_one_reader_does_not_answer(self):
        for kits in ((NEW, SAME), (OLD, NEW)):
            c = self.reported(*kits)
            for failed in (1, 2):
                for phase in ('plan', 'outcome'):
                    with self.subTest(kits=kits, failed=failed, phase=phase):
                        run = lambda a, **k: CALLS([*a[:3], '-c', SLOW % failed, *a[3:]], **k)
                        with patch.object(subprocess, 'run', run):
                            self.bad(c, self.names[3], phase, 'Не все указанные программы чтения ответили')


class Choice(Base):
    def test_only_one_exact_id(self):
        c = self.d.Controller(self.release, Ask())
        self.refuse(c.pick, 'точный ID', self.names[2])         # no report yet
        c = self.reported()
        for name in ('', None, self.names[2][:-1], self.names[2] + ' ', self.names[2] + '\n', self.names[2].upper() + 'A', '..',
                     '20200101-000000-0123456789', self.counter_id, 'Проверенный план'):
            with self.subTest(name=name):
                c.pick(self.names[2])
                c.attest(True)
                self.assertTrue(c.ready_view())
                self.refuse(c.pick, 'точный ID', name)
                self.assertIsNone(c.picked)                     # the former choice is not used instead
                with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
                    self.assertIsNone(c.begin_view('plan'))
        c.pick(self.names[2])
        for phase in ('both', '', None, '--phase'):
            self.refuse(c.begin_view, 'Фаза', phase)

    def test_attestation_cancel_and_busy(self):
        c = self.reported()
        with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
            c.pick(self.names[2])
            self.assertIsNone(c.begin_view('plan'))             # no tick: it is not even asked where to save
            c.attest(True)
            for empty in ('', ()):
                c.ask.answers = [empty]
                self.assertIsNone(c.begin_view('plan'))
            self.assertFalse(c.busy)
            c.ask.answers = [str(self.dir / 'x.html')]
            job = c.begin_view('plan')
            self.assertIsNone(c.begin_view('outcome'))
            self.assertIsNone(c.begin())
            for action in (c.choose_profile, c.choose_out, lambda: c.drop_kit(NEW), lambda: c.attest(True), lambda: c.pick(self.names[3])):
                self.refuse(action, 'создаётся')
        with patch.object(subprocess, 'run', side_effect=OSError):
            c.finish_view(c.work_view(job))
        self.failed(c.view, 'OSError')
        self.assertIsNone(c.begin_view('plan'))                 # one tick covers one run

    def test_nothing_stale(self):
        """Any new choice, report or ID removes the former screen text; a new report starts with no ID."""
        for label, change, answers in (
                ('profile', lambda c: c.choose_profile(), [str(self.counter), True]),
                ('add', lambda c: c.add_kit(SAME), [str(self.kits[SAME]), True]),
                ('drop', lambda c: c.drop_kit(NEW), []),
                ('out', lambda c: c.choose_out(), [str(self.dir / 'другой.html')])):
            with self.subTest(label):
                c = self.reported()
                self.good(c, self.names[2], 'plan')
                c.ask.answers = answers
                change(c)
                self.assertEqual((c.listed, c.picked, c.view), (None, None, self.d.NO_REPORT))
                self.refuse(c.pick, 'точный ID', self.names[2])
        c = self.reported()
        self.good(c, self.names[2], 'outcome')
        c.pick(self.names[3])
        self.assertEqual(c.view, self.d.NOT_YET)
        self.good(c, self.names[3], 'outcome')
        c.ask.answers = [str(self.history / 'x.html')]
        c.attest(True)
        self.refuse(c.begin_view, 'внутри', 'outcome')
        self.assertEqual(c.view, self.d.NOT_YET)
        c.attest(True)
        with patch.object(subprocess, 'run', side_effect=OSError):
            job = c.begin()
            self.assertEqual((c.listed, c.picked), (None, None))
            c.finish(c.work(job))
        self.assertEqual((c.listed, c.view), (None, self.d.NO_REPORT))

    def test_list_comes_only_from_a_recognised_report(self):
        c = self.reported()
        args = ['--out', 'x', '--closed', str(self.history), f'{OLD}={self.kits[OLD]}']
        before = self.release.stamp(self.history)
        kit_stamp = self.release.kit_stamp({OLD: str(self.kits[OLD])})
        row = '<tr class="plan"><th scope="row"><code>%s</code></th><td><b>Проверенный план</b><p>Подходит <code>' + OLD + '</code></p>'
        page = lambda n, *names: f'Видимых ID: <b>{n}</b>' + ''.join(row % x for x in names)
        a, b = self.names[1], self.names[2]
        self.assertEqual(c.listing(args, before, page(2, a, b), kit_stamp)[0].rows, dict.fromkeys((a, b), 'Проверенный план'))
        for bad in ('PAGE', page(1), page(1, a, b), page(2, a, a), page(1, '../x'), page(1, a) * 2):
            self.assertEqual(c.listing(args, before, bad, kit_stamp), (None, 'Просмотр недоступен: список ID в отчёте не распознан.'))
        self.assertIn('нет видимых', c.listing(args, before, page(0), kit_stamp)[1])
        for stamp in (None, 'другой'):
            self.assertIn('профиль изменился', c.listing(args, stamp, page(1, a), kit_stamp)[1])
        for bad in (page(1, a).replace(OLD, NEW), page(1, a).replace(f'<p>Подходит <code>{OLD}</code></p>', '')):
            self.assertIsNone(c.listing(args, before, bad, kit_stamp)[0])

    def test_switch_or_clear_id_consumes_attestation(self):
        c = self.reported()
        c.pick(self.names[2])
        c.attest(True)
        c.pick(self.names[3])
        self.assertFalse(c.closed or c.ready_view())
        c.attest(True)
        c.clear_pick()
        self.assertEqual((c.picked, c.closed, c.ready_view()), (None, False, False))
        c.pick(self.names[2])
        c.attest(True)
        self.refuse(c.pick, 'точный ID', 'wrong')
        self.assertFalse(c.closed or c.ready_view())

    def test_places(self):
        c = self.reported()
        c.pick(self.names[2])
        taken = self.dir / 'старый.html'
        taken.write_text('OLD')
        live = self.tmp / 'Enot-M1-v01/sub'
        live.mkdir(parents=True)
        (self.tmp / 'link').symlink_to(self.dir)
        was = state(self.sample), state(self.tmp / 'Enot-M1-v01')
        for name, reason in ((taken, 'уже есть'), (self.history / 'x.html', 'внутри'), (self.history / 'sessions/x.html', 'внутри'),
                             (self.sample / 'x.html', 'образца'), (self.counter / 'x.html', 'образца'), (live / 'x.html', 'Enot-M1'),
                             (self.package / 'x.html', 'внутри'), (self.kits[NEW] / 'tools/x.html', 'внутри'),
                             (self.tmp / 'link/x.html', 'ссылку'), (self.dir / 'нет/x.html', 'недоступна'),
                             (self.dir / 'x.txt', 'Имя'), (self.dir / 'NUL.html', 'Имя'), ('x.html', 'полный путь')):
            with self.subTest(name=name), patch.object(subprocess, 'run', side_effect=AssertionError('started')):
                c.attest(True)
                c.ask.answers = [str(name)]
                self.refuse(c.begin_view, reason, 'plan')
                self.assertFalse(c.busy)
        self.assertEqual((state(self.sample), state(self.tmp / 'Enot-M1-v01')), was)
        self.assertEqual([x.read_text() for x in self.dir.iterdir()], ['OLD'])


class Bound(Base):
    """Everything between the report and the new file may change or lie; then there is no file."""
    def around(self, before=lambda: None, after=lambda done, args: done):
        """The real command with something happening just before or just after it."""
        def run(args, **kw):
            if not is_view(args):
                return CALLS(args, **kw)
            self.started = args, kw
            before()
            return after(CALLS(args, **kw), args)
        return patch.object(subprocess, 'run', run)

    def test_exact_command(self):
        c = self.reported()
        with self.around():
            out = self.save(c, self.names[2], 'plan')
        args, options = self.started
        made = Path(args[5])
        self.assertEqual(args, [sys.executable, '-I', '-B', str(self.package / 'episode_view.py'), '--out', str(made),
                                '--id', self.names[2], '--phase', 'plan', '--closed', str(self.history),
                                f'{OLD}={self.kits[OLD]}', f'{NEW}={self.kits[NEW]}'])
        self.assertEqual((made.parent.parent, made.parent.exists(), out.exists()), (self.dir, False, True))
        self.assertNotIn('shell', options)
        self.assertEqual(options['timeout'], self.d.VIEW_LIMIT)

    def changed_profile(self, when):
        def swap(home):         # same bytes and times, another folder
            home.rename(home.with_name('прежний'))
            shutil.copytree(home.with_name('прежний'), home)
        def back(home):         # changed and returned, times included
            path = home / 'receipts' / self.names[2] / 'plan'
            raw, was = path.read_bytes(), path.stat()
            path.write_bytes(b'{')
            path.write_bytes(raw)
            os.utime(path, ns=(was.st_atime_ns, was.st_mtime_ns))
        for label, change in (
                ('neighbour', lambda h: (h / 'receipts' / self.names[5] / 'plan').write_bytes(b'{')), ('swap', swap), ('back', back),
                ('new record', lambda h: (h / 'sessions/20200101-000000-0123456789').mkdir()),
                ('lost', lambda h: shutil.rmtree(h / 'sessions' / self.names[2])), ('gone', lambda h: h.rename(h.with_name('нет')))):
            with self.subTest(label=label):
                home = Path(shutil.copytree(self.history, Path(tempfile.mkdtemp(dir=self.tmp)) / 'профиль'))
                c = self.reported(home=home)
                if when == 'before':
                    c.pick(self.names[2]), c.attest(True)
                    c.ask.answers = [str(self.dir / 'экран.html')]
                    job = c.begin_view('outcome')
                    change(home)
                    with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
                        c.finish_view(c.work_view(job))
                    self.assertIn('Профиль изменился после отчёта', c.view)
                else:
                    with self.around(**({'before': lambda: change(home)} if when == 'during' else
                                        {'after': lambda done, args: (change(home), done)[1]})):
                        self.save(c, self.names[2], 'outcome')
                self.failed(c.view)

    def test_profile_changed_before_the_run(self):
        self.changed_profile('before')

    def test_profile_changed_as_the_run_starts(self):
        self.changed_profile('during')

    def test_profile_changed_after_the_answer(self):
        self.changed_profile('after')

    def test_profile_changed_during_the_report(self):
        home = Path(shutil.copytree(self.history, self.tmp / 'профиль'))
        def run(args, **kw):
            done = CALLS(args, **kw)
            (home / 'receipts' / self.names[2] / 'plan').touch()
            return done
        with patch.object(subprocess, 'run', run):
            c = self.reported(home=home)                # the report itself stays what it was
        self.assertIsNone(c.listed)
        self.assertIn('профиль изменился', c.view)

    def test_kit_or_program_changed(self):
        for label, name, when in (('kit', 'tools/enot-eval/costs.py', 'before'), ('kit', 'tools/enot-eval/costs.py', 'during'),
                                  ('kit', 'tools/enot-eval/costs.py', 'after'),
                                  *(('package', x, w) for x in ('episode_view.py', 'start.py') for w in ('before', 'after'))):
            with self.subTest(label=label, name=name, when=when):
                kit, reader = self.copy(), Path(tempfile.mkdtemp(dir=self.tmp)) / 'reader'
                shutil.copytree(self.kits[OLD], reader)
                with patch.dict(self.kits, {OLD: reader}):
                    c = self.reported(release=self.d.Release(kit))
                def spoil(*_):
                    with open((reader if label == 'kit' else kit) / name, 'ab') as f:
                        f.write(b'\n')
                if when == 'before':
                    c.pick(self.names[2]), c.attest(True)
                    c.ask.answers = [str(self.dir / 'экран.html')]
                    job = c.begin_view('plan')
                    spoil()
                    c.finish_view(c.work_view(job))
                else:
                    with self.around(**({'before': spoil} if when == 'during' else {'after': lambda d, a: (spoil(), d)[1]})):
                        self.save(c, self.names[2], 'plan')
                self.failed(c.view)

    def test_equivalent_reader_replaced_after_report(self):
        for phase in ('plan', 'outcome'):
            reader = self.tmp / ('reader-' + phase)
            shutil.copytree(self.kits[OLD], reader)
            with patch.dict(self.kits, {OLD: reader}):
                c = self.reported()
            reader.rename(reader.with_name(reader.name + '-old'))
            shutil.copytree(reader.with_name(reader.name + '-old'), reader)
            with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
                self.bad(c, self.names[2], phase, 'Комплект чтения изменился')

    def test_report_works_without_the_viewer(self):
        for change in (lambda p: p.unlink(), lambda p: p.write_bytes(p.read_bytes() + b'\n')):
            kit = self.copy()
            change(kit / 'episode_view.py')
            c = self.reported(release=self.d.Release(kit))
            c.pick(self.names[2]), c.attest(True)
            c.ask.answers = [str(self.dir / 'x.html')]
            self.refuse(c.begin_view, 'отсутствует или изменён: episode_view.py', 'plan')
            self.assertEqual(list(self.dir.iterdir()), [])

    def test_lying_command(self):
        c, a, b = self.reported(), self.names[3], self.names[5]
        pages = {(n, p): self.good(c, n, p).encode() for n in (a, b) for p in ('plan', 'outcome')}
        def receipt(args, data, name=None, phase=None, kit=NEW):
            text = data.decode()
            kept = text.split(v.BEGIN)[0] + text.split(v.END)[1]
            return (f'Экран создан: {args[5]}\nID: {name or args[7]}\nФаза: {phase or args[9]}\nВерсия программы: {kit}\n'
                    f'SHA-256 сохранённого экрана: {sha256(kept.encode()).hexdigest()}\nSHA-256 файла: {sha256(data).hexdigest()}\n')
        def lie(phase, data, out=receipt, code=0):
            def run(args, **kw):
                if data is not None:
                    Path(args[5]).write_bytes(data)
                return subprocess.CompletedProcess(args, code, (out(args, data) if callable(out) else out).encode(), b'')
            with patch.object(subprocess, 'run', run):
                self.save(c, a, phase)
        for phase in ('plan', 'outcome'):               # the double itself is honest, so the refusals below mean something
            lie(phase, pages[a, phase])
            self.assertTrue(c.view.startswith('Экран '), c.view)
            (self.dir / 'экран.html').unlink()
            page = pages[a, phase]
            other = 'outcome' if phase == 'plan' else 'plan'
            mark = page.index('SHA-256 экрана'.encode())
            for label, args in (
                    ('code 2', (page, receipt, 2)), ('code 3', (page, receipt, 3)), ('killed', (page, receipt, -9)), ('no file', (None, 'x')),
                    ('silent', (page, '')), ('extra line', (page, lambda a, d: receipt(a, d) + 'ещё\n')),
                    ('other path', (page, lambda a, d: receipt(a, d).replace(a[5], str(self.out)))),
                    ('other ID in the receipt', (page, lambda a, d: receipt(a, d, name=b))),
                    ('page of another ID', (pages[b, phase], receipt)), ('page of the other phase', (pages[a, other], receipt)),
                    ('page changed after the receipt', (page.replace(b'</main>', b' </main>'), lambda a, d: receipt(a, page))),
                    ('page changed with its receipt', (page.replace(b'</main>', b' </main>'), receipt)),
                    ('page changed, only the file digest is new', (page.replace(b'</main>', b' </main>'), lambda a, d: receipt(a, page).replace(
                        sha256(page).hexdigest(), sha256(d).hexdigest()))),
                    ('fully rehashed foreign screen', (page.replace(b'</main>', b' </main>').replace(
                        sha256((page.decode().split(v.BEGIN)[0] + page.decode().split(v.END)[1]).encode()).hexdigest().encode(),
                        sha256((page.decode().split(v.BEGIN)[0] + page.decode().split(v.END)[1]).replace('</main>', ' </main>').encode()).hexdigest().encode()), receipt)),
                    ('chosen but wrong reader', (page.replace(NEW.encode(), OLD.encode()), lambda a, d: receipt(a, d, kit=OLD))),
                    ('forged notice', (page.replace(v.END.encode(), b'<p>fake</p>' + v.END.encode()), receipt)),
                    ('notice digest changed', (page[:mark] + page[mark:].replace(b': ', b': 0', 1), receipt)),
                    ('unchosen version', (page.replace(NEW.encode(), SAME.encode()), lambda a, d: receipt(a, d, kit=SAME))),
                    ('two notices', (page.replace(v.BEGIN.encode(), v.BEGIN.encode() * 2), lambda a, d: receipt(a, page))),
                    ('not text', (b'\xff', lambda a, d: receipt(a, page)))):
                with self.subTest(label=label, phase=phase):
                    lie(phase, *args)
                    self.failed(c.view)
        for error in (OSError('x'), subprocess.TimeoutExpired('x', 1), ValueError('x')):
            with self.subTest(error=error), patch.object(subprocess, 'run', side_effect=error):
                self.save(c, a, 'outcome')
                self.failed(c.view, type(error).__name__)

    def test_command_over_the_limit(self):
        c = self.reported()
        def run(args, **kw):
            return CALLS([sys.executable, '-c', 'import time; time.sleep(30)'], **{**kw, 'timeout': .2})
        start = time.monotonic()
        with patch.object(subprocess, 'run', run):
            self.save(c, self.names[2], 'plan')
        self.assertLess(time.monotonic() - start, 10)
        self.failed(c.view, 'TimeoutExpired')

    def test_name_taken_during_the_run(self):
        c, out = self.reported(), self.dir / 'экран.html'
        with self.around(before=lambda: out.write_text('чужой')):
            self.save(c, self.names[2], 'plan')
        self.failed(c.view, 'не подтверждён, не считайте', [out])
        self.assertEqual(out.read_text(), 'чужой')
        out.unlink()
        real = os.link
        def link(a, b, **k):
            if Path(b) == out:
                out.write_text('чужой')
            return real(a, b, **k)
        with patch.object(os, 'link', link):            # after the last check, before the publication
            self.save(c, self.names[2], 'plan')
        self.failed(c.view, 'FileExistsError', [out])
        self.assertEqual(out.read_text(), 'чужой')


class Widget:
    """Just enough of Tk to press what an operator can press."""
    def __init__(self, parent=None, text='', command=None, variable=None, **kw):
        self.options, self.command, self.variable, self.off = dict(text=text, **kw), command, variable, False
        self.rows, self.chosen, self.bound, self.tabs, self.body = {}, (), None, [], ''

    def nothing(self, *a, **k):
        pass

    pack = heading = column = title = protocol = nothing

    def __setitem__(self, k, value):
        self.options[k] = value

    def __getitem__(self, k):
        return self.options[k]

    def state(self, flags):
        self.off = 'disabled' in flags

    def invoke(self):
        if not self.off:
            if self.variable:
                self.variable.set(not self.variable.get())
            self.command()

    def add(self, tab, text):
        self.tabs.append(text)

    # Text
    def delete(self, *what):
        self.body = ''
        self.rows = {k: x for k, x in self.rows.items() if k not in what}
        self.chosen = tuple(x for x in self.chosen if x in self.rows)

    def insert(self, where, what, iid=None, **kw):
        if iid is None:
            self.body = what
        else:
            self.rows[iid] = kw

    # Treeview
    def bind(self, event, call):
        self.bound = call

    def get_children(self):
        return tuple(self.rows)

    def selection(self):
        return self.chosen

    def selection_set(self, chosen):
        self.chosen = tuple(chosen)
        self.bound()                    # the real one reports its own changes too

    def click(self, *names):
        if self.options['selectmode'] != 'none':
            self.selection_set(names)


class Var:
    def __init__(self, root, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class FakeWindow(Base):
    def open(self, *answers):
        root = Widget()
        root.waiting = []
        root.after = lambda ms, call: root.waiting.append(call)
        root.destroy = lambda: setattr(root, 'gone', True)
        ttk = types.SimpleNamespace(**dict.fromkeys(('Notebook', 'Frame', 'Label', 'Button', 'Checkbutton', 'Treeview'), Widget))
        tk = types.ModuleType('tkinter')
        tk.ttk, tk.Text, tk.BooleanVar = ttk, Widget, Var
        with patch.dict(sys.modules, {'tkinter': tk, 'tkinter.ttk': ttk}):
            return root, self.d.Window(root, self.release, Ask(*answers))

    def wait(self, root):
        end = time.monotonic() + 60
        while root.waiting and time.monotonic() < end:
            root.waiting.pop()()
            time.sleep(.01)
        self.assertEqual(root.waiting, [])

    def test_operator_path(self):
        root, w = self.open(str(self.history), True, str(self.kits[OLD]), True, str(self.kits[NEW]), True, str(self.out))
        plan, outcome = w.views['plan'], w.views['outcome']
        self.assertTrue(plan.off and outcome.off and not w.ids.rows)
        self.assertEqual(w.viewed.body, self.d.NO_REPORT)
        w.controls[0].invoke(), w.kits[OLD][0].invoke(), w.kits[NEW][0].invoke(), w.controls[1].invoke()
        w.check.invoke()
        w.start.invoke()
        self.wait(root)
        self.assertTrue(w.status.body.startswith('Отчёт создан.'), w.status.body)
        # All IDs are offered, none is chosen, and one tick was spent on the report.
        self.assertEqual((list(w.ids.rows), w.ids.selection()), (list(self.names.values()), ()))
        w.view_check.invoke()
        self.assertTrue(plan.off and outcome.off)
        w.ids.click(self.names[3])
        self.assertTrue(plan.off and outcome.off)
        w.view_check.invoke()
        self.assertFalse(plan.off or outcome.off)
        self.assertIn(self.names[3], w.texts['picked']['text'])
        first, second = self.dir / 'план.html', self.dir / 'исход.html'
        w.ask.answers = [str(first)]
        plan.invoke()
        plan.invoke(), outcome.invoke()                 # one run at a time
        w.ids.click(self.names[5])
        self.assertEqual(w.c.picked, self.names[3])
        w.ask.answers = [None]
        w.close()
        self.assertIn('Дождитесь', w.ask.seen[-1])
        self.wait(root)
        self.assertTrue(w.viewed.body.startswith('Экран плана создан.'), w.viewed.body)
        self.assertEqual((shown(first.read_text('utf-8')), second.exists()), ((), False))
        self.assertTrue(plan.off and not w.closed.get())
        w.view_check.invoke()
        w.ask.answers = [str(second)]
        outcome.invoke()
        self.wait(root)
        self.assertEqual(shown(second.read_text('utf-8')), TOTALS[3])
        w.view_check.invoke()
        w.ids.click()
        self.assertEqual((w.ids.selection(), w.c.picked, w.closed.get()), ((), None, False))
        self.assertTrue(plan.off and outcome.off)
        w.ids.click(self.names[3])
        # A refused place is said aloud and leaves no former result on the screen.
        w.view_check.invoke()
        w.ask.answers = [str(second), None]
        outcome.invoke()
        self.assertIn('уже есть', w.ask.seen[-1])
        self.assertEqual(w.viewed.body, self.d.NOT_YET)
        w.kits[OLD][1].invoke()                         # another selection: the list and the choice are gone
        self.assertEqual((w.ids.rows, w.ids.selection(), w.viewed.body), ({}, (), self.d.NO_REPORT))
        self.assertTrue(plan.off and outcome.off)
        w.close()
        self.assertTrue(root.gone)

    def test_thread_does_not_start(self):
        root, w = self.open()
        w.c = self.reported()
        w.show()
        w.ids.click(self.names[2])
        w.c.attest(True)
        w.show()
        w.ask = w.c.ask
        w.ask.answers = [str(self.dir / 'x.html')]
        with patch('threading.Thread.start', side_effect=RuntimeError("can't start new thread")):
            w.views['plan'].invoke()
        self.assertEqual((w.c.busy, w.c.closed, root.waiting), (False, False, []))
        self.failed(w.viewed.body, 'поток не запущен')


if __name__ == '__main__':
    sys.argv[:] = ARGV[:1] + ARGV[3:]
    unittest.main(verbosity=2)

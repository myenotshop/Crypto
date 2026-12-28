"""Saved screen of one episode. Disposable folders, no network.

python3 -B test_episode_view.py OLD_KIT NEW_KIT [unittest names]
"""
import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import episode_view as v
import sample_kit

OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
SAME = '4aee75359d90ca00f182d3037f091897ee05bd15'
KIT = {OLD: str(Path(sys.argv[1]).resolve()), NEW: str(Path(sys.argv[2]).resolve())}
KIT[SAME] = KIT[NEW]
del sys.argv[1:3]
TOOL = Path(v.__file__).resolve()
# By hand from the fixture's prices: exit - entry - 2 fees. None is unknown, not zero.
TOTALS = {2: (68-60-2, 65-70-2, 0), 3: (53-60-2, 82-70-2, 0), 5: (None, 65-70-2, 0)}
LEAKS = ('чистыми</strong>', 'Итог неизвестен', 'class="good"', 'class="bad"', 'Зачислено', 'выход 6', 'выход 5', 'выход 8')


def snapshot(root):
    """Bytes, mode and mtime of everything, the root included."""
    out = {}
    for p in (root, *sorted(root.rglob('*'))):
        st = p.lstat()
        out[str(p.relative_to(root))] = (st.st_mode, st.st_mtime_ns, p.read_bytes() if p.is_file() else None)
    return out


def shown(page):
    """Totals as an operator sees them."""
    out = []
    for x in re.findall(r'<p class="\w*"><strong>(.*?)</strong></p>', page):
        out.append(None if x == 'Итог неизвестен' else int(x.split()[0]))
    return tuple(out)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()
        cls.sample = cls.root / 'sample'
        done = subprocess.run([sys.executable, '-I', '-B', str(TOOL.with_name('sample_kit.py')), '--kit', OLD, KIT[OLD],
                               '--kit', NEW, KIT[NEW], '--out', str(cls.sample)], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        info = json.loads((cls.sample / 'SAMPLE.json').read_text('utf-8'))
        cls.ids = {x['n']: x['id'] for x in info['attempts']}
        cls.home, cls.counter = cls.sample / 'Учебная история', cls.sample / 'Контрпример'
        cls.counter_id = info['counterexample']['id']
        cls.was = snapshot(cls.sample), {k: snapshot(Path(KIT[k])) for k in (OLD, NEW)}

    @classmethod
    def tearDownClass(cls):
        assert cls.was == (snapshot(cls.sample), {k: snapshot(Path(KIT[k])) for k in (OLD, NEW)}), 'A source changed'

    def fresh(self):
        return Path(tempfile.mkdtemp(dir=self.root))

    def args(self, out, name, phase, home=None, kits=(OLD, NEW)):
        return ['--out', str(out), '--id', name, '--phase', phase, '--closed', str(home or self.home),
                *(f'{k}={KIT[k]}' for k in kits)]

    def run_tool(self, args, flags=('-I', '-B'), script=TOOL, **env):
        r = subprocess.run([sys.executable, *flags, str(script), *args], capture_output=True, text=True, env={**os.environ, **env})
        return r.returncode, r.stdout, r.stderr

    def good(self, name, phase, home=None, kits=(OLD, NEW)):
        out = self.fresh() / 'view.html'
        code, said, err = self.run_tool(self.args(out, name, phase, home, kits))
        self.assertEqual((code, err), (0, ''))
        self.assertEqual([p.name for p in out.parent.iterdir()], ['view.html'])
        raw = out.read_bytes()
        self.assertIn(sha256(raw).hexdigest(), said)
        return raw.decode(), said

    def bad(self, name, phase, reason, home=None, kits=(OLD, NEW)):
        folder = self.fresh()
        code, said, err = self.run_tool(self.args(folder / 'view.html', name, phase, home, kits))
        self.assertEqual((code, said, list(folder.iterdir())), (2, '', []))
        self.assertIn(reason, err)
        self.assertNotRegex(err, r'[+−-]\d+ чистыми|Traceback')
        return err


class View(Base):
    def saved(self, name, phase):
        return (self.home / 'sessions' / name / phase / 'screen' / dict(plan='before.html', outcome='after.html')[phase]).read_bytes()

    def test_every_attempt(self):
        for n, name in self.ids.items():
            for phase in ('plan', 'outcome'):
                with self.subTest(n=n, phase=phase):
                    if n == 4:
                        self.assertIn('Это не ноль', self.bad(name, phase, 'проверенный отказ (QuoteMismatch)'))
                        continue
                    if (n, phase) == (1, 'outcome'):
                        self.assertIn('Это не ноль', self.bad(name, phase, 'исход ещё не раскрыт'))
                        continue
                    page, said = self.good(name, phase)
                    # Exactly the saved bytes plus the marked notice.
                    a, b = page.index(v.BEGIN), page.index(v.END) + len(v.END)
                    self.assertEqual((page[:a] + page[b:]).encode(), self.saved(name, phase))
                    self.assertIn(f'<b>{name}</b>', page[a:b])
                    self.assertIn(sha256(self.saved(name, 'plan')).hexdigest(), page[a:b])      # the link between phases
                    self.assertIn(OLD if n < 3 else NEW, page[a:b])
                    self.assertEqual(shown(page), TOTALS[n] if phase == 'outcome' else ())
                    if phase == 'plan':
                        self.assertIn('ещё не раскрыт' if n == 1 else 'в этот файл не входит', page[a:b])
                        for leak in LEAKS:
                            self.assertNotIn(leak, page + said)
                        if n != 1:
                            for text in (sha256(self.saved(name, 'outcome')).hexdigest(),
                                         json.loads((self.home / 'receipts' / name / 'outcome').read_bytes())[1]):
                                self.assertNotIn(text[:12], page + said)

    def test_interrupted_disclosure(self):
        for phase in ('plan', 'outcome'):
            self.assertIn('Это не ноль', self.bad(self.counter_id, phase, 'раскрытие прервано', self.counter))

    def test_versions(self):
        """Which kits open attempts 2 (OLD) and 3 (NEW)."""
        for kits, old, new in (((OLD,), OLD, None), ((NEW,), None, NEW), ((SAME,), None, SAME), ((OLD, SAME), OLD, SAME),
                               ((NEW, SAME), None, 'twins'), ((OLD, NEW, SAME), OLD, 'twins'), ((NEW, NEW), None, NEW)):
            for n, who in ((2, old), (3, new)):
                for phase in ('plan', 'outcome'):
                    with self.subTest(kits=kits, n=n, phase=phase):
                        if who in KIT:
                            self.assertIn(who, self.good(self.ids[n], phase, kits=kits)[0])
                        else:
                            self.bad(self.ids[n], phase, 'сразу несколько' if who else 'не подтвердили', kits=kits)

    def test_ids(self):
        for name in ('20200101-000000-0123456789',):
            self.bad(name, 'plan', 'Такого ID в этой папке нет')
        for name in ('', '..', '../' + self.ids[2], self.ids[2] + '/', self.ids[2] + '\n', self.ids[2].upper() + 'A', '<script>', '\x1b[31m'):
            self.assertNotIn('\x1b', self.bad(name, 'plan', 'ID записан неверно'))
        self.bad(self.ids[2], 'both', 'Фаза должна быть')

    def test_other_registered_variants(self):
        home = self.fresh() / 'home'
        want = {'even': (68-60-2, 72-70-2, 0), 'mid-gap': (68-60-2, 65-70-2, 0), 'gap-b': (68-60-2, None, 0), 'gap-both': (None, None, 0)}
        for sha in (OLD, NEW):
            for variant, totals in want.items():
                with self.subTest(sha=sha[:8], variant=variant):
                    name = sample_kit.make(Path(KIT[sha]), home, variant, self.root)
                    self.assertEqual(shown(self.good(name, 'outcome', home)[0]), totals)
                    self.assertEqual(shown(self.good(name, 'plan', home)[0]), ())


class Changed(Base):
    def copy(self):
        return Path(shutil.copytree(self.home, self.fresh() / 'home'))

    def reseal(self, home, name, step, screen=True):
        """Forge every digest that can be recomputed without the program: screen list, receipt, final seal."""
        catalog = v.types.SimpleNamespace(**v.load('history_money.py').catalog())
        stage, receipt = home / 'sessions' / name / step, home / 'receipts' / name / step
        if screen:
            path = stage / 'screen/receipts.json'
            rows = json.loads(path.read_bytes())
            rows['files'] = {f: sha256((stage / 'screen' / f).read_bytes()).hexdigest() for f in rows['files']}
            path.write_bytes((json.dumps(rows, sort_keys=True, indent=2) + '\n').encode())
        row = json.loads(receipt.read_bytes())
        row[2] = catalog.tree(stage)
        receipt.write_bytes(catalog.canon(row))
        if step == 'outcome':
            started = home / 'receipts' / name / 'started'
            (home / 'disclosures' / name / 'complete').write_bytes((b'started\n' if started.exists() else b'') + receipt.read_bytes())
        self.assertEqual(catalog.integrity(home, name)[0], 'целая')      # the structure alone looks perfect

    def test_reseal_is_a_real_forgery(self):
        """Resealing unchanged files keeps the episode readable, so the refusals below are about the content."""
        for n in (2, 3):
            home = self.copy()
            self.reseal(home, self.ids[n], 'plan')
            self.reseal(home, self.ids[n], 'outcome')
            self.good(self.ids[n], 'outcome', home)

    def test_changed_screen(self):
        for n in (2, 3):
            for step, file in (('plan', 'before.html'), ('outcome', 'after.html')):
                for old, new in (('</main>', '<script>alert(1)</script></main>'), ('TEST-A#1', 'TEST-X#1'), ('</main>', ' </main>')):
                    for forged in (False, True):
                        with self.subTest(n=n, step=step, new=new, forged=forged):
                            home = self.copy()
                            path = home / 'sessions' / self.ids[n] / step / 'screen' / file
                            path.write_bytes(path.read_bytes().replace(old.encode(), new.encode(), 1))
                            if forged:
                                self.reseal(home, self.ids[n], step)
                            for phase in ('plan', 'outcome'):
                                self.bad(self.ids[n], phase, 'Неизвестно: ' + ('папки целы' if forged else 'запись не совпадает'), home)

    def test_foreign_screen(self):
        for a, b in ((3, 5), (5, 3), (2, 3), (3, 2)):
            with self.subTest(a=a, b=b):
                home = self.copy()
                screen = home / 'sessions' / self.ids[a] / 'outcome/screen'
                shutil.rmtree(screen)
                shutil.copytree(home / 'sessions' / self.ids[b] / 'outcome/screen', screen)
                self.reseal(home, self.ids[a], 'outcome', screen=False)
                for phase in ('plan', 'outcome'):
                    self.bad(self.ids[a], phase, 'папки целы', home)

    def test_foreign_outcome(self):
        """The whole outcome of attempt 5 with its receipts under the ID of attempt 3."""
        home, a, b = self.copy(), self.ids[3], self.ids[5]
        for section, step in (('sessions', 'outcome'), ('receipts', 'outcome'), ('disclosures', '')):
            target, source = home / section / a / step, home / section / b / step
            shutil.rmtree(target) if target.is_dir() else target.unlink()
            shutil.copytree(source, target) if source.is_dir() else shutil.copy2(source, target)
        for phase in ('plan', 'outcome'):
            self.bad(a, phase, 'запись не совпадает', home)

    def test_renamed_episode_and_lost_parts(self):
        home, other = self.copy(), '20200101-000000-0123456789'
        for section in ('sessions', 'receipts', 'disclosures'):
            (home / section / self.ids[3]).rename(home / section / other)
        self.bad(other, 'plan', 'Неизвестно', home)
        for part in ('sessions/%s/outcome', 'receipts/%s/outcome', 'disclosures/%s', 'receipts/%s/plan'):
            home = self.copy()
            path = home / (part % self.ids[3])
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            for phase in ('plan', 'outcome'):
                with self.subTest(part=part, phase=phase):
                    self.bad(self.ids[3], phase, 'Неизвестно', home)

    def test_damaged_neighbour_does_not_matter(self):
        home = self.copy()
        (home / 'receipts' / self.ids[5] / 'plan').write_bytes(b'{')
        self.assertEqual(shown(self.good(self.ids[3], 'outcome', home)[0]), TOTALS[3])


class Inside(Base):
    """In-process: moments and answers that cannot be arranged from outside."""
    def main(self, out, name=None, phase='outcome', home=None):
        err, said = io.StringIO(), io.StringIO()
        err.reconfigure = said.reconfigure = lambda **k: None
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(said):
            code = v.main(self.args(out, name or self.ids[3], phase, home))
        return code, said.getvalue(), err.getvalue()

    def test_profile_or_kit_changes_during_the_run(self):
        home = Path(shutil.copytree(self.home, self.fresh() / 'home'))
        out, real = self.fresh() / 'x.html', subprocess.run
        def run(*a, **k):
            (home / 'receipts' / self.ids[1] / 'plan').touch()
            return real(*a, **k)
        with patch.object(subprocess, 'run', run):
            code, said, err = self.main(out, home=home)
        self.assertEqual((code, said, out.exists()), (2, '', False))
        self.assertIn('изменился', err)

    def test_name_taken_at_the_last_moment(self):
        out, real = self.fresh() / 'x.html', os.link
        def link(a, b, **k):
            Path(b).write_bytes(b'foreign')
            return real(a, b, **k)
        with patch.object(os, 'link', link):
            self.assertEqual(self.main(out)[0], 3)
        self.assertEqual([(p.name, p.read_bytes()) for p in out.parent.iterdir()], [('x.html', b'foreign')])

    def test_only_the_wanted_episode_is_read(self):
        asked, real = [], subprocess.run
        def run(cmd, *a, **k):
            asked.append(cmd[-1])
            return real(cmd, *a, **k)
        with patch.object(subprocess, 'run', run):
            self.assertEqual(self.main(self.fresh() / 'x.html')[0], 0)
        self.assertEqual(asked, [self.ids[3]] * 2)      # one read per kit

    def test_plan_reader_hands_over_nothing_of_the_outcome(self):
        answers, real = [], subprocess.run
        def run(*a, **k):
            answers.append(real(*a, **k))
            return answers[-1]
        with patch.object(subprocess, 'run', run):
            self.assertEqual(self.main(self.fresh() / 'x.html', phase='plan')[0], 0)
        keys = [json.loads(a.stdout).keys() - set('registration read reason refusal future writes'.split()) for a in answers]
        self.assertEqual(keys, [set(), {'plan'}])

    def test_no_unique_version_when_one_reader_times_out(self):
        real = subprocess.run
        for phase in ('plan', 'outcome'):
            for kits in ((NEW, SAME), (OLD, NEW)):
                for failed in range(2) if kits[0] == NEW else (0,):
                    with self.subTest(phase=phase, kits=kits, failed=failed):
                        out = self.fresh() / 'view.html'
                        called = []
                        def run(cmd, *a, **kw):
                            called.append(cmd[-1])
                            if len(called) == failed + 1:
                                raise subprocess.TimeoutExpired(cmd, 120)
                            return real(cmd, *a, **kw)
                        err, said = io.StringIO(), io.StringIO()
                        err.reconfigure = said.reconfigure = lambda **k: None
                        with patch.object(subprocess, 'run', run), contextlib.redirect_stdout(said), contextlib.redirect_stderr(err):
                            code = v.main(self.args(out, self.ids[3], phase, kits=kits))
                        self.assertEqual((called, code, said.getvalue(), out.exists()),
                                         ([self.ids[3]] * 2, 2, '', False))
                        self.assertIn('Не все указанные программы чтения ответили', err.getvalue())
                        self.assertIn('Это не ноль', err.getvalue())

    def test_second_barrier(self):
        """Markup and totals are judged again even when the reader has confirmed the bytes."""
        account = lambda net, state='closed': dict(net=net, state=state)
        found = dict(accounts=dict(local=account(-9), A=account(10), B=account(0, 'pass')))
        text = (self.home / 'sessions' / self.ids[3] / 'outcome/screen/after.html').read_bytes().decode()
        row = json.loads((self.home / 'receipts' / self.ids[3] / 'outcome').read_bytes())
        got = dict(outcome=text, pin=row[0], result=row[1])
        self.assertEqual(v.screen(got, found, 'outcome'), text)
        for bad in ('<script>1</script>', '<img src=x>', '<p onclick=x>', '<a href="http://x">', '<iframe>', '<svg><script/></svg>',
                    '<p style="x">', '<meta http-equiv="refresh" content="0">', '<main>\n<header>', v.BEGIN, '<p class=a class=b>',
                    '<foreignobject>', '<link>', '<form>'):
            with self.subTest(bad=bad), self.assertRaisesRegex(v.Refused, 'разметку'):
                v.screen(dict(got, outcome=text.replace('</main>', bad + '</main>')), found, 'outcome')
        self.assertEqual(v.screen(dict(got, outcome=text.replace('</main>', '&lt;script&gt;</main>')), found, 'outcome').count('&lt;script'), 1)
        with self.assertRaisesRegex(v.Refused, 'разметку'):
            v.screen(dict(got, outcome=text.replace(v.CSP, v.CSP + "; script-src 'unsafe-inline'")), found, 'outcome')
        for role, net in (('local', None), ('local', 9), ('A', -10), ('B', None), ('local', 0)):
            wrong = dict(accounts={**found['accounts'], role: account(net)})
            with self.subTest(role=role, net=net), self.assertRaisesRegex(v.Refused, 'не совпал с пересчётом'):
                v.screen(got, wrong, 'outcome')
        wrong = dict(accounts={**found['accounts'], 'B': account(0, 'closed')})     # a trade with zero is not "no entry"
        with self.assertRaisesRegex(v.Refused, 'не совпал с пересчётом'):
            v.screen(got, wrong, 'outcome')
        for key in ('pin', 'result'):
            with self.assertRaisesRegex(v.Refused, 'другой фазе'):
                v.screen({**got, key: '0' * 64}, found, 'outcome')
        with self.assertRaisesRegex(v.Refused, 'другой фазе'):
            v.screen(dict(plan=text), None, 'plan')

    def test_notice_escapes(self):
        note = v.notice('<b>&"', '<script>', 'plan', dict(plan='', read='plan'))
        self.assertNotIn('<script>', note)
        self.assertIn('&lt;b&gt;&amp;&quot;', note)


class Places(Base):
    def test_destination(self):
        kits, name = (OLD, NEW), self.ids[2]
        free = self.fresh()
        (free / 'real').mkdir()
        (free / 'link').symlink_to(free / 'real')
        (free / 'busy.html').write_bytes(b'mine')
        (free / 'dangling.html').symlink_to(free / 'nowhere')
        (free / 'Enot-M1-v01/sub').mkdir(parents=True)
        home = Path(shutil.copytree(self.home, free / 'home'))
        kit = Path(shutil.copytree(KIT[OLD], free / 'kit'))
        was = snapshot(free)
        for out, reason in ((free / 'busy.html', 'уже есть'), (free / 'dangling.html', 'уже есть'), (free / 'link/x.html', 'через ссылку'),
                            (free / 'link/../x.html', 'через ссылку'), (free / 'no/x.html', 'через ссылку'), (free / 'x.txt', '.html'),
                            (home / 'x.html', 'внутри'), (home / 'sessions/x.html', 'внутри'), (home / '../home/receipts/x.html', 'внутри'),
                            (kit / 'tools/x.html', 'внутри'), (TOOL.parent / 'x.html', 'внутри'), (TOOL.parent.parent.parent / 'x.html', 'внутри'),
                            (free / 'Enot-M1-v01/sub/x.html', 'Enot-M1-v01'), (self.sample / 'x.html', 'образца')):
            with self.subTest(out=str(out)):
                code, said, err = self.run_tool([*self.args(out, name, 'plan', home, ()), f'{OLD}={kit}', f'{NEW}={KIT[NEW]}'])
                self.assertEqual((code, said), (2, ''))
                self.assertIn(reason, err)
        for temp in (home, kit):
            code, _, err = self.run_tool([*self.args(free / 'x.html', name, 'plan', home, ()), f'{OLD}={kit}'], TMPDIR=str(temp))
            self.assertEqual(code, 2)
        (free / 'alias').symlink_to(home)
        code, _, err = self.run_tool(self.args(free / 'x.html', name, 'plan', free / 'alias'))
        self.assertEqual(code, 2)
        self.assertIn('через ссылку', err)
        (free / 'alias').unlink()
        os.utime(free, ns=(was['.'][1], was['.'][1]))
        self.assertEqual(snapshot(free), was)

    def test_no_temporary_writes_in_protected_ancestors(self):
        root = self.fresh()
        sample = Path(shutil.copytree(self.sample, root / 'sample'))
        shared = root / 'other'
        (shared / 'Enot-M1-v01' / 'sub').mkdir(parents=True)
        (shared / 'other-profile' / 'sessions').mkdir(parents=True)
        (shared / 'other-profile' / 'receipts').mkdir()
        (shared / 'other-profile' / 'work').mkdir()
        before = snapshot(root)
        args = self.args(root / 'new.html', self.ids[3], 'plan', sample / 'Учебная история')
        for temp in (sample, sample / 'Контрпример', shared / 'Enot-M1-v01' / 'sub',
                     shared / 'other-profile' / 'work'):
            for key in ('TMPDIR', 'TEMP', 'TMP'):
                env = dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), '')
                env[key] = str(temp)
                code, said, err = self.run_tool(args, **env)
                self.assertEqual((code, said), (2, ''))
                self.assertIn('временных файлов', err)
                self.assertEqual(snapshot(root), before)
        for target in (shared / 'other-profile' / 'new.html', shared / 'Enot-M1-v01' / 'sub' / 'x.html'):
            code, said, err = self.run_tool(self.args(target, self.ids[3], 'plan', sample / 'Учебная история'))
            self.assertEqual((code, said), (2, ''))
            self.assertIn('профиле', err)
            self.assertEqual(snapshot(root), before)

    def test_command_and_programs(self):
        out = self.fresh() / 'x.html'
        args = self.args(out, self.ids[2], 'plan')
        i = args.index('--closed')
        for bad in (args[:i] + args[i+1:], args[:i+2], [], ['--help'], args + ['-x']):
            code, said, err = self.run_tool(bad)
            self.assertEqual((code, said), (2, ''))
            self.assertIn('Формат команды', err)
        self.assertIn('-I -B', self.run_tool(args, flags=('-B',))[2])
        code, _, err = self.run_tool([*args[:i+2], f'{OLD}={KIT[NEW]}'])
        self.assertEqual(code, 2)
        self.assertIn('опознанные комплекты', err)
        for changed in ('history_money.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py'):
            folder = self.fresh()
            for name in ('episode_view.py', 'history_money.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py'):
                shutil.copy2(TOOL.with_name(name), folder / name)
            with open(folder / changed, 'ab') as f:
                f.write(b'\n')
            self.assertEqual(self.run_tool(args, script=folder / 'episode_view.py')[0], 2, changed)
        self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)

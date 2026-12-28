"""Cost report file from a really unpacked package. Synthetic profiles only, no network.

python3 -B test_history_cost_save.py OLD_KIT NEW_KIT
"""
import copy, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
import test_history_cost_report as k    # both modules read the two kit paths from argv
sys.argv[:] = ARGV
import test_history_page as o
import package

t, OLD, NEW, SAME = k.t, k.OLD, k.NEW, k.SAME
PROGRAMS = ('history_cost_report.py', 'history_money.py', 'history_report.py', 'history_page.py',
            'history_catalog.py', 'manifest_check.py', 'catalog_launch.py')


def state(root):
    """Names, bytes, modes and times of a whole tree."""
    return {str(x.relative_to(root)): (x.lstat().st_mode, x.lstat().st_mtime_ns, x.read_bytes() if x.is_file() else None)
            for x in (root, *root.rglob('*'))}


class CostSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        k.Whole.setUpClass()
        cls.addClassCleanup(k.Whole.doClassCleanups)
        cls.whole, cls.home = k.Whole('test_command_line'), k.Whole.home
        root = k.Whole.root
        html = root / 'пример.html'
        html.write_text('<html>synthetic</html>', encoding='utf-8')
        with patch.object(package.subprocess, 'run'):
            package.pack(root / 'release.zip', html, 'test')
        cls.package = root / 'проверенный комплект'
        with zipfile.ZipFile(root / 'release.zip') as z:
            z.extractall(cls.package)
        cls.small, cls.id = cls.whole.single('normal/demo')

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.dir = self.tmp / 'папка отчётов'
        self.dir.mkdir()
        self.out = self.dir / 'расходы.html'

    def args(self, *specs, out=None, home=None):
        return list(map(str, ['--out', out or self.out, '--closed', home or self.small, *(specs or (NEW,))]))

    def call(self, *args, kit=None, script='history_cost_report.py', flags=('-I', '-B'), **kw):
        kw = {'stdout': subprocess.PIPE, 'stderr': subprocess.PIPE, **kw}
        return subprocess.run([sys.executable, *flags, str((kit or self.package) / script), *args], **kw)

    def watched(self, *args, kit=None):
        log = self.tmp / 'log'
        run = subprocess.run([sys.executable, '-I', '-B', '-c', o.WATCH, str(log),
                              str((kit or self.package) / 'history_cost_report.py'), *args], capture_output=True)
        return run, log.read_text(encoding='utf-8').split('\n')

    def nothing(self, run, code=2, reason=''):
        self.assertEqual(run.returncode, code, run.stderr.decode())
        self.assertIn(reason, run.stderr.decode())
        self.assertEqual(run.stdout, b'')
        self.assertEqual(list(self.dir.iterdir()), [])

    def copy(self):
        kit = Path(tempfile.mkdtemp(dir=self.tmp)) / 'kit'
        shutil.copytree(self.package, kit)
        return kit

    def load(self, kit=None):
        """The packaged program in this process, so one exact moment can be disturbed."""
        spec = importlib.util.spec_from_file_location('packaged_cost', (kit or self.package) / 'history_cost_report.py')
        made = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(made)
        said, real = [], made.pinned
        def pinned(name, **given):
            module = real(name, **given)
            if name == 'history_page.py':
                module.say = lambda stream, text: said.append(text)
            return module
        made.pinned = pinned
        return made, said

    def test_mixed_and_ambiguous_from_zip(self):
        roots = [self.home, self.package, *map(Path, t.KITS.values())]
        before = [state(x) for x in roots]
        for key, specs, counts in (('two', (OLD, NEW), [2, 9, 2, 0, 1]), ('three', (OLD, NEW, SAME), [1, 3, 0, 9, 1])):
            with self.subTest(key):
                run, seen = self.watched(*self.args(*specs, home=self.home))
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(list(self.dir.iterdir()), [self.out])
                data = self.out.read_bytes()
                self.assertIn(hashlib.sha256(data).hexdigest(), run.stdout.decode())
                page = k.Page(data.decode('utf-8'))
                self.assertEqual(page.counts, counts)
                self.assertEqual(set(page.rows), set(self.whole.labels))
                self.assertEqual(page.rows, self.whole.show(key).rows)
                # One reader process per ID and kit, nothing else is started.
                runs = [x for x in seen if x.startswith('RUN ')]
                self.assertEqual(len(runs), len(self.whole.labels) * len(specs))
                # The logged command spans several lines (reader code); its last line is CODE COPY ID.
                self.assertEqual({sum(x.endswith('/profile ' + name) for x in seen) for name in self.whole.labels}, {len(specs)})
                self.out.unlink()
        self.assertEqual([state(x) for x in roots], before)

    def test_hand_written_numbers_and_unknowns(self):
        want = {'normal/demo': (['60', '68', '8', '1', '1', '2', '6'], ['70', '65', '-5', '1', '1', '2', '-7']),
                'normal/gap': (['неизвестно'] * 7, ['70', '65', '-5', '1', '1', '2', '-7'])}
        for op, (local, leader) in want.items():
            home, name = self.whole.single(op)
            self.assertEqual(self.call(*self.args(home=home), env={'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C'}).returncode, 0)
            kind, money, text = k.Page(self.out.read_text(encoding='utf-8')).rows[name]
            self.assertEqual((kind, money[1][2:], money[2][2:]), ('result', local, leader))
            self.assertEqual(money[3][2:], ['не было'] * 2 + ['0'] * 5)
            self.out.unlink()

    def test_old_mode_has_the_same_records_without_money(self):
        self.assertEqual(self.call(*self.args(OLD, NEW, home=self.home), script='history_page.py').returncode, 0)
        html = self.out.read_text(encoding='utf-8')
        self.assertNotIn('После комиссий', html)
        for name in self.whole.labels:
            self.assertIn(name, html)

    def test_arguments_before_any_lookup(self):
        full = self.args()
        for args in (full[:2] + full[3:], full[:4], full[:1] + full[2:], ['--out', ' '] + full[2:],
                     full[:3] + [''] + full[4:], full[:4] + ['no-separator'], full + ['--x=1'], ['--out']):
            with self.subTest(args=args):
                run, seen = self.watched(*args)
                self.nothing(run)
                self.assertFalse([x for x in seen if str(self.small) in x or str(self.dir) in x or x.startswith(('RUN ', 'BAD '))])

    def test_stray_module_never_runs(self):
        kit, marker = self.copy(), self.tmp / 'executed'
        (kit / 'json.py').write_text(f'open({str(marker)!r}, "w").close()\n')
        self.nothing(self.call(*self.args(), kit=kit, flags=('-B',)), 2, '-I -B')
        self.assertFalse(marker.exists())

    def test_unknown_or_changed_kit(self):
        fake = self.tmp / 'unrelated'
        fake.mkdir()
        run, seen = self.watched(*self.args(NEW, f'unknown={fake}'))
        self.nothing(run, 2, 'опознанные')
        self.assertFalse([x for x in seen if str(fake) in x or str(self.small) in x or x.startswith('RUN ')])
        bad = self.copy()
        with (bad / 'tools/enot-eval/costs.py').open('ab') as f:
            f.write(b'#')
        self.nothing(self.call(*self.args(f'{t.NEW}={bad}')), 2, 'опознанные')

    def test_refused_places(self):
        link = self.tmp / 'ссылка'
        link.symlink_to(self.small / 'sessions', target_is_directory=True)
        cases = {'внутри': [self.small / 'x.html', self.small / 'sessions' / self.id / 'x.html', link / 'x.html',
                            self.dir / '..' / link.name / 'x.html', self.package / 'x.html',
                            self.package / 'tools/enot-eval/x.html', Path(t.KITS[t.NEW]) / 'tools/x.html'],
                 'Имя отчёта': [self.dir / 'x.txt', self.dir / 'NUL.html'], 'недоступна': [self.dir / 'нет/x.html']}
        before = [state(x) for x in (self.small, self.package)]
        for reason, places in cases.items():
            for place in places:
                with self.subTest(place=place):
                    run, seen = self.watched(*self.args(out=place))
                    self.nothing(run, 2, reason)
                    self.assertFalse([x for x in seen if x.startswith(('RUN ', 'BAD '))])
        self.assertEqual([state(x) for x in (self.small, self.package)], before)

    def test_existing_names_are_kept(self):
        victim = next(x for x in self.small.rglob('*') if x.is_file())
        original = victim.read_bytes()
        for name, make in {'file': lambda: self.out.write_text('OLD'), 'folder': self.out.mkdir,
                           'dangling': lambda: self.out.symlink_to(self.small / 'new.html'),
                           'symlink': lambda: self.out.symlink_to(victim), 'hard link': lambda: os.link(victim, self.out)}.items():
            with self.subTest(name):
                make()
                before = self.out.lstat()
                run = self.call(*self.args())
                self.assertEqual((run.returncode, run.stdout), (2, b''))
                self.assertIn('уже есть', run.stderr.decode())
                self.assertEqual((self.out.lstat().st_ino, self.out.lstat().st_mtime_ns), (before.st_ino, before.st_mtime_ns))
                self.assertEqual(list(self.dir.iterdir()), [self.out])
                self.out.rmdir() if name == 'folder' else self.out.unlink()
        self.assertEqual(victim.read_bytes(), original)
        self.assertFalse((self.small / 'new.html').exists())

    def test_changed_package_never_reaches_the_profile(self):
        kit, marker = self.copy(), self.tmp / 'executed'
        manifest = (kit / 'manifest.json').read_bytes()
        def refused(reason):
            run, seen = self.watched(*self.args(), kit=kit)
            self.nothing(run, 2, reason)
            self.assertFalse(marker.exists())
            self.assertFalse([x for x in seen if str(self.small) in x or x.startswith(('RUN ', 'BAD '))])
        for name in PROGRAMS:
            raw = (kit / name).read_bytes()
            entries = json.loads(manifest)
            if name != 'history_cost_report.py':        # the entry itself is the trust root
                with self.subTest(name=name, change='code and manifest together'):
                    evil = f'open({str(marker)!r}, "w").close()\n'.encode() + raw
                    (kit / name).write_bytes(evil)
                    entries[name] = hashlib.sha256(evil).hexdigest()
                    (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
                    refused(name)
            with self.subTest(name=name, change='only bytes'):
                (kit / name).write_bytes(raw + b'#')
                (kit / 'manifest.json').write_bytes(manifest)
                refused(name)
            (kit / name).write_bytes(raw)
            with self.subTest(name=name, change='not listed'):
                del entries[name]
                (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
                refused('Комплект не прошёл сверку')
        for name in ('tools/enot-eval/costs.py', 'start.py'):
            with self.subTest(name=name):
                (kit / 'manifest.json').write_bytes(manifest)
                raw = (kit / name).read_bytes()
                (kit / name).write_bytes(raw + b'#')
                refused(name)
                (kit / name).write_bytes(raw)
        for data in (b'', b'[]', b'\xff', manifest[:-1] + b',"start.py":"x"}'):
            with self.subTest(manifest=data[:3]):
                (kit / 'manifest.json').write_bytes(data)
                refused('Комплект не прошёл сверку')
        (kit / 'manifest.json').unlink()
        refused('Комплект не прошёл сверку')
        (kit / 'manifest.json').write_bytes(manifest)
        self.assertEqual(self.call(*self.args(), kit=kit).returncode, 0)

    def test_false_money_makes_no_file(self):
        def hide(e):
            e['accounts']['local'].update(state='withheld', entry=None, exit=None, gross=None, fees=None, other_costs=None, net=None)
        for label, change in {
                'same net, other prices': lambda e: e['accounts']['local'].update(entry=70, exit=78),
                'consistent profit': lambda e: e['accounts']['local'].update(exit=69, gross=9, net=7),
                'hidden outcome': hide, 'hidden money': lambda e: e.update(detail='not_reconciled', accounts=None)}.items():
            with self.subTest(label):
                made, said = self.load()
                real = made.observe
                def false(*a):
                    rules, answer, cost = real(*a)
                    cost = copy.deepcopy(cost)
                    change(cost['episodes'][0])
                    return rules, answer, cost
                made.observe = false
                self.assertEqual(made.main(self.args()), 2)
                self.assertIn('не следует из проводок', said[0])
                self.assertEqual(list(self.dir.iterdir()), [])

    def test_change_during_the_run(self):
        home, name = self.whole.single('normal/demo')
        kit = self.copy()
        victims = {'source': home / 'sessions' / name / 'late', 'package program': kit / 'history_money.py',
                   'package file': kit / 'start.py', 'manifest': kit / 'manifest.json', 'name taken': self.out}
        real = subprocess.run
        for label, victim in victims.items():
            with self.subTest(label):
                raw = victim.read_bytes() if victim.exists() else None
                def during(*a, **kw):
                    victim.write_bytes((raw or b'') + b' #')
                    return real(*a, **kw)
                made, said = self.load(kit)
                with patch.object(subprocess, 'run', during):
                    self.assertEqual(made.main(self.args(home=home)), 2, said)
                self.assertEqual(list(self.dir.iterdir()), [self.out] if label == 'name taken' else [])
                victim.unlink() if raw is None else victim.write_bytes(raw)
        made, said = self.load(kit)
        with patch.object(subprocess, 'run', side_effect=subprocess.TimeoutExpired('reader', 1)):
            self.assertEqual(made.main(self.args(home=home)), 2)
        self.assertIn('не ответила', said[0])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_consistent_package_change_during_run(self):
        # Both endpoint manifests can be individually valid yet be different releases.
        for name in ('start.py', 'history_cost_report.py', 'manifest.json'):
            with self.subTest(name=name):
                kit = self.copy()
                made, said = self.load(kit)
                real = made.build
                def during(args):
                    answer = real(args)
                    manifest = kit / 'manifest.json'
                    if name == 'manifest.json':
                        manifest.write_bytes(manifest.read_bytes() + b' ')
                    else:
                        target = kit / name
                        changed = target.read_bytes() + b'\n# changed while report runs\n'
                        target.write_bytes(changed)
                        entries = json.loads(manifest.read_bytes())
                        entries[name] = hashlib.sha256(changed).hexdigest()
                        manifest.write_text(json.dumps(entries, ensure_ascii=False), encoding='utf-8')
                    return answer
                made.build = during
                try:
                    self.assertEqual(made.main(self.args()), 2, said)
                    self.assertIn('Комплект изменился', said[0])
                    self.assertEqual(list(self.dir.iterdir()), [])
                finally:
                    self.out.unlink(missing_ok=True)  # keep red subcases independent

    def test_commit_decides_the_code(self):
        real_link, broken = os.link, OSError('broken')
        def late(src, dst):
            real_link(src, dst)
            raise KeyboardInterrupt
        def foreign(src, dst):
            self.out.write_text('FOREIGN')
            return real_link(src, dst)
        for label, name, effect, code in (('late interrupt', 'link', late, 0), ('no hard links', 'link', broken, 3),
                                          ('stopped', 'link', KeyboardInterrupt, 3), ('sync', 'fsync', broken, 3),
                                          ('foreign file', 'link', foreign, 3)):
            with self.subTest(label):
                made, said = self.load()
                with patch.object(os, name, side_effect=effect):
                    self.assertEqual(made.main(self.args()), code, said)
                self.assertEqual(list(self.dir.iterdir()), [self.out] if label in ('late interrupt', 'foreign file') else [])
                if code == 0:
                    self.assertIn(hashlib.sha256(self.out.read_bytes()).hexdigest(), said[0])
                    self.assertEqual(k.Page(self.out.read_text(encoding='utf-8')).counts, [0, 1, 0, 0, 0])
                elif label == 'foreign file':
                    self.assertEqual(self.out.read_text(), 'FOREIGN')
                self.out.unlink(missing_ok=True)

    @unittest.skipUnless(os.path.exists('/dev/full'), 'Linux only')
    def test_dead_console_and_unwritable_folder(self):
        self.nothing(self.call(*self.args(out='/proc/x.html')), 3, 'не записан')
        with open('/dev/full', 'wb') as full:
            self.assertEqual(self.call(*self.args(), stdout=full, stderr=full).returncode, 0)
        self.assertEqual(list(self.dir.iterdir()), [self.out])


if __name__ == '__main__':
    unittest.main(verbosity=2)

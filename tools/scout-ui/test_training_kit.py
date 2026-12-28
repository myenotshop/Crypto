"""python3 -B -m unittest -v test_training_kit

Synthetic data only. HOME is a temporary folder; its Enot-M1-v01 is made here by the engine itself.
The kit is built by training_kit.py into a temporary delivery folder and unpacked there by the unzip program.
"""
import json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training_kit as k
import training_start as t

app = t.engine()
UNZIP = shutil.which('unzip')


def tree(folder):
    """Names, bytes, kind, inode, times: also shows a file that was rewritten with the same bytes."""
    rows = []
    for p in (folder, *sorted(folder.rglob('*'))):
        s = p.lstat()
        rows.append([str(p), s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
                     sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else None])
    return sha256(json.dumps(rows).encode()).hexdigest()


def tool(*args, cwd=None):
    done = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'training_kit.py'), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd)
    return done.returncode, done.stdout + done.stderr


DRIVER = r'''
import sys, json, types
from unittest.mock import patch
launcher, step, folder, name = sys.argv[1:]
raw = open(launcher, 'rb').read()
made = types.ModuleType('training_launch')
made.__file__ = launcher
exec(compile(raw, launcher, 'exec'), made.__dict__)
asked = []
class P:
    def action(self):
        asked.append('action')
        return 'new' if step == 'create' else 'open'
    def folder(self, a): return folder
    def agree(self, text): return folder in text
    def refuse(self, text): print('REFUSE', text)
    def show(self, app, s, path):
        global out
        future = AssertionError('future touched')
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
code = made.start(launcher, P())
print(json.dumps([code, out, asked]))
'''


@unittest.skipUnless(UNZIP, 'no unzip program')
class Kit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.tmp.name).resolve()
        cls.home = cls.top / 'user'
        cls.usual = cls.home / 'Enot-M1-v01'
        cls.home.mkdir()
        cls.env = patch.dict(os.environ, HOME=str(cls.home), USERPROFILE=str(cls.home))
        cls.env.start()
        own = app.Episodes(cls.usual)          # the imitation of the usual profile, made by the engine itself
        cls.foreign = own.new()
        own.reveal(cls.foreign)
        cls.enot = cls.top / 'Enot'              # the delivery root of the guide
        for part in ('k', 'b', 'main', 'old', 'new', 'out'):
            (cls.enot / part).mkdir(parents=True)
            (cls.enot / part / 'note.txt').write_bytes(f'synthetic {part}\n'.encode())
        (cls.enot / 'sample').mkdir()
        (cls.enot / 'sample' / 'SAMPLE.json').write_bytes(b'{"synthetic": true}\n')
        (cls.enot / 'k' / 'HANDOFF.json').write_bytes(b'{"synthetic": true}\n')
        cls.zip = cls.enot / 'train.zip'
        code, text = tool('--out', cls.zip)
        assert code == 0, text
        cls.sha = sha256(cls.zip.read_bytes()).hexdigest()
        cls.kit = cls.enot / 'train'
        done = subprocess.run([UNZIP, '-q', str(cls.zip), '-d', str(cls.kit)], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        cls.fixed = (cls.usual, cls.enot)

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.before = [tree(x) for x in self.fixed]
        self.work = Path(tempfile.mkdtemp(dir=self.top))

    def tearDown(self):
        self.assertEqual([tree(x) for x in self.fixed], self.before, 'usual profile or delivery folder changed')

    def copy(self, name):
        """A second delivery root with its own unpacked copy, for substitutions."""
        root = self.work / name
        root.mkdir()
        shutil.copytree(self.kit, root / 'train')
        return root / 'train'

    def launch(self, kit, step, folder, name='-', cwd=None):
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER, str(kit / k.LAUNCH), step, str(folder), name],
                              capture_output=True, text=True, cwd=cwd or self.work, env={**os.environ})
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout.splitlines()[-1]), done.stdout + done.stderr

    # ---- the archive and its checks

    def test_build_is_deterministic_and_checked(self):
        again = self.work / 'again.zip'
        self.assertEqual(tool('--out', again)[0], 0)
        self.assertEqual(again.read_bytes(), self.zip.read_bytes())
        self.assertEqual(tool('--check', self.zip, self.sha), (0, f'Комплект тренировки принят: {k.FORMAT}\nSHA-256: {self.sha}\n'))
        code, text = tool('--check-unpacked', self.zip, self.sha, self.kit, cwd=self.home)
        self.assertEqual(code, 0, text)
        with zipfile.ZipFile(self.zip) as z:
            self.assertEqual(sorted(z.namelist()), sorted(k.NAMES))
        info = json.loads((self.kit / k.MANIFEST).read_bytes())
        self.assertEqual(info['files'], {x: sha256((self.kit / x).read_bytes()).hexdigest() for x in k.NAMES if x != k.MANIFEST})
        self.assertEqual((self.kit / 'training_start.py').read_bytes(), (HERE / 'training_start.py').read_bytes())
        self.assertEqual(sorted(k.MODULES), sorted(t.load('manifest_check.py').module_paths()))
        self.assertEqual(k.ENGINE, t.ENGINE)
        self.assertEqual(k.HELPERS, t.PINNED)

    def test_start_has_no_fallback(self):
        cmd = (self.kit / k.CMD).read_bytes().decode('ascii')
        self.assertEqual(cmd.count('training.pyw'), 2)
        self.assertEqual(cmd.count('%~dp0training.pyw'), 2)
        self.assertIn('|| exit /b 2', cmd)
        self.assertIn('NoDefaultCurrentDirectoryInExePath=1', cmd)
        self.assertNotIn('cd /d "%~dp0"', cmd)
        guide = (self.kit / k.GUIDE).read_text()
        self.assertLess(guide.index('certutil -hashfile C:\\Enot\\train\\Проверка'), guide.index('--check C:'))
        for word in ('start.py', 'Разведчик', 'case_desktop'):
            self.assertNotIn(word, cmd)
        launcher = (self.kit / k.LAUNCH).read_text(encoding='utf-8')
        self.assertNotIn('import case_desktop', launcher)
        self.assertIn('made.main(ask, protect=[root])', launcher)
        done = subprocess.run([sys.executable, '-B', str(self.kit / k.LAUNCH)], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 2)
        self.assertIn('-I -B', done.stderr)

    def test_archive_substitutions(self):
        raw = self.zip.read_bytes()
        bad = self.work / 'bad.zip'
        def refused(data, number=None):
            bad.write_bytes(data)
            code, text = tool('--check', bad, number or sha256(data).hexdigest())
            self.assertEqual(code, 2, text)
            return text
        self.assertIn('не совпал', tool('--check', self.zip, '0' * 64)[1])
        with zipfile.ZipFile(self.zip) as z:
            files = {x: z.read(x) for x in z.namelist()}
        def repack(files, method=zipfile.ZIP_STORED):
            out = self.work / 'x.zip'
            out.unlink(missing_ok=True)
            with zipfile.ZipFile(out, 'w', method) as z:
                for name, data in files.items():
                    z.writestr(name, data)
            return out.read_bytes()
        self.assertIn('Состав', refused(k.pack({**files, 'extra.py': b'x'})))
        self.assertIn('Состав', refused(k.pack({x: v for x, v in files.items() if x != 'tools/enot-eval/trial.py'})))
        self.assertIn('training_start.py', refused(k.pack({**files, 'training_start.py': files['training_start.py'] + b'\n'})))
        self.assertIn('другой версии', refused(k.pack({**files, 'tools/enot-eval/trial.py': files['tools/enot-eval/trial.py'] + b'#'})))
        self.assertIn('отличается', refused(k.pack({**files, k.LAUNCH: files[k.LAUNCH] + b'#'})))
        self.assertIn('отличается', refused(k.pack({**files, k.MANIFEST: files[k.MANIFEST].replace(b'true', b'false', 1)})))
        self.assertIn('проверки', refused(k.pack({**files, f'{k.CHECKS}/{k.OWN}': b'print(1)'})))
        self.assertIn('повреждён', refused(repack(files, zipfile.ZIP_DEFLATED)))
        self.assertIn('отличается', refused(repack(dict(reversed(files.items())))))
        self.assertIn('повреждён', refused(raw[:-30]))

    def test_unpacked_substitutions(self):
        cases = {
            'emptydir': lambda x: (x / 'unexpected').mkdir(),
            'oversized': lambda x: (x / k.MANIFEST).write_bytes(b'x' * (k.MAX_FILE + 1)),
            'extra': lambda x: (x / 'json.py').write_bytes(b'raise SystemExit(0)\n'),
            'missing': lambda x: (x / 'tools/enot-eval/trial.py').unlink(),
            'engine': lambda x: (x / 'tools/enot-eval/trial.py').write_bytes((x / 'tools/enot-eval/trial.py').read_bytes() + b'#'),
            'start': lambda x: (x / 'training_start.py').write_bytes((x / 'training_start.py').read_bytes() + b'#'),
            'link': lambda x: (shutil.copy(x / 'tools/enot-eval/test_trial.py', x.parent / 'test_trial.py'), (x / 'tools/enot-eval/test_trial.py').unlink(),
                               (x / 'tools/enot-eval/test_trial.py').symlink_to(x.parent / 'test_trial.py')),
            'cmd': lambda x: (x / k.CMD).write_bytes(b'@echo off\r\npy -3 start.py\r\n'),
            'manifest': lambda x: (x / k.MANIFEST).write_bytes(b'{}'),
            'launcher': lambda x: (x / k.LAUNCH).write_bytes((x / k.LAUNCH).read_bytes() + b'#'),
            'hardlink': lambda x: (shutil.copy(x / 'manifest_check.py', x.parent / 'outside.py'), (x / 'manifest_check.py').unlink(),
                                   os.link(x.parent / 'outside.py', x / 'manifest_check.py')),
        }
        inside = set(cases)       # also refused by the start itself
        for name, change in cases.items():
            with self.subTest(name):
                kit = self.copy(name)
                change(kit)
                code, text = tool('--check-unpacked', self.zip, self.sha, kit)
                self.assertEqual(code, 2, text)
                target = self.work / f'profile-{name}'
                if name in inside:
                    (code, out, asked), text = self.launch(kit, 'create', target)
                    self.assertEqual((code, asked), (2, []), text)
                    self.assertFalse(target.exists())
                    self.assertIn('Тренировка не открыта', text)

    # ---- the start and the protected roots

    def test_ordinary_start_without_protect_writes_into_the_delivery(self):
        """RED for the ordinary path: training_start.main without a list accepts a folder beside the parts."""
        kit = self.copy('plain')
        root = kit.parent
        (root / 'out').mkdir()
        target = root / 'out' / 'mine'
        script = r'''
import sys, types
path, folder = sys.argv[1:]
made = types.ModuleType('training_start'); made.__file__ = path
exec(compile(open(path, 'rb').read(), path, 'exec'), made.__dict__)
class P:
    def action(self): return 'new'
    def folder(self, a): return folder
    def agree(self, text): return True
    def refuse(self, text): print(text)
    def show(self, *a): pass
print(made.main(P()))
'''
        done = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(kit / 'training_start.py'), str(target)],
                              capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.stdout.split()[-1], '0', done.stdout + done.stderr)
        self.assertTrue((target / t.MARK).is_file(), 'the ordinary path did not write there')
        other = root / 'out' / 'mine2'
        (code, out, asked), text = self.launch(kit, 'create', other)
        self.assertEqual(code, 2, text)
        self.assertFalse(other.exists())
        self.assertIn('совпадает с основной, программой или архивной либо вложена', text)

    def test_every_part_of_the_delivery_is_protected(self):
        places = [self.enot / x / 'mine' for x in ('k', 'b', 'main', 'old', 'new', 'sample', 'out')]
        places += [self.enot / 'mine', self.kit / 'mine', self.usual / 'mine', self.usual, self.enot, self.home / 'enot-m1-v01']
        for place in places:
            with self.subTest(str(place)):
                (code, out, asked), text = self.launch(self.kit, 'create', place)
                self.assertEqual(code, 2, text)
                self.assertFalse(place.exists() and place not in (self.usual, self.enot))

    def test_delivery_root_must_be_an_ordinary_folder(self):
        at_home = self.home / 'train'
        shutil.copytree(self.kit, at_home)
        try:
            (code, out, asked), text = self.launch(at_home, 'create', self.work / 'p')
            self.assertEqual((code, asked), (2, []), text)
            self.assertIn('домашнюю', text)
        finally:
            shutil.rmtree(at_home)
        real = self.copy('real')
        via = self.work / 'via'
        via.symlink_to(real.parent)
        (code, out, asked), text = self.launch(via / 'train', 'create', self.work / 'p')
        self.assertEqual((code, asked), (2, []), text)
        self.assertIn('ссылк', text)

    def test_nested_handoff_extraction_is_refused(self):
        root = self.work / 'Delivery'
        (root / 'Архив').mkdir(parents=True)
        (root / 'Архив' / 'HANDOFF.json').write_bytes(b'{}')
        (root / 'out').mkdir()
        direct = root / 'train'
        nested = root / 'wrapper' / 'train'
        shutil.copytree(self.kit, direct)
        shutil.copytree(self.kit, nested)
        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, direct)[0], 0)
        before = tree(root)
        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, nested)[0], 2)
        target = root / 'out' / 'mine'
        for kit in (direct, nested):
            (code, out, asked), text = self.launch(kit, 'create', target)
            self.assertEqual(code, 2, text)
            self.assertFalse(target.exists())
            if kit == nested:
                self.assertEqual(asked, [])
        self.assertEqual(tree(root), before)

    def test_whole_path_from_the_unpacked_kit(self):
        folder = self.top / 'Training' / 'Моя тренировка'
        folder.parent.mkdir(exist_ok=True)
        def go(step, name='-'):
            (code, out, asked), text = self.launch(self.kit, step, folder, name, cwd=self.home)
            self.assertEqual(code, 0, text)
            self.assertIn(f'Защищена папка передачи: {self.enot}', text)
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
        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, self.kit)[0], 0, 'the kit changed by its use')
        print(f'\nID {name} pin {pin} result {got}', file=sys.stderr)


if __name__ == '__main__':
    unittest.main()

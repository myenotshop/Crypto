"""python3 -B -m unittest -v test_training_kit2

Synthetic data only, HOME is a temporary folder. Kit 2 is the output of training_kit2.py unpacked by unzip; the handoff is
the synthetic enot-scout-handoff/1 archive of test_training_bind. Every start runs in its own isolated process.
Linux imitation: no Windows, Tk, NTFS, junction or 8.3.
"""
import json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
from hashlib import sha1, sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training_kit as k1
import training_kit2 as k
import training_start as t
from test_training_kit import tree
from test_training_bind import handoff_zip

app = t.engine()
UNZIP = shutil.which('unzip')

DRIVER = r'''
import sys, json, types, os, shutil
from unittest.mock import patch
launcher, root, handoff, archive, number, step, folder, name, swap = sys.argv[1:]
m = types.ModuleType('training_launch'); m.__file__ = launcher
exec(compile(open(launcher, 'rb').read(), launcher, 'exec'), m.__dict__)
asked = []
class P:
    def binding(self):
        asked.append('binding')
        if step == 'nobind':
            return None
        if step == 'partial':
            return [root, handoff, archive]
        return [root, handoff, archive, number]
    def action(self):
        asked.append('action')
        return 'new' if step == 'create' else 'open'
    def folder(self, a): return folder
    def agree(self, text):
        asked.append('agree')
        if asked.count('agree') == 1:
            if step == 'cancelmap':
                return False
            assert 'ЕЩЁ НИЧЕГО НЕ ЗАПИСАНО' in text and 'неизвестны' in text and root in text, text
            if swap == 'aftermap':
                os.mkdir(os.path.join(root, 'second')); open(os.path.join(root, 'second', 'HANDOFF.json'), 'wb').close()
            return True
        if swap == 'root':
            os.rename(root, root + '.old'); os.mkdir(root); shutil.copytree(root + '.old/' + os.path.basename(handoff), handoff)
        elif swap == 'part':
            os.mkdir(os.path.join(root, 'second')); open(os.path.join(root, 'second', 'HANDOFF.json'), 'wb').close()
        return True
    def refuse(self, text): print('REFUSE', text)
    def show(self, app, s, path):
        global out
        asked.append('show')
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
        elif step == 'reveal':
            pin = s.read(name)[0]; out = s.reveal(name, expected_pin=pin)
        elif step.startswith('stale-'):
            # The window is open and agreed; the layout changes between actions, never inside one.
            act, change = step[6:], swap.split('+')
            pin = s.read(name)[0] if act == 'reveal' else None
            mutate(change[0])
            snap = layout()
            def attempt():
                try:
                    if act == 'new':
                        s.new()
                    elif act == 'reveal':
                        s.reveal(name, expected_pin=pin)
                    elif act == 'read':
                        s.read(name)
                    else:
                        s.names()
                    return 'done'
                except Exception as error:
                    return [type(error).__name__, str(error)]
            # Audit only the replaced runtime panel, not any protected/real files.
            if change[0] in ('owned-hardlink', 'owned-oversize'):
                home = os.path.expanduser('~')
                [rt] = [os.path.join(home, x) for x in os.listdir(home) if x.startswith('enot-training-runtime-')]
                monitored = os.path.join(rt, 'tools','enot-eval','panel.py')
                def audit(event, args):
                    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)) and os.fsdecode(args[0]) == monitored:
                        print('UNOWNED_OR_OVERSIZE_READ')
                sys.addaudithook(audit)
            got = attempt()
            if 'restore' in change:
                mutate('restore-' + change[0])
            act = 'names'          # the next action of the same window: the list
            out = [got, attempt(), snap == layout()]
def layout():
    rows = []
    for top, dirs, files in sorted(os.walk(os.path.dirname(root))):
        for x in sorted(dirs + files):
            st = os.lstat(os.path.join(top, x)); rows.append([os.path.join(top, x), st.st_ino, st.st_size, st.st_mtime_ns])
    return rows
def append(path, raw=b'\0'):
    with open(path, 'ab') as f:
        f.write(raw)
def mutate(change):
    kit = os.path.dirname(launcher)
    if change == 'root-copy':
        os.rename(root, root + '.old'); shutil.copytree(root + '.old', root)
    elif change == 'part-renamed':
        os.rename(os.path.join(root, 'b'), os.path.join(root, 'b2'))
    elif change == 'restore-part-renamed':
        os.rename(os.path.join(root, 'b2'), os.path.join(root, 'b'))
    elif change == 'archive':
        append(archive)
    elif change == 'unpacked':
        part = sorted(x for x in os.listdir(handoff) if x != 'HANDOFF.json' and os.path.isfile(os.path.join(handoff, x)))[0]
        append(os.path.join(handoff, part))
    elif change == 'kit':
        append(os.path.join(kit, 'Начните с этого файла.txt'), b'\r\n')
    elif change == 'kit-moved':
        os.rename(kit, kit + '.old'); shutil.copytree(kit + '.old', kit)
    elif change.startswith('owned-'):
        home = os.path.expanduser('~')
        [tmp] = [os.path.join(home, x) for x in os.listdir(home) if x.startswith('enot-training-runtime-')]
        if change == 'owned-copy':
            os.rename(tmp, os.path.join(home, 'original-runtime'))
            shutil.copytree(os.path.join(home, 'original-runtime'), tmp)
        elif change == 'owned-root-link':
            os.rename(tmp, os.path.join(home, 'original-runtime'))
            os.symlink(os.path.join(home, 'original-runtime'), tmp, target_is_directory=True)
        elif change == 'owned-foreign':
            alien = os.path.join(home, 'alien')
            os.mkdir(alien)
            open(os.path.join(alien, 'sentinel.txt'), 'wb').write(b'foreign synthetic data')
            os.rename(tmp, os.path.join(home, 'original-runtime'))
            os.rename(alien, tmp)
        elif change == 'owned-hardlink':
            panel = os.path.join(tmp, 'tools', 'enot-eval', 'panel.py')
            external = os.path.join(home, 'external-panel.py')
            shutil.copyfile(panel, external)
            os.unlink(panel)
            os.link(external, panel)
        elif change == 'owned-empty-dir':
            os.mkdir(os.path.join(tmp, 'foreign-empty'))
        elif change == 'owned-oversize':
            panel = os.path.join(tmp, 'tools', 'enot-eval', 'panel.py')
            with open(panel, 'ab') as fp:
                fp.truncate(16 << 20)
        else:
            assert False, change
    elif change == 'runtime':
        home = os.path.expanduser('~')
        [tmp] = [os.path.join(home, x) for x in os.listdir(home) if x.startswith('enot-training-runtime-')]
        append(os.path.join(tmp, 'tools', 'enot-eval', 'panel.py'), b'\n')
    else:
        assert change == 'none', change
out = None
code = m.start(launcher, P())
print(json.dumps([code, out, asked]))
'''


DIRECT=r'''
import sys, types, runpy
class Root:
    def withdraw(self): pass
    def deiconify(self): pass
    def title(self, text): print('DIRECT_WINDOW',text)
tk=types.ModuleType('tkinter')
tk.Tk=Root
tk.messagebox=types.SimpleNamespace(askyesnocancel=lambda *a,**kw:True,askokcancel=lambda *a,**kw:True,showerror=lambda *a,**kw:None)
tk.filedialog=types.SimpleNamespace(askdirectory=lambda *a,**kw:sys.argv[2])
tk.simpledialog=types.SimpleNamespace(askstring=lambda *a,**kw:'escaped')
tk.ttk=types.SimpleNamespace()
sys.modules['tkinter']=tk
sys.path.insert(0,str(__import__('pathlib').Path(sys.argv[1]).parent))
runpy.run_path(sys.argv[1],run_name='__main__')
'''

def tool(*args, script='training_kit2.py'):
    done = subprocess.run([sys.executable, '-I', '-B', str(HERE / script), *map(str, args)], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def blob(raw):
    return sha1(b'blob %d\0' % len(raw) + raw).hexdigest()


@unittest.skipUnless(UNZIP, 'no unzip program')
class Kit2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.tmp.name).resolve()
        cls.home = cls.top / 'user'
        cls.usual = cls.home / 'Enot-M1-v01'
        cls.home.mkdir()
        cls.env = patch.dict(os.environ, HOME=str(cls.home), USERPROFILE=str(cls.home))
        cls.env.start()
        own = app.Episodes(cls.usual)
        own.reveal(own.new())
        (cls.top / 'build').mkdir()
        cls.zip = cls.top / 'build' / 'train2.zip'
        code, text = tool('--out', cls.zip)
        assert code == 0, text
        cls.sha = sha256(cls.zip.read_bytes()).hexdigest()
        cls.kit = cls.top / 'build' / 'train2'
        done = subprocess.run([UNZIP, '-q', str(cls.zip), '-d', str(cls.kit)], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        cls.handoff = handoff_zip('a')
        cls.handoff_sha = sha256(cls.handoff).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.work = Path(tempfile.mkdtemp(dir=self.top))
        self.before = tree(self.usual)

    def tearDown(self):
        self.assertFalse(list(self.home.glob('enot-training-runtime-*')), 'runtime left behind')
        self.assertEqual(tree(self.usual), self.before, 'usual profile changed')

    def delivery(self, name='Enot', handoff='k'):
        """The guide's layout: kit.zip, the unpacked handoff, other parts and train2, all directly in one root."""
        root = self.work / name
        root.mkdir()
        (root / 'kit.zip').write_bytes(self.handoff)
        done = subprocess.run([UNZIP, '-q', str(root / 'kit.zip'), '-d', str(root / handoff)], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        (root / 'b').mkdir(); (root / 'b' / 'BUNDLE.json').write_bytes(b'{"synthetic": true}\n')
        for part in ('main', 'old'):
            (root / part / 'tools' / 'enot-eval').mkdir(parents=True)
            (root / part / 'tools' / 'enot-eval' / 'note.txt').write_bytes(b'synthetic\n')
        (root / 'sample').mkdir(); (root / 'sample' / 'SAMPLE.json').write_bytes(b'{"synthetic": true}\n')
        (root / 'out').mkdir()
        shutil.copytree(self.kit, root / 'train2')
        shutil.copy(self.zip, root / 'train2.zip')
        return root

    def run_kit(self, root, step, folder, name='-', swap='-', kit=None, handoff=None, archive=None, number=None):
        args = [(kit or root / 'train2') / k.LAUNCH, root, handoff or root / 'k', archive or root / 'kit.zip',
                number or self.handoff_sha, step, folder, name, swap]
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER, *map(str, args)], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout.splitlines()[-1]), done.stdout + done.stderr

    # (1) deterministic build, every file checked in the archive and in the unpacked folder

    def test_build_is_deterministic_and_checked(self):
        again = self.top / 'build' / 'again.zip'
        self.assertEqual(tool('--out', again)[0], 0)
        self.assertEqual(again.read_bytes(), self.zip.read_bytes())
        again.unlink()
        files = k.unpack(self.zip.read_bytes())
        self.assertEqual(set(files), k.NAMES)
        self.assertNotIn(k1.LAUNCH, files, 'kit 2 must not carry the old unbound launcher')
        payload = k.unpack(files[k.PAYLOAD], k.FIXED)
        self.assertEqual(sha256(payload['training_bind.py']).hexdigest(), k.BIND)
        self.assertEqual(sha256(payload['training_start.py']).hexdigest(), k.START)
        self.assertEqual(k.engine_digest(payload), k.ENGINE)
        self.assertTrue(set(k.FIXED).isdisjoint(files))
        self.assertEqual(json.loads(files[k.MANIFEST])['files'], {x: sha256(v).hexdigest() for x, v in files.items() if x != k.MANIFEST})
        self.assertEqual(tool('--check', self.zip, self.sha)[0], 0)
        code, text = tool('--check-unpacked', self.zip, self.sha, self.kit)
        self.assertEqual(code, 0, text)
        # every single file: changed in the archive (re-packed by the standard packer) and in the unpacked copy
        for name in sorted(k.NAMES):
            with self.subTest(name):
                bad = dict(files, **{name: files[name] + b'\n'})
                path = self.work / f'{sha256(name.encode()).hexdigest()}.zip'
                path.write_bytes(k.pack(bad))
                self.assertEqual(tool('--check', path, sha256(path.read_bytes()).hexdigest())[0], 2)
                copy = self.work / 'u' / sha256(name.encode()).hexdigest()
                shutil.copytree(self.kit, copy)
                (copy / name).write_bytes(files[name] + b'\n')
                self.assertEqual(tool('--check-unpacked', self.zip, self.sha, copy)[0], 2)
        for name in sorted(k.FIXED):
            with self.subTest(payload=name):
                bad_payload = dict(payload, **{name: payload[name] + b'\n'})
                bad = dict(files, **{k.PAYLOAD: k.pack(bad_payload)})
                path = self.work / ('runtime-' + sha256(name.encode()).hexdigest() + '.zip')
                path.write_bytes(k.pack(bad))
                self.assertEqual(tool('--check', path, sha256(path.read_bytes()).hexdigest())[0], 2)
        extra = self.work / 'extra'
        shutil.copytree(self.kit, extra)
        (extra / k1.LAUNCH).write_bytes(b'# old launcher dropped in\n')
        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, extra)[0], 2)
        self.assertEqual(tool('--check', self.zip, '0' * 64)[0], 2)

    def test_old_kit_is_kept_and_distinct(self):
        old = self.work / 'train.zip'
        self.assertEqual(tool('--out', old, script='training_kit.py')[0], 0)
        old_sha = sha256(old.read_bytes()).hexdigest()
        self.assertEqual(tool('--check', old, old_sha, script='training_kit.py')[0], 0)
        self.assertNotEqual(old_sha, self.sha)
        self.assertEqual(tool('--check', old, old_sha)[0], 2, 'the kit-2 checker must not accept the old kit')
        self.assertEqual(tool('--check', self.zip, self.sha, script='training_kit.py')[0], 2)
        pins = {'training_kit.py': '80970861d6bc4199370752b9f18c11d6052b8eb9', 'training_start.py': 'd9e5ee5ca6eae727d87d363e577d73a08105cd2b',
                'training_bind.py': 'f2b8543888d89d84cff0daba9879fc7e1150fcae', 'test_training_bind.py': '0d39cf95424491327a942ce24f529ec71838c964',
                'test_training_kit.py': '41c09064e03beac77d7a40253515103cf02c46de', 'handoff_kit.py': '119dae144020dbd69bfcf4f44e699bfb49b29018',
                'selector_bundle.py': 'fe0716b60b9a3af1faf028e29b759efc79070049', 'bundle_kit.py': 'bd8272d5a2bde8f69e5984de3bb9977d0711da30'}
        for name, pin in pins.items():
            self.assertEqual(blob((HERE / name).read_bytes()), pin, name)

    # (2) no binding, wrong data or a substituted start: refused before the first write, no fallback

    def alter_runtime(self, root, name, raw):
        path = root / 'train2' / k.PAYLOAD
        fixed = k.unpack(path.read_bytes(), k.FIXED)
        fixed[name] = raw
        path.write_bytes(k.pack(fixed))

    def test_refusals_before_writing(self):
        other = handoff_zip('b')
        cases = {
            'nobind': dict(step='nobind', asked=['binding']),
            'partial': dict(step='partial', asked=['binding']),
            'cancelmap': dict(step='cancelmap', asked=['binding', 'agree'], code=1),
            'short_sha': dict(number='abc', asked=['binding']),
            'wrong_sha': dict(number='0' * 64, asked=['binding']),
            'other_archive': dict(prep=lambda r: (r / 'kit2.zip').write_bytes(other), archive='{root}/kit2.zip',
                                  number=sha256(other).hexdigest(), asked=['binding']),
            'handoff_elsewhere': dict(handoff='{work}/k-moved', prep=lambda r: shutil.copytree(r / 'k', r.parent / 'k-moved'), asked=['binding']),
            'kit_elsewhere': dict(kit='{work}/train2', prep=lambda r: shutil.copytree(r / 'train2', r.parent / 'train2'), asked=['binding']),
            'second_handoff': dict(prep=lambda r: shutil.copytree(r / 'k', r / 'k2'), asked=['binding']),
            'changed_start': dict(prep=lambda r: (r / 'train2' / 'training_start.py').write_bytes(
                (HERE / 'training_start.py').read_bytes() + b'\nopen(' + repr(str(r.parent / 'marker')).encode() + b', "w").close()\n')),
            'changed_runtime': dict(prep=lambda r: self.alter_runtime(r, 'training_start.py',
                (HERE / 'training_start.py').read_bytes() + b'\nopen(' + repr(str(r.parent / 'marker')).encode() + b', "w").close()\n')),
            'changed_bind': dict(prep=lambda r: (r / 'train2' / 'training_bind.py').write_bytes(b'def bind(*a): return {}\n')),
            'old_launcher_added': dict(prep=lambda r: shutil.copy(r / 'train2' / k.LAUNCH, r / 'train2' / k1.LAUNCH)),
            'launcher_edited': dict(prep=lambda r: (r / 'train2' / k.LAUNCH).write_bytes((r / 'train2' / k.LAUNCH).read_bytes() + b'# edit\n')),
            'after_map': dict(swap='aftermap', asked=['binding', 'agree']),
        }
        for name, case in cases.items():
            with self.subTest(name):
                shell = self.work / name
                shell.mkdir()
                with patch.object(self, 'work', shell):
                    root = self.delivery()
                (case.get('prep') or (lambda r: None))(root)
                fill = lambda x: Path(x.format(root=root, work=shell)) if x else None
                before, target = tree(shell), self.top / 'Training' / name
                (code, out, asked), text = self.run_kit(root, case.get('step', 'create'), target, swap=case.get('swap', '-'),
                                                        kit=fill(case.get('kit')), handoff=fill(case.get('handoff')),
                                                        archive=fill(case.get('archive')), number=case.get('number'))
                self.assertEqual((code, asked), (case.get('code', 2), case.get('asked', [])), text)
                self.assertIn('Тренировка не открыта' if code == 2 else 'Отменено', text)
                self.assertFalse(target.exists())
                self.assertFalse((shell / 'marker').exists(), 'substituted code ran')
                if case.get('swap') is None:
                    self.assertEqual(tree(shell), before)

    def test_plain_command_line_without_binding_is_refused(self):
        root = self.delivery()
        before = tree(root)
        for args in (['--map'], ['--map', str(root)], [str(root), str(root / 'k'), str(root / 'kit.zip'), self.handoff_sha]):
            done = subprocess.run([sys.executable, '-I', '-B', str(root / 'train2' / k.LAUNCH), *args], capture_output=True, text=True,
                                  cwd=self.work, env=dict(os.environ, DISPLAY=''))
            self.assertEqual(done.returncode, 2, done.stderr)
        done = subprocess.run([sys.executable, '-B', str(root / 'train2' / k.LAUNCH)], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 2)
        self.assertIn('-I -B', done.stderr)
        self.assertEqual(tree(root), before)

    # (3) the lawful path: map before writing, a new profile outside R, plan before outcome, reveal, restart, second reading

    def test_lawful_new_profile(self):
        root = self.delivery()
        before = tree(root)
        folder = self.top / 'Training' / 'Моя тренировка'
        folder.parent.mkdir(exist_ok=True)
        done = subprocess.run([sys.executable, '-I', '-B', str(root / 'train2' / k.LAUNCH), '--map', str(root), str(root / 'k'),
                               str(root / 'kit.zip'), self.handoff_sha], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        seen = json.loads(done.stderr[:done.stderr.rindex('}') + 1])
        self.assertEqual((seen['root'], seen['kit'], seen['handoff'], seen['archive_sha256']),
                         (str(root), str(root / 'train2'), str(root / 'k'), self.handoff_sha))
        self.assertEqual(sorted(x[0] for x in seen['children']), sorted(os.listdir(root)))
        self.assertIn('не защищены', seen['unproven'])
        self.assertEqual(tree(root), before)
        self.assertFalse(folder.exists())
        def go(step, name='-'):
            (code, out, asked), text = self.run_kit(root, step, folder, name)
            self.assertEqual(code, 0, text)
            self.assertEqual(asked, ['binding', 'agree', 'action', 'agree', 'show'])
            self.assertIn(f'Защищён корень передачи: {root}', text)
            return out
        self.assertEqual(go('create'), [])
        self.assertTrue((folder / t.MARK).is_file())
        name, pin, result, report, names = go('plan')
        self.assertEqual((result, report, names), (None, None, [name]))
        self.assertFalse((folder / t.HISTORY / 'disclosures').exists())
        self.assertEqual(go('again', name), [name, pin, None, None, [name]])
        got = go('reveal', name)
        still = tree(folder)
        self.assertEqual(go('again', name), [name, pin, got, [6, -7, 0], [name]])
        self.assertEqual(tree(folder), still, 'a second reading wrote something')
        self.assertEqual(tree(root), before, 'the delivery changed')
        self.assertEqual(tool('--check-unpacked', root / 'train2.zip', self.sha, root / 'train2')[0], 0)
        print(f'\nID {name} pin {pin} result {got}', file=sys.stderr)

    def test_verified_archiv_layout(self):
        root = self.delivery(handoff='Архив')
        target = self.top / 'Training' / 'archiv'
        target.parent.mkdir(exist_ok=True)
        before = tree(root)
        (code, out, asked), text = self.run_kit(root, 'create', target, handoff=root / 'Архив')
        self.assertEqual((code, asked), (0, ['binding', 'agree', 'action', 'agree', 'show']), text)
        self.assertTrue((target / t.MARK).is_file())
        self.assertEqual(tree(root), before)

    # (4) a valid binding, but a profile inside R or a change after the profile agreement

    def test_refusal_inside_the_root(self):
        root = self.delivery()
        (self.work / 'via').symlink_to(root)
        news = [root / x / 'mine' for x in ('k', 'b', 'main', 'old', 'sample', 'out', 'train2')]
        news += [root / 'mine', root / 'k' / 'Проверка' / 'mine', root / 'out' / 'deep' / 'mine', self.work / 'via' / 'out' / 'mine']
        before = tree(root)
        for place in news:
            with self.subTest(str(place)):
                (code, out, asked), text = self.run_kit(root, 'create', place)
                self.assertEqual(code, 2, text)
                self.assertNotIn('show', asked)
                self.assertFalse(os.path.lexists(place))
        for place in (root, root.parent, root / 'k', root / 'out'):
            with self.subTest(f'open {place}'):
                (code, out, asked), text = self.run_kit(root, 'open', place)
                self.assertEqual(code, 2, text)
                self.assertNotIn('show', asked)
        self.assertEqual(tree(root), before)
        for swap in ('root', 'part'):
            with self.subTest(swap):
                shell = self.work / f'swap-{swap}'
                shell.mkdir()
                with patch.object(self, 'work', shell):
                    root = self.delivery()
                target = self.top / 'Training' / f'swap-{swap}'
                target.parent.mkdir(exist_ok=True)
                (code, out, asked), text = self.run_kit(root, 'create', target, swap=swap)
                self.assertEqual((code, asked), (2, ['binding', 'agree', 'action', 'agree']), text)
                self.assertIn('Привязка', text)
                self.assertFalse(target.exists())

    # (5) the open window: the binding is checked again before each action, not only at the start

    def stale_profile(self, label):
        """One profile outside every root, with a plan-only attempt and a revealed one, made by the lawful path."""
        shell = self.work / f'{label}-setup'
        shell.mkdir()
        with patch.object(self, 'work', shell):
            root = self.delivery()
        folder = self.top / 'Training' / label
        folder.parent.mkdir(exist_ok=True)
        def go(step, name='-'):
            (code, out, asked), text = self.run_kit(root, step, folder, name)
            self.assertEqual(code, 0, text)
            return out
        go('create')
        plan_only = go('plan')[0]
        revealed = go('plan')[0]
        go('reveal', revealed)
        return folder, plan_only, revealed

    def test_binding_rechecked_before_each_action(self):
        folder, plan_only, revealed = self.stale_profile('stale')
        acts = {'names': '-', 'new': '-', 'read': revealed, 'reveal': plan_only}
        for change in ('root-copy', 'part-renamed', 'archive', 'unpacked', 'kit', 'kit-moved', 'runtime'):
            for act, name in acts.items():
                with self.subTest(change=change, act=act):
                    shell = self.work / f'{change}-{act}'
                    shell.mkdir()
                    with patch.object(self, 'work', shell):
                        root = self.delivery()
                    before = tree(folder)
                    (code, out, asked), text = self.run_kit(root, 'open', folder, name, swap='-')
                    self.assertEqual(code, 0, text)
                    (code, out, asked), text = self.run_kit(root, f'stale-{act}', folder, name, swap=change)
                    self.assertEqual((code, asked), (0, ['binding', 'agree', 'action', 'agree', 'show']), text)
                    got, later, untouched = out
                    self.assertEqual(got[0], 'ValueError', text)
                    self.assertIn('Привязка изменилась после открытия', got[1])
                    self.assertEqual(later[0], 'ValueError', 'a stale window must stay stopped')
                    self.assertIn('Привязка изменилась после открытия', later[1])
                    self.assertTrue(untouched, 'the delivery or the kit was written by the refused action')
                    self.assertEqual(tree(folder), before, 'the training profile was written after the change')
                    self.assertEqual(text.count('REFUSE Учебное окно остановлено'), 1, text)
                    self.assertNotIn('"net"', text)

    def test_unchanged_and_restored_layout_keep_working(self):
        folder, plan_only, revealed = self.stale_profile('kept')
        root = self.delivery()
        for act, name in (('names', '-'), ('read', revealed), ('new', '-'), ('reveal', plan_only)):
            with self.subTest(act):
                (code, out, asked), text = self.run_kit(root, f'stale-{act}', folder, name, swap='none')
                self.assertEqual((code, out), (0, ['done', 'done', True]), text)
                self.assertNotIn('REFUSE', text)
        # a part renamed and put back inside one session: that session stays stopped, a newly opened one works
        (code, out, asked), text = self.run_kit(root, 'stale-names', folder, '-', swap='part-renamed+restore')
        self.assertEqual(code, 0, text)
        self.assertEqual([x[0] for x in out[:2]], ['ValueError', 'ValueError'], text)
        self.assertEqual(self.run_kit(root, 'again', folder, revealed)[0][0], 0)
        (code, out, asked), text = self.run_kit(root, 'stale-read', folder, revealed, swap='none')
        self.assertEqual(out, ['done', 'done', True], text)

    def test_private_runtime_ownership_and_safe_cleanup(self):
        folder, plan_only, revealed = self.stale_profile('owned')
        for change in ('owned-copy', 'owned-root-link', 'owned-foreign', 'owned-hardlink', 'owned-empty-dir', 'owned-oversize'):
            with self.subTest(change=change):
                shell = self.work / change
                shell.mkdir()
                with patch.object(self, 'work', shell):
                    root = self.delivery()
                before = tree(folder), tree(root), tree(self.usual)
                try:
                    (code,out,asked), text = self.run_kit(root, 'stale-names', folder, '-', swap=change)
                    retained = list(self.home.glob('enot-training-runtime-*'))
                    print('OWNERSHIP', change, 'code', code, 'action', str(out[0])[:100] if out else None,
                          'retained', len(retained), 'sentinel', any((x/'sentinel.txt').is_file() for x in retained),
                          'read', 'UNOWNED_OR_OVERSIZE_READ' in text)
                    self.assertNotIn('UNOWNED_OR_OVERSIZE_READ', text)
                    if change == 'owned-oversize':
                        self.assertEqual(code, 0, text) # same owned inode; safe cleanup, byte check refused
                        self.assertFalse(retained, text)
                    else:
                        self.assertEqual(code, 2, text)
                        self.assertEqual(len(retained), 1, text)
                        self.assertIn('Служебная папка сохранена', text)
                    self.assertIsInstance(out[0], list, text)
                    self.assertEqual(out[0][0], 'ValueError', text)
                    self.assertEqual(out[1][0], 'ValueError', text)
                    self.assertIn('Служебная копия программы изменилась', out[0][1])
                    if change == 'owned-foreign':
                        self.assertEqual((retained[0]/'sentinel.txt').read_bytes(), b'foreign synthetic data')
                    elif change == 'owned-copy':
                        self.assertTrue((retained[0]/'training_start.py').is_file())
                        self.assertTrue((self.home/'original-runtime'/'training_start.py').is_file())
                    elif change == 'owned-root-link':
                        self.assertTrue(retained[0].is_symlink())
                        self.assertTrue((self.home/'original-runtime'/'training_start.py').is_file())
                    elif change == 'owned-hardlink':
                        panel=retained[0]/'tools/enot-eval/panel.py'
                        self.assertEqual(panel.stat().st_ino,(self.home/'external-panel.py').stat().st_ino)
                        self.assertEqual(panel.stat().st_nlink,2)
                    elif change == 'owned-empty-dir':
                        self.assertTrue((retained[0]/'foreign-empty').is_dir())
                    self.assertEqual((tree(folder),tree(root),tree(self.usual)),before)
                finally:
                    # Test-fixture cleanup only; product is forbidden to touch unowned folders.
                    for item in [*self.home.glob('enot-training-runtime-*'), self.home/'original-runtime', self.home/'external-panel.py']:
                        if item.is_symlink():
                            item.unlink()
                        elif item.is_dir():
                            shutil.rmtree(item)
                        elif item.exists():
                            item.unlink()

    def test_no_direct_unbound_start(self):
        root = self.delivery()
        path = root / 'train2/training_start.py'
        dest = root / 'out'
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DIRECT, str(path), str(dest)],
                              cwd=self.work, capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse((dest / 'escaped' / 'ENOT-TRAINING.json').exists(), 'direct unbound entry wrote in handoff root')
        self.assertFalse(path.exists(), 'exposed direct writer')

    def test_no_direct_ordinary_desktop(self):
        root = self.delivery()
        path = root / 'train2/tools/enot-eval/case_desktop.py'
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DIRECT, str(path), str(root / 'out')],
                              cwd=self.work, capture_output=True, text=True)
        self.assertNotIn('DIRECT_WINDOW', done.stdout, 'ordinary-profile UI attempted directly')
        self.assertFalse(path.exists(), 'exposed ordinary desktop')

    def test_runtime_ignores_protected_temp_and_cleans(self):
        root = self.delivery()
        before = tree(root)
        home = {x.name: tree(x) for x in self.home.iterdir()}
        target = self.work / 'valid-profile'
        with patch.dict(os.environ, TMPDIR=str(root / 'out'), TMP=str(root / 'out'), TEMP=str(root / 'out')):
            (code, out, asked), text = self.run_kit(root, 'create', target)
        self.assertEqual((code, out, asked), (0, [], ['binding', 'agree', 'action', 'agree', 'show']), text)
        self.assertTrue((target / t.MARK).exists())
        self.assertEqual(tree(root), before)
        self.assertEqual({x.name: tree(x) for x in self.home.iterdir()}, home)


if __name__ == '__main__':
    unittest.main()

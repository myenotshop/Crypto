"""python3 -B -m unittest -v test_training_kit4

Synthetic data only, HOME is a temporary folder. Kit 4 (training_kit4.py) unpacked by unzip, opened through its bound
launcher in a separate isolated process, as kit 3 is in test_training_kit3. The learner picks one plan variant before reveal.
Linux imitation: no Windows, Tk, NTFS, junction or 8.3; the window itself is driven in test_training_paper (fake Tk).
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training_kit3 as k3
import training_kit4 as k
import training_start as t
import training_choice as c
import training_paper as P
from test_training_kit import tree
from test_training_bind import handoff_zip

app = t.engine()
UNZIP = shutil.which('unzip')

DRIVER = r'''
import sys, json, types, os
from unittest.mock import patch
launcher, root, handoff, archive, number, step, folder, name, swap = sys.argv[1:]
m = types.ModuleType('training_launch'); m.__file__ = launcher
exec(compile(open(launcher, 'rb').read(), launcher, 'exec'), m.__dict__)
asked = []
def attempt(call):
    try:
        return ['done', call()]
    except Exception as error:
        return [type(error).__name__, str(error)]
def mutate(change):
    if change == 'archive':
        with open(archive, 'ab') as f: f.write(b'\0')
    elif change == 'kit':
        with open(os.path.join(os.path.dirname(launcher), 'Начните с этого файла.txt'), 'ab') as f: f.write(b'\r\n')
    elif change == 'runtime':
        home = os.path.expanduser('~')
        [tmp] = [os.path.join(home, x) for x in os.listdir(home) if x.startswith('enot-training-runtime-')]
        with open(os.path.join(tmp, 'training_paper.py'), 'ab') as f: f.write(b'\n')
    else:
        assert change == '-', change
class P:
    def binding(self):
        asked.append('binding'); return [root, handoff, archive, number]
    def action(self):
        asked.append('action'); return 'new' if step == 'create' else 'open'
    def folder(self, a): return folder
    def agree(self, text):
        asked.append('agree'); return True
    def refuse(self, text): print('REFUSE', text)
    def show(self, app, s, path):
        global out
        asked.append('show')
        future = AssertionError('future touched')
        nets = lambda r: [r['single_case']['values'][x]['net'] for x in ('local', 'A', 'B')]
        if step == 'create':
            out = s.names()
        elif step == 'plan':
            with patch.object(app.case, 'reveal', side_effect=future), patch.object(app.case, '_world', side_effect=future):
                a, b = s.new(), s.new()
                pa, pb = s.read(a)[0], s.read(b)[0]
                early = attempt(lambda: s.reveal(a, expected_pin=pa))
                passonly = attempt(lambda: s.choose(a, pa, 'enter', 'B'))
                ga, gb = s.choose(a, pa, 'enter', 'A'), s.choose(b, pb, 'enter', 'local')
            out = [a, b, pa, pb, early, passonly, ga, gb]
        elif step == 'reveal':
            a, b = name.split(',')
            got = [s.choice(a), s.choice(b)]
            pins = [s.read(a)[0], s.read(b)[0]]
            s.reveal(a, expected_pin=pins[0]); s.reveal(b, expected_pin=pins[1])
            part = lambda r: [r[2], {x: r[3].get(x) for x in ('status', 'single_case', 'unused_permission')}]
            lines = [part(s.read(x)) for x in (a, b)]
            out = [got, pins, nets(s.read(a)[3]), nets(s.read(b)[3]), lines]
        elif step.startswith('stale-'):
            pin = s.read(name)[0]
            mutate(swap)
            call = {'choose': lambda: s.choose(name, pin, 'enter', 'A'), 'skip': lambda: s.choose(name, pin, 'skip'),
                    'choice': lambda: s.choice(name), 'reveal': lambda: s.reveal(name, expected_pin=pin)}[step[6:]]
            out = [attempt(call), attempt(s.names)]
        elif step == 'legacy':
            pin = s.read(name)[0]
            out = [s.names(), s.choice(name)['state'], attempt(s.new), attempt(lambda: s.choose(name, pin, 'enter', 'A')),
                   attempt(lambda: s.reveal(name, expected_pin=pin))]
        elif step == 'old-plan':
            n = s.new(); out = [n, s.read(n)[0]]
out = None
code = m.start(launcher, P())
print(json.dumps([code, out, asked]))
'''


def tool(*args, script='training_kit4.py'):
    done = subprocess.run([sys.executable, '-I', '-B', str(HERE / script), *map(str, args)], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


@unittest.skipUnless(UNZIP, 'no unzip program')
class Kit4(unittest.TestCase):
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
        cls.kits = {}
        for n, script in (('train4', 'training_kit4.py'), ('train3', 'training_kit3.py')):
            path = cls.top / 'build' / f'{n}.zip'
            code, text = tool('--out', path, script=script)
            assert code == 0, text
            done = subprocess.run([UNZIP, '-q', str(path), '-d', str(cls.top / 'build' / n)], capture_output=True, text=True)
            assert done.returncode == 0, done.stderr
            cls.kits[n] = path, sha256(path.read_bytes()).hexdigest()
        cls.zip, cls.sha = cls.kits['train4']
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

    def delivery(self):
        root = self.work / 'Enot'
        root.mkdir()
        (root / 'kit.zip').write_bytes(self.handoff)
        done = subprocess.run([UNZIP, '-q', str(root / 'kit.zip'), '-d', str(root / 'k')], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        for n in self.kits:
            shutil.copytree(self.top / 'build' / n, root / n)
        return root

    def run_kit(self, root, step, folder, name='-', swap='-', kit='train4'):
        launcher = root / kit / k.LAUNCH
        args = [launcher, root, root / 'k', root / 'kit.zip', self.handoff_sha, step, folder, name, swap]
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER, *map(str, args)], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        (code, out, asked), text = json.loads(done.stdout.splitlines()[-1]), done.stdout + done.stderr
        self.assertEqual((code, asked), (0, ['binding', 'agree', 'action', 'agree', 'show']), text)
        return out, text

    def test_build_check_and_kit3_kept(self):
        again = self.work / 'again.zip'
        self.assertEqual(tool('--out', again)[0], 0)
        self.assertEqual(again.read_bytes(), self.zip.read_bytes())
        files = k.unpack(self.zip.read_bytes())
        self.assertEqual(set(files), k.NAMES)
        payload = k.unpack(files[k.PAYLOAD], k.FIXED)
        self.assertEqual(sha256(payload['training_paper.py']).hexdigest(), k.PAPER)
        self.assertEqual(sha256((HERE / 'training_paper.py').read_bytes()).hexdigest(), k.PAPER)
        old = k3.unpack(k3.unpack(self.kits['train3'][0].read_bytes())[k3.PAYLOAD], k3.FIXED)
        for name in k3.FIXED:                                      # the kit-3 runtime, byte for byte
            self.assertEqual(payload[name], old[name])
        self.assertEqual(set(k.FIXED) - set(k3.FIXED), {'training_paper.py'})
        meta = json.loads(files[k.MANIFEST])
        self.assertEqual((meta['format'], meta['training_paper'], meta['training_choice']),
                         ('enot-scout-training-kit/4', k.PAPER, k3.CHOICE))
        self.assertEqual(tool('--check', self.zip, self.sha)[0], 0)
        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, self.top / 'build' / 'train4')[0], 0)
        for changed in ('training_paper.py', 'training_choice.py'):
            with self.subTest(changed):
                bad = dict(payload, **{changed: payload[changed] + b'\n'})
                path = self.work / 'bad.zip'
                path.write_bytes(k.pack(dict(files, **{k.PAYLOAD: k.pack(bad)})))
                self.assertEqual(tool('--check', path, sha256(path.read_bytes()).hexdigest())[0], 2)
        # kit 3 stays as it was (the ZIP named in ASK #1111) and the two checkers do not accept each other's archive
        self.assertEqual(self.kits['train3'][1], 'f1dd45ac5a6d73c48a14657ef1b2e06c6c7548dde793bc324c1ea9e41d09715f')
        self.assertEqual(tool('--check', *self.kits['train3'], script='training_kit3.py')[0], 0)
        self.assertEqual(tool('--check', *self.kits['train3'])[0], 2)
        self.assertEqual(tool('--check', self.zip, self.sha, script='training_kit3.py')[0], 2)

    def test_variant_choice_before_reveal_through_the_bound_launcher(self):
        root = self.delivery()
        before = tree(root)
        folder = self.top / 'Training' / 'c'
        folder.parent.mkdir(exist_ok=True)
        self.assertEqual(self.run_kit(root, 'create', folder)[0], [])
        self.assertEqual(json.loads((folder / t.MARK).read_bytes())['format'], P.PROFILE)
        (a, b, pa, pb, early, passonly, ga, gb), text = self.run_kit(root, 'plan', folder)
        self.assertEqual((early[0], passonly[0]), ('ChoiceRefused', 'ChoiceRefused'), text)
        self.assertFalse((folder / t.HISTORY / 'disclosures').exists())
        self.assertEqual([(ga['choice'], ga['variant'], ga['pin']), (gb['choice'], gb['variant'], gb['pin'])],
                         [('enter', 'A', pa), ('enter', 'local', pb)])
        (got, pins, na, nb, lines), text = self.run_kit(root, 'reveal', folder, f'{a},{b}')       # a new process: restart
        self.assertEqual([got[0], got[1]], [ga, gb])
        self.assertEqual(pins, [pa, pb])
        self.assertEqual(na, nb)
        self.assertEqual(na, [6, -7, 0], 'the same scenario results as kit 3 shows for this fixture')
        own = [P.paper_result(g, *line) for g, line in zip(got, lines)]
        self.assertEqual([(x['kind'], x['role'], x['net']) for x in own], [('money', 'A', -7), ('money', 'local', 6)])
        self.assertEqual(tree(root), before, 'the delivery changed')

    def test_every_new_action_is_rechecked_against_the_binding(self):
        folder = self.top / 'Training' / 's'
        folder.parent.mkdir(exist_ok=True)
        root = self.delivery()
        self.run_kit(root, 'create', folder)
        (a, *_), _ = self.run_kit(root, 'old-plan', folder)
        for change in ('archive', 'kit', 'runtime'):
            for act in ('choose', 'skip', 'choice', 'reveal'):
                with self.subTest(change=change, act=act):
                    shell = self.work / f'{change}-{act}'
                    shell.mkdir()
                    with patch.object(self, 'work', shell):
                        fresh = self.delivery()
                    snap = tree(folder)
                    (got, later), text = self.run_kit(fresh, f'stale-{act}', folder, a, swap=change)
                    self.assertEqual(got[0], 'ValueError', text)
                    self.assertIn('Привязка изменилась после открытия', got[1])
                    self.assertEqual(later[0], 'ValueError')
                    self.assertEqual(tree(folder), snap, 'written after the change')
        self.assertEqual(list((folder / P.CHOICES).iterdir()), [])

    def test_kit3_profile_is_read_only_in_kit4_and_kit3_refuses_format_3(self):
        root = self.delivery()
        old = self.top / 'Training' / 'old'
        old.parent.mkdir(exist_ok=True)
        self.run_kit(root, 'create', old, kit='train3')
        (n, pin), _ = self.run_kit(root, 'old-plan', old, kit='train3')
        snap = tree(old)
        (names, state, new, choose, reveal), text = self.run_kit(root, 'legacy', old, n)
        self.assertEqual((names, state), ([n], 'legacy'))
        for got in (new, choose, reveal):
            self.assertEqual(got, ['ChoiceRefused', P.LEGACY], text)
        self.assertEqual(tree(old), snap, 'kit 4 migrated or wrote the old profile')
        fresh = self.top / 'Training' / 'fresh'
        self.run_kit(root, 'create', fresh)
        launcher = root / 'train3' / k3.LAUNCH
        args = [launcher, root, root / 'k', root / 'kit.zip', self.handoff_sha, 'create-open', fresh, '-', '-']
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER.replace("'new' if step == 'create' else 'open'", "'open'"),
                               *map(str, args)], capture_output=True, text=True, cwd=self.work)
        code, out, asked = json.loads(done.stdout.splitlines()[-1])
        self.assertEqual(code, 2, done.stdout + done.stderr)
        self.assertNotIn('show', asked)


if __name__ == '__main__':
    unittest.main()

"""python3 -B -m unittest -v test_training_bind

Synthetic data only. HOME is a temporary folder. The kit is the unchanged output of training_kit.py, unpacked by unzip.
The handoff here is a synthetic enot-scout-handoff/1 archive: the binding compares bytes and digests only, so the
real one (V2 inside) is not needed and not assumed. Linux imitation: no Windows, Tk, NTFS, junction or 8.3.
"""
import json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training_kit as k
import training_start as t
import training_bind as b
from test_training_kit import DRIVER, tree, tool

app = t.engine()
UNZIP = shutil.which('unzip')

BOUND = r'''
import sys, json, types, os, shutil
from unittest.mock import patch
bind, launcher, root, handoff, archive, number, step, folder, name, swap = sys.argv[1:]
m = types.ModuleType('training_bind'); m.__file__ = bind
exec(compile(open(bind, 'rb').read(), bind, 'exec'), m.__dict__)
asked = []
class P:
    def action(self):
        asked.append('action')
        return {'create': 'new', 'plan': 'open', 'again': 'open', 'reveal': 'open', 'open': 'open'}[step]
    def folder(self, a): return folder
    def agree(self, text):
        asked.append('agree')
        if swap == 'root':          # the delivery root is replaced by another folder of the same name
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
out = None
code = m.start(launcher, root, handoff, archive, number, P())
print(json.dumps([code, out, asked]))
'''


def handoff_zip(tag):
    files = {'Начните с этого файла.txt': f'synthetic guide {tag}\n'.encode(), '1 Набор версии 2.zip': f'synthetic bundle {tag}'.encode(),
             '2 Учебный образец.zip': f'synthetic sample {tag}'.encode(), 'Проверка/handoff_kit.py': f'# synthetic {tag}\n'.encode()}
    info = dict(format=b.HANDOFF_FORMAT, synthetic=True, files={x: sha256(v).hexdigest() for x, v in files.items()})
    files[b.MANIFEST] = (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()
    return k.pack(files)


@unittest.skipUnless(UNZIP, 'no unzip program')
class Bind(unittest.TestCase):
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
        cls.zip = cls.top / 'build' / 'train.zip'
        code, text = tool('--out', cls.zip)
        assert code == 0, text
        cls.sha = sha256(cls.zip.read_bytes()).hexdigest()
        cls.kit = cls.top / 'build' / 'train'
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
        self.assertEqual(tree(self.usual), self.before, 'usual profile changed')

    def delivery(self, name, kit=True):
        """The guide's layout: kit.zip, k, b, main, old, new, sample, out and train in one root."""
        root = self.work / name
        root.mkdir()
        (root / 'kit.zip').write_bytes(self.handoff)
        done = subprocess.run([UNZIP, '-q', str(root / 'kit.zip'), '-d', str(root / 'k')], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        (root / 'b').mkdir(); (root / 'b' / 'BUNDLE.json').write_bytes(b'{"synthetic": true}\n')
        for part in ('main', 'old', 'new'):
            (root / part / 'tools' / 'enot-eval').mkdir(parents=True)
            (root / part / 'tools' / 'enot-eval' / 'note.txt').write_bytes(b'synthetic\n')
        (root / 'sample').mkdir(); (root / 'sample' / 'SAMPLE.json').write_bytes(b'{"synthetic": true}\n')
        (root / 'out').mkdir()
        if kit:
            shutil.copytree(self.kit, root / 'train')
        return root

    def bound(self, kit, root, step, folder, name='-', swap='-', handoff=None, archive=None, number=None):
        args = [HERE / 'training_bind.py', kit / k.LAUNCH, root, handoff or root / 'k', archive or root / 'kit.zip',
                number or self.handoff_sha, step, folder, name, swap]
        done = subprocess.run([sys.executable, '-I', '-B', '-c', BOUND, *map(str, args)], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout.splitlines()[-1]), done.stdout + done.stderr

    def base(self, kit, folder):
        done = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER, str(kit / k.LAUNCH), 'create', str(folder), '-'],
                              capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout.splitlines()[-1]), done.stdout + done.stderr

    # (1) negative control on the base launcher of 14b8e648

    def test_base_writes_into_an_undeclared_part_when_the_kit_lies_elsewhere(self):
        root = self.delivery('Enot', kit=False)
        other = self.work / 'Other'
        other.mkdir()
        shutil.copytree(self.kit, other / 'train')
        for target in (root / 'out' / 'mine', root / 'mine'):
            (code, out, asked), text = self.base(other / 'train', target)
            self.assertEqual(code, 0, text)
            self.assertIn(f'Защищена папка передачи: {other}', text)
            self.assertTrue((target / t.MARK).is_file(), 'RED: the base wrote a training inside the parts of the delivery')
        # The same moved kit with the explicit binding: refused before any dialog.
        before = tree(root)
        for claimed in (root, other):
            (code, out, asked), text = self.bound(other / 'train', claimed, 'create', root / 'out' / 'again', handoff=root / 'k',
                                                  archive=root / 'kit.zip')
            self.assertEqual((code, asked), (2, []), text)
            self.assertIn('прямо в корне передачи', text)
        self.assertEqual(tree(root), before)

    # (2) missing, wrong or ambiguous binding: refused before the first dialog and the first write

    def test_refusals_before_writing(self):
        other_zip = handoff_zip('b')
        cases = {
            'short_sha': dict(number='abc'),
            'wrong_sha': dict(number='0' * 64),
            'missing_archive': dict(archive='{root}/none.zip'),
            'other_handoff': dict(prep=lambda r: (r / 'kit2.zip').write_bytes(other_zip),
                                  archive='{root}/kit2.zip', number=sha256(other_zip).hexdigest()),
            'changed_part': dict(prep=lambda r: (r / 'k' / '1 Набор версии 2.zip').write_bytes(b'x')),
            'missing_manifest': dict(prep=lambda r: (r / 'k' / 'HANDOFF.json').unlink()),
            'second_handoff': dict(prep=lambda r: (shutil.copytree(r / 'k', r / 'k2'))),
            'handoff_elsewhere': dict(handoff='{work}/k-moved', prep=lambda r: shutil.copytree(r / 'k', r.parent / 'k-moved')),
            'archive_elsewhere': dict(archive='{work}/kit.zip', prep=lambda r: shutil.copy(r / 'kit.zip', r.parent / 'kit.zip')),
            'nested_kit': dict(kit='{root}/wrap/train', prep=lambda r: shutil.copytree(r / 'train', r / 'wrap' / 'train')),
            'root_in_part': dict(root='{root}/out', kit='{root}/out/train', handoff='{root}/out/k', archive='{root}/out/kit.zip',
                                 prep=lambda r: (shutil.copytree(r / 'train', r / 'out' / 'train'), shutil.copytree(r / 'k', r / 'out' / 'k'),
                                                 shutil.copy(r / 'kit.zip', r / 'out' / 'kit.zip'), (r / 'HANDOFF.json').write_bytes(b'{}'))),
            'archiv_above': dict(prep=lambda r: ((r.parent / 'Архив').mkdir(), (r.parent / 'Архив' / 'HANDOFF.json').write_bytes(b'{}'))),
            'link_in_root': dict(prep=lambda r: (r / 'via').symlink_to(r / 'out')),
            'kit_is_handoff': dict(handoff='{root}/train'),
        }
        for name, case in cases.items():
            with self.subTest(name):
                shell = self.work / name
                shell.mkdir()
                with patch.object(self, 'work', shell):
                    root = self.delivery('Enot')
                (case.get('prep') or (lambda r: None))(root)
                fill = lambda x: Path(x.format(root=root, work=shell)) if x else None
                before, target = tree(shell), self.top / 'Training' / name
                (code, out, asked), text = self.bound(fill(case.get('kit')) or root / 'train', fill(case.get('root')) or root, 'create', target,
                                                      handoff=fill(case.get('handoff')), archive=fill(case.get('archive')), number=case.get('number'))
                self.assertEqual((code, asked), (2, []), text)
                self.assertIn('Тренировка не открыта', text)
                self.assertFalse(target.exists())
                self.assertEqual(tree(shell), before)

    def test_root_home_and_linked_root_are_refused(self):
        via = self.work / 'via'
        root = self.delivery('Enot')
        via.symlink_to(root)
        (code, out, asked), text = self.bound(via / 'train', via, 'create', self.top / 'Training' / 'x', handoff=via / 'k', archive=via / 'kit.zip')
        self.assertEqual((code, asked), (2, []), text)
        self.assertFalse((self.top / 'Training' / 'x').exists())
        with self.assertRaises(b.Refused) as got:
            b.bind(self.home / 'train', str(self.home), str(self.home / 'k'), str(self.home / 'kit.zip'), self.handoff_sha)
        self.assertIn('Привязка', str(got.exception))

    # (3) the lawful path: map before the first write, a new profile, plan, explicit reveal, second reading

    def test_lawful_new_profile(self):
        root = self.delivery('Enot')
        before = tree(root)
        folder = self.top / 'Training' / 'Моя тренировка'
        folder.parent.mkdir(exist_ok=True)
        done = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'training_bind.py'), '--map', str(root / 'train' / k.LAUNCH),
                               str(root), str(root / 'k'), str(root / 'kit.zip'), self.handoff_sha], capture_output=True, text=True, cwd=self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        seen = json.loads(done.stderr[:done.stderr.rindex('}') + 1])
        self.assertEqual((seen['root'], seen['handoff'], seen['archive_sha256']), (str(root), str(root / 'k'), self.handoff_sha))
        self.assertEqual(sorted(x[0] for x in seen['children']), sorted(os.listdir(root)))
        self.assertIn('не защищены', seen['unproven'])
        self.assertFalse(folder.exists())
        def go(step, name='-'):
            (code, out, asked), text = self.bound(root / 'train', root, step, folder, name)
            self.assertEqual(code, 0, text)
            self.assertEqual(asked, ['action', 'agree', 'show'])
            return out
        self.assertEqual(go('create'), [])
        name, pin, result, report, names = go('plan')
        self.assertEqual((result, report, names), (None, None, [name]))
        self.assertFalse((folder / t.HISTORY / 'disclosures').exists())
        self.assertEqual(go('again', name), [name, pin, None, None, [name]])
        got = go('reveal', name)
        still = tree(folder)
        self.assertEqual(go('again', name), [name, pin, got, [6, -7, 0], [name]])
        self.assertEqual(tree(folder), still, 'a second reading wrote something')
        self.assertEqual(tree(root), before, 'the delivery changed')
        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, root / 'train')[0], 0)
        print(f'\nID {name} pin {pin} result {got}', file=sys.stderr)

    # (4) with a valid binding: old part, its ancestor or descendant, a link, a substituted folder

    def test_forbidden_places_with_a_valid_binding(self):
        root = self.delivery('Enot')
        (self.work / 'via').symlink_to(root)
        news = [root / x / 'mine' for x in ('k', 'b', 'main', 'old', 'new', 'sample', 'out', 'train')]
        news += [root / 'mine', root / 'k' / 'Проверка' / 'mine', root / 'out' / 'deep' / 'mine', self.work / 'via' / 'out' / 'mine']
        before = tree(root)
        for place in news:
            with self.subTest(str(place)):
                (code, out, asked), text = self.bound(root / 'train', root, 'create', place)
                self.assertEqual(code, 2, text)
                self.assertNotIn('show', asked)
                self.assertFalse(os.path.lexists(place))
        for place in (root, root.parent, root / 'k', root / 'out'):
            with self.subTest(f'open {place}'):
                (code, out, asked), text = self.bound(root / 'train', root, 'open', place)
                self.assertEqual(code, 2, text)
                self.assertNotIn('show', asked)
        self.assertEqual(tree(root), before)
        for swap in ('root', 'part'):
            with self.subTest(swap):
                shell = self.work / f'swap-{swap}'
                shell.mkdir()
                with patch.object(self, 'work', shell):
                    root = self.delivery('Enot')
                target = self.top / 'Training' / f'swap-{swap}'
                target.parent.mkdir(exist_ok=True)
                (code, out, asked), text = self.bound(root / 'train', root, 'create', target, swap=swap)
                self.assertEqual((code, asked), (2, ['action', 'agree']), text)
                self.assertIn('Привязка', text)
                self.assertFalse(target.exists())

    # (5) nothing old changed

    def test_old_files_unchanged(self):
        pins = {'training_kit.py': '80970861d6bc4199370752b9f18c11d6052b8eb9', 'test_training_kit.py': '41c09064e03beac77d7a40253515103cf02c46de',
                'training_start.py': 'd9e5ee5ca6eae727d87d363e577d73a08105cd2b', 'handoff_kit.py': '119dae144020dbd69bfcf4f44e699bfb49b29018',
                'selector_bundle.py': 'fe0716b60b9a3af1faf028e29b759efc79070049', 'bundle_kit.py': 'bd8272d5a2bde8f69e5984de3bb9977d0711da30'}
        for name, blob in pins.items():
            raw = (HERE / name).read_bytes()
            self.assertEqual(__import__('hashlib').sha1(b'blob %d\0' % len(raw) + raw).hexdigest(), blob, name)
        self.assertEqual(sha256((HERE / 'training_start.py').read_bytes()).hexdigest(), k.START)


    def test_untrusted_launcher_never_executes(self):
        root=self.delivery('Enot')
        path=root/'train'/k.LAUNCH
        marker=self.work/'marker'
        path.write_text("from pathlib import Path\nPath("+repr(str(marker))+").write_text('synthetic')\n")
        (code,out,asked),text=self.bound(root/'train',root,'create',self.work/'target')
        self.assertEqual((code,asked),(2,[]),text)
        self.assertFalse(marker.exists(),'launcher executed before validation')

    def test_duplicate_manifest_refused(self):
        root=self.delivery('Enot')
        z=root/'kit.zip'
        with zipfile.ZipFile(z,'a') as f: f.writestr('HANDOFF.json',(root/'k/HANDOFF.json').read_bytes())
        (code,out,asked),text=self.bound(root/'train',root,'create',self.work/'target',number=sha256(z.read_bytes()).hexdigest())
        self.assertEqual((code,asked),(2,[]),text)
        self.assertFalse((self.work/'target').exists())

    def test_disagreement_archive_and_manifest_refused(self):
        root=self.delivery('Enot')
        z=root/'kit.zip'
        with zipfile.ZipFile(z) as f: files={i.filename:f.read(i) for i in f.infolist()}
        files['1 Набор версии 2.zip']=b'different payload'
        z.write_bytes(k.pack(files))
        (code,out,asked),text=self.bound(root/'train',root,'create',self.work/'target',number=sha256(z.read_bytes()).hexdigest())
        self.assertEqual((code,asked),(2,[]),text)
        self.assertFalse((self.work/'target').exists())

    def test_extra_unpacked_file_refused(self):
        root=self.delivery('Enot')
        (root/'k'/'unlisted').write_bytes(b'extra')
        (code,out,asked),text=self.bound(root/'train',root,'create',self.work/'target')
        self.assertEqual((code,asked),(2,[]),text)
        self.assertFalse((self.work/'target').exists())

    def test_verified_archiv_child_is_allowed(self):
        root = self.delivery('Enot')
        (root / 'k').rename(root / 'Архив')
        target = self.work / 'target'
        before = tree(root)
        (code, out, asked), text = self.bound(root / 'train', root, 'create', target, handoff=root / 'Архив')
        self.assertEqual((code, asked), (0, ['action', 'agree', 'show']), text)
        self.assertTrue((target / t.MARK).is_file())
        self.assertEqual(tree(root), before)

if __name__ == '__main__':
    unittest.main()

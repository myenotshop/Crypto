"""Verified one-command catalog launch from a really unpacked ZIP. Synthetic data only."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import history_catalog
import package

SHA = '8e65772b36f8008a801cc556d2917a1040e536ba'
# Replace a file at an exact audit event instead of relying on timing.
SWAP = r'''
import os, runpy, sys
script, event, victim, number, payload, *args = sys.argv[1:]
seen = [0, False]
def hook(name, a):
    if name != event or seen[1]: return
    target = a[1] if name == 'compile' else a[0]
    if not isinstance(target, (str, os.PathLike)) or os.fspath(target) != os.path.join(os.path.dirname(script), victim): return
    seen[0] += 1
    if seen[0] == int(number):
        seen[1] = True
        for line in payload.split('\n'):
            source, target = line.split('|')
            os.replace(source, target)
sys.addaudithook(hook)
sys.argv = [script, *args]
try:
    runpy.run_path(script, run_name='__main__')
finally:
    sys.stderr.write('SWAPPED' if seen[1] else 'NOT REACHED')
'''


class Launch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        html = cls.base / 'пример.html'
        html.write_text('<html>synthetic</html>', encoding='utf-8')
        with patch.object(package.subprocess, 'run'):
            package.pack(cls.base / 'release.zip', html, 'test')

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.kit = self.root / 'новый комплект'
        with zipfile.ZipFile(self.base / 'release.zip') as archive:
            archive.extractall(self.kit)
        self.profile = self.root / 'учебная история'
        self.profile.mkdir()
        self.marker = self.root / 'executed'
        self.args = ['--closed', str(self.profile), f'{SHA}={self.kit}']

    def run_py(self, *args, flags=('-I', '-B')):
        return subprocess.run([sys.executable, *flags, *map(str, args)], capture_output=True)

    def launch(self, *args, **kw):
        return self.run_py(self.kit / 'catalog_launch.py', *args, **kw)

    def evil(self, text=''):
        return f'open({str(self.marker)!r}, "w").close()\n{text}'.encode()

    def refused(self, run, precondition):
        self.assertEqual(run.returncode, 2, run.stderr)
        out = json.loads(run.stdout.decode('utf-8'))
        self.assertEqual((out['episodes'], out['unchanged'], out['precondition']), ([], False, precondition))
        self.assertFalse(self.marker.exists(), 'unverified code executed')
        return out['error']

    def test_same_bytes_and_code_as_catalog(self):
        make = ("import sys; sys.path.insert(0,sys.argv[1]+'/tools/enot-eval'); import case_desktop as d; "
                "s=d.Episodes(sys.argv[2]); s.new(); s.reveal(s.new())")
        self.assertEqual(self.run_py('-c', make, self.kit, self.profile).returncode, 0)
        before = history_catalog.snapshot_scan(self.profile)
        for args, code in ((self.args, 0), ([*self.args[:2], f'unknown={self.kit}'], 0),
                           (['--closed', str(self.root / 'нет'), self.args[2]], 2)):
            with self.subTest(args=args):
                plain, run = self.run_py(self.kit / 'history_catalog.py', *args), self.launch(*args)
                self.assertEqual((run.returncode, run.stdout), (code, plain.stdout), run.stderr)
                self.assertEqual(plain.returncode, code)
        fits = [row['fit'] for row in json.loads(self.launch(*self.args).stdout)['episodes']]
        self.assertEqual(fits, [SHA, SHA])
        self.assertEqual(history_catalog.snapshot_scan(self.profile), before)

    def test_gate_precedes_kit_and_profile(self):
        # Even a damaged kit is not reached: the gate answers first.
        (self.kit / 'manifest.json').unlink()
        closed, profile, spec = self.args
        for args in ([], [closed], [profile], [closed, profile], [profile, spec, closed],
                     [closed, closed, spec], [closed, profile, 'no-separator'], [closed, profile, '--x=1']):
            with self.subTest(args=args):
                self.refused(self.launch(*args), 'usage')
        self.refused(self.launch(profile, spec), 'not_attested')

    def test_empty_arguments_never_select_working_directory(self):
        # A missing manifest distinguishes rejection before kit access.
        for missing in (False, True):
            if missing:
                (self.kit / 'manifest.json').unlink()
            for blank in ('', '  '):
                for args in ([blank, self.args[2]], [self.profile, SHA + '=' + blank],
                             [self.profile, blank + '=' + str(self.kit)],
                             [self.profile, self.args[2], SHA + '=' + blank]):
                    with self.subTest(args=args, missing=missing):
                        run = subprocess.run([sys.executable, '-I', '-B', self.kit / 'catalog_launch.py',
                                              '--closed', *args], cwd=self.profile, capture_output=True)
                        self.refused(run, 'usage')

    def test_not_isolated_is_refused_before_imports(self):
        for name in ('json.py', 'hashlib.py', 'pathlib.py'):
            (self.kit / name).write_bytes(self.evil())
        self.refused(self.launch(*self.args, flags=('-B',)), 'not_isolated')
        run = self.launch(*self.args)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(self.marker.exists())

    def test_every_damaged_or_missing_file(self):
        for name in json.loads((self.kit / 'manifest.json').read_bytes()):
            file = self.kit / name
            raw = file.read_bytes()
            # The launcher must still run to refuse itself; others get a pure marker.
            damaged = [raw + b'\n#'] if name == 'catalog_launch.py' else [self.evil(), raw + b' ', None]
            for data in damaged:
                with self.subTest(name=name, missing=data is None):
                    file.unlink() if data is None else file.write_bytes(data)
                    self.assertIn(name, self.refused(self.launch(*self.args), 'kit_not_verified'))
            file.write_bytes(raw)
        self.assertEqual(self.launch(*self.args).returncode, 0)

    def test_bad_manifest(self):
        file = self.kit / 'manifest.json'
        raw = file.read_bytes()
        base = json.loads(raw)
        cases = [b'', b'[]', b'null', b'{', b'\xff', b'[' * 200000, raw[:-1] + b',"start.py":"0"}',
                 json.dumps(dict(base, extra='0' * 64)).encode()]
        cases += [json.dumps({k: v for k, v in base.items() if k != name}).encode()
                  for name in ('catalog_launch.py', 'history_catalog.py', 'manifest_check.py', 'start.py')]
        cases += [json.dumps(dict(base, **{'history_catalog.py': value})).encode() for value in ('0' * 64, None, 1)]
        for data in cases:
            with self.subTest(data=data[:30]):
                file.write_bytes(data)
                self.refused(self.launch(*self.args), 'kit_not_verified')
        file.unlink()
        self.refused(self.launch(*self.args), 'kit_not_verified')

    def swap(self, event, victim, number, **files):
        lines = []
        for i, (name, data) in enumerate(files.items()):
            target = self.kit / {'catalog': 'history_catalog.py', 'checker': 'manifest_check.py',
                                 'manifest': 'manifest.json'}[name]
            source = self.root / f'swap{i}'
            source.write_bytes(data)
            lines.append(f'{source}|{target}')
        run = self.run_py('-c', SWAP, self.kit / 'catalog_launch.py', event, victim, number, '\n'.join(lines), *self.args)
        self.assertTrue(run.stderr.endswith(b'SWAPPED'), run.stderr)
        return run

    def coherent(self, name, data):
        entries = json.loads((self.kit / 'manifest.json').read_bytes())
        return json.dumps(dict(entries, **{name: history_catalog.digest(data)})).encode()

    def test_swap_after_verification_before_catalog_read(self):
        # First open belongs to verify_manifest, second to the launcher.
        self.refused(self.swap('open', 'history_catalog.py', 2, catalog=self.evil()), 'kit_not_verified')

    def test_swap_after_catalog_read_runs_checked_bytes(self):
        plain = self.launch(*self.args)
        run = self.swap('compile', 'history_catalog.py', 1, catalog=self.evil())
        self.assertEqual((run.returncode, run.stdout), (0, plain.stdout), run.stderr)
        self.assertEqual((self.kit / 'history_catalog.py').read_bytes(), self.evil())
        self.assertFalse(self.marker.exists())

    def test_swap_checker_after_read(self):
        self.refused(self.swap('compile', 'manifest_check.py', 1, checker=self.evil()), 'kit_not_verified')

    def test_swap_catalog_with_coherent_manifest_between_reads(self):
        self.refused(self.swap('open', 'manifest.json', 2, catalog=self.evil(),
                               manifest=self.coherent('history_catalog.py', self.evil())), 'kit_not_verified')

    def test_known_limit_coherent_replacement_is_not_detected(self):
        # Documented boundary, not a guarantee: a manifest is not a signature.
        (self.kit / 'manifest.json').write_bytes(self.coherent('history_catalog.py', self.evil()))
        (self.kit / 'history_catalog.py').write_bytes(self.evil())
        self.launch(*self.args)
        self.assertTrue(self.marker.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)

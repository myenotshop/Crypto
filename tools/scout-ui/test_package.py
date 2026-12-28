"""Isolated release guard regression tests. No live profile or Tk window."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import package
from manifest_check import verify_manifest


class ReleaseGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.html = self.root / 'учебный пример.html'
        self.html.write_text('<html>synthetic test</html>', encoding='utf-8')
        self.target = self.root / 'release.zip'

    def pack_without_smoke(self):
        # Mock ONLY the child runner; verify real zip/extraction/manifest.
        with patch.object(package.subprocess, 'run') as child:
            package.pack(self.target, self.html, 'test')
        self.assertEqual([call.args[0][-1] for call in child.call_args_list], list(package.STEPS))

    def test_each_failed_child_never_publishes_or_replaces(self):
        for step in package.STEPS:
            for existing in (False, True):
                with self.subTest(step=step, existing=existing):
                    self.target.unlink(missing_ok=True)
                    if existing:
                        self.target.write_bytes(b'prior archive remains unchanged')
                    def runner(args, **kwargs):
                        if args[-1] == step:
                            raise subprocess.CalledProcessError(1, args)
                    with patch.object(package.subprocess, 'run', side_effect=runner):
                        with self.assertRaises(subprocess.CalledProcessError):
                            package.pack(self.target, self.html, 'test')
                    if existing:
                        self.assertEqual(self.target.read_bytes(), b'prior archive remains unchanged')
                    else:
                        self.assertFalse(self.target.exists())
                    self.assertFalse(list(self.root.glob('.enot-build-*')))

    def unpack(self):
        dest = self.root / 'распаковано с пробелом'
        with zipfile.ZipFile(self.target) as archive:
            archive.extractall(dest)
        return dest

    def test_valid_manifest_and_replacement(self):
        self.target.write_bytes(b'prior')
        self.pack_without_smoke()
        dest = self.unpack()
        self.assertEqual(len(verify_manifest(dest)), 51)
        (dest / 'unrelated-profile-file').write_text('not a package dependency')
        self.assertEqual(len(verify_manifest(dest)), 51)
        self.assertIn(self.html.name, (dest / 'Как открыть.txt').read_text(encoding='utf-8-sig'))

    def test_missing_modified_and_untrusted_paths(self):
        self.pack_without_smoke()
        dest = self.unpack()
        manifest = dest / 'manifest.json'
        original = manifest.read_text(encoding='utf-8')
        base = json.loads(original)
        for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name,
                     'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
                     'history_page.py', 'history_report.py', 'Отчёт истории.txt',
                     'history_cost_report.py', 'history_money.py',
                     'history_cost_dialog.py', 'Отчёт расходов.cmd'):
            with self.subTest(name=name):
                file = dest / name
                raw = file.read_bytes()
                file.unlink()
                with self.assertRaises(ValueError):
                    verify_manifest(dest)
                file.write_bytes(raw + b'broken')
                with self.assertRaises(ValueError):
                    verify_manifest(dest)
                file.write_bytes(raw)
                modified = dict(base)
                del modified[name]
                manifest.write_text(json.dumps(modified), encoding='utf-8')
                with self.assertRaises(ValueError):
                    verify_manifest(dest)
                manifest.write_text(original, encoding='utf-8')
        for name in ('../outside.html', 'C:/outside.html', 'bad\\name.html', 'NUL.html'):
            modified = dict(base)
            del modified[self.html.name]
            modified[name] = base[self.html.name]
            manifest.write_text(json.dumps(modified), encoding='utf-8')
            with self.assertRaises(ValueError):
                verify_manifest(dest)
        manifest.write_text(original[:-1] + ',"start.py":"' + base['start.py'] + '"}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            verify_manifest(dest)

    def test_entry_refuses_before_app_import_and_no_profile_write(self):
        self.pack_without_smoke()
        dest = self.unpack()
        (dest / 'tools/enot-eval/case_desktop.py').write_text('this is invalid python !!!')
        for launch in ('start.py', 'Разведчик.pyw'):
            with self.subTest(launch=launch):
                # Mocking the Windows modal is not needed on Linux; error must
                # originate in integrity check, never the invalid app module.
                r = subprocess.run([sys.executable, '-I', '-B', str(dest / launch)],
                                   cwd=dest, capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn('Missing or changed package file: tools/enot-eval/case_desktop.py', r.stderr)
                self.assertNotIn('SyntaxError', r.stderr)
                self.assertFalse((dest / 'Профиль').exists())

    def test_catalog_is_manual_and_refuses_without_flag(self):
        self.pack_without_smoke()
        dest = self.unpack()
        self.assertEqual((dest / 'history_catalog.py').read_bytes(),
                         (package.here / 'history_catalog.py').read_bytes())
        before = sorted(p.relative_to(dest) for p in dest.rglob('*'))
        run = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'history_catalog.py'),
                              str(self.root / 'нет такого профиля')], capture_output=True, encoding='utf-8')
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(json.loads(run.stdout)['episodes'], [])
        self.assertEqual(json.loads(run.stdout)['precondition'], 'not_attested')
        self.assertEqual(sorted(p.relative_to(dest) for p in dest.rglob('*')), before)

    def test_catalog_from_zip_non_utf8_stdout(self):
        self.pack_without_smoke()
        dest = self.unpack()
        bootstrap = ("import sys,runpy; script,*args=sys.argv[1:]; "
                     "sys.stdout.reconfigure(encoding='cp1252',errors='strict'); "
                     "sys.argv=[script,*args]; runpy.run_path(script,run_name='__main__')")
        result = subprocess.run([sys.executable,'-I','-B','-c',bootstrap,
                                 str(dest/'history_catalog.py'),str(self.root/'missing')],
                                capture_output=True)
        self.assertEqual(result.returncode,2,result.stderr)
        out=json.loads(result.stdout.decode('utf-8'))
        self.assertEqual(out['precondition'],'not_attested')
        self.assertEqual(out['episodes'],[])
        self.assertFalse((self.root/'missing').exists())

    def test_manifest_command_line(self):
        self.pack_without_smoke()
        dest = self.unpack()
        def check():
            return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'manifest_check.py')],
                                  capture_output=True, encoding='utf-8')
        self.assertEqual((check().returncode, check().stdout), (0, 'OK 51\n'))
        with (dest / 'history_catalog.py').open('ab') as file:
            file.write(b'#')
        self.assertNotEqual(check().returncode, 0)
        self.assertIn('Missing or changed package file: history_catalog.py', check().stderr)

"""Deterministic boundary tests on disposable profiles; no timing/sleeps."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import history_catalog as c


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / 'profile'
        self.home.mkdir()
        self.file = self.home / 'A'
        self.file.write_bytes(b'abc')
        self.before = c.snapshot_scan(self.home)

    def run_catalog(self, closed=True):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            rc = c.main(self.home, [], closed=closed)
        return rc, json.loads(stream.getvalue())

    def reject(self, result):
        rc, out = result
        self.assertEqual(rc, 2)
        self.assertEqual(out['episodes'], [])
        self.assertFalse(out['unchanged'])

    def test_default_no_io(self):
        with patch.object(c, 'checked_root', side_effect=AssertionError('path access')), \
             patch.object(c.tempfile, 'TemporaryDirectory', side_effect=AssertionError('tmp')), \
             patch.object(c, 'inspect_copy', side_effect=AssertionError('reader')):
            rc, out = self.run_catalog(False)
        self.reject((rc, out))
        self.assertIsNone(out['observed_same'])
        self.assertEqual(out['precondition'], 'not_attested')
        cli = subprocess.run([sys.executable, '-I', '-B', c.__file__, str(self.home / 'missing')],
                             capture_output=True, text=True, check=False)
        self.reject((cli.returncode, json.loads(cli.stdout)))

    def test_cli_json_encoding_is_independent_of_initial_stdout(self):
        # -I keeps Python environment isolated; emulate a non-UTF8 stdout
        # explicitly before running the exact command-line entry point.
        bootstrap = (
            "import runpy,sys; enc,script,*args=sys.argv[1:]; "
            "sys.stdout.reconfigure(encoding=enc,errors='strict'); "
            "sys.argv=[script,*args]; runpy.run_path(script,run_name='__main__')"
        )
        for encoding in ('cp1252','cp1251','cp866','ascii','utf-16','utf-8'):
            for args, expected in (([str(self.home/'missing')],2), ([],2),
                                   (['--closed',str(self.home/'missing')],2),
                                   (['--closed',str(self.home)],0)):
                with self.subTest(encoding=encoding,args=args):
                    run = subprocess.run([sys.executable,'-I','-B','-c',bootstrap,encoding,
                                          c.__file__,*args],capture_output=True)
                    self.assertEqual(run.returncode,expected,run.stderr)
                    out=json.loads(run.stdout.decode('utf-8'))
                    self.assertEqual(out['episodes'],[])
                    self.assertNotIn(b'UnicodeEncodeError',run.stderr)
                    self.assertEqual(out['unchanged'],expected==0)
        self.assertEqual(c.snapshot_scan(self.home),self.before)

    def test_closed_private_copy(self):
        copies = []
        def inspect(copy, specs, temp):
            self.assertNotEqual(copy, self.home)
            self.assertEqual(copy.parent, temp)
            self.assertEqual((copy/'A').read_bytes(), b'abc')
            self.assertNotEqual((copy/'A').stat().st_ino, self.file.stat().st_ino)
            copies.append(copy)
            return [{'fit': 'test-SHA'}]
        with patch.object(c, 'inspect_copy', side_effect=inspect):
            rc, out = self.run_catalog()
        self.assertEqual(rc, 0)
        self.assertEqual(out['snapshot_kind'], 'private_copy_not_atomic')
        self.assertEqual(out['precondition'], c.ATTESTED)
        self.assertEqual(out['episodes'], [{'fit': 'test-SHA'}])
        self.assertTrue(out['observed_same'])
        self.assertFalse(copies[0].exists())
        self.assertEqual(c.snapshot_scan(self.home), self.before)

    def test_changed_source_discards_entire_output(self):
        # The separate writer runs only at a known phase after first scan.
        # Reader sees original private snapshot, not modified source.
        def inspect(copy, specs, temp):
            subprocess.run([sys.executable,'-I','-B','-c',
                            "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b'bad')",
                            str(self.file)], check=True)
            self.assertEqual((copy/'A').read_bytes(), b'abc')
            return [{'fit': 'test-SHA', 'raw': 'private diagnostic'}]
        with patch.object(c, 'inspect_copy', side_effect=inspect):
            rc, out = self.run_catalog()
        self.reject((rc, out))
        self.assertIs(out['observed_same'], False)

    def test_ordinary_aba_with_restored_mtime(self):
        if not sys.platform.startswith('linux'):
            self.skipTest('ctime semantics verified on Linux only')
        st = self.file.stat()
        def inspect(copy, specs, temp):
            subprocess.run([sys.executable,'-I','-B','-c',
                            "from pathlib import Path; import os,sys; p=Path(sys.argv[1]); "
                            "p.write_bytes(b'bad'); p.write_bytes(b'abc'); "
                            "os.utime(p,ns=(int(sys.argv[2]),int(sys.argv[3])))",
                            str(self.file),str(st.st_atime_ns),str(st.st_mtime_ns)],check=True)
            return [{'fit': 'test-SHA'}]
        with patch.object(c, 'inspect_copy', side_effect=inspect):
            self.reject(self.run_catalog())
        self.assertEqual(self.file.read_bytes(), b'abc')
        self.assertEqual(self.file.stat().st_mtime_ns, st.st_mtime_ns)

    def test_transient_created_removed_entry(self):
        if not sys.platform.startswith('linux'):
            self.skipTest('ctime semantics verified on Linux only')
        st = self.home.stat()
        def inspect(copy, specs, temp):
            p=self.home/'temporary'
            p.write_bytes(b'x')
            p.unlink()
            os.utime(self.home, ns=(st.st_atime_ns,st.st_mtime_ns))
            return [{'fit': 'test-SHA'}]
        with patch.object(c, 'inspect_copy', side_effect=inspect):
            self.reject(self.run_catalog())

    def test_replacement_same_bytes_and_mtime(self):
        st = self.file.stat()
        def inspect(copy, specs, temp):
            p=self.home/'replacement'
            p.write_bytes(b'abc')
            os.utime(p, ns=(st.st_atime_ns,st.st_mtime_ns))
            p.replace(self.file)
            return [{'fit': 'test-SHA'}]
        with patch.object(c, 'inspect_copy', side_effect=inspect):
            self.reject(self.run_catalog())

    def test_limits_before_reader(self):
        with patch.object(c,'inspect_copy',side_effect=AssertionError('reader ran')):
            for limit,value in [('MAX_BYTES',2),('MAX_ENTRIES',1),('MAX_DEPTH',0)]:
                with self.subTest(limit=limit), patch.object(c,limit,value):
                    self.reject(self.run_catalog())

    def test_links_and_special_files_before_reader(self):
        with patch.object(c,'inspect_copy',side_effect=AssertionError('reader ran')):
            alias = self.home/'alias'
            try:
                alias.symlink_to(self.file)
            except OSError:
                self.skipTest('symlink unsupported')
            self.reject(self.run_catalog())
            alias.unlink()
            os.link(self.file, alias)
            self.reject(self.run_catalog())
            alias.unlink()
            if hasattr(os,'mkfifo'):
                os.mkfifo(alias)
                self.reject(self.run_catalog())
                alias.unlink()

    def test_copy_read_failure_before_reader(self):
        with patch.object(c.os,'open',side_effect=OSError('read error')), \
             patch.object(c,'inspect_copy',side_effect=AssertionError('reader ran')):
            self.reject(self.run_catalog())

    def test_inside_profile_temp_refused(self):
        with patch.dict(os.environ,{'TMPDIR':str(self.home)}), \
             patch.object(c,'snapshot_scan',side_effect=AssertionError('scan ran')):
            self.reject(self.run_catalog())
        self.assertEqual(list(self.home.iterdir()),[self.file])


if __name__=='__main__':
    unittest.main(verbosity=2)

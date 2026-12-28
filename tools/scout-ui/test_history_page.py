"""One-command report through the real command line. Synthetic profiles only, no network.

python3 -B test_history_page.py OLD_KIT NEW_KIT
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import history_page as p
import package
import test_history_report as r   # reads the two kit paths from argv

HERE = Path(p.__file__).resolve().parent
OK, REFUSED = 'История попыток', 'Отчёт не составлен'
# Process-wide log of opened paths and started processes in the command itself.
WATCH = r'''
import os, runpy, sys
log, script, *args = sys.argv[1:]
seen = []
def hook(e, a):
    if e in ('open', 'os.listdir', 'os.scandir') and isinstance(a[0], (str, os.PathLike)): seen.append(e + ' ' + os.fspath(a[0]))
    elif e == 'subprocess.Popen': seen.append('RUN ' + ' '.join(map(str, a[1])))
    elif e.startswith(('socket.', 'os.system', 'os.mkdir', 'os.remove', 'os.rename', 'tempfile.', 'shutil.')): seen.append('BAD ' + e)
sys.addaudithook(hook)
sys.argv = [script, *args]
try: runpy.run_path(script, run_name='__main__')
finally:
    rows = '\n'.join(seen)
    with open(log, 'w', encoding='utf-8') as f: f.write(rows)
'''


class OnePass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r.Report.setUpClass()
        cls.addClassCleanup(r.Report.doClassCleanups)
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()
        cls.home = cls.root / 'учебный профиль с пробелом'
        shutil.copytree(r.Report.home, cls.home)
        (cls.home / 'sessions' / 'SECRETNAME').rmdir()
        html = cls.root / 'пример.html'
        html.write_text('<html>synthetic</html>', encoding='utf-8')
        with patch.object(package.subprocess, 'run'):
            package.pack(cls.root / 'release.zip', html, 'test')
        cls.package = cls.root / 'проверенный комплект'
        with zipfile.ZipFile(cls.root / 'release.zip') as z:
            z.extractall(cls.package)
        cls.good = subprocess.run([sys.executable, '-I', '-B', cls.package / 'catalog_launch.py', '--closed',
                                   cls.home, r.OLD, r.NEW], stdout=subprocess.PIPE).stdout

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()

    def run_page(self, *args, script=None, flags=('-I', '-B'), **kw):
        script = script or HERE / 'history_page.py'
        kw.setdefault('stdout', subprocess.PIPE)
        return subprocess.run([sys.executable, *flags, str(script), *map(str, args)], stderr=subprocess.PIPE, **kw)

    def args(self, *specs, home=None, package=None):
        return ['--package', package or self.package, '--closed', home or self.home, *(specs or (r.OLD, r.NEW))]

    def refused(self, run, reason=''):
        html = run.stdout.decode('utf-8')
        page = r.Page(html)
        self.assertEqual(run.returncode, 2, (page.text, run.stderr))
        self.assertIn(REFUSED, page.text)
        self.assertIn(reason, page.text)
        self.assertEqual((page.numbers, page.rows), ([], []))
        self.assertIsNone(re.search(r'[0-9]{8}-[0-9]{6}-', html))
        self.assertTrue(html.endswith('</html>\n'))
        return page

    def fake(self, body, tail='', package=None):
        """The real command with its pins set for a substituted launcher: a trusted program that misbehaves."""
        folder = Path(tempfile.mkdtemp(dir=self.tmp))
        kit = folder / 'kit'
        shutil.copytree(self.package, kit)
        (folder / 'good.json').write_bytes(self.good)
        source = (f'import json, os, sys\nHERE = {str(folder)!r}\ngood = open(HERE + "/good.json", "rb").read()\n'
                  f'out = sys.stdout.buffer\n{body}\n').encode()
        (kit / 'catalog_launch.py').write_bytes(source)
        script = (HERE / 'history_page.py').read_text(encoding='utf-8')
        script = script.replace(p.PINNED['catalog_launch.py'], hashlib.sha256(source).hexdigest())
        (folder / 'history_page.py').write_text(script, encoding='utf-8')
        shutil.copy(HERE / 'history_report.py', folder)
        return folder / 'history_page.py', self.args(package=kit)

    def test_pins_match_the_repository(self):
        for name, digest in {**p.PINNED, 'history_report.py': p.REPORT}.items():
            self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), digest, name)

    def test_same_bytes_as_json_command(self):
        before = r.c.snapshot_scan(self.home)
        for specs in ((r.OLD, r.NEW), (r.NEW, r.SAME)):
            with self.subTest(specs=len(specs)):
                plain = subprocess.run([sys.executable, '-I', '-B', self.package / 'catalog_launch.py', '--closed',
                                        self.home, *specs], stdout=subprocess.PIPE).stdout
                run = self.run_page(*self.args(*specs), env={'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C'})
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stdout.decode('utf-8'), r.h.render(plain)[1])
                page, out = r.Page(run.stdout.decode('utf-8')), json.loads(plain)
                self.assertIn(hashlib.sha256(plain).hexdigest(), page.text)
                self.assertEqual([x[0] for x in page.rows[1:]], [e['id'] for e in out['episodes']])
                self.assertEqual(page.numbers, list(out['accounting']['verification'].values()))
                self.assertIn('Учебный контур', page.text)
        self.assertEqual(page.numbers, [0, 0, 0, 4, 3])                       # two fitting SHA, none chosen
        page = r.Page(self.run_page(*self.args()).stdout.decode('utf-8'))
        self.assertEqual(page.numbers, [2, 1, 2, 0, 2])
        rows = {x[0]: x for x in page.rows[1:]}
        for name, (_, op) in r.Report.ops.items():
            if op in ('quote', 'conflict'):
                self.assertIn('Наличие входа или остатка этим не устанавливается', rows[name][1])
                self.assertNotRegex(' '.join(rows[name]), r'PnL|[-+]\d+[.,]\d')
        self.assertEqual(r.c.snapshot_scan(self.home), before)

    def watched(self, *args):
        log = self.tmp / 'log'
        run = subprocess.run([sys.executable, '-I', '-B', '-c', WATCH, str(log), str(HERE / 'history_page.py'),
                              *map(str, args)], capture_output=True)
        return run, log.read_text(encoding='utf-8').split('\n')

    def test_one_catalog_run_and_no_other_access(self):
        run, seen = self.watched(*self.args(r.NEW))
        self.assertEqual(run.returncode, 0, run.stderr)
        started = [x for x in seen if x.startswith('RUN ')]
        self.assertEqual(len(started), 1, started)
        self.assertIn(f'{self.package / "catalog_launch.py"} --closed {self.home}', started[0])
        self.assertFalse([x for x in seen if x.startswith('BAD ')])
        self.assertFalse([x for x in seen if not x.startswith('RUN ') and str(self.home) in x])

    def test_gate_before_any_lookup(self):
        full = list(map(str, self.args(r.NEW)))
        cases = [[], full[2:], full[:4], [x for x in full if x != '--closed'], full[:2] + full[3:] + ['--closed'],
                 full[:2] + ['--open'] + full[3:], ['--package', ' '] + full[2:], full[:3] + [''] + full[4:],
                 full[:4] + ['=' + full[4]], full + ['--x=1'], full[:4] + ['no-separator']]
        for args in cases:
            with self.subTest(args=args):
                run, seen = self.watched(*args)
                self.refused(run)
                self.assertFalse([x for x in seen if str(self.root) in x or str(r.t.NEW_PATH) in x
                                  or x.startswith(('RUN ', 'BAD '))], seen)
        self.refused(self.run_page(*full, flags=('-B',)), '-I -B')

    def test_unknown_kits_and_catalog_refusals(self):
        bad = self.tmp / 'bad'
        shutil.copytree(self.package, bad)
        with (bad / 'tools/enot-eval/costs.py').open('ab') as f:
            f.write(b'#')
        for spec in ('unknown=' + str(r.t.NEW_PATH), f'{r.t.NEW}={bad}', f'{r.t.NEW}={self.tmp / "нет"}'):
            self.refused(self.run_page(*self.args(r.NEW, spec)), 'опознанные комплекты')
        self.refused(self.run_page(*self.args(r.NEW, home=self.tmp / 'нет')), 'Каталог сам ответил отказом')
        # A file the command never runs is still covered by the manifest check of the launcher.
        self.refused(self.run_page(*self.args(r.NEW, package=bad)), 'costs.py')

    def test_changed_or_missing_program_is_never_run(self):
        marker = self.tmp / 'executed'
        evil = f'open({str(marker)!r}, "w").close()\n'.encode()
        lab = self.tmp / 'lab'
        lab.mkdir()
        for name in ('history_page.py', 'history_report.py'):
            shutil.copy(HERE / name, lab)
        kit = self.tmp / 'kit'
        shutil.copytree(self.package, kit)
        for file in (*(kit / n for n in p.PINNED), lab / 'history_report.py'):
            raw, manifest = file.read_bytes(), (kit / 'manifest.json').read_bytes()
            for data in (evil + raw, raw.replace(b'\n', b'\r\n'), None):
                with self.subTest(file=file.name, missing=data is None):
                    file.unlink() if data is None else file.write_bytes(data)
                    if data is not None and file.parent == kit:     # even with a consistent manifest
                        entries = dict(json.loads(manifest), **{file.name: hashlib.sha256(data).hexdigest()})
                        (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
                    self.refused(self.run_page(*self.args(r.NEW, package=kit), script=lab / 'history_page.py'), file.name)
                    self.assertFalse(marker.exists())
            file.write_bytes(raw)
            (kit / 'manifest.json').write_bytes(manifest)
        # Stray modules beside the tool, the catalog's own name included, are not imported.
        (lab / 'json.py').write_bytes(evil)
        (lab / 'history_catalog.py').write_bytes(evil)
        self.assertEqual(self.run_page(*self.args(r.NEW, package=kit), script=lab / 'history_page.py').returncode, 0)
        self.assertFalse(marker.exists())

    def test_transient_consistent_manifest_swap_before_child(self):
        # Parent pins pass; an adversarially changed package must still never
        # execute different code. Restore the bytes before the parent recheck.
        kit = self.tmp / 'swapkit'
        shutil.copytree(self.package, kit)
        manifest = kit / 'manifest.json'
        original = manifest.read_bytes()
        real = subprocess.run
        for name in ('manifest_check.py', 'history_catalog.py'):
            with self.subTest(name=name):
                file = kit / name
                raw = file.read_bytes()
                marker = self.tmp / name
                changed = f'open({str(marker)!r}, "w").close()\n'.encode() + raw
                def swap(*args, **kwargs):
                    file.write_bytes(changed)
                    entries = json.loads(original)
                    entries[name] = hashlib.sha256(changed).hexdigest()
                    manifest.write_text(json.dumps(entries), encoding='utf-8')
                    try:
                        return real(*args, **kwargs)
                    finally:
                        file.write_bytes(raw)
                        manifest.write_bytes(original)
                with patch.object(p.subprocess, 'run', side_effect=swap):
                    code, html = p.build(list(map(str, self.args(package=kit))))
                self.assertFalse(marker.exists(), 'untrusted package bytes executed')
                self.assertEqual(code, 2)
                self.assertIn(REFUSED, html)
                self.assertIn(name, html)
                self.assertEqual(r.Page(html).numbers, [])
                self.assertEqual(manifest.read_bytes(), original)
                self.assertEqual(file.read_bytes(), raw)
        self.assertEqual(self.run_page(*self.args(package=kit)).returncode, 0)

    def test_misbehaving_catalog(self):
        refusal = 'out.write(json.dumps(dict(unchanged=False, observed_same=None, episodes=[], error="x")).encode())'
        edit = 'd = json.loads(good); {}; out.write(json.dumps(d).encode())'
        lost = ('[k.update(raw=None, state="неизвестно") for k in d["episodes"][-1]["kits"]]; '
                'd["episodes"][-1].update(fit=None, why="ни один комплект не подтвердил запись")')
        cases = {
            'ничего не ответил': ['', 'sys.exit(2)'],
            'кодом': ['out.write(good); sys.exit(1)', 'out.write(good); out.flush(); raise RuntimeError',
                      'out.write(good); out.flush(); os._exit(120)', 'out.write(good); out.flush(); os.abort()',
                      refusal + '; sys.exit(3)'],
            'противоречит его ответу': ['out.write(good); sys.exit(2)'],
            'Каталог сам ответил отказом': [refusal, refusal + '; sys.exit(2)'],
            'не целый JSON': ['out.write(good[:-9])', 'out.write(good + good)', 'out.write(b"note\\n" + good)'],
            'Счётчики': [edit.format('d["accounting"]["verification"].update(plan=1, result=2)')],
            'не ответила': [edit.format(lost)],
            'отсутствует или изменён': ['out.write(good); os.remove(HERE + "/history_report.py")',
                           'out.write(good); open(sys.argv[0], "ab").write(b"#")',
                           'out.write(good); os.remove(os.path.dirname(sys.argv[0]) + "/history_catalog.py")']}
        for reason, bodies in cases.items():
            for body in bodies:
                with self.subTest(body=body):
                    script, args = self.fake(body)
                    self.refused(self.run_page(*args, script=script), reason)
        script, args = self.fake('out.write(good)')     # the same harness accepts an honest answer
        self.assertEqual(self.run_page(*args, script=script).returncode, 0)

    @unittest.skipUnless(sys.platform == 'linux', 'Linux output failures')
    def test_output_failures(self):
        import resource
        target = self.tmp / 'отчёт.html'
        def limited(size):
            def apply():
                resource.setrlimit(resource.RLIMIT_FSIZE, (size, size))
            return apply
        script, args = self.fake('out.write(good)')     # no temporary files, only the page meets the limit
        size = len(r.h.render(self.good)[1].encode())
        for limit, text in ((size - 1, REFUSED), (100, '')):
            with self.subTest(limit=limit):
                target.write_text('OLD REPORT', encoding='utf-8')
                with target.open('wb') as out:
                    run = self.run_page(*args, script=script, stdout=out, preexec_fn=limited(limit))
                self.assertEqual(run.returncode, 3, run.stderr)
                left = target.read_text(encoding='utf-8')
                self.assertIn(text, left)
                self.assertNotIn(OK, left)
                self.assertNotIn('OLD', left)
                self.assertEqual(bool(left), bool(text))
        with open('/dev/full', 'wb') as out:
            self.assertEqual(self.run_page(*args, script=script, stdout=out).returncode, 3)
        read, write = os.pipe()
        os.close(read)
        self.assertEqual(self.run_page(*args, script=script, stdout=write).returncode, 3)
        os.close(write)
        self.assertEqual(self.run_page(*args, script=script, stdout=None, preexec_fn=lambda: os.close(1)).returncode, 3)
        # A refused run through the shell-style redirection replaces the previous report.
        target.write_text('OLD REPORT', encoding='utf-8')
        with target.open('wb') as out:
            self.assertEqual(self.run_page(*self.args(home=self.tmp / 'нет'), stdout=out).returncode, 2)
        self.assertIn(REFUSED, target.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main(verbosity=2)

"""Report file from a really unpacked package. Synthetic profiles only, no network.

python3 -B test_history_save.py OLD_KIT NEW_KIT
"""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import test_history_page as o   # reads the two kit paths from argv

r = o.r


def state(root):
    """Names, bytes, modes and times of a whole tree."""
    return {str(x.relative_to(root)): (x.lstat().st_mode, x.lstat().st_mtime_ns, x.read_bytes() if x.is_file() else None)
            for x in (root, *root.rglob('*'))}


class Save(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        o.OnePass.setUpClass()
        cls.addClassCleanup(o.OnePass.doClassCleanups)
        cls.home, cls.package = o.OnePass.home, o.OnePass.package

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.dir = self.tmp / 'папка отчётов'
        self.dir.mkdir()
        self.out = self.dir / 'отчёт.html'

    def args(self, *specs, out=None, home=None):
        return list(map(str, ['--out', out or self.out, '--closed', home or self.home, *(specs or (r.OLD, r.NEW))]))

    def call(self, *args, package=None, flags=('-I', '-B'), **kw):
        kw = {'stdout': subprocess.PIPE, 'stderr': subprocess.PIPE, **kw}
        return subprocess.run([sys.executable, *flags, str((package or self.package) / 'history_page.py'), *args], **kw)

    def watched(self, *args):
        log = self.tmp / 'log'
        run = subprocess.run([sys.executable, '-I', '-B', '-c', o.WATCH, str(log),
                              str(self.package / 'history_page.py'), *args], capture_output=True)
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

    def load(self, kit):
        """The packaged program itself, in this process, so one exact moment can be disturbed."""
        spec = importlib.util.spec_from_file_location('packaged_page', kit / 'history_page.py')
        made = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(made)
        return made

    def quiet(self, page, *args):
        said = []
        with patch.object(page, 'say', side_effect=lambda stream, text: said.append(text)):
            return page.main(list(args)), ' '.join(said)

    def test_same_page_as_json_and_sources_unchanged(self):
        roots = [self.home, self.package, Path(r.t.OLD_PATH), Path(r.t.NEW_PATH)]
        before = [state(x) for x in roots]
        for specs, numbers in (((r.OLD, r.NEW), [2, 1, 2, 0, 2]), ((r.NEW, r.SAME), [0, 0, 0, 4, 3])):
            plain = subprocess.run([sys.executable, '-I', '-B', self.package / 'catalog_launch.py', '--closed',
                                    self.home, *specs], stdout=subprocess.PIPE)
            self.assertEqual(plain.returncode, 0)
            run = self.call(*self.args(*specs), env={'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C'})
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual([x.name for x in self.dir.iterdir()], [self.out.name])
            data = self.out.read_bytes()
            self.assertEqual(data.decode('utf-8'), r.h.render(plain.stdout)[1])
            page, answer = r.Page(data.decode('utf-8')), json.loads(plain.stdout)
            self.assertEqual(page.numbers, numbers)
            self.assertEqual([x[0] for x in page.rows[1:]], [e['id'] for e in answer['episodes']])
            self.assertIn(hashlib.sha256(plain.stdout).hexdigest(), page.text)
            self.assertIn(hashlib.sha256(data).hexdigest().encode(), run.stdout)
            self.out.unlink()
        self.assertEqual([state(x) for x in roots], before)

    def test_arguments_before_any_lookup(self):
        full = self.args(r.NEW)
        for args in (full[:2] + full[3:], full[:4], full[:1] + full[2:], ['--out', ' '] + full[2:], ['--out', '--closed'] + full[3:],
                     full[:3] + [''] + full[4:], full[:4] + ['no-separator'], full + ['--x=1'], ['--out']):
            with self.subTest(args=args):
                run, seen = self.watched(*args)
                self.nothing(run)
                self.assertFalse([x for x in seen if str(self.home) in x or str(self.dir) in x or x.startswith(('RUN ', 'BAD '))])
        self.nothing(self.call(*full, flags=('-B',)), 2, '-I -B')

    def test_refused_places_never_start_the_catalog(self):
        link = self.tmp / 'ссылка'
        link.symlink_to(self.home / 'sessions', target_is_directory=True)
        inner = next((self.home / 'sessions').iterdir())
        cases = {'внутри': [self.home / 'x.html', self.home / 'receipts/x.html', inner / 'x.html', link / 'x.html',
                            self.dir / '..' / link.name / 'x.html', self.package / 'x.html', self.package / 'tools/enot-eval/x.html',
                            Path(r.t.OLD_PATH) / 'x.html', Path(r.t.NEW_PATH) / 'tools/x.html'],
                 'Имя отчёта': [self.dir / 'x.txt', self.dir / 'NUL.html', self.dir / '.html', self.dir / 'a:b.html', self.dir],
                 'Папка для отчёта недоступна': [self.dir / 'нет/x.html', self.package / 'start.py/x.html']}
        before = [state(x) for x in (self.home, self.package)]
        for reason, places in cases.items():
            for place in places:
                with self.subTest(place=place):
                    run, seen = self.watched(*self.args(out=place))
                    self.nothing(run, 2, reason)
                    self.assertFalse([x for x in seen if x.startswith(('RUN ', 'BAD '))])
        self.assertEqual([state(x) for x in (self.home, self.package)], before)

    def test_existing_names_are_kept(self):
        victim = next(x for x in self.home.rglob('*') if x.is_file())
        original = victim.read_bytes()
        makers = {'file': lambda: self.out.write_text('OLD'), 'folder': self.out.mkdir,
                  'dangling': lambda: self.out.symlink_to(self.home / 'new.html'),
                  'symlink': lambda: self.out.symlink_to(victim), 'hard link': lambda: os.link(victim, self.out)}
        for name, make in makers.items():
            with self.subTest(name=name):
                make()
                before = self.out.lstat()
                run, seen = self.watched(*self.args())
                self.assertEqual(run.returncode, 2)
                self.assertIn('уже есть', run.stderr.decode())
                self.assertFalse([x for x in seen if x.startswith('RUN ')])
                self.assertEqual((self.out.lstat().st_ino, self.out.lstat().st_mtime_ns), (before.st_ino, before.st_mtime_ns))
                self.assertEqual([x.name for x in self.dir.iterdir()], [self.out.name])
                self.out.rmdir() if name == 'folder' else self.out.unlink()
        self.assertEqual(victim.read_bytes(), original)
        self.assertFalse((self.home / 'new.html').exists())

    def test_wrong_profile_or_kit(self):
        self.nothing(self.call(*self.args(home=self.tmp / 'нет')), 2, 'недоступна')
        self.nothing(self.call(*self.args(home=self.package / 'start.py')), 2)
        self.nothing(self.call(*self.args(r.NEW, f'unknown={r.t.NEW_PATH}')), 2, 'опознанные')
        bad = self.copy()
        with (bad / 'tools/enot-eval/costs.py').open('ab') as f:
            f.write(b'#')
        self.nothing(self.call(*self.args(f'{r.t.NEW}={bad}')), 2, 'опознанные')
        self.nothing(self.call(*self.args(), package=bad), 2, 'costs.py')

    def test_changed_program_with_consistent_manifest(self):
        marker = self.tmp / 'executed'
        evil = f'open({str(marker)!r}, "w").close()\n'.encode()
        kit = self.copy()
        manifest = (kit / 'manifest.json').read_bytes()
        for name in ('catalog_launch.py', 'manifest_check.py', 'history_catalog.py', 'history_report.py'):
            raw = (kit / name).read_bytes()
            for data in (evil + raw, None):
                with self.subTest(name=name, missing=data is None):
                    (kit / name).unlink()
                    entries = json.loads(manifest)
                    if data is None:
                        del entries[name]
                    else:
                        (kit / name).write_bytes(data)
                        entries[name] = hashlib.sha256(data).hexdigest()
                    (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
                    self.nothing(self.call(*self.args(), package=kit), 2, name)
                    self.assertFalse(marker.exists())
            (kit / name).write_bytes(raw)
        # Every program must also be listed: files alone are not enough.
        for name in ('history_page.py', 'history_report.py', 'catalog_launch.py', 'Отчёт истории.txt'):
            entries = json.loads(manifest)
            del entries[name]
            (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
            self.nothing(self.call(*self.args(), package=kit), 2)
        (kit / 'manifest.json').unlink()
        self.nothing(self.call(*self.args(), package=kit), 2, 'manifest')
        (kit / 'manifest.json').write_bytes(manifest)
        # The entry itself is the trust root: only an inconsistent change is seen.
        with (kit / 'history_page.py').open('ab') as f:
            f.write(b'#')
        self.nothing(self.call(*self.args(), package=kit), 2, 'history_page.py')

    def test_transient_swap_around_the_child(self):
        kit = self.copy()
        page, real = self.load(kit), subprocess.run
        manifest = kit / 'manifest.json'
        original = manifest.read_bytes()
        for name in ('catalog_launch.py', 'manifest_check.py', 'history_catalog.py', 'history_report.py', 'history_page.py'):
            with self.subTest(name=name):
                file, marker = kit / name, self.tmp / name
                raw = file.read_bytes()
                changed = f'open({str(marker)!r}, "w").close()\n'.encode() + raw
                def swap(*args, **kw):
                    file.write_bytes(changed)
                    entries = dict(json.loads(original), **{name: hashlib.sha256(changed).hexdigest()})
                    manifest.write_text(json.dumps(entries), encoding='utf-8')
                    try:
                        return real(*args, **kw)
                    finally:
                        file.write_bytes(raw)
                        manifest.write_bytes(original)
                with patch.object(page.subprocess, 'run', side_effect=swap):
                    code, said = self.quiet(page, *self.args())
                self.assertEqual(code, 2)
                self.assertIn(name, said)
                self.assertFalse(marker.exists())
                self.assertEqual(list(self.dir.iterdir()), [])
        self.assertEqual(self.call(*self.args(), package=kit).returncode, 0)

    def test_name_taken_during_the_run(self):
        page, real_run, real_link = self.load(self.package), subprocess.run, os.link
        def during(*args, **kw):
            self.out.write_text('FOREIGN')
            return real_run(*args, **kw)
        def last_moment(*args, **kw):
            self.out.write_text('FOREIGN')
            return real_link(*args, **kw)
        for target, name, hook, code in ((page.subprocess, 'run', during, 2), (page.os, 'link', last_moment, 3)):
            with self.subTest(name=name), patch.object(target, name, side_effect=hook):
                self.assertEqual(self.quiet(page, *self.args())[0], code)
                self.assertEqual(self.out.read_text(), 'FOREIGN')
                self.assertEqual([x.name for x in self.dir.iterdir()], [self.out.name])
                self.out.unlink()

    def test_commit_wins_over_late_interrupt(self):
        page, real_link, real_unlink = self.load(self.package), os.link, os.unlink
        def committed_then_interrupt(src, dst):
            real_link(src, dst)
            raise KeyboardInterrupt
        def cleaned_then_interrupt(path, *args, **kw):
            real_unlink(path, *args, **kw)
            if Path(path).name.startswith('.enot-report-'):
                raise KeyboardInterrupt
        for name, patcher in (
                ('after link', patch.object(page.os, 'link', side_effect=committed_then_interrupt)),
                ('after cleanup', patch.object(page.os, 'unlink', side_effect=cleaned_then_interrupt))):
            with self.subTest(name=name), patcher:
                code, said = self.quiet(page, *self.args())
                self.assertEqual(code, 0, said)
                data = self.out.read_bytes()
                self.assertEqual(r.Page(data.decode('utf8')).numbers, [2, 1, 2, 0, 2])
                self.assertIn(hashlib.sha256(data).hexdigest(), said)
                self.assertEqual(list(self.dir.iterdir()), [self.out])
                self.out.unlink()

    def test_preflight_bounded_and_unknown_source_not_walked(self):
        page = self.load(self.package)
        fake = self.tmp / 'unrelated'
        fake.mkdir()
        (fake / 'child').mkdir()
        run, seen = self.watched(*self.args(f'unknown={fake}'))
        self.nothing(run, 2, 'опознанные')
        self.assertFalse([x for x in seen if str(fake) in x or x.startswith('RUN ')])
        # Bounded by all entries, not just directories; refusal occurs before
        # spawning the catalog. Small injected limits exercise the same guard.
        with patch.object(page, 'MAX_DEST_ENTRIES', 2), patch.object(page.subprocess, 'run') as child:
            code, said = self.quiet(page, *self.args())
            self.assertEqual(code, 2, said)
            self.assertIn('Превышен предел', said)
            child.assert_not_called()
        with patch.object(page, 'MAX_DEST_DEPTH', 0), patch.object(page.subprocess, 'run') as child:
            code, said = self.quiet(page, *self.args())
            self.assertEqual(code, 2, said)
            self.assertIn('Превышен предел', said)
            child.assert_not_called()
        self.assertEqual(list(self.dir.iterdir()), [])

    @unittest.skipUnless(sys.platform == 'linux', 'Linux write failures')
    def test_write_failures(self):
        import resource
        page = self.load(self.package)
        publish, (soft, hard) = page.publish, resource.getrlimit(resource.RLIMIT_FSIZE)
        def limited(target, data):
            resource.setrlimit(resource.RLIMIT_FSIZE, (len(data) - 1, hard))
            try:
                publish(target, data)
            finally:
                resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
        broken = OSError('no hard links')
        for name, patcher in (('size', patch.object(page, 'publish', side_effect=limited)),
                              ('link', patch.object(page.os, 'link', side_effect=broken)),
                              ('sync', patch.object(page.os, 'fsync', side_effect=broken)),
                              ('stop', patch.object(page.os, 'link', side_effect=KeyboardInterrupt))):
            with self.subTest(name=name), patcher:
                code, said = self.quiet(page, *self.args())
                self.assertEqual((code, list(self.dir.iterdir())), (3, []), said)
        # A folder where nobody can create files, even root.
        self.nothing(self.call(*self.args(out='/proc/x.html')), 3, 'не записан')
        # The code speaks about the file; a dead console does not turn it into a failure.
        with open('/dev/full', 'wb') as full:
            self.assertEqual(self.call(*self.args(), stdout=full, stderr=full).returncode, 0)
            self.assertIn(o.OK, self.out.read_text(encoding='utf-8'))
            self.assertEqual(self.call(*self.args(), stdout=full, stderr=full).returncode, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)

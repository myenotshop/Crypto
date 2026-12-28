"""Portable reader kit: the archive, its refusals, then the packaged report on really unpacked kits.

python3 -B test_reader_kit.py OLD_KIT NEW_KIT
Synthetic profiles only, no network.
"""
import hashlib, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, unittest, warnings, zipfile
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
import test_history_cost_dialog as d    # reads the two kit paths from argv
import history_catalog as catalog
import manifest_check

OLD, NEW, SAME, state = d.OLD, d.NEW, d.SAME, d.state
TOOL = Path(__file__).resolve().with_name('reader_kit.py')
DIGEST = {OLD: 'e2ff8e14fc408a32a22affeea558ac4d318190dd60f4a918855f0d53d22947f0',
          NEW: '10d66c27f6b41da0104080e991deaf45bbf5e135fa17b8134b1c2dfc74e4df39'}
DIGEST[SAME] = DIGEST[NEW]
EXTRA = {'READER-KIT.json', 'Как использовать.txt'}
WATCH = r'''
import os, runpy, sys
log, script, *args = sys.argv[1:]
seen = []
def hook(e, a):
    if e == 'open' and isinstance(a[0], (str, os.PathLike)): seen.append('open ' + os.fspath(a[0]))
    elif e == 'exec': seen.append('exec ' + a[0].co_filename)
    elif e.startswith(('socket.', 'subprocess.', 'os.system', 'os.exec', 'os.posix_spawn', 'os.fork')): seen.append('BAD ' + e)
sys.addaudithook(hook)
sys.argv = [script, *args]
try: runpy.run_path(script, run_name='__main__')
finally:
    rows = '\n'.join(seen)
    with open(log, 'w', encoding='utf-8') as f: f.write(rows)
'''


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Kit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.dir = self.tmp / 'новая папка'
        self.dir.mkdir()
        self.out = self.dir / 'комплект чтения.zip'
        self.source = {x: Path(d.t.KITS[NEW if x == SAME else x]).resolve() for x in (OLD, NEW, SAME)}

    def args(self, build=OLD, source=None, out=None):
        return list(map(str, ['--sha', build, '--source', source or self.source[build], '--out', out or self.out]))

    def call(self, *args, flags=('-I', '-B'), tool=TOOL, **kw):
        return subprocess.run([sys.executable, *flags, str(tool), *args], capture_output=True, **kw)

    def copy(self, build=OLD):
        made = Path(tempfile.mkdtemp(dir=self.tmp)) / 'источник'
        shutil.copytree(self.source[build], made)
        return made

    def load(self):
        """The tool in this process, so one exact moment can be disturbed."""
        spec = importlib.util.spec_from_file_location('reader_kit', TOOL)
        made = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(made)
        page, cat, checker = made.trusted()
        made.said = []
        page.say = lambda stream, text: made.said.append((stream, text))
        made.trusted = lambda: (page, cat, checker)
        return made, page, cat

    def refused(self, run, reason, code=2, left=()):
        self.assertEqual(run.returncode, code, run.stderr.decode())
        self.assertIn(reason, run.stderr.decode())
        self.assertEqual(run.stdout, b'')
        self.assertEqual(sorted(self.dir.iterdir()), sorted(left))


class Archive(Kit):
    def test_known_builds(self):
        before = {x: state(self.source[x]) for x in (OLD, NEW)}
        body = {}
        for build in (OLD, NEW, SAME):
            with self.subTest(build):
                out = self.dir / f'{build}.zip'
                run = self.call(*self.args(build, out=out))
                self.assertEqual((run.returncode, run.stderr), (0, b''))
                raw, said = out.read_bytes(), run.stdout.decode()
                for part in (str(out), f'SHA-256: {sha(raw)}\n', f'Комплект: {build}\n', DIGEST[build]):
                    self.assertIn(part, said)
                with zipfile.ZipFile(out) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(len(z.namelist()), 37)
                    self.assertEqual(set(z.namelist()), set(catalog.FILES) | EXTRA)
                    files = {x: z.read(x) for x in z.namelist()}
                for name in catalog.FILES:
                    self.assertEqual(files[name], (self.source[build] / name).read_bytes())
                info, guide = json.loads(files['READER-KIT.json']), files['Как использовать.txt'].decode('utf-8-sig')
                other = {NEW: [SAME], SAME: [NEW], OLD: []}[build]
                self.assertEqual((info['reader'], info['reader_digest'], info['same_bytes']), (build, DIGEST[build], other))
                self.assertEqual(info['files'], {x: sha(files[x]) for x in catalog.FILES})
                self.assertIn('не доказательство происхождения', info['note'])
                self.assertIn(build, guide)
                for text in (said, guide):
                    self.assertEqual([x in text for x in (OLD, NEW, SAME)], [x in (build, *other) for x in (OLD, NEW, SAME)])
                self.assertNotIn(str(self.source[build]), files['READER-KIT.json'].decode() + guide)
                body[build] = files
        # Equal reader bytes, but the choice of the caller stays visible.
        self.assertEqual({x: body[NEW][x] for x in catalog.FILES}, {x: body[SAME][x] for x in catalog.FILES})
        self.assertNotEqual(body[NEW]['READER-KIT.json'], body[SAME]['READER-KIT.json'])
        self.assertEqual({x: state(self.source[x]) for x in (OLD, NEW)}, before)

    def test_same_choice_gives_same_bytes(self):
        for name in ('a.zip', 'b.zip'):
            self.assertEqual(self.call(*self.args(out=self.dir / name)).returncode, 0)
        self.assertEqual((self.dir / 'a.zip').read_bytes(), (self.dir / 'b.zip').read_bytes())

    def test_neighbours_are_neither_read_nor_packed_nor_run(self):
        source = self.copy()
        marker = self.tmp / 'executed'
        bad = f'open({str(marker)!r}, "w").close()\n'
        for name in ('.env', 'ключи.txt', 'json.py', 'zipfile.py', 'tools/enot-eval/личное.py', 'tools/enot-eval/__init__.py',
                     'tools/scout-ui/history_catalog.py', 'sessions/20261228-000000-aaaaaaaaaa/plan'):
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            (source / name).write_text(bad + '# SECRET')
        before, log = state(source), self.tmp / 'log'
        run = subprocess.run([sys.executable, '-I', '-B', '-c', WATCH, str(log), str(TOOL), *self.args(source=source)],
                             capture_output=True, cwd=source)
        self.assertEqual(run.returncode, 0, run.stderr)
        seen = log.read_text(encoding='utf-8').split('\n')
        opened = {x[5:] for x in seen if x.startswith('open ') and str(source) in x}
        self.assertEqual(opened, {str(source / x) for x in catalog.FILES})
        self.assertFalse([x for x in seen if x.startswith('BAD ') or x.startswith('exec ') and str(source) in x])
        self.assertFalse(marker.exists())
        self.assertNotIn(b'SECRET', self.out.read_bytes())
        self.assertNotIn(str(source).encode(), self.out.read_bytes())
        self.assertEqual(state(source), before)

    def test_verification_temp_never_touches_protected_roots(self):
        # TMPDIR must not choose the proof destination: it can point at another
        # reader, the tool folder or the selected source. Only the explicitly
        # approved external destination directory may receive scratch files.
        source, other = self.copy(OLD), self.copy(NEW)
        home = self.tmp / 'папка утилиты'
        home.mkdir()
        for x in TOOL.parent.iterdir():
            if x.is_file():
                shutil.copy2(x, home / x.name)
        for label, temp in (('other reader', other), ('tool folder', home), ('source', source)):
            with self.subTest(label):
                self.out.unlink(missing_ok=True)
                os.utime(temp, ns=(1_000_000_000, 1_000_000_000))
                before = [state(x) for x in (source, other, home)]
                env = {**os.environ, 'TMPDIR': str(temp), 'TEMP': str(temp), 'TMP': str(temp)}
                run = self.call(*self.args(source=source), tool=home / TOOL.name, env=env)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual([state(x) for x in (source, other, home)], before)
                self.assertEqual(list(self.dir.iterdir()), [self.out])
                with zipfile.ZipFile(self.out) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(len(z.namelist()), 37)

    def test_developer_tool_only(self):
        self.assertNotIn(TOOL.name, manifest_check.ROOT_FILES)
        self.assertNotIn(TOOL.stem, TOOL.with_name('package.py').read_text(encoding='utf-8'))


class Refusals(Kit):
    def test_arguments(self):
        full = self.args()
        for args in ([], full[:4], full + ['--force', 'x'], full[:4] + full[:2], ['--sha', ' '] + full[2:],
                     full[:3] + ['--out'] + full[4:], ['--SHA'] + full[1:]):
            with self.subTest(args=args):
                self.refused(self.call(*args), 'Формат команды')
        self.refused(self.call(*full, flags=('-B',)), '-I -B')

    def test_sha(self):
        for build in ('f' * 40, OLD[:12], OLD.upper(), OLD + ' ', f'{OLD}={self.source[OLD]}', 'main'):
            with self.subTest(build):
                self.refused(self.call(*self.args(build, source=self.source[OLD])), 'Неизвестный SHA')
        for build, other in ((OLD, NEW), (NEW, OLD), (SAME, OLD)):
            self.refused(self.call(*self.args(build, source=self.source[other])), 'не соответствуют')

    def test_source(self):
        name = 'tools/enot-eval/costs.py'
        def spoil(kit): (kit / name).write_bytes((kit / name).read_bytes() + b' ')
        def lose(kit): (kit / name).unlink()
        def folder(kit): lose(kit), (kit / name).mkdir()
        def link(kit): lose(kit), (kit / name).symlink_to(self.source[OLD] / name)
        def part(kit): shutil.rmtree(kit / 'tools/brain02'), (kit / 'tools/brain02').symlink_to(self.source[OLD] / 'tools/brain02')
        for change in (spoil, lose, folder, link, part):
            with self.subTest(change.__name__):
                kit = self.copy()
                change(kit)
                self.refused(self.call(*self.args(source=kit)), 'не соответствуют')
        whole = self.tmp / 'ссылка'
        whole.symlink_to(self.source[OLD])
        for bad in (whole, self.tmp / 'нет', self.source[OLD] / name):
            self.refused(self.call(*self.args(source=bad)), 'источника недоступна')

    def test_destination(self):
        source, other = self.copy(), self.copy(NEW)
        outside = self.tmp / 'вне'
        outside.mkdir()
        old = self.dir / 'старый.zip'
        old.write_bytes(b'OLD')
        dangling, live, through = (self.dir / x for x in ('пустая.zip', 'живая.zip', 'папка'))
        dangling.symlink_to(self.tmp / 'цель.zip')
        live.symlink_to(old)
        through.symlink_to(outside)
        left = [old, dangling, live, through]
        roots = [source, other, TOOL.parent]
        before = [state(x) for x in roots]
        for out, reason in ((old, 'уже есть'), (dangling, 'уже есть'), (live, 'уже есть'), (through / 'x.zip', 'ссылку'),
                            (source / 'x.zip', 'внутри'), (source / 'tools/brain02/x.zip', 'внутри'),
                            (self.dir / '..' / source.relative_to(self.tmp) / 'x.zip', 'внутри'),
                            (other / 'tools/x.zip', 'внутри'), (TOOL.parent / 'x.zip', 'внутри'),
                            (self.dir / 'нет/x.zip', 'недоступна'), (self.dir / 'x.html', 'Имя'), (self.dir / '.zip', 'Имя'),
                            (self.dir / 'NUL.zip', 'Имя'), (self.dir / 'a:b.zip', 'Имя')):
            with self.subTest(out=out):
                self.refused(self.call(*self.args(source=source, out=out)), reason, left=left)
        self.assertEqual(old.read_bytes(), b'OLD')
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.tmp / 'цель.zip').exists())
        self.assertEqual([state(x) for x in roots], before)

    def test_same_folder_by_another_name(self):
        """A bind mount has a different path and no link; only folder identity shows it."""
        tool, page, cat = self.load()
        source, real = self.copy(), os.stat
        inside = real(source / 'tools/brain02')
        with patch.object(os, 'stat', lambda p, *a, **kw: inside if str(p) == str(self.dir) else real(p, *a, **kw)):
            self.assertEqual(tool.main(self.args(source=source)), 2)
        self.assertIn('внутри', tool.said[0][1])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_changed_program(self):
        for name in ('history_page.py', 'history_catalog.py', 'manifest_check.py'):
            with self.subTest(name):
                home = Path(tempfile.mkdtemp(dir=self.tmp))
                for x in TOOL.parent.iterdir():
                    if x.is_file():
                        shutil.copy(x, home)
                marker = home / 'executed'
                (home / name).write_bytes(f'open({str(marker)!r}, "w").close()\n'.encode() + (home / name).read_bytes())
                self.refused(self.call(*self.args(), tool=home / TOOL.name), name)
                self.assertFalse(marker.exists())


class Moments(Kit):
    def test_source_changes_during_the_build(self):
        name = 'tools/enot-eval/costs.py'
        def spoil(p): p.write_bytes(p.read_bytes() + b' ')
        def back(p):                    # the same bytes again: only the file identity tells
            raw = p.read_bytes()
            p.unlink()
            p.write_bytes(raw)
        for change, reason in ((spoil, 'не соответствуют'), (back, 'изменился'), (Path.unlink, 'не соответствуют')):
            with self.subTest(change.__name__):
                tool, page, cat = self.load()
                source, prove = self.copy(), tool.prove
                tool.prove = lambda *a: (prove(*a), change(source / name))
                self.assertEqual(tool.main(self.args(source=source)), 2)
                self.assertIn(reason, tool.said[0][1])
                self.assertEqual(list(self.dir.iterdir()), [])

    def test_source_replaced_during_one_reading(self):
        tool, page, cat = self.load()
        source, load = self.copy(), cat.load_kit
        def replaced(spec):
            data, path = load(spec), source / 'tools/enot-eval/costs.py'
            raw = path.read_bytes()
            path.unlink()
            path.write_bytes(raw)
            return data
        cat.load_kit = replaced
        self.assertEqual(tool.main(self.args(source=source)), 2)
        self.assertIn('во время чтения', tool.said[0][1])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_repeated_entry(self):
        tool, page, cat = self.load()
        pack = tool.pack
        def twice(files):
            raw = io.BytesIO(pack(files))
            with zipfile.ZipFile(raw, 'a') as z, warnings.catch_warnings():
                warnings.simplefilter('ignore')
                z.writestr('READER-KIT.json', files['READER-KIT.json'])
            return raw.getvalue()
        tool.pack = twice
        self.assertEqual(tool.main(self.args()), 2)
        self.assertIn('Состав архива', tool.said[0][1])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_damaged_archive_is_not_published(self):
        def swap(raw): return raw.replace(b'def ', b'dex ', 1)      # CRC no longer agrees
        def cut(raw): return raw[:-30]
        for damage in (swap, cut):
            with self.subTest(damage.__name__):
                tool, page, cat = self.load()
                pack = tool.pack
                tool.pack = lambda files: damage(pack(files))
                self.assertEqual(tool.main(self.args()), 2)
                self.assertEqual(list(self.dir.iterdir()), [])
        for label, edit in (('extra', lambda f: {**f, 'лишний.txt': b'x'}), ('less', lambda f: dict(list(f.items())[1:])),
                            ('other', lambda f: {**f, 'tools/enot-eval/costs.py': b'#'})):
            with self.subTest(label):
                tool, page, cat = self.load()
                pack = tool.pack
                tool.pack = lambda files: pack(edit(files))
                self.assertEqual(tool.main(self.args()), 2)
                self.assertEqual(list(self.dir.iterdir()), [])

    def test_publication_fails(self):
        for name in ('link', 'fsync'):
            for error in (OSError('disk'), KeyboardInterrupt()):
                with self.subTest(name=name, error=error):
                    tool, page, cat = self.load()
                    with patch.object(os, name, side_effect=error):
                        self.assertEqual(tool.main(self.args()), 3)
                    self.assertEqual(tool.said, [('stderr', f'Архив не записан: {type(error).__name__}')])
                    self.assertEqual(list(self.dir.iterdir()), [])

    def test_name_taken_at_the_last_moment(self):
        tool, page, cat = self.load()
        real = os.link
        def late(a, b):
            Path(b).write_bytes(b'OTHER')
            real(a, b)
        with patch.object(os, 'link', late):
            self.assertEqual(tool.main(self.args()), 3)
        self.assertEqual(self.out.read_bytes(), b'OTHER')
        self.assertEqual(list(self.dir.iterdir()), [self.out])

    def test_replaced_after_publication(self):
        tool, page, cat = self.load()
        publish = page.publish
        page.publish = lambda target, raw: (publish(target, raw), target.write_bytes(b'OTHER'))
        self.assertEqual(tool.main(self.args()), 3)
        self.assertEqual([x for x, _ in tool.said], ['stderr'])
        self.assertIn('не подтверждён', tool.said[0][1])


class Used(d.Base):
    """Mixed profile, portable ZIP and both readers taken only from the archives of this tool."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for build, source in list(cls.kits.items()):
            out = cls.root / f'reader {build[:4]}.zip'
            subprocess.run([sys.executable, '-I', '-B', str(TOOL), '--sha', build, '--source', str(source), '--out', str(out)],
                           check=True, capture_output=True)
            cls.kits[build] = cls.root / f'распакованный {build[:4]}'
            with zipfile.ZipFile(out) as z:
                z.extractall(cls.kits[build])

    def test_report_from_unpacked_kits(self):
        roots = [self.home, self.package, *self.kits.values()]
        before = [state(x) for x in roots]
        first, second = self.ids            # written by OLD and by NEW
        money = ['60', '68', '8', '1', '1', '2', '6']
        for builds, counts, known in (((OLD, NEW), [0, 2, 0, 0, 0], {first, second}), ((NEW,), [0, 1, 0, 0, 1], {second}),
                                      ((OLD,), [0, 1, 0, 0, 1], {first}), ((OLD, NEW, SAME), [0, 1, 0, 1, 0], {first})):
            with self.subTest(builds=len(builds), first=builds[0][:4]):
                run = subprocess.run([sys.executable, '-I', '-B', str(self.package / 'history_cost_report.py'), '--out', str(self.out),
                                      '--closed', str(self.home), *(f'{x}={self.kits[x]}' for x in builds)], capture_output=True)
                self.assertEqual(run.returncode, 0, run.stderr.decode())
                page = d.k.Page(self.out.read_text(encoding='utf-8'))
                self.assertEqual((page.counts, set(page.rows)), (counts, {first, second}))
                for name, (kind, cells, _) in page.rows.items():
                    if name in known:
                        self.assertEqual((kind, cells[1][2:]), ('result', money))
                    else:
                        self.assertEqual((kind, cells), ('ambiguous' if SAME in builds else 'unconfirmed', None))
                self.out.unlink()
        self.assertEqual([state(x) for x in roots], before)

    def test_dialog_logic_takes_the_unpacked_kits(self):
        status = self.go(self.filled())
        self.assertEqual(status, f'Отчёт создан.\n{self.out}\nSHA-256: {sha(self.out.read_bytes())}')
        c = self.d.Controller(self.release, d.Ask(str(self.kits[OLD])))
        with self.assertRaises(self.d.Refused):
            c.add_kit(NEW)


if __name__ == '__main__':
    sys.argv[:] = ARGV[:1] + ARGV[3:]
    unittest.main(verbosity=2)

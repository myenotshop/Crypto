"""Version 2 of the offline bundle: every test of version 1 again, then the two versions against each other,
then the window, the report and single episodes from what was really unpacked.

MAIN_SOURCE=FOLDER python3 -B test_selector_bundle.py OLD_KIT NEW_KIT [unittest names]
FOLDER is `git archive 297e3085... tools` unpacked: the sources of version 1. MAIN_ZIP=main.zip adds the main
archive of version 1 that was really accepted; without it an equivalent one is built from FOLDER.
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
sys.argv[:] = ARGV[:3]
import test_bundle_kit as t             # reads the two kit paths from argv
sys.argv[:] = ARGV[:3]
import test_episode_selector as e
import selector_bundle as s

OLD, NEW, SAME, HERE, sha, rezip, honest = t.OLD, t.NEW, t.SAME, t.HERE, t.sha, t.rezip, t.honest
FIRST, FIRST_BASE, FIRST_SOURCE, VIEW = t.TOOL, t.BASE, t.SOURCE, 'episode_view.py'
FIRST_MAIN = t.load().MAIN
# The same tests, now about version 2 and the sources of this folder.
t.TOOL, t.BASE, t.SOURCE, t.load = HERE / 'selector_bundle.py', s.BASE, HERE, s.versioned
t.UNLISTED = (VIEW,)
t.NAMES = ['1 Разведчик с просмотром эпизода.zip', *t.NAMES[1:]]


def setUpModule():
    global V1
    if FIRST_SOURCE == HERE:
        raise ValueError('MAIN_SOURCE is required: the sources of version 1')
    given = os.environ.pop('MAIN_ZIP', None)
    t.setUpModule()
    V1 = t.ROOT / 'v1'
    V1.mkdir()
    if given:
        shutil.copyfile(given, V1 / 'main.zip')
        return
    for x in (('build.py', V1 / 'a.html'), ('package.py', V1 / 'main.zip', V1 / 'a.html', FIRST_BASE)):
        subprocess.run([sys.executable, '-B', str(FIRST_SOURCE / x[0]), *map(str, x[1:])], check=True, capture_output=True)


class Bundle(t.Bundle):
    def test_every_file_of_the_main_zip_is_listed(self):
        self.assertEqual(self.call(*self.args()).returncode, 0)
        with zipfile.ZipFile(self.out) as z:
            info, main = json.loads(z.read('BUNDLE.json')), z.read(t.NAMES[0])
        files = t.load().entries(main)
        self.assertEqual((info['format'], info['base'], info['main']['fingerprint']), ('enot-scout-bundle/2', s.BASE, s.MAIN))
        self.assertEqual(info['main']['files'], {k: sha(v) for k, v in files.items()})
        self.assertEqual(len(files), 53)
        self.assertEqual(files[VIEW], (HERE / VIEW).read_bytes())
        self.assertNotIn(VIEW, json.loads(files['manifest.json']))      # why the list above exists


class Refusals(t.Refusals):
    def test_duplicate_example_id_with_honest_hashes(self):
        original = t.INPUT['main'].read_bytes()
        def duplicate(f):
            page = next(k for k in f if k.endswith('.html'))
            ids = list(re.finditer(rb'"id":"([0-9a-f]{64})"', f[page]))
            self.assertEqual(len({m[1] for m in ids}), 6)
            m = ids[1]
            return honest({**f, page: f[page][:m.start(1)] + ids[0][1] + f[page][m.end(1):]})
        bad = rezip(original, duplicate)
        self.refused(self.call(*self.args(main=self.write(bad))), 'ID основного ZIP повторяются')
        # Build a fully self-consistent malicious outer bundle without the validator.
        b = t.load()
        kit, _, catalog, _ = b.trusted()
        readers = {x: (t.INPUT[x].read_bytes(), b.entries(t.INPUT[x].read_bytes())) for x in (OLD, NEW)}
        forged = kit.pack(b.contents(catalog, (bad, b.entries(bad)), readers)[0])
        run = self.call('--check', str(self.write(forged)), sha(forged))
        self.assertEqual((run.returncode, run.stdout), (2, b''))
        self.assertIn('ID основного ZIP повторяются', run.stderr.decode())

    def test_changed_first_tool(self):
        home = Path(tempfile.mkdtemp(dir=self.tmp))
        for x in HERE.iterdir():
            if x.is_file():
                shutil.copy(x, home)
        for change in (lambda p: p.write_bytes(b'open("executed", "w")\n' + p.read_bytes()), Path.unlink):
            change(home / FIRST.name)
            self.refused(self.call(*self.args(), tool=home / t.TOOL.name, cwd=home), FIRST.name)
            self.assertFalse((home / 'executed').exists())

    def test_viewer_and_inventory(self):
        """Every number recomputed honestly, the outer SHA-256 as well: still not the accepted program."""
        main = t.INPUT['main'].read_bytes()
        def listed(f):
            return {**f, 'manifest.json': json.dumps({k: sha(v) for k, v in f.items() if k != 'manifest.json'},
                                                     ensure_ascii=False, indent=2).encode()}
        def viewer(f):
            return {**f, VIEW: f[VIEW] + b'\n'}
        def repinned(f):
            new, name = viewer(f), 'history_cost_dialog.py'
            assert f[name].count(sha(f[VIEW]).encode()) == 1
            return honest({**new, name: f[name].replace(sha(f[VIEW]).encode(), sha(new[VIEW]).encode())})
        self.assertEqual(self.call(*self.args(main=self.write(rezip(main, honest)))).returncode, 0)    # the control
        self.out.unlink()
        base, content, manifest = 'не из принятой базы', 'Состав', 'Манифест'
        for label, change, reason in (
                ('viewer', viewer, base), ('viewer and its pin in the window', repinned, base),
                ('viewer listed', listed, manifest),
                ('viewer lost', lambda f: {k: v for k, v in f.items() if k != VIEW}, 'другой версии'),
                ('viewer renamed', lambda f: {('View.py' if k == VIEW else k): v for k, v in f.items()}, 'другой версии'),
                ('window', lambda f: honest({**f, 'history_cost_dialog.py': f['history_cost_dialog.py'] + b'\n'}), base),
                ('unknown, not listed', lambda f: {**f, 'ещё.py': b'x'}, content),
                ('unknown, listed', lambda f: honest({**f, 'ещё.py': b'x'}), content),
                ('second page', lambda f: honest({**f, 'ещё.html': b'x'}), content),
                ('lost module', lambda f: honest({k: v for k, v in f.items() if k != 'tools/enot-eval/costs.py'}), content)):
            with self.subTest(label):
                path = self.write(rezip(main, change))
                self.refused(self.call(*self.args(main=path)), reason)
                self.refused(self.call(*self.args(main=path), tool=FIRST), 'Набор не создан.')


class Moments(t.Moments):
    pass


class Used(t.Used):
    pass


class Versions(t.Case):
    def first(self, out=None):
        return self.call(*self.args(main=V1 / 'main.zip', out=out), tool=FIRST)

    def test_each_tool_accepts_only_its_own(self):
        self.assertNotEqual(FIRST_MAIN, s.MAIN)
        self.assertEqual((sha(FIRST.read_bytes()), FIRST_BASE), (s.BUNDLE, '297e30855f80cdd409f70c34210c0985894f3347'))
        self.refused(self.call(*self.args(main=V1 / 'main.zip')), 'другой версии')
        self.refused(self.call(*self.args(), tool=FIRST), 'Состав')
        self.assertEqual(self.first().returncode, 0)
        with zipfile.ZipFile(self.out) as z:
            info = json.loads(z.read('BUNDLE.json'))
            self.assertEqual(z.namelist()[0], '1 Разведчик.zip')
        self.assertEqual((info['format'], info['base'], info['main']['fingerprint']), ('enot-scout-bundle/1', FIRST_BASE, FIRST_MAIN))

    def test_relabelled(self):
        one, two = (V1 / 'main.zip').read_bytes(), t.INPUT['main'].read_bytes()
        view, guide = (HERE / VIEW).read_bytes(), 'Как открыть.txt'
        def dressed(f):         # version 1 with the new base name and the viewer
            return {**honest({**f, guide: f[guide].replace(FIRST_BASE.encode(), s.BASE.encode())}), VIEW: view}
        def stripped(f):        # version 2 with the former base name and no viewer
            return honest({**{k: v for k, v in f.items() if k != VIEW}, guide: f[guide].replace(s.BASE.encode(), FIRST_BASE.encode())})
        for tool in (t.TOOL, FIRST):
            for raw in (rezip(one, dressed), rezip(two, stripped), rezip(one, lambda f: {**f, VIEW: view})):
                self.refused(self.call(*self.args(main=self.write(raw)), tool=tool), 'Набор не создан.')
        self.refused(self.call(*self.args(main=self.write(rezip(one, dressed)))), 'не из принятой базы')
        self.refused(self.call(*self.args(main=self.write(rezip(two, stripped))), tool=FIRST), 'не из принятой базы')


class Checked(t.Case):
    """--check: a finished bundle is only accepted when it is exactly what the tool writes."""
    def check(self, raw, number=None):
        path = self.write(raw)
        return self.call('--check', str(path), number or sha(raw)), path

    def no(self, raw, reason, number=None):
        run, _ = self.check(raw, number)
        self.assertEqual((run.returncode, run.stdout), (2, b''))
        self.assertIn('Набор не принят. ', run.stderr.decode())
        self.assertIn(reason, run.stderr.decode())

    def test_check(self):
        for twin in (NEW, SAME):
            out = self.dir / f'{twin[:4]}.zip'
            self.assertEqual(self.call(*self.args((OLD, twin), out=out)).returncode, 0)
            run, path = self.check(out.read_bytes())
            self.assertEqual((run.returncode, run.stderr), (0, b''))
            for part in ('enot-scout-bundle/2', sha(out.read_bytes()), s.BASE, s.MAIN, OLD, twin):
                self.assertIn(part, run.stdout.decode())
            self.assertEqual(list(path.parent.iterdir()), [path])
        raw = (self.dir / f'{NEW[:4]}.zip').read_bytes()
        same = lambda edit=lambda f: f: rezip_plain(raw, edit)
        self.assertEqual(same(), raw)
        main, info, guide = t.NAMES[0], 'BUNDLE.json', 'Начните здесь.txt'
        one, view = (V1 / 'main.zip').read_bytes(), lambda f: {**f, VIEW: f[VIEW] + b'\n'}
        def recounted(name, new):       # every number of BUNDLE.json corrected as well
            def edit(f):
                f = {**f, name: new(f[name])}
                text = json.loads(f[info])
                text['main']['sha256'] = sha(f[main])
                text['main']['files'] = {k: sha(v) for k, v in t.load().entries(f[main]).items()}
                text['guide']['sha256'] = sha(f[guide])
                return {**f, info: (json.dumps(text, ensure_ascii=False, indent=1) + '\n').encode()}
            return edit
        reader = t.NAMES[2]
        for label, bad, reason in (
                ('viewer', same(recounted(main, lambda x: rezip(x, view))), 'не из принятой базы'),
                ('version 1 inside', same(recounted(main, lambda x: one)), 'другой версии'),
                ('guide', same(recounted(guide, lambda x: x + b'!')), 'отличается'),
                ('list', same(lambda f: {**f, info: f[info].replace(b'"episode_view.py"', b'"episode_View.py"')}), 'отличается'),
                ('order', same(lambda f: dict(reversed(f.items()))), 'отличается'),
                ('added', same(lambda f: {**f, 'x.txt': b'x'}), 'Состав'),
                ('lost', same(lambda f: {k: v for k, v in f.items() if k != reader}), 'Состав'),
                ('twin bytes under the other name', same(lambda f: {**f, reader: t.INPUT[SAME].read_bytes()}), 'не штатной утилитой'),
                ('both twins', same(lambda f: {(k if k != t.NAMES[1] else f'2 Чтение {SAME[:8]}.zip'):
                                               (v if k != t.NAMES[1] else t.INPUT[SAME].read_bytes()) for k, v in f.items()}), 'Состав'),
                ('hidden', b'SECRET' + raw, 'неучтённые'), ('cut', raw[:-30], 'Заголовки ZIP')):
            with self.subTest(label):
                self.assertNotEqual(bad, raw)
                self.no(bad, reason)
        self.no(raw, 'Заявленный', sha(b''))
        self.no(raw, '64 знака', sha(raw)[:12])
        for args in ([], ['x'], ['x', sha(raw), '--force'], [' ', sha(raw)]):
            self.assertIn('Формат команды', self.call('--check', *args).stderr.decode())

    def test_first_version(self):
        self.assertEqual(self.call(*self.args(main=V1 / 'main.zip'), tool=FIRST).returncode, 0)
        self.no(self.out.read_bytes(), 'прежней версии 1')

    def unpacked(self, twin=NEW):
        self.assertEqual(self.call(*self.args((OLD, twin))).returncode, 0)
        raw = self.out.read_bytes()
        roots = {}
        with zipfile.ZipFile(self.out) as outer:
            info = json.loads(outer.read('BUNDLE.json'))
            for row in [info['main'], *info['readers']]:
                key = row.get('reader', 'main')
                roots[key] = self.tmp / key
                with zipfile.ZipFile(t.io.BytesIO(outer.read(row['file']))) as z:
                    z.extractall(roots[key])
        args = ['--check-unpacked', str(self.out), sha(raw), str(roots['main']),
                f'{OLD}={roots[OLD]}', f'{twin}={roots[twin]}']
        return roots, args

    def test_unpacked_exact_inventory(self):
        roots, args = self.unpacked(SAME)
        before = [t.state(p) for p in roots.values()]
        for order in (args, [*args[:-2], args[-1], args[-2]]):
            run = self.call(*order)
            self.assertEqual((run.returncode, run.stderr), (0, b''))
            self.assertIn('распакованы и сверены все три комплекта', run.stdout.decode())
            self.assertIn(SAME, run.stdout.decode())
        self.assertEqual(before, [t.state(p) for p in roots.values()])
        viewer = roots['main'] / VIEW
        original = viewer.read_bytes()
        def no(reason):
            run = self.call(*args)
            self.assertEqual((run.returncode, run.stdout), (2, b''))
            self.assertIn(reason, run.stderr.decode())
        viewer.write_bytes(original[:-1]+bytes([original[-1]^1]))
        no('байты отличаются')
        viewer.write_bytes(original)
        viewer.unlink()
        no('отсутствуют')
        viewer.write_bytes(original)
        extra = roots['main'] / 'лишняя папка'
        extra.mkdir()
        no('Лишний')
        extra.rmdir()
        # Same valid bytes in a symlink or hardlink still do not describe the extracted inventory.
        source = self.tmp / 'outside.py'
        source.write_bytes(original)
        if os.name != 'nt':
            viewer.unlink()
            viewer.symlink_to(source)
            no('Ссылка')
            viewer.unlink()
            os.link(source, viewer)
            no('Необычный')
            viewer.unlink()
            viewer.write_bytes(original)
        cost = roots[SAME] / 'tools/enot-eval/costs.py'
        raw = cost.read_bytes()
        cost.write_bytes(raw+b'\n')
        no('изменённый')
        cost.write_bytes(raw)
        # An explicitly wrong kit root, wrong SHA or same folder is never silently repaired.
        for bad in ([*args[:-1], f'{SAME}={roots[OLD]}'], [*args[:-1], f'{NEW}={roots[SAME]}'],
                    [*args[:-1], f'{SAME}={roots["main"]}'], [*args[:-2], args[-1], args[-1]]):
            self.assertEqual(self.call(*bad).returncode, 2)
        self.assertEqual(self.call(*args).returncode, 0)

    def test_unpacked_late_change(self):
        roots, args = self.unpacked()
        b = t.load()
        first = s.unpacked_stamp
        viewer = roots['main'] / VIEW
        def disturbed(*a):
            result = first(*a)
            viewer.write_bytes(viewer.read_bytes())   # equivalent bytes, new identity token (ctime/mtime)
            return result
        with patch.object(s, 'unpacked_stamp', disturbed):
            code, message = s.check(b, args[1:], unpacked=True)
        self.assertEqual(code, 2, message)
        self.assertIn('изменился во время проверки', message)


def rezip_plain(raw, edit):
    """The bundle written again by its own writer after an edit."""
    kit = t.load().trusted()[0]
    with zipfile.ZipFile(t.io.BytesIO(raw)) as z:
        return kit.pack(edit({x: z.read(x) for x in z.namelist()}))


class Walk(e.Saved):
    """The window from the unpacked bundle: report, then plan and outcome of the five attempts, twins refused."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kits = {}
        for twin in (NEW, SAME):
            root = cls.root / f'набор {twin[:4]}'
            root.mkdir()
            row = [x for b in ('main', OLD, twin) for x in ('--main', *([] if b == 'main' else [b]), t.INPUT[b], sha(t.INPUT[b].read_bytes()))]
            row = [('--reader' if x == '--main' and i else x) for i, x in enumerate(row)]
            subprocess.run([*t.ISOLATED, str(t.TOOL), *map(str, row), '--out', str(root / 'набор.zip')], check=True, capture_output=True)
            with zipfile.ZipFile(root / 'набор.zip') as z:
                z.extractall(root / 'распаковано')
            info = json.loads((root / 'распаковано/BUNDLE.json').read_text(encoding='utf-8'))
            for part in (info['main'], *info['readers']):
                with zipfile.ZipFile(root / 'распаковано' / part['file']) as z:
                    z.extractall(root / Path(part['file']).stem)
                if 'reader' in part:
                    cls.kits.setdefault(part['reader'], root / Path(part['file']).stem)
                elif twin == NEW:
                    cls.package = root / Path(part['file']).stem
        cls.was = [e.state(x) for x in (cls.sample, cls.package, cls.kits[OLD], cls.kits[NEW])]

    def test_it_is_the_unpacked_bundle(self):
        self.assertEqual({p.relative_to(self.package).as_posix(): p.read_bytes() for p in self.package.rglob('*') if p.is_file()},
                         t.load().entries(t.INPUT['main'].read_bytes()))
        self.assertNotEqual(self.kits[NEW], self.kits[SAME])


if __name__ == '__main__':
    sys.argv[:] = ARGV[:1] + ARGV[3:]
    unittest.main(verbosity=2)

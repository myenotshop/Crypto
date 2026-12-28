"""Whole offline bundle: real main ZIP, real reader ZIPs, refusals, then the report from what was unpacked.

MAIN_SOURCE=FOLDER python3 -B test_bundle_kit.py OLD_KIT NEW_KIT
FOLDER is `git archive BASE tools` unpacked: version 1 is compared with its own sources, not with this folder,
whose window is newer (see test_selector_bundle.py). MAIN_ZIP=main.zip takes a main archive already built from BASE.
Synthetic profiles only, no network. Folders are the reader sources, as for test_reader_kit.py.
"""
import hashlib, importlib.util, io, json, os, re, shutil, stat, subprocess, sys, tempfile, unittest, warnings, zipfile
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
import test_reader_kit as kit_test      # reads the two kit paths from argv
import history_catalog as catalog
import manifest_check

d, WATCH = kit_test.d, kit_test.WATCH
OLD, NEW, SAME, state = d.OLD, d.NEW, d.SAME, d.state
HERE = Path(__file__).resolve().parent
TOOL = HERE / 'bundle_kit.py'
SOURCE = Path(os.environ.get('MAIN_SOURCE') or HERE.parent.parent).resolve() / 'tools/scout-ui'     # what the main ZIP was packed from
HTML = 'Enot_0.1_Razvedchik.html'
ISOLATED = [sys.executable, '-I', '-B']
UNLISTED = ()           # files of the main ZIP that its own manifest.json does not name
NAMES = ['1 Разведчик.zip', '2 Чтение 1c77623a.zip', '3 Чтение 8e65772b.zip', 'Начните здесь.txt', 'BUNDLE.json']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load():
    spec = importlib.util.spec_from_file_location('bundle_kit', TOOL)
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    return made


BASE = load().BASE


def setUpModule():
    """One real build of everything; the seven package.py steps run here as well."""
    global ROOT, INPUT, HTML
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    ROOT = Path(tmp.name).resolve()
    home = ROOT / 'входы'
    home.mkdir()
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
    run('-B', SOURCE / 'build.py', home / HTML)
    if os.environ.get('MAIN_ZIP'):
        shutil.copyfile(os.environ['MAIN_ZIP'], home / 'main.zip')
        with zipfile.ZipFile(home / 'main.zip') as archive:
            pages = [name for name in archive.namelist() if manifest_check.html_name(name)]
        if len(pages) != 1:
            raise ValueError('Expected exactly one root HTML in the supplied main ZIP')
        HTML = pages[0]
    else:
        run('-B', SOURCE / 'package.py', home / 'main.zip', home / HTML, BASE)
    INPUT = {'main': home / 'main.zip'}
    for build, source in ((OLD, OLD), (NEW, NEW), (SAME, NEW)):
        INPUT[build] = home / f'{build}.zip'
        run('-I', '-B', HERE / 'reader_kit.py', '--sha', build, '--source', d.t.KITS[source], '--out', INPUT[build])


def rezip(raw, edit=lambda files: files, info=lambda x: x, method=zipfile.ZIP_DEFLATED):
    """The same archive written again after a change of its files or entry headers."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = edit({x: z.read(x) for x in z.namelist()})
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', method) as z, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        for name, data in (files.items() if isinstance(files, dict) else files):
            x = zipfile.ZipInfo(name)
            x.compress_type = method
            z.writestr(info(x), data)
    return out.getvalue()


def honest(files):
    """A self-consistent manifest over whatever the files now are."""
    files = {k: v for k, v in files.items() if k != 'manifest.json'}
    return {**files, 'manifest.json': json.dumps({k: sha(v) for k, v in files.items() if k not in UNLISTED},
                                                  ensure_ascii=False, indent=2).encode()}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.dir = self.tmp / 'готовое'
        self.dir.mkdir()
        self.out = self.dir / 'набор.zip'

    def args(self, builds=(OLD, NEW), out=None, main=None, **swap):
        main = main or INPUT['main']
        row = ['--main', main, sha(main.read_bytes())]
        for x in builds:
            path = swap.get('r' + x[:4], INPUT[x])
            row += ['--reader', x, path, sha(path.read_bytes())]
        return [str(x) for x in (*row, '--out', out or self.out)]

    def call(self, *args, tool=None, flags=('-I', '-B'), **kw):
        return subprocess.run([sys.executable, *flags, str(tool or TOOL), *args], capture_output=True, **kw)

    def refused(self, run, reason, left=()):
        self.assertEqual(run.returncode, 2, run.stderr.decode())
        self.assertIn(reason, run.stderr.decode())
        self.assertNotIn('ошибкой', run.stderr.decode())
        self.assertEqual(run.stdout, b'')
        self.assertEqual(sorted(self.dir.iterdir()), sorted(left))

    def write(self, raw, name='вход.zip'):
        path = Path(tempfile.mkdtemp(dir=self.tmp)) / name
        path.write_bytes(raw)
        return path

    def quiet(self):
        """The tool in this process, so one exact moment can be disturbed."""
        tool = load()
        made = tool.trusted()
        tool.said = []
        made[1].say = lambda stream, text: tool.said.append((stream, text))
        tool.trusted = lambda: made
        return tool, made


class Bundle(Case):
    def test_contents_and_same_bytes_again(self):
        before = state(INPUT['main'].parent)
        self.assertEqual(self.call(*self.args()).returncode, 0)
        # Other names, other places, other order of the options: the same archive.
        moved = {x: self.write(INPUT[x].read_bytes(), 'другое имя.zip') for x in (OLD, NEW)}
        again = self.call(*self.args((NEW, OLD), out=self.dir / 'b.zip', main=self.write(INPUT['main'].read_bytes()),
                                     **{'r' + x[:4]: p for x, p in moved.items()}))
        self.assertEqual((again.returncode, again.stderr), (0, b''))
        raw, said = self.out.read_bytes(), again.stdout.decode()
        self.assertEqual(raw, (self.dir / 'b.zip').read_bytes())
        self.assertIn(f'SHA-256: {sha(raw)}\n', said)
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.namelist(), NAMES)
            files = {x: z.read(x) for x in NAMES}
        for name, source in zip(NAMES, ('main', OLD, NEW)):
            self.assertEqual(files[name], INPUT[source].read_bytes())
        info, guide = json.loads(files['BUNDLE.json']), files['Начните здесь.txt'].decode('utf-8-sig')
        self.assertEqual((info['base'], info['main']['sha256']), (BASE, sha(files[NAMES[0]])))
        self.assertEqual(info['guide']['sha256'], sha(files['Начните здесь.txt']))
        self.assertEqual([(x['file'], x['sha256'], x['reader'], x['reader_digest'], x['same_bytes'], x['same_as_main'])
                          for x in info['readers']],
                         [(NAMES[1], sha(files[NAMES[1]]), OLD, kit_test.DIGEST[OLD], [], False),
                          (NAMES[2], sha(files[NAMES[2]]), NEW, kit_test.DIGEST[NEW], [SAME], True)])
        self.assertIn('не доказательство происхождения', ' '.join(info['note'].split()))
        for text in (OLD, NEW, SAME, 'Для второго SHA папку не назначайте', 'Enot-M1-v01', *NAMES[:3]):
            self.assertIn(text, guide)
        self.assertNotIn(str(self.tmp).encode(), raw)
        self.assertNotIn(str(ROOT).encode(), raw)
        self.assertEqual(state(INPUT['main'].parent), before)

    def test_twin_is_the_callers_choice(self):
        run = self.call(*self.args((OLD, SAME)))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(f'Выбран {SAME}. Те же байты у SHA {NEW}, он не вложен и не назначен.', run.stdout.decode())
        with zipfile.ZipFile(self.out) as z:
            row = json.loads(z.read('BUNDLE.json'))['readers'][1]
            self.assertEqual((row['reader'], row['same_bytes'], row['file']), (SAME, [NEW], '3 Чтение 4aee7535.zip'))
        self.refused(self.call(*self.args((NEW, SAME), out=self.dir / 'x.zip')), 'одинаковые байты', left=[self.out])

    def test_main_files_are_those_of_its_own_base(self):
        """The pinned fingerprint is not only a number: compare with the sources of BASE."""
        tool, _ = self.quiet()
        files = tool.entries(INPUT['main'].read_bytes())
        for name in manifest_check.module_paths():
            self.assertEqual(files[name], (SOURCE.parent.parent / name).read_bytes())
        for name in manifest_check.ROOT_FILES:
            if name.endswith(('.py', '.pyw')) and name != 'start.py':
                self.assertEqual(files[name], (SOURCE / name).read_bytes())
        self.assertEqual({x: files[x] for x in catalog.FILES}, {x: (Path(d.t.KITS[NEW]) / x).read_bytes() for x in catalog.FILES})

    def test_nothing_else_is_opened_written_or_started(self):
        log = self.tmp / 'log'
        run = subprocess.run([*ISOLATED, '-c', WATCH, str(log), str(TOOL), *self.args()], capture_output=True, cwd=self.dir)
        self.assertEqual(run.returncode, 0, run.stderr)
        seen = log.read_text(encoding='utf-8').split('\n')
        self.assertFalse([x for x in seen if x.startswith('BAD ') or x.startswith('exec ') and str(self.tmp) in x])
        ours = {x[5:] for x in seen if x.startswith('open /') and str(ROOT) in x}
        self.assertEqual(ours, {str(INPUT[x]) for x in ('main', OLD, NEW)})
        self.assertEqual(list(self.dir.iterdir()), [self.out])

    def test_temp_variables_do_not_choose_the_scratch(self):
        profile = self.tmp / 'профиль'
        for x in ('sessions', 'receipts', 'disclosures'):
            (profile / x).mkdir(parents=True)
        for temp in (profile, INPUT['main'].parent, Path(d.t.KITS[OLD]).resolve()):
            with self.subTest(temp=temp):
                self.out.unlink(missing_ok=True)
                before = state(temp)
                run = self.call(*self.args(), env={**os.environ, 'TMPDIR': str(temp), 'TEMP': str(temp), 'TMP': str(temp)})
                self.assertEqual((run.returncode, state(temp)), (0, before), run.stderr)
                self.assertEqual(list(self.dir.iterdir()), [self.out])

    def test_developer_tool_only(self):
        self.assertNotIn(TOOL.name, manifest_check.ROOT_FILES)
        self.assertNotIn(TOOL.stem, (HERE / 'package.py').read_text(encoding='utf-8'))


class Refusals(Case):
    def test_arguments(self):
        full = self.args()
        for args in ([], full[:-2], full[:-1], full + full[:3], full + full[3:7], full[:3] + full[7:], full + ['--force'],
                     ['--main', ' ', *full[2:]], ['--MAIN', *full[1:]]):
            with self.subTest(args=args):
                self.refused(self.call(*args), 'Формат команды')
        self.refused(self.call(*full, flags=('-B',)), '-I -B')
        self.refused(self.call(*full[:2], full[2].upper(), *full[3:]), '64 знака')
        self.refused(self.call(*full[:2], full[2][:12], *full[3:]), '64 знака')
        self.refused(self.call(*full[:4], OLD[:12], *full[5:]), 'Неизвестный SHA')
        self.refused(self.call(*self.args((OLD, OLD))), 'дважды')

    def test_declared_hash_is_not_the_actual_one(self):
        for at in (2, 6, 10):
            args = self.args()
            args[at] = sha(b'other')
            with self.subTest(at):
                self.refused(self.call(*args), 'Заявленный SHA-256 не совпал')
        # One byte changed in the file, the declared number is the old one.
        for at, name in ((1, 'main'), (5, OLD), (9, NEW)):
            raw, args = bytearray(INPUT[name].read_bytes()), self.args()
            raw[len(raw) // 2] ^= 1
            args[at] = str(self.write(raw))
            with self.subTest(name):
                self.refused(self.call(*args), 'Заявленный SHA-256 не совпал')

    def test_damaged_even_when_the_hash_is_declared_honestly(self):
        for name in ('main', OLD, NEW):
            raw = bytearray(INPUT[name].read_bytes())
            raw[len(raw) // 2] ^= 1
            path = self.write(raw)
            with self.subTest(name):
                swap = {'main': path} if name == 'main' else {'r' + name[:4]: path}
                run = self.call(*self.args(**swap))
                self.refused(run, 'Набор не создан.')
        for raw in (b'', b'not a zip', INPUT['main'].read_bytes()[:-30]):
            self.refused(self.call(*self.args(main=self.write(raw))), 'повреждён')

    def test_another_build(self):
        main = INPUT['main'].read_bytes()
        def edit(name, old, new, fix=honest):
            return lambda f: fix({**f, name: f[name].replace(old, new, 1)})
        for label, change, reason in (
                ('other base', edit('Как открыть.txt', BASE.encode(), OLD.encode()), 'не из принятой базы'),
                ('other module', edit('tools/enot-eval/costs.py', b'def ', b'def  '), 'не из принятой базы'),
                ('other root file', edit('Запуск.cmd', b'echo', b'ECHO'), 'не из принятой базы'),
                ('other page', edit(HTML, b'<title>', b'<title>!'), 'не из принятой базы'),
                ('page without an id', edit(HTML, b'"id":"', b'"ID":"'), 'не опознана'),
                ('manifest not updated', edit('tools/enot-eval/costs.py', b'def ', b'def  ', dict), 'Манифест'),
                ('manifest reordered', lambda f: {**f, 'manifest.json': json.dumps(dict(reversed(json.loads(
                    f['manifest.json']).items())), ensure_ascii=False, indent=2).encode()}, 'Манифест'),
                ('extra file', lambda f: honest({**f, 'ключи.txt': b'SECRET'}), 'Состав'),
                ('lost file', lambda f: honest({k: v for k, v in f.items() if k != 'history_money.py'}), 'Состав')):
            with self.subTest(label):
                self.refused(self.call(*self.args(main=self.write(rezip(main, change)))), reason)
        # Only times and packing differ: an honest build again.
        self.assertEqual(self.call(*self.args(main=self.write(rezip(main)))).returncode, 0)

    def test_reader_is_not_the_chosen_one(self):
        old, new, same = (INPUT[x].read_bytes() for x in (OLD, NEW, SAME))
        claims = lambda f: {**f, 'READER-KIT.json': f['READER-KIT.json'].replace(OLD.encode(), NEW.encode())}
        stored = zipfile.ZIP_STORED
        for label, swap, reason in (
                ('old under new', {'r8e65': INPUT[OLD]}, 'не соответствуют выбранному SHA'),
                ('new under old', {'r1c77': INPUT[NEW]}, 'не соответствуют выбранному SHA'),
                ('false self-declaration', {'r8e65': self.write(rezip(old, claims, method=stored))}, 'не соответствуют выбранному SHA'),
                ('twin with its own choice', {'r8e65': INPUT[SAME]}, 'не штатной утилитой'),
                ('main as a reader', {'r8e65': INPUT['main']}, 'не штатной утилитой'),
                ('extra file', {'r8e65': self.write(rezip(new, lambda f: {**f, 'x.txt': b'SECRET'}, method=stored))}, 'не штатной утилитой'),
                ('lost file', {'r1c77': self.write(rezip(old, lambda f: dict(list(f.items())[1:]), method=stored))}, 'Состав')):
            with self.subTest(label):
                self.refused(self.call(*self.args(**swap)), reason)
        self.refused(self.call(*self.args(main=INPUT[NEW])), 'Состав основного')

    def test_unsafe_archives(self):
        main = INPUT['main'].read_bytes()
        add = lambda name, data=b'x': rezip(main, lambda f: [*f.items(), (name, data)])
        def raw_name(name):         # a name that zipfile itself would tidy up
            return add('Q' * len(name.encode())).replace(b'Q' * len(name.encode()), name.encode())
        for name in ('../x', '/x', 'a/../x', './x', 'a//x', 'C:/x', 'C:x', 'x.', 'x ', 'NUL', 'nul.txt', 'a/COM1.py', 'LPT9 .txt',
                     'a\x01b', 'a*b', 'tools/'):
            with self.subTest(name):
                self.refused(self.call(*self.args(main=self.write(raw_name(name)))), 'Небезопасное имя')
        self.refused(self.call(*self.args(main=self.write(raw_name('a\\b')))), 'Небезопасное имя')
        self.refused(self.call(*self.args(main=self.write(raw_name('a\0b')))), 'Небезопасное имя')
        self.refused(self.call(*self.args(main=self.write(add('и\u0306.txt')))), 'Небезопасное имя')
        for name in ('start.py', 'START.py', 'TOOLS/enot-eval/costs.py'):
            with self.subTest(name):
                self.refused(self.call(*self.args(main=self.write(add(name)))), 'Повтор имени')
        self.refused(self.call(*self.args(main=self.write(add('start.py/x')))), 'и файлом, и папкой')
        def kind(mode, low=0):
            def change(x):
                if x.filename == 'start.py':
                    x.external_attr = mode << 16 | low
                return x
            return rezip(main, info=change)
        for raw in (kind(stat.S_IFLNK | 0o777), kind(stat.S_IFDIR | 0o755), kind(stat.S_IFIFO), kind(0, 0x400), kind(0, 0x10),
                    rezip(main, method=zipfile.ZIP_BZIP2)):
            self.refused(self.call(*self.args(main=self.write(raw))), 'необычная запись')

    def test_limits_before_reading(self):
        main, tool = INPUT['main'].read_bytes(), load()
        many = rezip(main, lambda f: {**f, **{f'x{i}': b'' for i in range(20)}})
        large = rezip(main, lambda f: {**f, 'x': bytes((1 << 20) + 1)})
        total = rezip(main, lambda f: {**f, **{f'x{i}': bytes(1 << 20) for i in range(4)}})
        for raw in (many, large, total):
            with self.subTest(len(raw)), patch.object(zipfile.ZipFile, 'read', side_effect=AssertionError('read')), \
                    patch.object(tool.zlib, 'decompressobj', side_effect=AssertionError('read')):
                with self.assertRaisesRegex(tool.Refused, 'размеры'):
                    tool.entries(raw)
            self.refused(self.call(*self.args(main=self.write(raw))), 'размеры')
        huge = self.write(b'')
        os.truncate(huge, (4 << 20) + 1)
        with patch('builtins.open', side_effect=AssertionError('opened')), self.assertRaisesRegex(tool.Refused, 'больше'):
            tool.observe(catalog, huge, '0' * 64)

    def test_consistent_zip_headers(self):
        # Python uses central-directory metadata and may ignore contradictory
        # local headers or multidisk/count claims. The original content/CRC
        # still verifies there; other readers must not see a different archive.
        import struct
        original = INPUT['main'].read_bytes()
        with zipfile.ZipFile(io.BytesIO(original)) as z:
            info = z.infolist()[0]
            count = len(z.infolist())
            central = z.start_dir
        edits = [
            ('local CRC', info.header_offset + 14, 'I', info.CRC ^ 1),
            ('local compressed size', info.header_offset + 18, 'I', info.compress_size + 1),
            ('local uncompressed size', info.header_offset + 22, 'I', info.file_size + 1),
            ('local method', info.header_offset + 8, 'H', 0 if info.compress_type else 8),
            ('local descriptor flag', info.header_offset + 6, 'H', info.flag_bits | 8),
            ('EOCD disk', len(original) - 22 + 4, 'H', 1),
            ('EOCD directory disk', len(original) - 22 + 6, 'H', 1),
            ('EOCD disk count', len(original) - 22 + 8, 'H', count - 1),
            ('EOCD total count', len(original) - 22 + 10, 'H', count - 1),
            ('entry disk start', central + 34, 'H', 1),
        ]
        for label, offset, fmt, value in edits:
            with self.subTest(label=label):
                raw = bytearray(original)
                struct.pack_into('<' + fmt, raw, offset, value)
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    self.assertIsNone(z.testzip())
                path = self.write(raw)
                self.out.unlink(missing_ok=True)
                before = state(path.parent)
                self.refused(self.call(*self.args(main=path)), 'Заголовки ZIP не согласованы')
                self.assertEqual(state(path.parent), before)

    def test_hidden_bytes(self):
        main = INPUT['main'].read_bytes()
        start = int.from_bytes(main[-6:-2], 'little')
        def shifted(raw, by):       # the directory offset corrected, so zipfile is content
            return raw[:-6] + (int.from_bytes(raw[-6:-2], 'little') + by).to_bytes(4, 'little') + raw[-2:]
        for label, raw in (('before', b'SECRET' + main), ('gap', shifted(main[:start] + b'SECRET' + main[start:], 6)),
                           ('comment', main[:-2] + b'\6\0SECRET')):
            with self.subTest(label):
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    self.assertIsNone(z.testzip())
                self.refused(self.call(*self.args(main=self.write(raw))), 'неучтённые')
        def extra(x):
            x.extra = b'\x99\x99\2\0ab'
            return x
        self.refused(self.call(*self.args(main=self.write(rezip(main, info=extra)))), 'неучтённые')
        # Extra bytes after the end of one compressed stream, both sizes corrected.
        with zipfile.ZipFile(io.BytesIO(main)) as z:
            x = z.infolist()[-1]
        end, size = start, (x.compress_size + 6).to_bytes(4, 'little')
        raw = bytearray(main[:end] + b'SECRET' + main[end:])
        raw[x.header_offset + 18:x.header_offset + 22] = size
        entry = raw.rindex(b'PK\1\2')
        raw[entry + 20:entry + 24] = size
        raw = shifted(bytes(raw), 6)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertIsNone(z.testzip())
        self.refused(self.call(*self.args(main=self.write(raw))), 'неучтённые')

    def test_input_places(self):
        link, folder = self.tmp / 'ссылка.zip', self.tmp / 'папка'
        link.symlink_to(INPUT['main'])
        folder.symlink_to(INPUT['main'].parent)
        number = sha(INPUT['main'].read_bytes())
        for path, reason in ((link, 'не обычный'), (self.tmp, 'не обычный'), (folder / 'main.zip', 'ссылку'), (self.tmp / 'нет.zip', 'недоступен')):
            args = self.args()
            args[1:3] = [str(path), number]
            with self.subTest(path=path):
                self.refused(self.call(*args), reason)

    def test_destination(self):
        profile, unpacked, reader = self.tmp / 'профиль', self.tmp / 'основной', self.tmp / 'чтение'
        for x in ('sessions/a', 'receipts'):
            (profile / x).mkdir(parents=True)
        named = self.tmp / 'Enot-M1-v01'
        named.mkdir()
        for path, name in ((unpacked, 'main'), (reader, OLD)):
            with zipfile.ZipFile(INPUT[name]) as z:
                z.extractall(path)
        old, dangling, through = self.dir / 'старый.zip', self.dir / 'пустая.zip', self.dir / 'папка'
        old.write_bytes(b'OLD')
        dangling.symlink_to(self.tmp / 'цель.zip')
        through.symlink_to(profile)
        left = [old, dangling, through]
        roots = [profile, named, unpacked, reader, INPUT['main'].parent, HERE]
        before = [state(x) for x in roots]
        for out, reason in ((old, 'уже есть'), (dangling, 'уже есть'), (through / 'x.zip', 'ссылку'), (profile / 'x.zip', 'профиля'),
                            (profile / 'sessions/a/x.zip', 'профиля'), (named / 'x.zip', 'профиля'), (unpacked / 'x.zip', 'внутри'),
                            (reader / 'tools/brain02/x.zip', 'внутри'), (HERE / 'x.zip', 'внутри'),
                            (INPUT['main'].parent / 'x.zip', 'отдельно'), (INPUT['main'], 'уже есть'),
                            (self.dir / 'нет/x.zip', 'недоступна'), (self.dir / 'x.html', 'Имя'), (self.dir / 'NUL.zip', 'Имя')):
            with self.subTest(out=out):
                self.refused(self.call(*self.args(out=out)), reason, left=left)
        self.assertEqual((old.read_bytes(), (self.tmp / 'цель.zip').exists()), (b'OLD', False))
        self.assertEqual([state(x) for x in roots], before)

    def test_changed_program(self):
        for name in ('reader_kit.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py'):
            with self.subTest(name):
                home = Path(tempfile.mkdtemp(dir=self.tmp))
                for x in HERE.iterdir():
                    if x.is_file():
                        shutil.copy(x, home)
                marker = home / 'executed'
                (home / name).write_bytes(f'open({str(marker)!r}, "w").close()\n'.encode() + (home / name).read_bytes())
                self.refused(self.call(*self.args(), tool=home / TOOL.name), name)
                self.assertFalse(marker.exists())


class Moments(Case):
    def inputs(self):
        made = {x: self.write(INPUT[x].read_bytes()) for x in ('main', OLD, NEW)}
        return made, self.args(main=made['main'], **{'r' + x[:4]: made[x] for x in (OLD, NEW)})

    def test_input_changes_during_the_build(self):
        def spoil(p): p.write_bytes(p.read_bytes() + b' ')
        def back(p):                    # the same bytes again: only the file identity tells
            raw = p.read_bytes()
            p.unlink()
            p.write_bytes(raw)
        for name in ('main', OLD, NEW):
            for change in (spoil, back, Path.unlink):
                with self.subTest(name=name, change=change.__name__):
                    tool, _ = self.quiet()
                    (made, args), prove = self.inputs(), tool.prove
                    tool.prove = lambda *a: (prove(*a), change(made[name]))
                    self.assertEqual(tool.main(args), 2)
                    self.assertEqual([x for x, _ in tool.said], ['stderr'])
                    self.assertEqual(list(self.dir.iterdir()), [])

    def test_input_replaced_during_one_reading(self):
        tool, _ = self.quiet()
        made, args = self.inputs()
        real = os.fstat
        def late(fd):
            seen = real(fd)
            raw = made['main'].read_bytes()
            made['main'].unlink()
            made['main'].write_bytes(raw)
            return seen
        with patch.object(tool.os, 'fstat', late):
            self.assertEqual(tool.main(args), 2)
        self.assertIn('во время чтения', tool.said[0][1])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_destination_becomes_a_profile_or_a_link(self):
        tool, _ = self.quiet()
        prove = tool.prove
        def changed(*a):
            prove(*a)
            for x in ('sessions', 'receipts'):
                (self.dir / x).mkdir()
        tool.prove = changed
        self.assertEqual(tool.main(self.args()), 2)
        self.assertIn('профиля', tool.said[0][1])
        self.assertFalse(self.out.exists())

    def test_damaged_bundle_is_not_published(self):
        cut = lambda pack: lambda files: pack(files)[:-30]
        swap = lambda pack: lambda files: pack(files).replace(b'enot-scout-bundle/', b'enot-scout-bundle?')
        extra = lambda pack: lambda files: pack({**files, 'x.txt': b'x'} if 'BUNDLE.json' in files else files)
        less = lambda pack: lambda files: pack({k: v for k, v in files.items() if k != 'BUNDLE.json'})
        def twice(pack):
            def made(files):
                raw = io.BytesIO(pack(files))
                with zipfile.ZipFile(raw, 'a') as z, warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    z.writestr('BUNDLE.json', files['BUNDLE.json'])
                return raw.getvalue()
            return made
        for damage in (cut, swap, extra, less, twice):
            with self.subTest(damage):
                tool, made = self.quiet()
                pack = made[0].pack
                calls = []
                def late(files):        # readers are compared through the same function; only the bundle is spoiled
                    calls.append(1)
                    return damage(pack)(files) if len(calls) == 3 else pack(files)
                made[0].pack = late
                self.assertEqual(tool.main(self.args()), 2)
                self.assertEqual(len(calls), 3)
                self.assertEqual(list(self.dir.iterdir()), [])

    def test_publication(self):
        for name in ('link', 'fsync'):
            for error in (OSError('disk'), KeyboardInterrupt()):
                with self.subTest(name=name, error=error):
                    tool, _ = self.quiet()
                    with patch.object(os, name, side_effect=error):
                        self.assertEqual(tool.main(self.args()), 3)
                    self.assertEqual(tool.said, [('stderr', f'Набор не записан: {type(error).__name__}')])
                    self.assertEqual(list(self.dir.iterdir()), [])
        real = os.link
        def late(a, b):
            Path(b).write_bytes(b'OTHER')
            real(a, b)
        tool, _ = self.quiet()
        with patch.object(os, 'link', late):
            self.assertEqual(tool.main(self.args()), 3)
        self.assertEqual((self.out.read_bytes(), list(self.dir.iterdir())), (b'OTHER', [self.out]))
        self.out.unlink()
        tool, made = self.quiet()
        publish = made[1].publish
        made[1].publish = lambda target, raw: (publish(target, raw), target.write_bytes(b'OTHER'))
        self.assertEqual(tool.main(self.args()), 3)
        self.assertEqual([x for x, _ in tool.said], ['stderr'])
        self.assertIn('не подтверждён', tool.said[0][1])


class Used(Case):
    """Follow the guide: unpack the bundle, unpack every inner ZIP, run the packaged report on a mixed profile."""
    def test_report(self):
        for twin in (NEW, SAME):
            out = self.dir / f'{twin[:4]}.zip'
            self.assertEqual(self.call(*self.args((OLD, twin), out=out)).returncode, 0)
            root = self.tmp / f'распаковано {twin[:4]}'
            with zipfile.ZipFile(out) as z:
                z.extractall(root / 'набор')
            info = json.loads((root / 'набор/BUNDLE.json').read_text(encoding='utf-8'))
            place = {}
            for row in (info['main'], *info['readers']):
                raw = (root / 'набор' / row['file']).read_bytes()
                self.assertEqual(sha(raw), row['sha256'])
                place[row.get('reader', 'main')] = root / Path(row['file']).stem
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    z.extractall(root / Path(row['file']).stem)
            home = root / 'учебный профиль'
            ids = [d.t.make(x, root / x, 'normal/demo') for x in (OLD, NEW)]
            for x in (OLD, NEW):
                shutil.copytree(root / x, home, dirs_exist_ok=True)
            roots = [home, *place.values()]
            before = [state(x) for x in roots]
            choices = [((OLD, twin), [0, 2, 0, 0, 0], set(ids))]
            if twin == NEW:     # one folder under both equal SHA: honest ambiguity, no money
                place[SAME] = place[NEW]
                choices.append(((OLD, NEW, SAME), [0, 1, 0, 1, 0], {ids[0]}))
            for builds, counts, known in choices:
                with self.subTest(twin=twin[:4], builds=len(builds)):
                    report = self.dir / 'расходы.html'
                    run = subprocess.run([*ISOLATED, str(place['main'] / 'history_cost_report.py'), '--out', str(report),
                                          '--closed', str(home), *(f'{x}={place[x]}' for x in builds)], capture_output=True)
                    self.assertEqual(run.returncode, 0, run.stderr.decode())
                    page = d.k.Page(report.read_text(encoding='utf-8'))
                    self.assertEqual((page.counts, set(page.rows)), (counts, set(ids)))
                    for name, (kind, cells, _) in page.rows.items():
                        if name in known:       # 68 - 60 = 8, fees 1 + 1 = 2, net 6
                            self.assertEqual((kind, cells[1][2:]), ('result', ['60', '68', '8', '1', '1', '2', '6']))
                        else:
                            self.assertEqual((kind, cells), ('ambiguous', None))
                    report.unlink()
            self.assertEqual([state(x) for x in roots], before)


if __name__ == '__main__':
    sys.argv[:] = ARGV[:1] + ARGV[3:]
    unittest.main(verbosity=2)

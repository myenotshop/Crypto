"""Training handoff: the accepted bundle and the synthetic sample in one archive, substitutions, transfer and the operator's path.

python3 -B test_handoff_kit.py OLD_KIT NEW_KIT [unittest names]
BUNDLE=bundle.zip takes a bundle of version 2 already accepted; without it an equivalent one is built from this folder.
Disposable folders, synthetic data, no network. The window itself is not covered here.
"""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ARGV = sys.argv[:]
import test_sample_kit as st            # takes the two kit paths out of argv
import handoff_kit as h

OLD, NEW, KIT, MONEY, IDLE, table, snapshot = st.OLD, st.NEW, st.KIT, st.MONEY, st.IDLE, st.table, st.snapshot
HERE = Path(h.__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
HISTORY, COUNTER = 'Учебная история', 'Контрпример'


def call(*args, tool=HERE / h.OWN, flags=('-I', '-B'), **env):
    r = subprocess.run([sys.executable, *flags, str(tool), *map(str, args)], capture_output=True, text=True, env={**os.environ, **env})
    return r.returncode, r.stdout, r.stderr


def must(*args, tool):
    code, out, err = call(*args, tool=tool)
    if code:
        raise RuntimeError(err)
    return out


def setUpModule():
    global TMP, ROOT, BUNDLE, SAMPLE, SEAL, OUT, RAW, FILES, T, IDS, LAST
    TMP = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(TMP.cleanup)
    ROOT = Path(TMP.name).resolve()
    a, b, c = (ROOT / x for x in ('входы', 'набор', 'образцы'))
    for x in (a, b, c):
        x.mkdir()
    BUNDLE, SAMPLE = b / 'набор.zip', c / 'образец'
    if os.environ.get('BUNDLE'):
        shutil.copyfile(os.environ['BUNDLE'], BUNDLE)
    else:
        for x in (('build.py', a / 'a.html'), ('package.py', a / 'main.zip', a / 'a.html', h.Kit().selector.BASE)):
            subprocess.run([sys.executable, '-B', str(HERE / x[0]), *map(str, x[1:])], check=True, capture_output=True)
        row = ['--main', a / 'main.zip', sha((a / 'main.zip').read_bytes())]
        for x in (OLD, NEW):
            must('--sha', x, '--source', KIT[x], '--out', a / f'{x}.zip', tool=HERE / 'reader_kit.py')
            row += ['--reader', x, a / f'{x}.zip', sha((a / f'{x}.zip').read_bytes())]
        must(*row, '--out', BUNDLE, tool=HERE / 'selector_bundle.py')
    must('--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', SAMPLE, tool=HERE / 'sample_kit.py')
    SEAL = sha((SAMPLE / 'SAMPLE.json').read_bytes())
    OUT = ROOT / 'комплект.zip'
    must(*given(), '--out', OUT, tool=HERE / h.OWN)
    RAW, T, FILES = OUT.read_bytes(), h.Kit(), read(SAMPLE)
    IDS, LAST = h.names(T, FILES)


def given(bundle=None, sample=None):
    bundle, sample = bundle or BUNDLE, sample or SAMPLE
    return ['--bundle', bundle, sha(bundle.read_bytes()), '--sample', sample, sha((sample / 'SAMPLE.json').read_bytes())]


def read(folder):
    return {p.relative_to(folder).as_posix(): None if p.is_dir() else p.read_bytes() for p in folder.rglob('*')}


def recount(files):
    """An honest SAMPLE.json over whatever the files now are."""
    info = json.loads(files['SAMPLE.json'])
    info['files'] = {k: None if v is None else sha(v) for k, v in sorted(files.items()) if k != 'SAMPLE.json'}
    return {**files, 'SAMPLE.json': (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()}


def forged(files, bundle=None):
    """A handoff with every inner number right, written without the checks."""
    return T.kit.pack(h.contents(T, bundle or BUNDLE.read_bytes(), files, IDS))


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=ROOT))

    def refused(self, answer, reason, start='Комплект не принят.'):
        code, out, err = answer
        self.assertEqual((code, out), (2, ''), err)
        self.assertTrue(err.startswith(start), err)
        self.assertIn(reason, err)

    def check(self, raw, number=None):
        path = Path(tempfile.mkdtemp(dir=self.dir)) / 'k.zip'
        path.write_bytes(raw)
        return call('--check', path, number or sha(raw))


class Build(Case):
    def test_same_inputs_same_bytes_and_nothing_replaced(self):
        was = snapshot(SAMPLE), snapshot(BUNDLE.parent), [snapshot(Path(KIT[x])) for x in (OLD, NEW)]
        out = self.dir / 'другое имя.zip'
        code, said, err = call(*given(), '--out', out)
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out.read_bytes(), RAW)
        self.assertIn(sha(RAW), said)
        self.assertEqual([x.name for x in self.dir.iterdir()], [out.name])
        self.refused(call(*given(), '--out', out), 'уже есть', 'Комплект не создан.')
        self.assertEqual(out.read_bytes(), RAW)
        self.assertEqual((snapshot(SAMPLE), snapshot(BUNDLE.parent), [snapshot(Path(KIT[x])) for x in (OLD, NEW)]), was)

    def test_contents(self):
        with zipfile.ZipFile(io.BytesIO(RAW)) as z:
            outer = {x: z.read(x) for x in z.namelist()}
        self.assertEqual(outer[h.BUNDLE], BUNDLE.read_bytes())          # the accepted bundle, byte for byte
        self.assertEqual(h.unpack(outer[h.SAMPLE], h.pack_sample, ''), FILES)
        empty = f'{COUNTER}/disclosures/{LAST}'
        self.assertIsNone(FILES[empty])
        with zipfile.ZipFile(io.BytesIO(outer[h.SAMPLE])) as z:
            self.assertIn(empty + '/', z.namelist())                    # would be lost by packing files only
        info = json.loads(outer[h.MANIFEST])
        self.assertEqual(info['files'], {k: sha(v) for k, v in outer.items() if k != h.MANIFEST})
        self.assertEqual({k.split('/')[1]: v for k, v in outer.items() if '/' in k}, {k: (HERE / k).read_bytes() for k in (h.OWN, *h.TOOLS)})
        self.assertEqual((info['synthetic'], info['market_data'], info['sample']['manifest_sha256']), (True, False, SEAL))
        guide = outer[h.GUIDE].decode('utf-8-sig')
        self.assertNotRegex(guide, r'(?<!\r)\n|[{}]')
        for part in (*IDS, OLD, NEW, 'Enot-M1-v01', 'а не проверка умения', 'Это не рынок', '--check-unpacked'):
            self.assertIn(part, guide)
        self.assertNotRegex(guide, r'(?<!\S)(?<!py )[+-]\d+(?!\S)|QuoteMismatch|чистыми|' + LAST)     # the guide does not tell the outcome

    def test_another_honest_sample(self):
        """The scenario is the same, the instance is not: only the SHA-256 given separately tells them apart."""
        other = self.dir / 'второй'
        must('--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', other, tool=HERE / 'sample_kit.py')
        out = self.dir / 'x' / 'k.zip'
        out.parent.mkdir()
        self.assertEqual(call(*given(sample=other), '--out', out)[0], 0)
        self.assertNotEqual(out.read_bytes(), RAW)
        self.refused(call('--check', out, sha(RAW)), 'Заявленный SHA-256')
        args = given(sample=other)
        args[-1] = SEAL
        self.refused(call(*args, '--out', self.dir / 'y.zip'), 'SAMPLE.json', 'Комплект не создан.')

    def test_destinations_and_arguments(self):
        root = self.dir
        for name in ('чужой/sessions', 'чужой/receipts', 'Enot-M1-v01', 'сэмпл/x', 'обычная'):
            (root / name).mkdir(parents=True)
        (root / 'сэмпл/SAMPLE.json').write_text('{}')
        (root / 'обычная/файл.zip').write_text('моё')
        (root / 'ссылка').symlink_to(root / 'обычная')
        was, no = snapshot(root), 'Комплект не создан.'
        for name, reason in {'чужой/k.zip': 'профиля', 'Enot-M1-v01/k.zip': 'профиля', 'сэмпл/x/k.zip': 'образца', 'обычная/файл.zip': 'уже есть',
                             'ссылка/k.zip': 'через ссылку', 'обычная/k.txt': '.zip', 'нет/k.zip': 'недоступна'}.items():
            with self.subTest(name):
                self.refused(call(*given(), '--out', root / name), reason, no)
        self.refused(call(*given(), '--out', BUNDLE.parent / 'k.zip'), 'отдельно от исходных', no)
        self.refused(call(*given(), '--out', SAMPLE / 'k.zip'), 'образца', no)
        self.refused(call(*given(), '--out', HERE / 'k.zip'), 'рабочей базы', no)
        for args in ((), ('--check',), ('--check', OUT), ('--check', OUT, sha(RAW), 'x'), ('--check-unpacked', OUT, sha(RAW)), ('--build',),
                     given(), (*given(), '--out', ' '), (*given(), '--out', '--force')):
            self.assertIn('Формат команды', call(*args)[2])
        self.assertIn('64 знака', call('--check', OUT, sha(RAW)[:12])[2])
        self.assertEqual(call('--check', OUT, sha(RAW), flags=('-B',))[0], 2)
        self.assertEqual(snapshot(root), was)

    def test_name_taken_at_the_last_moment(self):
        for step in ('place', 'link'):
            with self.subTest(step):
                target = Path(tempfile.mkdtemp(dir=self.dir)) / 'k.zip'
                if step == 'place':
                    real = h.accept
                    change = patch.object(h, 'accept', lambda *a: (real(*a), target.write_text('чужое')))
                else:
                    real_link = os.link
                    change = patch.object(os, 'link', lambda a, b: (target.write_text('чужое'), real_link(a, b)))
                with change, open(os.devnull, 'w') as null, patch.object(sys, 'stdout', null), patch.object(sys, 'stderr', null):
                    self.assertEqual(h.main([str(x) for x in (*given(), '--out', target)]), 2 if step == 'place' else 3)
                self.assertEqual(([x.name for x in target.parent.iterdir()], target.read_text()), (['k.zip'], 'чужое'))


class Substituted(Case):
    """Every number inside is recounted honestly and the outer SHA-256 is the real one of the forged archive."""
    def both(self, files, reason, seal=True):
        files = recount(files) if seal else files
        self.refused(self.check(forged(files)), reason)
        folder = Path(tempfile.mkdtemp(dir=self.dir)) / 'образец'
        h.write(folder, files)
        self.refused(call(*given(sample=folder), '--out', self.dir / 'x.zip'), reason, 'Комплект не создан.')
        self.assertFalse((self.dir / 'x.zip').exists())

    def test_control(self):
        self.assertEqual(recount(FILES), FILES)
        self.assertEqual(forged(FILES), RAW)
        self.assertEqual(self.check(RAW)[0], 0)

    def test_attempt_made_by_the_real_program(self):
        """Attempt 3 is a genuine record with genuine receipts, only of another world. Its reader accepts it."""
        s, temp = h.Kit().samples, self.dir / 't'
        temp.mkdir()
        s.Refused = h.Refused
        s.ATTEMPTS = (*s.ATTEMPTS[:2], ('new', 'demo', 'result', s.ATTEMPTS[1][3]), *s.ATTEMPTS[3:])
        data = {role: T.catalog.load_kit(f'{x}={KIT[x]}')[1] for role, x in h.READERS.items()}
        made, info = s.assemble((T.bundle, T.kit, T.page, T.catalog, T.checker), T.money, data, h.READERS, temp)
        files = read(made)
        self.assertEqual(recount(files), files)
        self.assertNotEqual(info['scenario'], h.SCENARIO)
        with patch.object(sys.modules[__name__], 'IDS', h.names(T, files)[0]):
            self.both(files, 'не соответствуют принятому образцу')
            told = json.loads(files['SAMPLE.json'])                     # and with the accepted fingerprint written in
            told['scenario'] = h.SCENARIO
            self.both({**files, 'SAMPLE.json': (json.dumps(told, ensure_ascii=False, indent=1) + '\n').encode()}, 'не соответствуют', False)

    def test_changed_files(self):
        one = lambda n, end: next(k for k in sorted(FILES) if f'sessions/{[*IDS, LAST][n - 1]}/' in k and k.endswith(end))
        price, page, wrong = one(3, 'outcome.json'), one(1, 'before.html'), 'не соответствуют принятому'
        empty = f'{COUNTER}/disclosures/{LAST}'
        swap = {IDS[1]: IDS[2], IDS[2]: IDS[1]}
        def swapped(k):
            for x in swap:
                if x in k:
                    return k.replace(x, swap[x])
            return k
        for label, files, reason in (
                ('price', {**FILES, price: FILES[price].replace(b'"price":53', b'"price":54')}, wrong),
                ('page', {**FILES, page: FILES[page] + b' '}, wrong),
                ('lost empty folder', {k: v for k, v in FILES.items() if k != empty}, wrong),
                ('file in the empty folder', {**FILES, empty + '/complete': b'x'}, wrong),
                ('lost receipt', {k: v for k, v in FILES.items() if k != f'{HISTORY}/receipts/{IDS[2]}/started'}, wrong),
                ('extra file', {**FILES, 'ещё.txt': b'x'}, wrong), ('extra folder', {**FILES, 'ещё': None}, wrong),
                ('two attempts exchanged', {swapped(k): v for k, v in FILES.items()}, wrong),
                ('lost attempt', {k: v for k, v in FILES.items() if IDS[4] not in k}, 'пять попыток'),
                ('answers', {**FILES, 'Ответы.txt': FILES['Ответы.txt'].replace(b'-9', b'+9')}, 'Задание или ответы'),
                ('task', {**FILES, 'Задание.txt': FILES['Задание.txt'].replace(IDS[1].encode(), IDS[2].encode())}, 'Задание или ответы')):
            with self.subTest(label):
                self.assertNotEqual(files, FILES)
                self.both(files, reason)
        for label, change in (('market', lambda x: x.update(market_data=True)), ('kit', lambda x: x['attempts'][0].update(kit=NEW)),
                              ('scenario', lambda x: x.update(scenario='0' * 64)), ('file', lambda x: x['files'].update({price: '0' * 64}))):
            with self.subTest(label):
                info = json.loads(FILES['SAMPLE.json'])
                change(info)
                self.both({**FILES, 'SAMPLE.json': (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()}, 'SAMPLE.json', False)

    def test_sample_manifest_is_canonical(self):
        for label, change in (
                ('note', lambda x: x.update(note='Рыночные сделки')),
                ('twin', lambda x: x.update(same_bytes=['0' * 40])),
                ('extra', lambda x: x.update(claim='Рынок принят')),
                ('missing', lambda x: x.pop('note'))):
            with self.subTest(label):
                info = json.loads(FILES['SAMPLE.json'])
                change(info)
                self.both({**FILES, 'SAMPLE.json': (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()},
                          'SAMPLE.json', False)
        raw = FILES['SAMPLE.json'].replace(b'"synthetic": true', b'"synthetic": false, "synthetic": true')
        self.both({**FILES, 'SAMPLE.json': raw}, 'SAMPLE.json', False)

    def test_links_of_the_chain(self):
        """What the fingerprint must leave out, one digit each: only the reader or the counterexample rules see it."""
        def digit(raw):
            at = next(i for i in range(len(raw)) if h.re.match(rb'\b[0-9a-f]{64}\b', raw[i:i + 65]))
            return raw[:at] + (b'0' if raw[at:at + 1] != b'0' else b'1') + raw[at + 1:]
        for name in (f'{HISTORY}/receipts/{IDS[1]}/outcome', f'{HISTORY}/sessions/{IDS[4]}/plan/screen/receipts.json',
                     f'{HISTORY}/receipts/{IDS[3]}/quote-refused', f'{HISTORY}/disclosures/{IDS[2]}/complete',
                     f'{COUNTER}/receipts/{LAST}/plan', f'{COUNTER}/receipts/{LAST}/started',
                     f'{COUNTER}/sessions/{LAST}/outcome/journal/frozen', f'{COUNTER}/sessions/{LAST}/plan/screen/receipts.json'):
            with self.subTest(name):
                files = recount({**FILES, name: digit(FILES[name])})
                h.check_sample(T, files)                                # nothing static notices it
                self.refused(self.check(forged(files)), 'разошёлся' if HISTORY in name or name.endswith('receipts.json') else 'расходится')

    def test_bundle(self):
        b, raw = T.bundle, BUNDLE.read_bytes()
        inner = b.entries(raw)
        main = b.entries(inner[b.MAIN_NAME])
        main['episode_view.py'] += b'\n'
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for k, v in main.items():
                z.writestr(k, v)
        bad = T.kit.pack({**inner, b.MAIN_NAME: out.getvalue()})
        self.refused(self.check(forged(FILES, bad)), 'не из принятой базы')
        path = self.dir / 'b' / 'bad.zip'
        path.parent.mkdir()
        path.write_bytes(bad)
        self.refused(call(*given(bundle=path), '--out', self.dir / 'x.zip'), 'не из принятой базы', 'Комплект не создан.')

    def test_archive(self):
        outer = h.unpack(RAW, T.kit.pack, '')
        pack, tool = T.kit.pack, f'{h.CHECKS}/{h.OWN}'
        with self.assertWarns(UserWarning):
            twice = io.BytesIO(RAW)
            with zipfile.ZipFile(twice, 'a') as z:
                z.writestr(h.MANIFEST, outer[h.MANIFEST])
        def sample(change):
            raw = change(outer[h.SAMPLE])
            info = json.loads(outer[h.MANIFEST])
            info['files'][h.SAMPLE] = sha(raw)
            return pack({**outer, h.SAMPLE: raw, h.MANIFEST: (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()})
        for label, raw, reason in (
                ('added', pack({**outer, 'ещё.txt': b'x'}), 'Состав'), ('lost', pack({k: v for k, v in outer.items() if k != h.GUIDE}), 'Состав'),
                ('repeated', twice.getvalue(), 'повреждён'), ('hidden', b'SECRET' + RAW, 'повреждён'), ('cut', RAW[:-30], 'повреждён'),
                ('checker', pack({**outer, tool: outer[tool] + b'\n'}), 'Программы проверки'),
                ('order', pack(dict(reversed(outer.items()))), 'отличается'),
                ('guide', pack({**outer, h.GUIDE: outer[h.GUIDE].replace(b'10', b'11')}), 'отличается'),
                ('manifest', pack({**outer, h.MANIFEST: outer[h.MANIFEST] + b' '}), 'отличается'),
                ('hidden in the sample', sample(lambda x: b'SECRET' + x), 'Архив образца'),
                ('folder with bytes', sample(lambda x: x.replace(b'"synthetic": true', b'"synthetic": TRUE')), 'Архив образца')):
            with self.subTest(label):
                self.refused(self.check(raw), reason)
        self.refused(self.check(RAW, sha(b'')), 'Заявленный SHA-256')

    def test_changed_neighbour_is_not_run(self):
        for name in h.TOOLS:
            home = Path(tempfile.mkdtemp(dir=self.dir))
            for x in (h.OWN, *h.TOOLS):
                shutil.copy(HERE / x, home)
            (home / name).write_bytes(b'open("executed", "w")\n' + (home / name).read_bytes())
            self.refused(subprocess_in(home, '--check', OUT, sha(RAW)), name)
            self.assertFalse((home / 'executed').exists())


def subprocess_in(home, *args):
    r = subprocess.run([sys.executable, '-I', '-B', str(home / h.OWN), *map(str, args)], capture_output=True, text=True, cwd=home)
    return r.returncode, r.stdout, r.stderr


class Operator(Case):
    """From the one archive in a new folder with spaces, by the guide, with the checker that travelled inside."""
    def setUp(self):
        super().setUp()
        self.home = self.dir / 'Новая папка Енот'
        self.home.mkdir()
        self.zip = self.home / 'мой комплект.zip'
        self.zip.write_bytes(RAW)
        def out(archive, name):
            with zipfile.ZipFile(archive) as z:
                z.extractall(self.home / name)
            return self.home / name
        k = out(self.zip, 'комплект')
        b = out(k / h.BUNDLE, 'набор 2')
        self.main = out(b / T.bundle.MAIN_NAME, 'раз ведчик')
        self.kits = {OLD: out(b / '2 Чтение 1c77623a.zip', 'чтение старое'), NEW: out(b / '3 Чтение 8e65772b.zip', 'чтение новое')}
        self.sample = out(k / h.SAMPLE, 'об разец')
        self.tool = k / h.CHECKS / h.OWN
        self.pages, self.temp = self.home / 'мои файлы', self.home / 'temp'
        self.pages.mkdir(), self.temp.mkdir()

    def verify(self, sample=None, **env):
        return call('--check-unpacked', self.zip, sha(RAW), self.main, *(f'{x}={self.kits[x]}' for x in (OLD, NEW)), sample or self.sample, tool=self.tool, **env)

    def test_path(self):
        self.assertEqual(call('--check', self.zip, sha(RAW), tool=self.tool)[0], 0)
        self.assertEqual(self.verify(TMPDIR=str(self.temp))[0], 0)
        self.assertEqual(list(self.temp.iterdir()), [])
        was = snapshot(self.home)
        specs = [f'{x}={self.kits[x]}' for x in (OLD, NEW)]
        run = lambda name, *a, tool: call('--out', self.pages / name, *a, *specs, tool=self.main / tool, TMPDIR=str(self.temp))
        report = lambda name, home: run(name, '--closed', home, tool='history_cost_report.py')
        view = lambda name, n, phase: run(name, '--id', IDS[n - 1], '--phase', phase, '--closed', self.sample / HISTORY, tool='episode_view.py')
        code, said, err = view('план 3.html', 3, 'plan')
        self.assertEqual(code, 0, err)
        page = (self.pages / 'план 3.html').read_text('utf-8')
        self.assertIn('в этот файл не входит', page)
        saved = (self.sample / HISTORY / 'sessions' / IDS[2] / 'plan/screen/before.html').read_text('utf-8')
        self.assertEqual(h.re.sub(r'<!--enot-view-->.*?<!--/enot-view-->\n', '', page, flags=h.re.S), saved)
        self.assertNotRegex(saved + said, r'чистыми|Итог неизвестен|\b(?:53|82)\b')     # the two exit prices of attempt 3
        self.assertEqual([x.name for x in self.pages.iterdir()], ['план 3.html'])       # the plan brings nothing else with it
        self.assertEqual(view('исход 3.html', 3, 'outcome')[0], 0)
        self.assertIn('-9 чистыми', (self.pages / 'исход 3.html').read_text('utf-8'))
        self.assertEqual(view('план 1.html', 1, 'plan')[0], 0)
        for args, reason in ((('x.html', 1, 'outcome'), 'исход ещё не раскрыт'), (('x.html', 4, 'plan'), 'отказ'), (('план 1.html', 1, 'plan'), 'уже есть')):
            code, said, err = view(*args)
            self.assertEqual((code, said), (2, ''))
            self.assertIn(reason, err)
        self.assertEqual(report('все.html', self.sample / HISTORY)[0], 0)
        rows, counts = table((self.pages / 'все.html').read_text('utf-8'))
        self.assertEqual((list(rows), counts), (IDS, [1, 3, 1, 0, 0]))
        for n, name in enumerate(IDS, 1):
            self.assertEqual(rows[name][1], [*MONEY[n], IDLE] if n in MONEY else None)
        self.assertEqual(report('контрпример.html', self.sample / COUNTER)[0], 0)
        self.assertEqual(table((self.pages / 'контрпример.html').read_text('utf-8')), ({LAST: ('Неизвестно', None)}, [0, 0, 0, 0, 1]))
        shutil.rmtree(self.pages)
        self.pages.mkdir()
        self.assertEqual({k: v for k, v in snapshot(self.home).items() if k not in ('.', 'мои файлы', 'temp')},
                         {k: v for k, v in was.items() if k not in ('.', 'мои файлы', 'temp')})
        self.assertEqual(self.verify()[0], 0)                           # still exactly what was delivered

    def test_check_never_uses_verifier_as_temp_workspace(self):
        stamp = snapshot(self.tool.parent)
        self.refused(call('--check', self.zip, sha(RAW), tool=self.tool, TMPDIR=str(self.tool.parent)), 'временных')
        self.refused(self.verify(TMPDIR=str(self.tool.parent)), 'временных')
        self.assertEqual(snapshot(self.tool.parent), stamp)

    def test_long_check_detects_change_after_inner_selector(self):
        view = self.main / 'episode_view.py'
        raw = view.read_bytes()
        args = ['--check-unpacked', str(self.zip), sha(RAW), str(self.main),
                *(f'{x}={self.kits[x]}' for x in (OLD, NEW)), str(self.sample)]
        # h.Kit() in the local test uses the same source bytes as the packed verifier.
        real = h.read_sample
        for revert in (False, True):
            with self.subTest(revert):
                def change(*a):
                    real(*a)
                    view.write_bytes(raw + b'\n')
                    if revert:
                        view.write_bytes(raw)
                try:
                    with patch.object(h, 'read_sample', change), tempfile.TemporaryFile(mode='w+', encoding='utf-8') as out, \
                         tempfile.TemporaryFile(mode='w+', encoding='utf-8') as err, patch.object(sys, 'stdout', out), patch.object(sys, 'stderr', err):
                        self.assertEqual(h.main(args), 2)
                        out.seek(0)
                        err.seek(0)
                        self.assertIn('изменился во время общей проверки', err.read())
                        self.assertEqual(out.read(), '')
                finally:
                    view.write_bytes(raw)
        self.assertEqual(self.verify()[0], 0)

    def test_unpacked_changes(self):
        page = self.sample / HISTORY / 'sessions' / IDS[0] / 'plan/screen/before.html'
        empty = self.sample / COUNTER / 'disclosures' / LAST
        view, extra, reader = self.main / 'episode_view.py', self.sample / 'ещё.txt', self.kits[NEW] / 'READER-KIT.json'
        raw = {x: x.read_bytes() for x in (page, view, reader)}
        put = lambda x: (lambda: x.write_bytes(raw[x]))
        away = self.home / 'away'
        def link():
            page.rename(away)
            page.symlink_to(away)
        def unlink():
            page.unlink()
            away.rename(page)
        for label, change, back, reason in (
                ('sample page', lambda: page.write_bytes(raw[page] + b' '), put(page), 'образец изменён'),
                ('viewer', lambda: view.write_bytes(raw[view] + b'\n'), put(view), 'episode_view.py'),
                ('reader', lambda: reader.write_bytes(raw[reader] + b'\n'), put(reader), 'READER-KIT.json'),
                ('lost empty folder', empty.rmdir, empty.mkdir, 'отсутствует'),
                ('extra', lambda: extra.write_text('x'), extra.unlink, 'Лишний'),
                ('symlink', link, unlink, 'ссылку'), ('hard link', lambda: os.link(page, away), away.unlink, 'ссылку')):
            with self.subTest(label):
                change()
                self.refused(self.verify(), reason)
                back()
        self.assertEqual(self.verify()[0], 0)
        self.refused(self.verify(self.sample / HISTORY), 'образце')
        self.refused(self.verify(self.main), 'отдельно')
        self.refused(self.verify(TMPDIR=str(self.sample)), 'временных')
        self.refused(self.verify(self.home / 'нет'), 'недоступна')


if __name__ == '__main__':
    sys.argv[:] = ARGV[:1] + ARGV[3:]
    unittest.main(verbosity=2)

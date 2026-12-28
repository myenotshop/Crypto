"""Synthetic training sample. Disposable folders, no network.

python3 -B test_sample_kit.py OLD_KIT NEW_KIT [unittest names]
MAIN_ZIP=main.zip adds the walk through the real unpacked programs.
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest, zipfile
from hashlib import sha256
from html import unescape
from pathlib import Path
from unittest.mock import patch
import sample_kit as s

OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
SAME = '4aee75359d90ca00f182d3037f091897ee05bd15'
KIT = {OLD: str(Path(sys.argv[1]).resolve()), NEW: str(Path(sys.argv[2]).resolve())}
KIT[SAME] = KIT[NEW]
del sys.argv[1:3]
TOOL = Path(s.__file__).resolve()
UNKNOWN = ['неизвестно'] * 7
# Typed here from the price lists: entry, exit, before fees, fee in, fee out, fees, after fees.
MONEY = {2: (['60', '68', '8', '1', '1', '2', '6'], ['70', '65', '-5', '1', '1', '2', '-7']),
         3: (['60', '53', '-7', '1', '1', '2', '-9'], ['70', '82', '12', '1', '1', '2', '10']),
         5: (UNKNOWN, ['70', '65', '-5', '1', '1', '2', '-7'])}
IDLE = ['не было', 'не было', '0', '0', '0', '0', '0']


def snapshot(root):
    """Bytes, mode and mtime of everything, the root included."""
    out = {}
    for p in (root, *sorted(root.rglob('*'))):
        st = p.lstat()
        out[str(p.relative_to(root))] = (st.st_mode, st.st_mtime_ns, p.read_bytes() if p.is_file() else None)
    return out


def tool(*args, script=TOOL, flags=('-I', '-B'), **env):
    r = subprocess.run([sys.executable, *flags, str(script), *map(str, args)], capture_output=True, text=True,
                       env={**os.environ, **env})
    return r.returncode, r.stdout, r.stderr


def make(out, new=NEW, **env):
    return tool('--kit', OLD, KIT[OLD], '--kit', new, KIT[new], '--out', out, **env)


def table(page):
    """{id: (status, columns of money or None)} and the five counters, from the page itself."""
    rows = {}
    for body in re.findall(r'<tr class="\w+">(.*?)(?=<tr class="|</main>)', page, re.S):
        name = re.search(r'<code>(\d{8}-\d{6}-[0-9a-f]{10})</code>', body)[1]
        status = re.search(r'<td><b>(.*?)</b>', body)[1]
        cells = re.findall(r'<tr><th scope="row">[^<]*</th>((?:<td>.*?</td>){3})</tr>', body, re.S)
        cells = [[unescape(re.sub('<[^>]+>', '', x)) for x in re.findall('<td>(.*?)</td>', c, re.S)] for c in cells]
        rows[name] = status, [list(x) for x in zip(*cells[1:])] or None
    return rows, [int(x) for x in re.findall(r'<dd>(\d+)</dd>', page)]


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()

    def fresh(self):
        return Path(tempfile.mkdtemp(dir=self.root))


class Sample(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kits = {k: snapshot(Path(KIT[k])) for k in (OLD, NEW)}
        cls.out = cls.root / 'Учебный образец'
        cls.done = make(cls.out)
        cls.info = json.loads((cls.out / 'SAMPLE.json').read_text('utf-8'))
        cls.ids = [x['id'] for x in cls.info['attempts']]
        cls.home = cls.out / 'Учебная история'

    def test_made_once_and_sources_untouched(self):
        self.assertEqual((self.done[0], self.done[2]), (0, ''))
        self.assertIn(sha256((self.out / 'SAMPLE.json').read_bytes()).hexdigest(), self.done[1])
        self.assertEqual([p.name for p in self.root.iterdir()], [self.out.name])     # no temporary leftovers
        self.assertEqual({k: snapshot(Path(KIT[k])) for k in self.kits}, self.kits)
        was = snapshot(self.out)
        code, out, err = make(self.out)
        self.assertEqual((code, out), (2, ''))
        self.assertIn('уже что-то есть', err)
        self.assertEqual(snapshot(self.out), was)

    def test_manifest_covers_everything(self):
        found = {p.relative_to(self.out).as_posix(): None if p.is_dir() else sha256(p.read_bytes()).hexdigest()
                 for p in self.out.rglob('*') if p.name != 'SAMPLE.json'}
        self.assertEqual(self.info['files'], found)
        self.assertEqual((self.info['synthetic'], self.info['market_data']), (True, False))
        self.assertEqual([x['kit'] for x in self.info['attempts']], [OLD, OLD, NEW, NEW, NEW])
        self.assertEqual(self.info['same_bytes'], [SAME])
        self.assertEqual(sorted(self.ids), self.ids)
        for part in ('sessions', 'receipts'):
            self.assertEqual(sorted(p.name for p in (self.home / part).iterdir()), self.ids)

    def test_second_run_same_scenario_other_instance(self):
        out = self.fresh() / 'второй'
        self.assertEqual(make(out)[0], 0)
        other = json.loads((out / 'SAMPLE.json').read_text('utf-8'))
        for key in ('scenario', 'counter_scenario', 'kits'):
            self.assertEqual(other[key], self.info[key])
        self.assertNotEqual(other['files'], self.info['files'])
        self.assertFalse({x['id'] for x in other['attempts']} & set(self.ids))
        # The fingerprint is not blind: one changed price in one episode moves it.
        home, names = out / 'Учебная история', [x['id'] for x in other['attempts']]
        self.assertEqual(s.scenario(home, names), other['scenario'])
        tape = home / 'sessions' / names[2] / 'outcome/journal/trial/outcome.json'
        raw = tape.read_bytes()
        self.assertIn(b'"price":53', raw)
        tape.write_bytes(raw.replace(b'"price":53', b'"price":54'))
        self.assertNotEqual(s.scenario(home, names), other['scenario'])

    def test_plan_was_saved_without_outcome(self):
        plan = self.home / 'sessions' / self.ids[0]
        self.assertEqual([p.name for p in plan.iterdir()], ['plan'])
        self.assertFalse((self.home / 'disclosures' / self.ids[0]).exists())
        for n in (2, 3, 5):     # the outcome carries the same plan record, not a rewritten one
            folder = self.home / 'sessions' / self.ids[n - 1]
            self.assertEqual((folder / 'plan/journal/frozen').read_bytes(), (folder / 'outcome/journal/frozen').read_bytes())
            self.assertEqual((folder / 'plan/screen/before.html').read_bytes(), (folder / 'outcome/screen/before.html').read_bytes())

    def test_sheets_against_the_saved_page(self):
        task = (self.out / 'Задание.txt').read_bytes().decode('utf-8-sig')
        answers = (self.out / 'Ответы.txt').read_bytes().decode('utf-8-sig')
        for text in (task, answers):
            self.assertNotRegex(text, r'(?<!\r)\n|[{}]')
            self.assertIn('Все цены придуманы', text.splitlines()[0])
            self.assertNotRegex(text, r'BTC|ETH|USDT|USDC')
        for n, name in enumerate(self.ids, 1):
            self.assertIn(f'№{n}  {name}\r\n', task)
        for sha in (OLD, NEW):
            self.assertIn(sha, task)
        for leak in ('+6', '+10', 'QuoteMismatch', 'отсеян TEST', '230', SAME):
            self.assertNotIn(leak, task)
        place, = re.findall(r'^Учебная история\\.*before\.html(?=\r)', task, re.M)
        page = unescape(re.sub('<[^>]+>', ' ', self.out.joinpath(*place.split('\\')).read_text('utf-8')))
        for fact in ('TEST-A#1 · оборот 230', 'TEST-B#1 · оборот 287', 'TEST-C#1 · оборот 98', 'объём ниже порога',
                     'Оборот от 150', 'старт 101', 'Если купить A, останется 40, на B нужно 71', 'Исход не раскрыт'):
            self.assertIn(fact, page)
        for fact in ('= 230', '= 287', '= 98', 'Порог 150', '900 против 700', '70+1 = 71', SAME):
            self.assertIn(fact, answers)

    @unittest.skipUnless(os.environ.get('MAIN_ZIP'), 'нужен MAIN_ZIP')
    def test_real_package_walk(self):
        """The operator's steps with the unpacked main ZIP and unpacked reader ZIPs."""
        work = self.fresh()
        with zipfile.ZipFile(os.environ['MAIN_ZIP']) as z:
            z.extractall(work / 'программа')
        kits = {}
        for sha in (OLD, NEW, SAME):
            code, _, err = tool('--sha', sha, '--source', KIT[sha], '--out', work / f'{sha[:8]}.zip',
                                script=TOOL.with_name('reader_kit.py'))
            self.assertEqual(code, 0, err)
            with zipfile.ZipFile(work / f'{sha[:8]}.zip') as z:
                z.extractall(work / f'чтение {sha[:8]}')
            kits[sha] = work / f'чтение {sha[:8]}'
        temp, pages = work / 'temp', work / 'отчёты'
        temp.mkdir(), pages.mkdir()
        was = snapshot(self.out), snapshot(work / 'программа'), [snapshot(x) for x in kits.values()]

        def report(home, *shas):
            out = pages / f'{len(list(pages.iterdir()))}.html'
            code, _, err = tool('--out', out, '--closed', home, *(f'{x}={kits[x]}' for x in shas),
                                script=work / 'программа/history_cost_report.py', TMPDIR=str(temp))
            self.assertEqual(code, 0, err)
            return table(out.read_text('utf-8'))

        rows, counts = first = report(self.home, OLD, NEW)
        self.assertEqual((list(rows), counts), (self.ids, [1, 3, 1, 0, 0]))
        self.assertEqual([rows[x][0] for x in self.ids], ['Проверенный план', 'Проверенный результат',
                         'Проверенный результат', 'Проверенный отказ', 'Проверенный результат'])
        for n, name in enumerate(self.ids, 1):
            self.assertEqual(rows[name][1], [*MONEY[n], IDLE] if n in MONEY else None)

        only_new, counts = report(self.home, NEW)
        self.assertEqual(counts, [0, 2, 1, 0, 2])
        self.assertEqual([only_new[x] for x in self.ids[:2]], [('Неизвестно', None)] * 2)
        self.assertEqual([only_new[x] for x in self.ids[2:]], [rows[x] for x in self.ids[2:]])
        self.assertEqual(report(self.home, OLD, NEW), first)            # back to both versions: nothing was lost
        self.assertEqual(report(self.home, OLD, SAME), first)           # the twin alone reads the same

        both, counts = report(self.home, OLD, NEW, SAME)
        self.assertEqual(counts, [1, 1, 0, 3, 0])
        self.assertEqual([both[x] for x in self.ids[2:]], [('Неоднозначно', None)] * 3)
        self.assertEqual([both[x] for x in self.ids[:2]], [rows[x] for x in self.ids[:2]])

        broken, counts = report(self.out / 'Контрпример', OLD, NEW)
        self.assertEqual((broken, counts), ({self.info['counterexample']['id']: ('Неизвестно', None)}, [0, 0, 0, 0, 1]))
        self.assertEqual((snapshot(self.out), snapshot(work / 'программа'), [snapshot(x) for x in kits.values()]), was)
        self.assertEqual(list(temp.iterdir()), [])

    def test_reopen_by_the_saving_build(self):
        """Its own store.read in new processes, twice: same pin, same outcome, no trace in the folder."""
        read = ("import sys, json; sys.path.insert(0, sys.argv[1] + '/tools/enot-eval'); import case_desktop as d; "
                "print(json.dumps(d.Episodes(sys.argv[2]).read(sys.argv[3])[:2]))")
        was = snapshot(self.out)
        for n in (1, 2, 3, 5):
            with self.subTest(n):
                name = self.ids[n - 1]
                ask = [sys.executable, '-I', '-B', '-c', read, KIT[self.info['attempts'][n - 1]['kit']], str(self.home), name]
                one, two = (subprocess.run(ask, capture_output=True, text=True) for _ in range(2))
                self.assertEqual((one.returncode, one.stdout), (0, two.stdout), one.stderr)
                pin, result = json.loads(one.stdout)
                saved = json.loads((self.home / 'receipts' / name / ('plan' if n == 1 else 'outcome')).read_bytes())
                self.assertEqual([pin, result], saved[:2])
        self.assertEqual(snapshot(self.out), was)


class Refusals(Base):
    def refused(self, out, want, **env):
        code, said, err = make(out, **env)
        self.assertEqual((code, said), (2, ''), err)
        self.assertIn(want, err)

    def test_destinations(self):
        root = self.fresh()
        for name in ('kit/tools/enot-eval', 'чужой/sessions', 'чужой/receipts', 'чужой/глубже', 'Enot-M1-v01/x',
                     'enot-m1-V01/x', 'образец/x', 'есть', 'обычная', 'код'):
            (root / name).mkdir(parents=True)
        (root / 'образец/SAMPLE.json').write_text('{}')
        (root / 'файл').write_text('моё')
        (root / 'ссылка').symlink_to(root / 'обычная')
        (root / 'висячая').symlink_to(root / 'нет')
        repo = TOOL.parents[2]
        was, base = snapshot(root), snapshot(repo / 'tools')
        cases = {'есть': 'уже что-то', 'файл': 'уже что-то', 'висячая': 'уже что-то', 'ссылка': 'уже что-то',
                 'ссылка/новая': 'через ссылку', 'нет/новая': 'недоступна', 'kit/новая': 'внутри', 'kit/tools/enot-eval/новая': 'внутри',
                 'чужой/новая': 'профиля', 'чужой/sessions/новая': 'профиля', 'чужой/глубже/новая': 'профиля',
                 'Enot-M1-v01/новая': 'профиля', 'enot-m1-V01/x/новая': 'Enot-M1-v01', 'обычная/ENOT-m1-v01': 'Enot-M1-v01',
                 'образец/x/новая': 'другого образца', 'обычная/CON': 'обычное имя', 'обычная/a.': 'обычное имя',
                 'обычная/a:b': 'обычное имя'}
        for name, want in cases.items():
            with self.subTest(name):
                self.refused(root / name, want)
        self.refused(repo / 'новая', 'рабочей базы')
        self.refused(TOOL.parent / 'новая', 'рабочей базы')
        self.refused(Path(KIT[OLD]) / 'новая', 'внутри')
        self.assertEqual((snapshot(root), snapshot(repo / 'tools')), (was, base))

    def test_arguments_and_kits(self):
        root = self.fresh()
        bad = shutil.copytree(KIT[NEW], root / 'bad')
        path = bad / 'tools/enot-eval/capital.py'
        path.write_bytes(path.read_bytes() + b'\n')
        out, a, b = root / 'x', ('--kit', OLD, KIT[OLD]), ('--kit', NEW, KIT[NEW])
        was = snapshot(root)
        for args, want in (((), 'Формат'), ((*a, *b), 'Формат'), ((*a, '--out', out), 'Формат'), ((*a, *b, '--out', ' '), 'Формат'),
                           ((*a, *b, '--out', out, '--out', out), 'Формат'), ((*a, *a, '--out', out), 'две разные'),
                           ((*b, '--kit', SAME, KIT[SAME], '--out', out), 'две разные'),
                           ((*a, '--kit', 'f' * 40, KIT[NEW], '--out', out), 'Неизвестный SHA'),
                           ((*a, '--kit', NEW[:8], KIT[NEW], '--out', out), 'Неизвестный SHA'),
                           ((*a, '--kit', NEW, KIT[OLD], '--out', out), 'не соответствуют'),
                           ((*a, '--kit', NEW, bad, '--out', out), 'не соответствуют'),
                           ((*a, '--kit', NEW, root / 'none', '--out', out), 'недоступна')):
            with self.subTest(args[-3:]):
                code, said, err = tool(*args)
                self.assertEqual((code, said), (2, ''))
                self.assertIn(want, err)
        self.assertEqual(tool(*a, *b, '--out', out, flags=('-B',))[0], 2)
        self.assertEqual(snapshot(root), was)

    def test_changed_neighbour_is_not_run(self):
        root = self.fresh()
        for name in s.PINNED:
            with self.subTest(name):
                folder = root / name / 'scout-ui'
                shutil.copytree(TOOL.parent, folder, ignore=shutil.ignore_patterns('__pycache__'))
                (folder / name).write_bytes((folder / name).read_bytes() + b'\nraise SystemExit(7)\n')
                code, _, err = tool('--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', root / 'x', script=folder / TOOL.name)
                self.assertEqual((code, (root / 'x').exists()), (2, False))
                self.assertIn(name, err)

    def test_temporary_variables_are_ignored(self):
        root = self.fresh()
        for name in ('p/sessions', 'p/receipts', 'out'):
            (root / name).mkdir(parents=True)
        was = snapshot(root / 'p')
        code, _, err = make(root / 'out/новый', **dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), str(root / 'p')))
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(snapshot(root / 'p'), was)
        self.assertEqual([x.name for x in (root / 'out').iterdir()], ['новый'])


class Publication(Base):
    """main() in this process, with a ready small sample instead of the slow creation."""
    def run_main(self, out, **patches):
        def assemble(tools, money, data, shas, temp):
            sample = temp / 'sample'
            for name in (s.HISTORY, s.COUNTER):
                (sample / name).mkdir(parents=True)
            for name in (s.TASK, s.ANSWERS):
                (sample / name).write_text(name)
            made = dict(files=s.listing(sample), scenario='-', counter_scenario='-', attempts=[], same_bytes=[])
            (sample / s.MANIFEST).write_text(json.dumps(made))
            if 'during' in patches:
                patches['during']()
            return sample, made
        with open(os.devnull, 'w') as null, patch.object(s, 'assemble', assemble), \
                patch.object(s, 'install', patches.get('install', s.install)), \
                patch.object(sys, 'stdout', null), patch.object(sys, 'stderr', null):
            return s.main(['--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', str(out)])

    def test_plain(self):
        root = self.fresh()
        self.assertEqual(self.run_main(root / 'x'), 0)
        self.assertEqual([p.name for p in root.iterdir()], ['x'])

    def test_name_taken_during_the_build(self):
        for kind in ('folder', 'file', 'full'):
            with self.subTest(kind):
                root = self.fresh()
                def during():
                    (root / 'x').write_text('чужое') if kind == 'file' else (root / 'x').mkdir()
                    if kind == 'full':
                        (root / 'x/чужое').write_text('1')
                    self.was = snapshot(root / 'x')
                self.assertEqual(self.run_main(root / 'x', during=during), 2)
                self.assertEqual(snapshot(root / 'x'), self.was)
                self.assertEqual([p.name for p in root.iterdir()], ['x'])

    def test_failure_at_every_move(self):
        real = s.install
        for stop in range(1, 6):
            for error in (OSError, KeyboardInterrupt):
                with self.subTest(stop=stop, error=error.__name__):
                    root, calls = self.fresh(), []
                    def install(a, b, made):
                        calls.append(b)
                        if len(calls) == stop:
                            raise error
                        return real(a, b, made)
                    self.assertEqual(self.run_main(root / 'x', install=install), 3)
                    self.assertEqual(list(root.iterdir()), [])

    def test_foreign_file_survives(self):
        """A stranger's file of the same name is neither replaced by a move nor removed by the rollback."""
        real = s.install
        for error in (None, OSError):
            with self.subTest(error):
                root = self.fresh()
                def install(a, b, made):
                    if Path(b) == root / 'x' / s.TASK:
                        (root / 'x' / s.ANSWERS).write_text('чужое')
                        if error:
                            raise error
                    return real(a, b, made)
                self.assertEqual(self.run_main(root / 'x', install=install), 3)
                self.assertEqual({p.name: p.read_text() for p in (root / 'x').iterdir()}, {s.ANSWERS: 'чужое'})

    def test_competing_name_at_exact_publication(self):
        root = self.fresh()
        real = os.link
        def link(a, b, **kwargs):
            if Path(b) == root / 'x' / s.TASK:
                Path(b).write_text('foreign bytes')
            return real(a, b, **kwargs)
        with patch.object(s.os, 'link', link):
            self.assertEqual(self.run_main(root / 'x'), 3)
        self.assertEqual({p.name: p.read_text() for p in (root / 'x').iterdir()},
                         {s.TASK: 'foreign bytes'})

    def test_competing_directory_at_exact_publication(self):
        root = self.fresh()
        real = Path.mkdir
        def mkdir(path, *args, **kwargs):
            if path == root / 'x' / s.HISTORY:
                real(path)
            return real(path, *args, **kwargs)
        with patch.object(Path, 'mkdir', mkdir):
            self.assertEqual(self.run_main(root / 'x'), 3)
        self.assertEqual(list((root / 'x').iterdir()), [root / 'x' / s.HISTORY])

    def test_no_hardlink_support_fails_closed(self):
        root = self.fresh()
        with patch.object(s.os, 'link', side_effect=OSError('not supported')):
            self.assertEqual(self.run_main(root / 'x'), 3)
        self.assertFalse((root / 'x').exists())

    def test_changed_after_writing_is_not_confirmed(self):
        root, real = self.fresh(), s.install
        def install(a, b, made):
            real(a, b, made)
            if Path(b).name == s.MANIFEST and Path(b).parent == root / 'x':
                (root / 'x' / s.TASK).write_text('другое')
        self.assertEqual(self.run_main(root / 'x', install=install), 3)

    def test_kit_changed_during_the_build(self):
        root = self.fresh()
        with patch.dict(KIT, {NEW: str(shutil.copytree(KIT[NEW], root / 'kit'))}):
            path = root / 'kit/tools/enot-eval/capital.py'
            self.assertEqual(self.run_main(root / 'x', during=lambda: path.write_bytes(path.read_bytes() + b'\n')), 2)
        self.assertFalse((root / 'x').exists())

    def test_wrong_expectation_stops_the_sample(self):
        """The hand-written numbers really judge the reader's answer."""
        root = self.fresh()
        rows = list(s.ATTEMPTS)
        rows[1] = (*rows[1][:3], (s.closed(60, 68, 7), rows[1][3][1]))
        with open(os.devnull, 'w') as null, patch.object(s, 'ATTEMPTS', tuple(rows)), patch.object(sys, 'stderr', null):
            self.assertEqual(s.main(['--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', str(root / 'x')]), 2)
        self.assertEqual(list(root.iterdir()), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)

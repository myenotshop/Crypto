"""One page with counts and proven money, on disposable synthetic profiles. No network.

python3 -B test_history_cost_report.py OLD_KIT NEW_KIT
"""
import contextlib, copy, json, os, re, shutil, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import history_cost_report as r
import test_history_money as t      # reads the two kit paths from argv

c, m = t.c, t.m
OLD, NEW = t.SPECS
SAME = f'{t.SAME}={t.KITS[t.NEW]}'
SCRIPT = str(Path(r.__file__).resolve())
KINDS = ('plan', 'result', 'refusal', 'ambiguous', 'unconfirmed')
EVIL = '<img src=x onerror=alert(1)>"\'&\u202e'
JOBS = [(t.OLD, x) for x in ('normal/', 'normal/demo', 'legacy/demo', 'normal/gap')] + [
    (t.NEW, x) for x in ('normal/', 'normal/demo', 'normal/reverse', 'normal/gap', 'held/demo', 'unconfirmed/demo',
                         'late-entry/demo', 'quote/', 'normal/conflict', 'normal/even')]
DAMAGED = (t.NEW, 'normal/even')    # its receipt is broken after a real result


def words(node):
    return ' '.join(' '.join(node.itertext()).split())


class Page:
    """Read the finished page back. Strict XML parsing also proves that the markup is balanced."""
    def __init__(self, html):
        self.main = ET.fromstring(re.search(r'<main>.*</main>', html, re.S)[0])
        self.text = words(self.main)
        self.counts = [int(x.text) for x in self.main.iter('dd')]
        self.rows = {}
        listed = self.main.find('.//table[@class="list"]/tbody')
        for tr in listed if listed is not None else ():
            money = tr.findall('.//table[@class="money"]/*/tr')
            cells = [list(x) for x in zip(*([words(x) for x in line] for line in money))]     # one list per account
            name = words(tr[0])
            assert name not in self.rows
            self.rows[name] = (tr.get('class'), cells or None, words(tr))
        self.folders = [[words(x) for x in tr] for tr in self.main.findall('.//table[@class="folders"]/tbody/tr')]


def line(account):
    """Expected cells, from the values written by hand in test_history_money.WHAT."""
    if account['net'] is None:
        return ['неизвестно'] * 7
    f = account['fees']
    prices = [account['entry'], account['exit']] if account['entry'] else ['не было'] * 2
    return [str(x) for x in (*prices, account['gross'], f['entry'], f['exit'], f['total'], account['net'])]


class Whole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.home = cls.root / 'профиль с пробелом'
        with ThreadPoolExecutor(4) as pool:
            names = list(pool.map(lambda i: t.make(JOBS[i][0], cls.root / f'w{i}', JOBS[i][1]), range(len(JOBS))))
        for i in range(len(JOBS)):
            shutil.copytree(cls.root / f'w{i}', cls.home, dirs_exist_ok=True)
        cls.labels = dict(zip(names, JOBS))
        cls.name = {v: k for k, v in cls.labels.items()}
        p = cls.home / 'receipts' / cls.name[DAMAGED] / 'outcome'
        p.write_bytes(p.read_bytes() + b' ')
        # Objects outside the count: two foreign, one system.
        (cls.home / 'sessions' / 'SECRET<b>').mkdir()
        (cls.home / 'SECRET.txt').write_text('SECRET')
        (cls.home / 'receipts' / 'desktop.ini').write_text('')
        cls.before = c.tree(cls.home, True)
        cls.runs = {}
        for key, specs in (('two', (OLD, NEW)), ('three', (OLD, NEW, SAME))):
            real, calls = subprocess.run, []
            def counted(*a, **k):
                calls.append(a[0][-1])
                return real(*a, **k)
            with patch.object(subprocess, 'run', counted):
                rules, answer, cost = r.observe(str(cls.home), specs)
            cls.runs[key] = (r.pinned('history_report.py', c=rules), answer, cost, calls)
        cls.after = c.tree(cls.home, True)

    def show(self, key='two', answer=None, cost=None):
        report, a, k, _ = self.runs[key]
        a, k = answer or a, cost or k
        return Page(r.page(report, *r.join(report, a, k), k['limit']))

    def refuse(self, answer=None, cost=None, key='two'):
        report, a, k, _ = self.runs[key]
        with self.assertRaises((r.Refused, report.Refused)) as got:
            r.join(report, a if answer is None else answer, k if cost is None else cost)
        return str(got.exception)

    def test_mixed_profile_two_readers(self):
        page = self.show()
        self.assertEqual(page.counts, [2, 9, 2, 0, 1])
        self.assertEqual(set(page.rows), set(self.labels))
        for name, job in self.labels.items():
            kind, money, text = page.rows[name]
            with self.subTest(kit=job[0][:4], op=job[1]):
                want = {'normal/': 'plan', 'quote/': 'refusal', 'normal/conflict': 'refusal'}.get(job[1], 'result')
                want = 'unconfirmed' if job == DAMAGED else want
                self.assertEqual(kind, want)
                if want != 'result':
                    self.assertIsNone(money)
                    self.assertIn('Деньги не показаны', text)
                    continue
                local, leader = t.WHAT[job[1]]
                idle = m.blank('outcome_unproven') if job[1] == 'unconfirmed/demo' else t.PASS
                self.assertEqual([x[0].split()[0] for x in money], ['Вариант', 'local', 'A', 'B'])
                self.assertEqual(money[0][2:], list(r.LINES))
                for cells, account in zip(money[1:], (local, leader, idle)):
                    self.assertEqual(cells[2:], line(account))
                    self.assertEqual('Это не ноль' in cells[1], account['net'] is None)
                    if account['net'] is None:
                        self.assertIn(r.UNKNOWN[account['state']], cells[1])

    def test_ambiguous_and_five_counters(self):
        page = self.show('three')
        self.assertEqual(page.counts, [1, 3, 0, 9, 1])
        for name, (sha, op) in self.labels.items():
            if sha == t.NEW:
                self.assertIsNone(page.rows[name][1])
        # Real twins confirm every NEW record, so no real run holds all five kinds. Splice one real row to see five.
        two, three = (json.loads(self.runs[k][1]) for k in ('two', 'three'))
        cost = copy.deepcopy(self.runs['two'][2])
        i = next(i for i, x in enumerate(two['episodes']) if x['id'] == self.name[t.NEW, 'normal/demo'])
        two['episodes'][i] = three['episodes'][i]
        cost['episodes'][i] = self.runs['three'][2]['episodes'][i]
        two['accounting']['verification'].update(result=8, ambiguous=1)
        page = self.show(answer=json.dumps(two), cost=cost)
        self.assertEqual(page.counts, [2, 8, 2, 1, 1])
        self.assertEqual({x[0] for x in page.rows.values()}, set(KINDS))

    def test_one_snapshot_one_read(self):
        for key, kits in (('two', 2), ('three', 3)):
            calls = self.runs[key][3]
            self.assertEqual({x: calls.count(x) for x in calls}, dict.fromkeys(self.labels, kits))
            raws = [k['raw'] for e in json.loads(self.runs[key][1])['episodes'] for k in e['kits']]
            self.assertEqual({(x['future'], x['writes']) for x in raws}, {(0, 0)})
        self.assertEqual(self.before, self.after)
        # One catalog run: one copied scan and one closing scan.
        real = r.pinned
        scans = []
        def spy(name, **given):
            made = real(name, **given)
            if name == 'history_money.py':
                space = made.catalog()
                scan = space['snapshot_scan']
                space['snapshot_scan'] = lambda home, copy=None: scans.append(copy is not None) or scan(home, copy)
                made.catalog = lambda: space
            return made
        with patch.object(r, 'pinned', spy):
            r.observe(str(self.home), (NEW,))
        self.assertEqual(scans, [True, False])

    def test_uncounted_objects_and_limits(self):
        page = self.show()
        ids = str(len(JOBS))
        self.assertEqual(page.folders[:2], [['sessions', 'есть', ids, '1', '0'], ['receipts', 'есть', ids, '0', '1']])
        self.assertIn('В корне папки их 1.', page.text)
        for x in ('Учёт под вопросом', 'Полнота не доказывается', 'нельзя складывать', 'не моделировались',
                  'не являются независимыми наблюдениями', 'Общей суммы по попыткам нет'):
            self.assertIn(x, page.text)
        self.assertNotIn('SECRET', page.text)

    def test_contradicting_cost_refuses_whole_page(self):
        i = next(i for i, e in enumerate(self.runs['two'][2]['episodes'])
                 if e['id'] == self.name[t.NEW, 'normal/demo'])
        plan = next(i for i, e in enumerate(self.runs['two'][2]['episodes']) if e['evidence'] == 'plan')
        gap = next(i for i, e in enumerate(self.runs['two'][2]['episodes'])
                   if e['id'] == self.name[t.NEW, 'normal/gap'])
        E = ('episodes', i)
        L = (*E, 'accounts', 'local')
        good = self.runs['two'][2]['episodes'][i]
        cases = {
            'net': (*L, 'net', 7), 'gross': (*L, 'gross', 9), 'price': (*L, 'exit', 69), 'fee': (*L, 'fees', 'entry', 2),
            'fee total': (*L, 'fees', 'total', 3), 'float': (*L, 'net', 6.0), 'text': (*L, 'net', '6'),
            'bool fee': (*L, 'fees', 'entry', True), 'null': (*L, 'net', None), 'unknown state': (*L, 'state', 'won'),
            'list state': (*L, 'state', []), 'idle with trade': (*L, 'state', 'pass'), 'hidden outcome': (*L, 'state', 'withheld'),
            'funding zero': (*L, 'other_costs', 'funding', 0), 'extra field': (*L, 'total', 6),
            'idle price': (*E, 'accounts', 'B', 'entry', 0), 'idle fee': (*E, 'accounts', 'B', 'fees', 'entry', 1),
            'role': (*E, 'accounts', 'C', good['accounts']['B']), 'unknown gets zero': ('episodes', gap, 'accounts', 'local', 'fees', 0),
            'id': (*E, 'id', self.name[t.NEW, 'normal/reverse']), 'kit': (*E, 'kit', t.OLD), 'evidence': (*E, 'evidence', 'plan'),
            'detail': (*E, 'detail', 'not_reconciled'), 'lost accounts': (*E, 'accounts', None),
            'plan with money': ('episodes', plan, 'accounts', good['accounts']),
            'contract': ('contract', 'enot-scout-cost-detail/2'), 'unit': ('units', 'money', 'USDT'),
            'currency': ('units', 'real_currency', 'USDT'), 'not synthetic': ('synthetic', 1),
            'basis': ('basis', 'entry_round'), 'order': ('episodes', self.runs['two'][2]['episodes'][::-1]),
            'short': ('episodes', self.runs['two'][2]['episodes'][:-1]), 'envelope': ('total', 6)}
        for label, (*path, value) in cases.items():
            with self.subTest(label):
                cost = copy.deepcopy(self.runs['two'][2])
                at = cost
                for k in path[:-1]:
                    at = at[k]
                at[path[-1]] = value
                self.assertIn('Детализация расходов', self.refuse(cost=cost))

    def test_cost_values_must_follow_same_raw_postings(self):
        # Same ID, kit, category and valid arithmetic do not prove the prices.
        i = next(i for i, e in enumerate(self.runs['two'][2]['episodes'])
                 if e['id'] == self.name[t.NEW, 'normal/demo'])
        _, answer, original, _ = self.runs['two']
        for changes in (dict(entry=70, exit=78), dict(exit=69, gross=9, net=7),
                        dict(state='withheld', entry=None, exit=None, gross=None,
                             fees=None, other_costs=None, net=None)):
            with self.subTest(changes=changes):
                cost = copy.deepcopy(original)
                cost['episodes'][i]['accounts']['local'].update(changes)
                self.assertIn('Детализация расходов', self.refuse(answer, cost))
        cost = copy.deepcopy(original)
        cost['episodes'][i].update(detail='not_reconciled', accounts=None)
        self.assertIn('Детализация расходов', self.refuse(answer, cost))

    def test_contradicting_answer_refuses_whole_page(self):
        def change(f):
            out = json.loads(self.runs['two'][1])
            f(out)
            return json.dumps(out)
        kits = lambda out, op: next(e for e in out['episodes'] if e['id'] == self.name[t.NEW, op])['kits'][1]
        for label, f in {
                'count': lambda o: o['accounting']['verification'].update(result=8),
                'sum kept': lambda o: o['accounting']['verification'].update(result=8, plan=3),
                'bool count': lambda o: o['accounting']['verification'].update(unconfirmed=True),
                'category': lambda o: kits(o, 'normal/demo').update(state='совместимый план'),
                'repeat': lambda o: o['episodes'].append(o['episodes'][0]),
                'extra': lambda o: o['episodes'][0].update(net=6),
                'no answer': lambda o: kits(o, 'normal/demo').update(raw=None),
                'money in plan': lambda o: kits(o, 'normal/')['raw'].update(money={}),
                'changed': lambda o: o.update(observed_same=False),
                'folders': lambda o: o['accounting']['sections']['sessions'].update(ids=0)}.items():
            with self.subTest(label):
                self.refuse(answer=change(f))
        self.refuse(answer=self.runs['two'][1].replace('"unchanged": true', '"unchanged": true, "unchanged": true', 1))

    def test_two_scans_do_not_join(self):
        """The same IDs, but the outcome was lost between two runs: categories disagree."""
        home, name = self.single('normal/demo')
        _, answer, cost = r.observe(str(home), (NEW,))
        for p in ('sessions/%s/outcome', 'receipts/%s/outcome', 'receipts/%s/started', 'disclosures/%s'):
            p = home / (p % name)
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        _, answer2, cost2 = r.observe(str(home), (NEW,))
        self.assertEqual([x['id'] for x in cost['episodes']], [x['id'] for x in cost2['episodes']])
        self.assertIn('не совпадает', self.refuse(answer, cost2))
        self.assertIn('не совпадает', self.refuse(answer2, cost))

    def test_unreconciled_postings_are_unknown_not_zero(self):
        real = r.pinned
        def broken(name, **given):
            made = real(name, **given)
            if name == 'history_money.py':
                made.FEE = 2        # the registered rule no longer matches the unit of the record
            return made
        home, name = self.single('normal/demo')
        with patch.object(r, 'pinned', broken):
            code, html = r.build(['--closed', str(home), NEW])
        kind, money, text = Page(html).rows[name]
        self.assertEqual((code, kind, money), (0, 'result', None))
        self.assertIn('Деньги неизвестны.', text)

    def test_text_is_escaped_and_page_is_passive(self):
        out = json.loads(self.runs['two'][1])
        out['accounting']['reasons'].append(EVIL)
        next(e for e in out['episodes'] if e['record'] == 'повреждённая')['detail'] = EVIL
        cost = dict(self.runs['two'][2], limit=EVIL)
        report = self.runs['two'][0]
        html = r.page(report, *r.join(report, json.dumps(out), cost), EVIL)
        page = Page(html)
        self.assertEqual(page.text.count('<img src=x onerror=alert(1)>"\'&\\u202e'), 3)
        self.assertNotIn('\u202e', html)
        tags = {x.tag for x in page.main.iter()}
        self.assertFalse(tags & {'img', 'script', 'iframe', 'object', 'form', 'input', 'link', 'svg', 'button'})
        attrs = {(k, v) for x in page.main.iter() for k, v in x.attrib.items() if k in ('href', 'src') or k.startswith('on')}
        self.assertEqual(attrs, {('href', '#list')})
        self.assertIsNone(re.search(r'https?:|url\(|@import', html))
        self.assertIn("default-src 'none'", html)

    def single(self, op, sha=t.NEW):
        name = self.name[sha, op]
        home = Path(tempfile.mkdtemp(dir=self.root)) / 'p'
        for part in c.SECTIONS:
            if (self.home / part / name).is_dir():
                shutil.copytree(self.home / part / name, home / part / name)
        return home, name

    def test_source_or_kit_changed_during_run(self):
        home, name = self.single('normal/demo')
        real = subprocess.run
        def swap(*a, **k):
            (home / 'sessions' / name / 'late').write_text('x')
            return real(*a, **k)
        with patch.object(subprocess, 'run', swap), self.assertRaises(r.Refused):
            r.build(['--closed', str(home), NEW])

    def test_reader_without_answer_refuses(self):
        home, _ = self.single('normal/demo')
        def dead(*a, **k):
            raise subprocess.TimeoutExpired('reader', 1)
        with patch.object(subprocess, 'run', dead), self.assertRaisesRegex(r.Refused, 'не ответила'):
            r.build(['--closed', str(home), NEW])

    def cli(self, *args, flags=('-I', '-B'), script=SCRIPT, out=subprocess.PIPE):
        done = subprocess.run([sys.executable, *flags, script, *map(str, args)], stdout=out, stderr=subprocess.PIPE)
        return done.returncode, (done.stdout or b'').decode('utf-8')

    def test_command_line(self):
        code, html = self.cli('--closed', self.home, OLD, NEW)
        self.assertEqual(code, 0)
        page = Page(html)
        self.assertEqual((page.counts, page.rows), (self.show().counts, self.show().rows))
        self.assertEqual(c.tree(self.home, True), self.before)
        empty = self.root / 'пусто'
        empty.mkdir()
        code, html = self.cli('--closed', empty, NEW)
        self.assertEqual((code, Page(html).counts), (0, [0] * 5))
        self.assertIn('Это не доказывает, что попыток не было', html)
        for args in ((self.home, NEW), ('--closed', self.home), ('--closed', '', NEW), ('--out', 'x.html', '--closed', self.home, NEW),
                     ('--closed', self.root / 'none', NEW), ('--closed', self.home, NEW, f'{t.SAME}={t.KITS[t.OLD]}')):
            with self.subTest(args=args[0]):
                code, html = self.cli(*args)
                page = Page(html)
                self.assertEqual((code, page.counts, page.rows), (2, [], {}))
                self.assertNotRegex(html, r'\d{8}-\d{6}-')
        self.assertEqual(self.cli('--closed', self.home, NEW, flags=('-B',)), (2, ''))

    def test_changed_program_is_not_executed(self):
        for name in ('history_money.py', 'history_report.py', 'history_page.py', 'history_catalog.py'):
            with self.subTest(name):
                folder = Path(tempfile.mkdtemp(dir=self.root))
                for x in Path(SCRIPT).parent.glob('history_*.py'):
                    shutil.copy(x, folder)
                with (folder / name).open('a') as f:
                    f.write('\nraise SystemExit(7)\n')
                code, html = self.cli('--closed', self.home, NEW, script=str(folder / 'history_cost_report.py'))
                self.assertEqual(code, 2)
                self.assertNotIn('<dd>', html)

    @unittest.skipUnless(os.path.exists('/dev/full'), 'Linux only')
    def test_full_disk_is_code_3(self):
        home, _ = self.single('normal/demo')
        with open('/dev/full', 'wb') as full:
            self.assertEqual(self.cli('--closed', home, NEW, out=full)[0], 3)


if __name__ == '__main__':
    unittest.main(verbosity=2)

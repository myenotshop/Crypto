"""Cost detail on disposable synthetic profiles. No network.

python3 -B test_history_money.py OLD_KIT NEW_KIT
"""
import contextlib, copy, io, json, shutil, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import history_catalog as c
import history_money as m

OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
SAME = '4aee75359d90ca00f182d3037f091897ee05bd15'
KITS = dict(zip((OLD, NEW), (str(Path(x).resolve()) for x in sys.argv[1:3])))
sys.argv[:] = sys.argv[:1]
SPECS = [f'{k}={v}' for k, v in KITS.items()]

MAKE = r'''
import json, shutil, sys
from unittest.mock import patch
code, home, op = sys.argv[1:]
sys.path.insert(0, code + '/tools/enot-eval')
import case_desktop as d
s = d.Episodes(home)
prepare, world, obs = d.case.prepare, d.case._world, d.case.fx.obs
perm, _, name = op.partition('/')
def future(_):
    w = world('demo' if name == 'conflict' else name)
    if name == 'conflict':
        rows = w['messages'][d.case.A]
        rows.append(dict(rows[-2], price=69, received_ms=d.case.Q+4999))
    return w
def shifted(v, at, *a, **k):
    return obs(v + (1 if v == 60 else -1) if perm == 'quote' and at == d.case.T+1100 else v, at, *a, **k)
fixture = perm if perm in ('held', 'held-b', 'unconfirmed', 'late-entry') else 'normal'
with patch.object(d.case, 'prepare', lambda r: prepare(r, fixture)), patch.object(d.case, '_world', future), \
        patch.object(d.case.fx, 'obs', shifted):
    try:
        n = s.new()
        if perm == 'legacy':
            p = s.paths(n)[1] / 'plan'
            p.write_bytes(d.as_bytes(json.loads(p.read_bytes())[:3]))
        if name:
            s.reveal(n)
    except (d.QuoteMismatch, d.TapeConflict) as e:
        n = getattr(e, 'name', None) or n
print(n)
'''
CASES = ('normal/', 'normal/demo', 'legacy/demo', 'normal/reverse', 'normal/even', 'normal/gap', 'normal/gap-both',
         'held/demo', 'held-b/demo', 'unconfirmed/demo', 'late-entry/demo', 'quote/', 'normal/conflict')


def closed(entry, out):
    return dict(state='closed', entry=entry, exit=out, gross=out-entry, fees=dict(entry=1, exit=1, total=2),
                other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=out-entry-2)


# Written by hand from the synthetic tape: last price before the horizon, not from the ledger.
A, B = closed(60, 68), closed(70, 65)
WHAT = {
    'normal/demo': (A, B), 'legacy/demo': (A, B),
    'normal/reverse': (closed(60, 53), closed(70, 82)), 'normal/even': (A, closed(70, 72)),
    'normal/gap': (m.blank('missing_exit'), B), 'normal/gap-both': (m.blank('missing_exit'),) * 2,
    'held/demo': (m.blank('withheld'), B), 'held-b/demo': (A, m.blank('withheld')),
    'unconfirmed/demo': (m.blank('outcome_unproven'),) * 2,
    'late-entry/demo': (m.blank('basis_dependent'), B)}
PASS = dict(state='pass', entry=None, exit=None, gross=0, fees=dict(entry=0, exit=0, total=0),
            other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=0)


def make(sha, home, op):
    done = subprocess.run([sys.executable, '-I', '-B', '-c', MAKE, KITS[sha], str(home), op],
                          capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout.strip()


def ask(home, *specs):
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        code = m.main(['--closed', str(home), *specs])
    return code, json.loads(stream.getvalue())


def numbers(x):
    """Every number anywhere in an answer, however deep."""
    if isinstance(x, dict):
        return [n for v in x.values() for n in numbers(v)]
    if isinstance(x, list):
        return [n for v in x for n in numbers(v)]
    return [x] if isinstance(x, (int, float)) and not isinstance(x, bool) else []


class Money(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.home = cls.root / 'профиль с пробелом'
        # The old build has no typed refusals to record.
        jobs = [(sha, op) for sha in KITS for op in CASES if sha == NEW or op not in ('quote/', 'normal/conflict')]
        # Separate homes while writing in parallel: the profile allows one writer.
        with ThreadPoolExecutor(4) as pool:
            names = list(pool.map(lambda i: make(jobs[i][0], cls.root / f'w{i}', jobs[i][1]), range(len(jobs))))
        for i in range(len(jobs)):
            shutil.copytree(cls.root / f'w{i}', cls.home, dirs_exist_ok=True)
        cls.labels = dict(zip(names, jobs))
        cls.before = c.tree(cls.home, True)
        cls.code, cls.out = ask(cls.home, *SPECS)
        cls.after = c.tree(cls.home, True)

    def one(self, op='normal/demo', sha=NEW):
        """A disposable copy of a single episode."""
        name = next(n for n, x in self.labels.items() if x == (sha, op))
        home = Path(tempfile.mkdtemp(dir=self.root)) / 'p'
        for part in c.SECTIONS:
            if (self.home / part / name).is_dir():
                shutil.copytree(self.home / part / name, home / part / name)
        return home, name

    def silent(self, home, *specs, evidence='unconfirmed'):
        code, out = ask(home, *(specs or SPECS))
        self.assertEqual(code, 0)
        self.assertEqual([(e['evidence'], e['accounts']) for e in out['episodes']], [(evidence, None)])
        self.assertEqual(numbers(out), [])

    def test_every_case_in_both_kits(self):
        self.assertEqual((self.code, self.out['contract'], self.out['synthetic']), (0, m.CONTRACT, True))
        self.assertEqual({e['id'] for e in self.out['episodes']}, set(self.labels))
        for e in self.out['episodes']:
            sha, op = self.labels[e['id']]
            with self.subTest(kit=sha[:4], op=op):
                self.assertEqual(e['kit'], sha)
                if op in WHAT:
                    local, leader = WHAT[op]
                    idle = m.blank('outcome_unproven') if op == 'unconfirmed/demo' else PASS
                    self.assertEqual((e['evidence'], e['detail']), ('result', 'recalculated'))
                    self.assertEqual(e['accounts'], dict(local=local, A=leader, B=idle))
                else:
                    self.assertEqual((e['evidence'], e['accounts'], numbers(e)),
                                     ('plan' if op == 'normal/' else 'refusal', None, []))

    def test_profile_untouched_and_no_totals(self):
        self.assertEqual(self.before, self.after)
        self.assertEqual(set(self.out), {'contract', 'synthetic', 'units', 'basis', 'limit', 'precondition', 'episodes'})
        for e in self.out['episodes']:
            self.assertEqual(set(e), {'id', 'evidence', 'kit', 'detail', 'accounts'})
            self.assertIn(set(e['accounts'] or m.ROLES), (set(m.ROLES),))

    def test_ambiguous_kits_have_no_numbers(self):
        home, _ = self.one()
        self.silent(home, SPECS[1], f'{SAME}={KITS[NEW]}', evidence='ambiguous')

    def test_kit_changed_after_preflight_even_without_ids(self):
        for populated in (False, True):
            with self.subTest(populated=populated):
                home = self.one()[0] if populated else Path(tempfile.mkdtemp(dir=self.root))
                kit = Path(tempfile.mkdtemp(dir=self.root)) / 'kit'
                shutil.copytree(KITS[NEW], kit)
                path = kit / 'tools/enot-eval/capital.py'
                before = c.tree(home, True)
                space = m.catalog()
                scan = space['snapshot_scan']
                def change(*a, **kw):
                    path.write_bytes(path.read_bytes() + b'# changed after preflight\n')
                    return scan(*a, **kw)
                space['snapshot_scan'] = change
                with patch.object(m, 'catalog', return_value=space):
                    code, out = ask(home, f'{NEW}={kit}')
                self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))
                self.assertEqual(c.tree(home, True), before)

    def test_wrong_reader_only(self):
        self.silent(self.one()[0], SPECS[0])

    def test_one_unknown_kit_refuses_everything(self):
        home, _ = self.one()
        for spec in (f'{SAME}={KITS[OLD]}', 'f' * 40 + '=' + KITS[NEW], f'{NEW}={self.root}/none'):
            code, out = ask(home, SPECS[1], spec)
            self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))
        empty = Path(tempfile.mkdtemp(dir=self.root))
        self.assertEqual(ask(empty, SPECS[1])[0], 0)
        self.assertEqual(ask(empty, SPECS[1], f'{SAME}={KITS[OLD]}')[0], 2)

    def test_damage_removes_numbers(self):
        def append(p): p.write_bytes(p.read_bytes() + b' ')
        def money(p): p.write_text(p.read_text().replace('+6', '+9'))
        hits = {
            'receipt': lambda h, n: append(h / 'receipts' / n / 'outcome'),
            'plan receipt': lambda h, n: append(h / 'receipts' / n / 'plan'),
            'journal': lambda h, n: append(h / 'sessions' / n / 'outcome/journal/released'),
            'tape': lambda h, n: append(h / 'sessions' / n / 'outcome/journal/trial/outcome.json'),
            'page number': lambda h, n: money(h / 'sessions' / n / 'outcome/screen/after.html'),
            'seal': lambda h, n: append(h / 'disclosures' / n / 'complete'),
            'seal lost': lambda h, n: shutil.rmtree(h / 'disclosures' / n),
            'outcome lost': lambda h, n: shutil.rmtree(h / 'sessions' / n / 'outcome'),
            'extra file': lambda h, n: (h / 'sessions' / n / 'outcome/x').write_text('6')}
        for sha in KITS:
            for label, hit in hits.items():
                with self.subTest(kit=sha[:4], damage=label):
                    home, name = self.one(sha=sha)
                    was = c.tree(home)
                    hit(home, name)
                    self.assertNotEqual(c.tree(home), was)
                    self.silent(home, f'{sha}={KITS[sha]}')

    def test_resealed_page_number(self):
        """A forged amount with a matching inventory receipt and seal still fails the reader's own recalculation."""
        home, name = self.one()
        page = home / 'sessions' / name / 'outcome/screen/after.html'
        text = page.read_text()
        self.assertIn('+6 чистыми', text)
        page.write_text(text.replace('+6 чистыми', '+9 чистыми'))
        receipt, seal = home / 'receipts' / name / 'outcome', home / 'disclosures' / name / 'complete'
        old = receipt.read_bytes()
        row = json.loads(old)
        row[2] = c.tree(home / 'sessions' / name / 'outcome')
        receipt.write_bytes(c.canon(row))
        seal.write_bytes(seal.read_bytes().replace(old, c.canon(row)))
        self.assertEqual(c.integrity(home, name), ('целая', 'result'))
        self.silent(home, SPECS[1])

    def test_source_changed_during_read(self):
        home, name = self.one()
        real = subprocess.run
        def swap(*a, **k):
            (home / 'sessions' / name / 'late').write_text('x')
            return real(*a, **k)
        with patch.object(subprocess, 'run', swap):
            code, out = ask(home, SPECS[1])
        self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))

    def test_command_line(self):
        home, _ = self.one()
        script = str(Path(m.__file__).resolve())
        def cli(*flags, args):
            r = subprocess.run([sys.executable, *flags, '-B', script, *args], capture_output=True)
            return r.returncode, json.loads(r.stdout.decode('utf-8'))
        good = ['--closed', str(home), SPECS[1]]
        code, out = cli('-I', args=good)
        self.assertEqual((code, out['episodes'][0]['accounts']['local']['net']), (0, 6))
        for flags, args in ((['-I'], good[1:]), (['-I'], good[:2]), (['-I'], ['--closed', '', SPECS[1]]), ([], good)):
            code, out = cli(*flags, args=args)
            self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))

    def test_changed_catalog_is_not_executed(self):
        folder = Path(tempfile.mkdtemp(dir=self.root))
        (folder / 'history_catalog.py').write_bytes(Path(c.__file__).read_bytes() + b'\nraise SystemExit(7)\n')
        with patch.object(m, '__file__', str(folder / 'history_money.py')):
            code, out = ask(self.home, *SPECS)
        self.assertEqual((code, out['episodes']), (2, []))


class Recalculation(unittest.TestCase):
    """The parent does not trust the child's sums."""
    GOOD = dict(basis='retrospective', initial=101, fee=1, roles=dict(
        local=dict(state='closed', net=6, fees=2, reserve=None, rows=[
            dict(key=['case:snap','TEST-A#1'], action='enter', before=101, after=40, locked=60, fee=1, net=None),
            dict(key=['case:snap','TEST-B#1'], action='skip', before=40, after=40, locked=60, fee=0, net=0),
            dict(key=['case:snap','TEST-A#1'], action='exit', before=40, after=107, locked=0, fee=1, net=6)]),
        A=dict(state='missing_exit', net=None, fees=1, reserve=[None], rows=[
            dict(key=['case:snap','TEST-A#1'], action='enter', before=101, after=30, locked=70, fee=1, net=None)]),
        B=dict(state='pass', net=0, fees=0, reserve=[dict(net=0, fees=0, rows=[])], rows=[])))

    GOOD['roles']['local']['reserve'] = [dict(net=6, fees=2,
        rows=copy.deepcopy(GOOD['roles']['local']['rows'][::2]))]

    def test_same_totals_do_not_prove_same_prices_or_key(self):
        for field in ('prices', 'key'):
            x = copy.deepcopy(self.GOOD)
            rows = x['roles']['local']['reserve'][0]['rows']
            if field == 'prices':
                rows[0].update(after=30, locked=70)
                rows[1].update(before=30)
            else:
                for row in rows: row['key'] = ['case:snap','OTHER']
            e = m.episode(self.row(x))
            self.assertEqual(e['accounts']['local'], m.blank('basis_dependent'))
            self.assertEqual(e['accounts']['B'], PASS)

    def test_invalid_cash_and_posting_invariants(self):
        changes = [('skip lock', 1, {'locked': 999}), ('skip net', 1, {'net': 99}),
                   ('entry net', 0, {'net': 0}), ('exit key', 2, {'key': ['case:snap','OTHER']})]
        for name, i, fields in changes:
            with self.subTest(name=name):
                x = copy.deepcopy(self.GOOD)
                x['roles']['local']['rows'][i].update(fields)
                self.assertEqual(m.episode(self.row(x))['detail'], 'not_reconciled')
        x = copy.deepcopy(self.GOOD)
        rows = x['roles']['local']['rows']
        rows[0].update(after=-1,locked=101)
        rows[1].update(before=-1,after=-1,locked=101)
        rows[2].update(before=-1)
        self.assertEqual(m.episode(self.row(x))['detail'], 'not_reconciled')

    def row(self, money):
        return dict(id='x', fit=NEW, kits=[dict(sha=NEW, state='проверенный результат', raw=dict(money=money))])

    def test_good(self):
        self.assertEqual(m.episode(self.row(self.GOOD))['accounts'], dict(local=A, A=m.blank('missing_exit'), B=PASS))

    def test_contradictions(self):
        def at(*path, value):
            x = copy.deepcopy(self.GOOD)
            y = x
            for k in path[:-1]:
                y = y[k]
            y[path[-1]] = value
            return x
        L = ('roles', 'local')
        both = at(*L, 'net', value=7)  # the same wrong total in the summary and in the row
        both['roles']['local']['rows'][2]['net'] = 7
        bad = dict(both=both,
            net=at(*L, 'net', value=7), fees=at(*L, 'fees', value=1), floats=at(*L, 'net', value=6.0),
            boolean=at('fee', value=True), unit=at('initial', value=10100), basis=at('basis', value='entry_round'),
            entry_fee=at(*L, 'rows', 0, 'fee', value=0), exit_fee=at(*L, 'rows', 2, 'fee', value=2),
            price=at(*L, 'rows', 0, 'locked', value=61), gap=at(*L, 'rows', 2, 'before', value=41),
            skip=at(*L, 'rows', 1, 'after', value=39), held=at(*L, 'rows', 2, 'locked', value=1),
            row_net=at(*L, 'rows', 2, 'net', value=5), state=at(*L, 'state', value='pass'),
            word=at(*L, 'state', value='won'), action=at(*L, 'rows', 1, 'action', value='funding'),
            no_exit=at(*L, 'rows', value=self.GOOD['roles']['local']['rows'][:2]),
            unknown_net=at('roles', 'A', 'net', value=0), idle=at('roles', 'B', 'state', value='closed'),
            role=at('roles', 'C', value=self.GOOD['roles']['B']), empty=None, missing={})
        for label, money in bad.items():
            with self.subTest(label):
                e = m.episode(self.row(money))
                self.assertEqual((e['evidence'], e['detail'], e['accounts']), ('result', 'not_reconciled', None))

    def test_reserve_disagreement(self):
        for other in ([], [None], [[0, 0]], [[6, 2], [0, 0]]):
            x = copy.deepcopy(self.GOOD)
            x['roles']['local']['reserve'] = other
            e = m.episode(self.row(x))
            self.assertEqual(e['accounts']['local'], m.blank('basis_dependent'))
            self.assertEqual(e['accounts']['B'], PASS)

    def test_numbers_of_a_non_result_never_leave(self):
        for state, kind in (('совместимый план', 'plan'), ('проверенный отказ', 'refusal'), ('неизвестно', 'unconfirmed')):
            row = self.row(self.GOOD)
            row['kits'][0]['state'] = state
            if kind == 'unconfirmed':
                row['fit'] = None
            e = m.episode(row)
            self.assertEqual((e['evidence'], e['accounts'], numbers(e)), (kind, None, []))


if __name__ == '__main__':
    unittest.main(verbosity=2)

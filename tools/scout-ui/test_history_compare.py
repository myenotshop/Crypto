"""Comparison of two disposable histories with real verified kits. Synthetic only, no network.

python3 -B test_history_compare.py OLD_KIT NEW_KIT
"""
import contextlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import history_compare as h
import test_history_catalog as t   # reads the two kit paths from argv

c = h.c
SPEC = f'{t.NEW}={t.NEW_PATH}'


class Compare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        root = Path(cls.tmp.name)
        _, data = c.load_kit(SPEC)
        for name, raw in data.items():
            (root / 'kit' / name).parent.mkdir(parents=True, exist_ok=True)
            (root / 'kit' / name).write_bytes(raw)
        cls.ref, cls.ids = root / 'контроль', {}
        for op in ('plan', 'result', 'quote'):
            cls.ids[op] = subprocess.run([sys.executable, '-I', '-B', '-c', t.MAKE, str(root / 'kit'), str(cls.ref), op],
                                         capture_output=True, text=True, check=True).stdout.strip()

    def setUp(self):
        self.cur = Path(self.tmp.name) / 'current'
        shutil.copytree(self.ref, self.cur)
        self.addCleanup(shutil.rmtree, self.cur, True)

    def call(self, a, b, *specs, code=0):
        homes = [Path(x) for x in (a, b)]
        was = [c.tree(x, True) for x in homes]
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            got = h.main(['--closed-reference', str(a), '--closed-current', str(b), *(specs or (SPEC,))])
        self.assertEqual([c.tree(x, True) for x in homes], was)
        self.assertEqual(got, code, stream.getvalue())
        self.assertNotIn('SECRET', stream.getvalue())
        out = json.loads(stream.getvalue())
        if code:
            self.assertEqual(set(out), {'status', 'precondition', 'error'})
        return out

    def one(self, out, op):
        """The record under test is the only difference; the others are the same."""
        rows = {x['id']: x for x in out['common']}
        self.assertEqual(out['status'], 'есть видимые отличия')
        self.assertEqual([x['id'] for x in out['common'] if x['observed'] != 'same'], [self.ids[op]])
        self.assertEqual(out['only_reference'] + out['only_current'], [])
        return rows[self.ids[op]]

    def lose_reveal(self, name):
        for p in ('sessions/%s/outcome', 'receipts/%s/outcome', 'receipts/%s/started', 'disclosures/%s'):
            p = self.cur / (p % name)
            shutil.rmtree(p) if p.is_dir() else p.unlink()

    def drop(self, name, *sections):
        for x in sections:
            shutil.rmtree(self.cur / x / name, True)

    def test_equal_copies(self):
        out = self.call(self.ref, self.cur)
        self.assertEqual((out['status'], out['content'], out['atomic']), ('видимых отличий нет', 'not_compared', False))
        # Each ID lives in several sections and is still listed once.
        self.assertEqual({x['id']: x['reference']['stage'] for x in out['common']},
                         {self.ids['plan']: 'plan', self.ids['result']: 'result', self.ids['quote']: 'refusal'})
        self.assertEqual(len(out['common']), 3)
        self.assertEqual({x['reference']['confidence'] for x in out['common']}, {'confirmed'})

    def test_whole_id_absent_and_added(self):
        for op, stage in (('plan', 'plan'), ('result', 'result'), ('quote', 'refusal')):
            with self.subTest(op=op):
                shutil.rmtree(self.cur)
                shutil.copytree(self.ref, self.cur)
                self.drop(self.ids[op], *c.SECTIONS)
                lost, added = self.call(self.ref, self.cur), self.call(self.cur, self.ref)
                self.assertEqual([(x['id'], x['stage']) for x in lost['only_reference']], [(self.ids[op], stage)])
                self.assertEqual(lost['only_reference'], added['only_current'])
                self.assertEqual((lost['only_current'], added['only_reference']), ([], []))
                self.assertEqual(lost['counts']['same'], 2)

    def test_reveal_lost_and_mirrored(self):
        self.lose_reveal(self.ids['result'])
        row = self.one(self.call(self.ref, self.cur), 'result')
        self.assertEqual((row['observed'], row['stages']), ('stage_differs', 'result→plan'))
        self.assertEqual(row['current']['confidence'], 'confirmed')
        row = self.one(self.call(self.cur, self.ref), 'result')
        self.assertEqual((row['observed'], row['stages']), ('stage_differs', 'plan→result'))

    def test_ambiguous_kit_does_not_hide_stage(self):
        self.lose_reveal(self.ids['result'])
        row = self.one(self.call(self.ref, self.cur, SPEC, f'{t.SAME}={t.NEW_PATH}'), 'result')
        self.assertEqual((row['observed'], row['stages']), ('stage_differs', 'result→plan'))
        for side in h.ROLES:
            self.assertEqual((row[side]['confidence'], row[side]['candidates']), ('ambiguous', sorted((t.NEW, t.SAME))))

    def test_unconfirmed_never_gets_a_stage(self):
        self.lose_reveal(self.ids['result'])
        row = self.one(self.call(self.ref, self.cur, f'{t.OLD}={t.OLD_PATH}'), 'result')
        self.assertEqual((row['observed'], row['stages']), ('evidence_differs', None))
        for side, hint in zip(h.ROLES, ('result', 'plan')):
            self.assertEqual((row[side]['stage'], row[side]['confidence'], row[side]['structure']),
                             (None, 'unconfirmed', hint))

    def test_one_section_lost(self):
        for x in c.SECTIONS:
            with self.subTest(section=x):
                shutil.rmtree(self.cur)
                shutil.copytree(self.ref, self.cur)
                self.drop(self.ids['result'], x)
                row = self.one(self.call(self.ref, self.cur), 'result')
                self.assertEqual((row['observed'], row['stages'], row['reference']['stage']),
                                 ('evidence_differs', None, 'result'))
                self.assertEqual((row['current']['stage'], row['current']['confidence']), (None, 'incomplete'))

    def test_damage(self):
        for op, name in (('plan', 'plan'), ('quote', c_refusal(self))):
            with self.subTest(op=op):
                p = self.cur / 'receipts' / self.ids[op] / name
                raw = p.read_bytes()
                p.write_bytes(raw + b' ')
                row = self.one(self.call(self.ref, self.cur), op)
                self.assertEqual((row['observed'], row['current']['stage']), ('evidence_differs', None))
                self.assertEqual(row['current']['confidence'], 'damaged' if op == 'plan' else 'unconfirmed')
                p.write_bytes(raw)

    def test_foreign_objects_are_not_records(self):
        (self.cur / 'sessions' / 'SECRET').mkdir()
        (self.cur / 'SECRET.txt').write_text('SECRET')
        out = self.call(self.ref, self.cur)
        self.assertEqual(out['status'], 'видимых отличий нет')
        self.assertEqual([out['structure'][r]['status'] for r in h.ROLES], ['расхождений не видно', 'учёт под вопросом'])

    def test_empty_sources(self):
        shutil.rmtree(self.cur)
        self.cur.mkdir()
        other = Path(self.tmp.name) / 'empty'
        other.mkdir()
        self.addCleanup(shutil.rmtree, other)
        out = self.call(other, self.cur)
        self.assertEqual(out['status'], 'сравнивать нечего: видимых записей нет')
        self.assertEqual(self.call(self.ref, self.cur)['counts']['only_reference'], 3)

    def test_unverified_source_gives_no_summary(self):
        (self.cur / 'sessions' / 'link').symlink_to(self.ref)
        for pair in ((self.ref, self.cur), (self.cur, self.ref)):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(h.main(['--closed-reference', str(pair[0]), '--closed-current', str(pair[1]), SPEC]), 2)
            self.assertEqual(set(json.loads(stream.getvalue())), {'status', 'precondition', 'error'})

    def test_catalog_code_2_of_either_source(self):
        real = c.main
        for bad in (self.ref, self.cur):
            with self.subTest(bad=bad.name):
                def answer(home, specs, *, closed):
                    if home == bad:
                        print(json.dumps(dict(observed_same=False, episodes=[])))
                        return 2
                    return real(home, specs, closed=closed)
                with patch.object(c, 'main', answer):
                    self.call(self.ref, self.cur, code=2)

    def test_reference_changed_while_current_is_read(self):
        real, late = h.observe, self.ref / 'late'
        def observe(role, home, specs):
            if role == 'current':
                late.write_text('SECRET')
            return real(role, home, specs)
        stream = io.StringIO()
        stamp = self.ref.stat()
        try:
            with patch.object(h, 'observe', observe), contextlib.redirect_stdout(stream):
                self.assertEqual(h.main(['--closed-reference', str(self.ref), '--closed-current', str(self.cur), SPEC]), 2)
        finally:
            late.unlink()
            os.utime(self.ref, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertIn('между наблюдениями', json.loads(stream.getvalue())['error'])

    def test_kits(self):
        # Refused before any profile is read, not only when an episode reveals the bad kit.
        for specs in ((f'{t.NEW}={t.OLD_PATH}',), (SPEC, 'x=y')):
            with patch.object(c, 'snapshot_scan', side_effect=AssertionError('read')):
                self.assertIn('опознанные', self.call(self.ref, self.cur, *specs, code=2)['error'])
        real, calls = c.load_kit, []
        def vanishing(spec):
            calls.append(spec)
            return real(spec) if len(calls) < 3 else (t.NEW, None)
        with patch.object(c, 'load_kit', vanishing):
            self.assertIn('Комплект', self.call(self.ref, self.cur, code=2)['error'])

    def test_empty_sources_do_not_hide_lost_kit(self):
        # Neither empty answer has a per-ID reader diagnostic.
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / 'a', Path(tmp) / 'b'
            a.mkdir(); b.mkdir()
            exact, data = c.load_kit(SPEC)
            kit = Path(tmp) / 'kit'
            for name, raw in data.items():
                p = kit / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(raw)
            original = f'{exact}={kit}'
            observe = h.observe
            seen = []
            def change(role, home, specs):
                seen.append(tuple(specs))
                if role == 'reference':
                    out = observe(role, home, specs)
                    (kit / c.FILES[0]).unlink()
                    return out
                return observe(role, home, specs)
            with patch.object(h, 'observe', change):
                out = self.call(a, b, original, code=2)
            self.assertIn('Комплект изменился', out['error'])
            self.assertEqual(len(seen), 1)
            self.assertNotEqual(seen[0], (original,))

    def test_both_observations_receive_same_private_kit(self):
        real, seen = h.observe, []
        def capture(role, home, specs):
            seen.append(tuple(specs))
            self.assertTrue(c.load_kit(specs[0])[1])
            self.assertNotEqual(specs[0], SPEC)
            return real(role, home, specs)
        with patch.object(h, 'observe', capture):
            self.call(self.ref, self.cur)
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0], seen[1])
        self.assertFalse(Path(seen[0][0].partition('=')[2]).exists())

    def test_same_nested_and_temp_inside_other(self):
        self.call(self.cur, self.cur, code=2)
        self.call(self.cur, self.cur / 'sessions', code=2)
        self.call(self.cur / 'sessions', self.cur, code=2)
        for inside in (self.ref, self.cur):
            with patch.dict(os.environ, TMPDIR=str(inside)), patch.object(c, 'main', side_effect=AssertionError('read')):
                self.call(self.ref, self.cur, code=2)

    def test_gate_before_any_read(self):
        a, b = str(self.ref), str(self.cur)
        for args in ([], [a, b, SPEC], ['--closed', a, b, SPEC], ['--closed-reference', a, b, SPEC, SPEC],
                     ['--closed-reference', a, '--closed-current', b], ['--closed-current', a, '--closed-reference', b, SPEC],
                     ['--closed-reference', ' ', '--closed-current', b, SPEC], ['--closed-reference', a, '--closed-current', '', SPEC]):
            with self.subTest(args=len(args)), patch.object(h, 'run', side_effect=AssertionError('read')):
                stream = io.StringIO()
                with contextlib.redirect_stdout(stream):
                    self.assertEqual(h.main(args), 2)
                self.assertEqual(json.loads(stream.getvalue())['precondition'], 'not_attested')

    def test_isolated_cli_is_utf8(self):
        self.lose_reveal(self.ids['result'])
        r = subprocess.run([sys.executable, '-I', '-B', h.__file__, '--closed-reference', str(self.ref),
                            '--closed-current', str(self.cur), SPEC], capture_output=True,
                           env={**os.environ, 'PYTHONIOENCODING': 'ascii', 'LC_ALL': 'C'})
        self.assertEqual((r.returncode, r.stderr), (0, b''))
        self.one(json.loads(r.stdout.decode('utf-8')), 'result')


class Rows(unittest.TestCase):
    """Combinations the available kits cannot produce for one real ID."""
    def row(self, *kits, record='целая', detail='plan', name='x'):
        return dict(id=name, record=record, detail=detail,
                    kits=[dict(sha=s, state=st, raw=dict(refusal=f)) for s, st, f in kits])

    def pair(self, a, b):
        return h.compare([a], [b])['common'][0]

    def test_same_stage_other_evidence(self):
        plan = 'совместимый план'
        a, b, both = self.row(('a', plan, None)), self.row(('b', plan, None)), self.row(('a', plan, None), ('b', plan, None))
        none = self.row(('a', 'неизвестно', None))
        for x, y in ((a, b), (a, both), (a, none), (none, both)):
            self.assertEqual(self.pair(x, y)['observed'], 'evidence_differs')
        self.assertEqual(self.pair(none, none)['observed'], 'same')
        self.assertIsNone(self.pair(none, none)['reference']['stage'])

    def test_refusal_kind_and_conflicting_candidates(self):
        def refusal(kind):
            return self.row(('a', 'проверенный отказ', kind), record='проверенный отказ', detail='требуется проверка отказа')
        self.assertEqual(self.pair(refusal('QuoteMismatch'), refusal('TapeConflict'))['observed'], 'evidence_differs')
        torn = h.view(self.row(('a', 'совместимый план', None), ('b', 'проверенный результат', None)))
        self.assertEqual((torn['stage'], torn['confidence']), (None, 'ambiguous'))

    def test_repeated_id_refused(self):
        with self.assertRaises(h.Refused):
            h.compare([self.row(), self.row()], [self.row()])


def c_refusal(case):
    """Name of the refusal receipt in this profile."""
    return next(p.name for p in (case.ref / 'receipts' / case.ids['quote']).iterdir() if p.name in c.SPECIAL)


del t.Catalog   # only its helpers are reused here
if __name__ == '__main__':
    unittest.main(verbosity=2)

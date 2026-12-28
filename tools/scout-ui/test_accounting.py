"""Completeness of the catalog answer on disposable profiles. Structure only, no kits, no network."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import history_catalog as c

A, B = '20260101-000000-aaaaaaaaaa', '20260101-000001-bbbbbbbbbb'
SECRET = 'SECRETNAME'


class Accounting(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / 'profile'
        self.home.mkdir()

    def plan(self, name):
        """A structurally whole plan; no reader is asked to certify it."""
        stage = self.home / 'sessions' / name / 'plan'
        stage.mkdir(parents=True)
        (stage / 'x').write_bytes(b'x')
        anchors = self.home / 'receipts' / name
        anchors.mkdir(parents=True)
        (anchors / 'plan').write_bytes(c.canon(['0' * 64, None, c.tree(stage), name]))

    def ask(self):
        before = c.tree(self.home, True)
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(c.main(self.home, [], closed=True), 0)
        self.assertEqual(c.tree(self.home, True), before)
        self.assertNotIn('SECRET', stream.getvalue())
        out = json.loads(stream.getvalue())
        self.assertEqual(out['accounting']['episodes'], len(out['episodes']))
        self.assertEqual(sum(out['accounting']['verification'].values()), len(out['episodes']))
        self.assertEqual(out['accounting']['limit'], c.LIMIT)
        return out['accounting'], out['episodes']

    def doubt(self, text):
        got, rows = self.ask()
        self.assertEqual(got['status'], 'учёт под вопросом')
        self.assertTrue(any(text in r for r in got['reasons']), got)
        return got, rows

    def test_no_sections(self):
        self.assertEqual(self.ask()[0]['status'], 'записей нет')

    def test_whole_history_without_disclosures_and_no_double_count(self):
        self.plan(A)
        self.plan(B)
        got, rows = self.ask()
        self.assertEqual((got['status'], got['reasons'], got['episodes']), ('расхождений не видно', [], 2))
        self.assertEqual([got['sections'][x]['ids'] for x in c.SECTIONS], [2, 2, 0])
        self.assertEqual(got['sections']['disclosures']['state'], 'нет')

    def test_empty_sections_are_not_a_new_folder(self):
        for x in c.SECTIONS:
            (self.home / x).mkdir()
        self.doubt('записей в них нет')

    def test_empty_disclosures_beside_whole_history(self):
        self.plan(A)
        (self.home / 'disclosures').mkdir()
        got, rows = self.doubt('раскрытие начиналось')
        self.assertEqual((len(got['reasons']), rows[0]['record']), (1, 'целая'))

    def test_section_is_a_file(self):
        self.plan(A)
        for x in c.SECTIONS:
            with self.subTest(section=x):
                p, aside = self.home / x, self.home.parent / x
                if p.exists():
                    p.rename(aside)
                p.write_text(SECRET)
                got, _ = self.doubt('вместо раздела')
                self.assertEqual(got['sections'][x], dict(state='не папка', ids=0, other=0, system=0))
                p.unlink()
                if aside.exists():
                    aside.rename(p)

    def test_missing_section_and_single_leftover(self):
        self.plan(A)
        (self.home / 'receipts').rename(self.home.parent / 'gone')
        got, rows = self.doubt('нет раздела')
        self.assertEqual([r['record'] for r in rows], ['неполная'])
        (self.home / 'receipts').mkdir()
        self.doubt('неполна')

    def test_unknown_entries_are_counted_not_promoted(self):
        self.plan(A)
        clean = self.ask()[1]
        for place in (self.home, *(self.home / x for x in c.SECTIONS[:2])):
            for name in (SECRET, A + ' (1)', A.upper(), '.receipt-abcdefgh'):
                with self.subTest(place=place.name, name=name):
                    p = place / name
                    p.mkdir()
                    got, rows = self.doubt('посторонние')
                    self.assertEqual(rows, clean)
                    self.assertEqual(got['other_in_root'] + sum(s['other'] for s in got['sections'].values()), 1)
                    p.rmdir()

    def test_renamed_sections(self):
        self.plan(A)
        for x in c.SECTIONS[:2]:
            (self.home / x).rename(self.home / (x + ' (1)'))
        got, rows = self.doubt('посторонние')
        self.assertEqual((rows, got['other_in_root']), ([], 2))

    def test_system_files_only_when_regular(self):
        self.plan(A)
        for name in ('desktop.ini', 'Thumbs.db', '.DS_Store'):
            (self.home / 'sessions' / name).write_text(SECRET)
        got, _ = self.ask()
        self.assertEqual((got['status'], got['sections']['sessions']['system']), ('расхождений не видно', 3))
        (self.home / 'receipts' / 'desktop.ini').mkdir()
        self.doubt('посторонние')

    def test_structure_does_not_certify_reader_evidence(self):
        self.plan(A)
        got, rows = self.ask()
        self.assertEqual(got['verification'], dict(plan=0, result=0, refusal=0,
                                                  ambiguous=0, unconfirmed=1))
        self.assertIsNone(rows[0]['fit'])

    def test_evidence_partition_no_double_count(self):
        def candidate(sha, state):
            return dict(sha=sha, state=state)
        plan = candidate('a', 'совместимый план')
        result = candidate('a', 'проверенный результат')
        refusal = candidate('a', 'проверенный отказ')
        wrong = candidate('x', 'комплект не опознан')
        rows = [dict(fit='a', kits=[plan, wrong]), dict(fit='a', kits=[result]),
                dict(fit='a', kits=[refusal]), dict(fit=None, kits=[plan, candidate('b', plan['state'])]),
                dict(fit=None, kits=[wrong]), dict(fit=None, kits=[])]
        self.assertEqual(c.verification_counts(rows), dict(plan=1, result=1, refusal=1,
                                                            ambiguous=1, unconfirmed=2))

    def test_refusal_has_no_accounting(self):
        stream = io.StringIO()
        with patch.object(c, 'accounting', side_effect=OSError('read')), contextlib.redirect_stdout(stream):
            self.assertEqual(c.main(self.home, [], closed=True), 2)
        out = json.loads(stream.getvalue())
        self.assertNotIn('accounting', out)
        self.assertEqual(out['episodes'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)

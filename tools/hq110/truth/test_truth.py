"""Artificial inputs only. The saved example is checked for inventory, never as evidence."""
from copy import deepcopy
from graphlib import CycleError
from hashlib import sha256
import json
from pathlib import Path
import unittest

from truth import trace, reopened


def note(data, address, field, reader, binding):
    meta = dict(field=field, reader=reader, binding=binding, direct=True,
                independent=True, result='supports')
    data[address] = json.dumps(dict(meta, note=f'Example {reader} {field}')).encode()
    return dict(meta, record=address, digest=sha256(data[address]).hexdigest())


def example():
    fields = {
        'a': {'claim': 'A', 'clear': True, 'sources': ['part/1']},
        'b': {'claim': 'B', 'clear': True, 'depends': ['a']},
        'c': {'claim': 'C', 'clear': True, 'depends': ['a', 'b']},
        'd': {'claim': 'D', 'clear': True, 'sources': ['part/2'], 'readers': ['Л']},
    }
    data, reads = {'part/1': b'one', 'part/2': b'two'}, []
    for field, spec in fields.items():
        binding = trace(fields, data, reads)[field]['binding']
        for reader in spec.get('readers', ['Л', 'С']):
            name = f'note/{reader}/{field}'
            reads.append(note(data, name, field, reader, binding))
    return fields, data, reads


class Tests(unittest.TestCase):
    def setUp(self):
        self.fields, self.data, self.reads = example()
        self.before = self.run_trace()
        self.assertTrue(all(r['state'] == 'documented' for r in self.before.values()))

    def run_trace(self):
        return trace(self.fields, self.data, self.reads)

    def test_changed_fragment_and_rechecks(self):
        self.data['part/1'] = b'new'
        after = self.run_trace()
        self.assertEqual(reopened(self.before, after), ['a', 'b', 'c'])
        self.assertEqual(self.before['d'], after['d'])
        self.assertEqual(after['a']['stale'], 2)
        self.assertIsNone(after['b']['binding'])
        # Новые чтения не восстанавливают зависимые поля заочно.
        for r in self.reads[:2]:
            record = r['record'] + '/new'
            self.reads.append(note(self.data, record, 'a', r['reader'], after['a']['binding']))
        self.assertEqual(reopened(self.before, self.run_trace()), ['b', 'c'])

    def test_relabeling_old_reads_is_not_new_evidence(self):
        self.data['part/1'] = b'new'
        binding = self.run_trace()['a']['binding']
        for r in self.reads[:2]:
            r['binding'] = binding
        self.assertEqual(reopened(self.before, self.run_trace()), ['a', 'b', 'c'])
        self.assertIn('record-content:note/Л/a', self.run_trace()['a']['gaps'])

    def test_address_even_when_bytes_match(self):
        self.data['part/3'] = self.data['part/2']
        self.fields['d']['sources'] = ['part/3']
        self.assertEqual(reopened(self.before, self.run_trace()), ['d'])

    def test_missing_empty_uncertain(self):
        for data in [None, b'', 'first']:
            self.data['part/1'] = data
            self.assertIn('source:part/1', self.run_trace()['a']['gaps'])
        self.data['part/1'] = b'one'
        self.fields['a']['clear'] = False
        self.assertEqual(reopened(self.before, self.run_trace()), ['a', 'b', 'c'])
        self.fields['a'].update(clear=True, claim='[?]')
        self.assertIn('unclear', self.run_trace()['a']['gaps'])

    def test_disagreement_and_independence(self):
        original = deepcopy(self.reads)
        for update in [dict(reader='Л'), dict(independent=False), dict(direct=False),
                       dict(result='conflicts'), dict(result='unclear'),
                       dict(record=self.reads[0]['record'])]:
            self.reads = deepcopy(original)
            self.reads[1].update(update)
            self.assertEqual(reopened(self.before, self.run_trace()), ['a', 'b', 'c'])
        self.reads = original[1:]
        self.assertIn('reading:Л', self.run_trace()['a']['gaps'])

    def test_identical_notes_or_changed_note(self):
        first, second = self.reads[:2]
        self.data[second['record']] = self.data[first['record']]
        second['digest'] = first['digest']
        self.assertIn('shared-record', self.run_trace()['a']['gaps'])
        self.data[second['record']] = b'newer'
        self.assertIn('changed-record:' + second['record'], self.run_trace()['a']['gaps'])

    def test_changed_conclusion_or_graph(self):
        self.fields['b']['claim'] = 'B2'
        self.assertEqual(reopened(self.before, self.run_trace()), ['b', 'c'])
        self.fields['b']['claim'] = 'B'
        self.fields['b']['depends'].append('d')
        self.assertEqual(reopened(self.before, self.run_trace()), ['b', 'c'])

    def test_missing_parent_cycle_and_removal(self):
        self.fields['a']['depends'] = ['c']
        with self.assertRaises(CycleError):
            self.run_trace()
        del self.fields['a']
        self.reads = self.reads[2:]
        self.assertIn('dependency:a', self.run_trace()['b']['gaps'])
        self.assertEqual(reopened(self.before, self.run_trace()), ['a', 'b', 'c'])

    def test_relaxed_requirements_cannot_reuse_old_reads(self):
        self.fields['a']['readers'] = ['Л']
        self.assertIn('reading:Л', self.run_trace()['a']['gaps'])
        for readers in [[], ['Л', 'Л'], ['?']]:
            self.fields['a']['readers'] = readers
            with self.assertRaises(ValueError):
                self.run_trace()

    def test_origin_and_determinism(self):
        self.assertEqual(self.before, trace(self.fields, self.data, reversed(self.reads)))
        self.fields['b']['depends'] = []
        self.assertIn('no-origin', self.run_trace()['b']['gaps'])


class Inventory(unittest.TestCase):
    def test_open_items_only(self):
        doc = json.loads(Path(__file__).with_name('open.json').read_text(encoding='utf-8'))
        self.assertEqual(doc['sha'], '117f20fe4f2e869b50e576a0f89233b77aeb7f91')
        self.assertEqual(set(doc['fields']), {'1738', '157166', '157971', '233770', '234030'})
        for key, field in doc['fields'].items():
            self.assertIsNone(field['claim'])
            self.assertFalse(field['clear'])
            self.assertEqual(field['sources'][0].split('/')[-1], key)
            self.assertTrue(field['note'])


if __name__ == '__main__':
    unittest.main()

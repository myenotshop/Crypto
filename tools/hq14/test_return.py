import unittest,csv,json,hashlib,collections
from return_l1 import build,audit,trace
from skill_evidence import HERE,refs
class Return(unittest.TestCase):
    def test_audit(self):
        result=audit(build())
        self.assertEqual(json.loads(json.dumps(result)),json.loads((HERE/'return_result.json').read_bytes()))
        self.assertEqual(result['correct_by_shortcut']['strict_three_closes'],288)
        self.assertEqual(result['events_by_suffix'],{3:96,7:96,11:96})
    def test_reject(self):
        cases=build(44)
        x,k,i=next(row for row in cases if row[2])
        with self.assertRaises(ValueError):audit([(x,k,i-1)])
        with self.assertRaises(ValueError):audit([(x,k,i)])
        for x,k,i in cases:
            self.assertEqual(trace(x),(k,i))
            self.assertEqual(trace(x,True),('WAIT',None))
    def test_readers(self):
        def read(file):
            with (HERE/file).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
        self.assertEqual(hashlib.sha256((HERE/'text_first.tsv').read_bytes()).hexdigest(),
                         'b569a837697ef43edc7dc273236d5f71d68b04eb0917b6b52a63eb287450ad1e')
        answers=read('text_first.tsv')
        self.assertEqual(len(answers),30)
        for a,b in zip(answers,read('text_peer.tsv'),strict=True):
            self.assertEqual((a['id'],a['conclusion']),(b['id'],b['conclusion']))
            self.assertTrue(refs(b['srt'],range(2324)))
        self.assertEqual(collections.Counter(a['conclusion'] for a in answers),{'А':11,'Б':11,'В':8})

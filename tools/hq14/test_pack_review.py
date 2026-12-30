import csv,json,os,unittest
from pack_review import HERE,ROOT,layer,read,CAPTIONS,reconcile,sha
from review_delta import audit,change,packets

class PackTest(unittest.TestCase):
    def setUp(self):
        self.blocks=read(ROOT,CAPTIONS).strip().split('\n\n')
        with (HERE/'l1_corrections.tsv').open(encoding='utf8') as f:self.rows=list(csv.DictReader(f,delimiter='\t'))

    def test_freeze(self):
        data=json.loads((HERE/'pack_result.json').read_bytes())
        self.assertEqual(data['proposal_sha256'],sha((HERE/'l1_corrections.tsv').read_bytes()))
        self.assertEqual(set(layer(self.rows,self.blocks)),{1233,1645,1647})
        self.assertEqual([x['id'] for x in data['intervals']],list(range(1,138)))
        self.assertFalse(data['accepted'] or data['training'])
        self.assertFalse(any(x['accepted'] for x in data['intervals']))

    def test_reject(self):
        for invalid in [dict(cue='0'),dict(cue='1647'),dict(old='чужая фраза'),dict(proposed='\nлишняя строка')]:
            with self.assertRaises(ValueError):layer([dict(self.rows[0],**invalid)],self.blocks)
        with self.assertRaises(ValueError):layer(self.rows+self.rows,self.blocks)

    def test_restore_context(self):
        payload=list(packets(ROOT))[152][2]
        original={i:(i,*b.split('\n',2)[1:]) for i,b in enumerate(self.blocks,1)}
        new=change(152,payload,{},original)
        self.assertEqual([i for i,_,_ in new['context'][:7]],list(range(957,964)))
        self.assertEqual(payload['context'][0][0],961)
        self.assertEqual(new['lines'],payload['lines'])
        with self.assertRaises(ValueError):change(152,new,{},original)
        with self.assertRaises(ValueError):change(152,payload,{961:('wrong time','abc')},original)

    @unittest.skipUnless(os.getenv('L1_ARCHIVE') and os.getenv('L1_PACK'),'private archives')
    def test_both(self):
        d=reconcile(os.environ['L1_ARCHIVE'],os.environ['L1_PACK'])
        self.assertEqual(d,json.loads((HERE/'pack_result.json').read_bytes()))
        self.assertEqual((d['unique_png'],d['with_png']['union'],d['complete_parts']),(579,63,[280,281,282]))

    @unittest.skipUnless(os.getenv('L1_ARCHIVE'),'private archive')
    def test_delta(self):
        d=audit(os.environ['L1_ARCHIVE'])
        self.assertEqual(d,json.loads((HERE/'delta_result.json').read_bytes()))
        self.assertEqual(d['original_reader_records']['unchanged']+d['original_reader_records']['review'],1507)
        self.assertEqual((d['unchanged_parts'],d['core_cues']),(365,2324))
        self.assertFalse(d['auto_reuse'] or d['training'] or d['editor_run'])

    def test_lag(self):
        try:import scipy, numpy as np
        except ImportError:self.skipTest('requires scipy and numpy')
        from align_audio import align
        rng=np.random.default_rng(30)
        signal=rng.normal(size=5000)
        for delta in [-99,0,17,88]:
            self.assertEqual(align(signal,signal[100+delta:4900+delta]*.5,100)['lag_samples'],delta)
        with self.assertRaises(ValueError):align(signal,np.zeros(4800),100)
        d=json.loads((HERE/'aligned.json').read_bytes())
        self.assertEqual(len(d['windows']),35)
        self.assertTrue(all(x['correlation']>.9999 and x['lag_samples']==0 for x in d['windows']))

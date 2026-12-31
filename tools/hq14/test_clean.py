import csv,json,os,unittest
from paired_l1 import generate,visible,report,witness
from clean_audit import rows,diagnostic,HERE
from checkpoint import read,CAPTIONS

class Clean(unittest.TestCase):
    def test_review(self):
        r=diagnostic(rows())
        self.assertEqual((r['n_rows'],r['visible'],r['closed_count']),(26,392,390))
        self.assertEqual(r['n']['opposite_direction_correct'],24)
        self.assertEqual(json.loads(json.dumps(r)),json.loads((HERE/'clean_result.json').read_bytes()))

    def test_text_refs(self):
        with (HERE/'text_first.tsv').open(encoding='utf8') as f:
            answers=list(csv.DictReader(f,delimiter='\t'))
        srt=read(HERE.parents[1],CAPTIONS).strip().split('\n\n')
        self.assertEqual([int(a['id']) for a in answers],list(range(1,31)))
        for a in answers:
            self.assertIn(a['conclusion'],('А','Б','В'))
            for ref in a['srt'].split(','):
                start,end=map(int,ref.split('-'))
                self.assertTrue(1<=start<=end<=len(srt))
                self.assertTrue(srt[start-1].startswith(str(start)+'\n'))
                self.assertTrue(srt[end-1].startswith(str(end)+'\n'))

    def test_balance(self):
        stats=report(generate())
        self.assertEqual(stats,json.loads((HERE/'paired_result.json').read_bytes()))
        for seed in [0,1,23,47,1226]:
            r=report(generate(seed))
            self.assertEqual((r['sets'],r['contrasts'],r['prefix_checks']),(192,96,4064))
            self.assertEqual(r['best_with_length'],r['always_wait'])
            self.assertEqual(r['best_without_two_fields'],r['always_wait'])

    def test_no_label_or_future(self):
        for x,label in generate():
            y=visible(dict(x,id='target',answer=label,comment='secret'),len(x['bars'])-1)
            self.assertEqual(set(y),{'bars','upper','lower','direction'})
            self.assertEqual(witness(y),'WAIT')
            # A completely different suffix must leave every previously exposed candle intact.
            z=dict(x,bars=x['bars'][:-1]+((2,4,1,3),)*11)
            for k in range(1,len(x['bars'])):self.assertEqual(visible(x,k),visible(z,k))
        for bad in [0,False,1.1,-1,10000]:
            with self.assertRaises(ValueError):visible(x,bad)

    def test_missing_or_wrong(self):
        cases=generate()
        with self.assertRaises(ValueError):report(cases[1:])
        with self.assertRaises(ValueError):report(cases+cases[:1])
        cases[0]=(cases[0][0],'bogus')
        with self.assertRaises(ValueError):report(cases)

class SkillReferences(unittest.TestCase):
    def test_rejected(self):
        from skill_evidence import refs
        for code in ['0-2','2-1','1-3','1-2,2-2']:
            with self.assertRaises(ValueError):refs(code,{1:None,2:None})

    @unittest.skipUnless(os.getenv('L1_ARCHIVE'),'private material required')
    def test_mapping(self):
        from skill_evidence import assemble
        import os
        data=assemble(HERE.parents[1],os.environ['L1_ARCHIVE'])
        self.assertEqual(data,json.loads((HERE/'references.json').read_bytes()))
        self.assertEqual([f['frame'] for card in data['cards'] for f in card['frames'] if not f['inside_cues']],
                         [328255,328660,63960,223985,224239])
        self.assertFalse(data['training'] or data['ready'] or any(c['accepted'] for c in data['cards']))

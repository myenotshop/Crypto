"""No media or model calls. Only prepared transcripts, synthetic examples and frozen exercises."""
import sys, tempfile, unittest, sqlite3, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from enot52 import Practice,here
from lesson import *
from gaps import *
ROOT=Path(sys.argv.pop(1))
SRC=load_inputs(ROOT)
RAW=SRC[SRT]
def srt(*lines):
    return ''.join(f'{i}\n00:00:{i:02},000 --> 00:00:{i:02},990\n{s}\n\n' for i,s in enumerate(lines,1)).encode()
def check(x):
    return observe(parse(x),[1])
class Checks(unittest.TestCase):
    def test_actual_context(self):
        x=observe(parse(RAW),[1233])[1233]
        self.assertEqual(x['state'],'conflict')
        self.assertEqual(set(g['word'] for g in x['guesses']),{'двох','трьох'})
        self.assertTrue(all(g['kind']=='hypothesis' for g in x['guesses']))
    def test_mask_real(self):
        for n,w in [(754,'трьох'),(780,'двох'),(853,'трьох'),(1638,'двох')]:
            rows=parse(RAW);rows[n]['text']=rows[n]['text'].replace(w,'[?]')
            y=observe(rows,[n])[n]
            self.assertIn(w,[a['word'] for a in y['guesses']])
            self.assertTrue(all(n not in g['cues'] for g in y['guesses']))
    def test_no_invention(self):
        y=check(srt('Завжди [?] вихід.','Завжди є вихід.'))[1]
        self.assertEqual(y['state'],'hypothesis')
        self.assertNotIn('author',y)
        self.assertEqual(check(srt('[?]'))[1]['guesses'],[])
    def test_missing_negative(self):
        y=check(srt('Це [?] правильно','Це завжди правильно','Це не правильно'))[1]
        self.assertEqual(y['state'],'conflict')
    def test_questions(self):
        r=parse(srt('Ждём три свечи?','Нет.','Ні, дві.'))
        y=observe(r,[1,2,3]);self.assertEqual(set(y),{1,2})
        self.assertTrue(all(not o['guesses'] for o in y.values()))
    def test_asr(self):
        a=parse(srt('Пробій не рахується.'))
        b=parse(srt('Пробій рахується.'))
        self.assertEqual(observe(a,[1],other=b)[1]['state'],'conflict')
        b[1]['start_ms']+=8
        self.assertEqual(observe(a,[1],other=b)[1]['signals'][0]['kind'],'unmatched_timing')
    def test_receipts(self):
        a=review(SRC);self.assertFalse(a['automatic_rules'])
        self.assertEqual(len(a['evidence']),4)
        self.assertFalse(a['evidence'][1134]['join_question'])
        self.assertEqual(a['observations'][2166]['state'],'conflict')
        self.assertEqual(a['observations'][1494]['state'],'conflict')
        self.assertFalse(a['exam'])
    def test_change(self):
        for name in PINS:
            v=review({**SRC,name:SRC[name]+b'\n'})
            self.assertFalse(v['evidence']);self.assertEqual(v['changed'],[name])
    def test_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'errors.db'
            a=srt('Це [?] правильно','Це завжди правильно')
            with Memory(db) as m:
                self.assertEqual(m.scan('lesson','a',a,[1])[0],1)
            with Memory(db) as m:
                self.assertEqual(m.scan('lesson','a',a,[1])[0],1)
                b=srt('Це [?] правильно','Це не правильно')
                self.assertEqual(m.scan('lesson','a',b,[1])[0],2)
                self.assertEqual(m.pending('lesson','a')['1']['guesses'][0]['word'],'не')
                m.scan('lesson','a',srt('Це правильно'),[1])
                self.assertEqual(m.pending('lesson','a')['1']['state'],'recheck')
                self.assertEqual(len(m.history('lesson','a')[0]),3)
                with self.assertRaises(sqlite3.DatabaseError):m.db.execute('DELETE FROM revisions')
    def test_invalid(self):
        with self.assertRaises(ValueError):parse(srt('1','2').replace(b'2\n00',b'4\n00'))
        with self.assertRaises(ValueError):observe(parse(srt('стоп')),[1],reports={1:['confirmed']})
    def test_integration(self):
        cases=json.loads((here.parent/'skill51/входы.json').read_bytes())
        expected=json.loads((here.parent/'skill51/ответы.json').read_bytes())
        with Memory(':memory:') as m:
            for n,series in cases.items():
                p=Practice(m,ROOT)
                for bar in series:p.step(bar)
                a=p.finish()
                self.assertIsNone(a['author_rule']);self.assertFalse(a['credit'])
                self.assertTrue(a['exercise'] is None or a['exercise']==expected[n])
                if n=='П2':
                    self.assertEqual(a['state'],'abstain')
                    self.assertIn('return_through_level',a['reasons'])
                    self.assertIsNone(a['exercise'])
                if n=='П7':self.assertEqual(a['state'],'abstain')
            self.assertEqual(len(m.history('L1','review-52')[0]),1)
    def test_stale_between_bars(self):
        with Memory(':memory:') as m:
            p=Practice(m,ROOT)
            p.step([2,3,1,2])
            refresh(m,{**SRC,NOTES:b'invalid'})
            self.assertEqual(p.finish()['state'],'source_review_required')
    def test_svet_counterexample(self):
        r=parse(srt('Третя тілом закрилась вище','Третя тілом закрилась вище',
            'Третя [нерозбірливо] закрилась вище','Тобто закрилась?','Да'))
        z=observe(r,range(1,6))
        self.assertEqual(z[3]['guesses'][0]['word'],'тілом')
        self.assertTrue(z[3]['may_hide_negation'] and z[3]['allow_no_match'])
        self.assertFalse(z[3]['can_teach'])
        self.assertEqual(z[5]['possible_questions'],[4])
        self.assertIsNone(z[5]['confirmed_question'])
        self.assertFalse(z[5]['can_teach'])
        self.assertEqual(z[5]['speaker'],'unknown')
    def test_policy(self):
        with Memory(':memory:') as m:
            old=review(SRC);old['policy']='old'
            m.record('L1','review-52',old)
            version,new=refresh(m,SRC)
            self.assertTrue(new['policy_recheck'])
            self.assertEqual(new['evidence'],{})
            self.assertEqual(refresh(m,SRC)[0],version)
    def test_disagreement_blocks_practice(self):
        with Memory(':memory:') as m:
            p=Practice(m,ROOT)
            p.step([2,3,1,2])
            text=parse(RAW)[754]['text']
            self.assertIn('трьох',text)
            altered=RAW.replace(text.encode(),text.replace('трьох','двох').encode())
            m.scan('L1','window-754-754',RAW,[754],other=altered)
            out=p.finish()
            self.assertEqual(out['unresolved_cues'],[754])
            self.assertIsNone(out['exercise'])
            m.scan('L1','window-754-754',RAW,[754])
            self.assertEqual(Practice(m,ROOT).finish()['unresolved_cues'],[754])
    def test_partial_disappearance(self):
        with Memory(':memory:') as m:
            a=srt('Третя [?] закрилась')
            b=srt('Третя не закрилась')
            m.scan('L1','window-1-1',a,[1],other=b)
            m.scan('L1','window-1-1',a,[1])
            z=m.pending('L1','window-1-1')['1']
            self.assertEqual(z['state'],'recheck')
            self.assertEqual(z['removed_signals'],['asr_disagreement'])
    def test_original(self):
        self.assertEqual(SRC,load_inputs(ROOT))
if __name__=='__main__':unittest.main()

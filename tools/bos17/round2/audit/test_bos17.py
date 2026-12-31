"""Synthetic counterexamples for the e1e908c6 BOS pilot. No API calls."""
import json, subprocess, sys, unittest
from pathlib import Path
import hashlib
from verify_bos17 import generate

# All synthetic bars are O,H,L,C. Mirror around 100 without any negative prices.
ABOVE=(107,118,106,117)
HIGHER=(117,125,116,122)
THIRD=(122,125,120,124)
WICK=(107,115,103,108)
REJECT=(117,119,105,107)
GAP=(107,109,101,106)
EQ=(110,113,104,110)
DOJI=(115,119,112,115)
TARGET=(119,130,108,112)
CANCEL=(119,120,89,111)
BOTH=(117,136,85,110)
NEUTRAL=(117,119,115,117)

def mirror(a):
    return [(200-o,200-l,200-h,200-c) for o,h,l,c in a]

def data(progress):
    bars=[(105,107,102,106)]*24+[
        (107,111,105,110), # 24
        (110,130,109,115), # 25 A
        (115,119,104,107),
        (107,108,98,103),  # 27 H
        (103,106,101,105),
        (105,110,104,107), # 29 B
        (107,108,100,103),
        (103,105,94,95), # 31 first close below H
        (95,101,92,93),
        (93,98,89,96),   # 33 CONF, cancellation 89
    ]+progress+[NEUTRAL]*14
    return bars

def select(bars,d=1):
    rows=[(i*60,*x,1) for i,x in enumerate(bars)]
    bal,events=generate(rows,d)
    return [e for e in events if e['A']==(130 if d==1 else -70) and e['B']==(110 if d==1 else -90)]

def record(progress):
    bars=data(progress)
    return select(bars)[0]

EXAMPLES={
    'wick_first':[WICK,WICK,ABOVE,HIGHER,THIRD,TARGET],
    'gap_in_count':[ABOVE,REJECT,GAP,GAP,ABOVE,HIGHER,TARGET],
    'three_consecutive':[ABOVE,HIGHER,THIRD,TARGET],
    'third_returns':[ABOVE,HIGHER,REJECT,GAP,ABOVE,TARGET],
    'both_on_third':[ABOVE,HIGHER,BOTH],
    'two_bodies_on_C1':[REJECT,GAP,ABOVE,HIGHER,THIRD,TARGET],
    'return_then_wait':[ABOVE,REJECT,GAP,GAP,GAP,GAP,ABOVE,HIGHER,THIRD],
    'third_at_equality':[ABOVE,HIGHER,(122,124,106,110),GAP,ABOVE],
    'third_doji':[ABOVE,HIGHER,DOJI,THIRD],
    'cancel_on_second':[ABOVE,CANCEL],
    'target_on_second':[ABOVE,TARGET],
    'doji_start':[DOJI,HIGHER,THIRD,THIRD],
    'C1_at_limit':[WICK]*5+[ABOVE,HIGHER,THIRD,TARGET],
    'C1_too_late':[WICK]*6+[ABOVE,HIGHER,THIRD,TARGET],
    'C1_touched_target':[TARGET,HIGHER,THIRD],
    'C1_touched_stop':[CANCEL,HIGHER,THIRD],
    'C1_touched_both':[BOTH,HIGHER,THIRD],
    'pierce_at_limit':[GAP]*47+[ABOVE,HIGHER,THIRD,TARGET],
    'pierce_too_late':[GAP]*48+[ABOVE,HIGHER,THIRD,TARGET],
    'B_untouched_since_confirm':[GAP]*8+[EQ,ABOVE,HIGHER,THIRD,TARGET],
}

def js_result(path,cases):
    blob=Path(path).read_bytes()
    if hashlib.sha256(blob).hexdigest()!='86d4044acf438b978f9d5a109a540af969e006f81554436804b30a6eb8002a15': raise ValueError('Expected check.cjs at e1e908c6')
    source=blob.decode()
    a=source.index('function protectedTest(')
    b=source.index('function protect(',a)
    js=source[a:b]+"""
const obj=JSON.parse(require('fs').readFileSync(0,'utf8')),out={}
for(const [k,rows] of Object.entries(obj)){
 const data={t:rows.map((x,i)=>i*60),v:rows.map(x=>1)}
 for(const [i,id] of [...'ohlc'].entries())data[id]=rows.map(x=>x[i])
 out[k]=protectedTest(data,'TEST','1m','synthetic').events
}
console.log(JSON.stringify(out))
"""
    return json.loads(subprocess.run(['node','-e',js],input=json.dumps(cases),text=True,capture_output=True,check=True).stdout)

class Tests(unittest.TestCase):
    def test_boundaries(self):
        for key in ['C1_too_late','C1_touched_target','C1_touched_stop','C1_touched_both','pierce_too_late']:
            self.assertFalse(select(data(EXAMPLES[key])),key)
        self.assertEqual(record(EXAMPLES['pierce_at_limit'])['x'],81)
        self.assertEqual(record(EXAMPLES['C1_at_limit'])['j'],39)
        self.assertEqual(record(EXAMPLES['B_untouched_since_confirm'])['x'],42)
    def test_signal_bar(self):
        for key in ['cancel_on_second','target_on_second']:
            z=record(EXAMPLES[key])
            self.assertEqual((z['hits']['two'],z['end']),(1,1))
        y=record(EXAMPLES['both_on_third'])
        self.assertEqual((y['hits']['two'],y['end'],y['term']),(1,2,'both'))
    def test_count(self):
        z=record(EXAMPLES['wick_first'])
        self.assertEqual(z['ids'],(36,37,38))
        self.assertEqual(z['hits']['initialDelay'],2)
        self.assertTrue('late'in z['hits'] and 'spaced'not in z['hits'])
        z=record(EXAMPLES['gap_in_count'])
        self.assertEqual(z['ids'],(34,35,38))
        self.assertTrue('late'in z['hits'] and 'spaced'in z['hits'])
        self.assertNotIn('body',record(EXAMPLES['return_then_wait'])['hits'])
        self.assertTrue('two' in record(EXAMPLES['doji_start'])['hits'])
        self.assertEqual(record(EXAMPLES['third_doji'])['hits']['body'],3)
        self.assertEqual(record(EXAMPLES['third_at_equality'])['hits']['body'],2)
        z=record(EXAMPLES['two_bodies_on_C1'])
        self.assertTrue('twoBodies'not in z['hits'] and z['hits']['preC1two']==0)
        z=record(EXAMPLES['third_returns'])
        self.assertEqual((z['hits']['body'],z['hits']['back'],z['hits']['retry']),(2,2,4))
        self.assertTrue('three'not in z['hits'])
    def test_disallow_retest_before_confirm(self):
        for j in [30,31,32,33]:
            bars=data(EXAMPLES['three_consecutive'])
            o,h,l,c=bars[j]
            bars[j]=(o,110,l,c)
            self.assertFalse(select(bars),j)
    def test_mirror(self):
        for k,pr in EXAMPLES.items():
            z=select(data(pr));x=select(mirror(data(pr)),-1)
            self.assertEqual(len(z),len(x),k)
            for e,f in zip(z,x):
                for key in ('j','x','ids','term','end','hits','held','dist'):
                    self.assertEqual(e[key],f[key],(k,key))
    def test_mutating_future(self):
        # A signal under test is computed by end C2, independently of the next 12 bars.
        for third in [TARGET,CANCEL,BOTH,DOJI,WICK,THIRD]:
            z=record([ABOVE,HIGHER,third])
            self.assertEqual((z['hits']['two'],z['hits']['strong'],z['hits']['twoBodies']),(1,1,1))
    def test_original(self):
        cases={k:data(v) for k,v in EXAMPLES.items()}
        cases.update({'reflected_'+k:mirror(data(v)) for k,v in EXAMPLES.items()})
        js=js_result(path,cases)
        for k,bars in cases.items():
            direction=-1 if k.startswith('reflected_') else 1
            x=[e for e in js[k] if e['direction']==direction]
            y=select(bars,direction)
            self.assertEqual(len(x),len(y),k)
            for j,p in zip(x,y):
                for a,b in [('t','ts'),('when','end'),('terminal','term'),('distance','dist'),('held','held')]:
                    self.assertEqual(j[a],p[b],(k,a))
                self.assertEqual(j['hits'],{key:v for key,v in p['hits'].items() if key in (
                    'two','strong','strong3','three','back','retry','body','twoBodies','now','late')},k)
if __name__=='__main__':
    path=sys.argv.pop(1) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'check.cjs'
    unittest.main(verbosity=2)

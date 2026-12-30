import unittest,json
from measure import check_preview,BASE,projection
from pilot import assess,compare,schedule

def sample(width=1,phase='baseline',model='base'):
    rows=[]
    for j,(s,k,n,h) in enumerate(schedule("A",width,phase)):
        t=(0,1,1,2,3,3,4)[j] if width==2 else j
        rows.append(dict(side=s,stage=k,part=n,input=h,observed_model=model,effort='high',
            status='ok',attempts=1,cache_hit=False,subscription_only=True,fast=False,charged=False,
            quota_block=False,start=t,finish=t+1,output='e'*64))
    return rows

class Offline(unittest.TestCase):
    def test_preview(self):
        p=json.loads((BASE/'mini_linux.json').read_bytes())
        self.assertEqual(check_preview(p)['wins'],4)
        for k,v in [('same_bytes',False),('models',1),('models',False),('sheets',32),
                    ('ordered_digest','0'*64),('frames',127),('runs',p['runs'][1:]),
                    ('runs',p['runs'][::-1][1:]+p['runs'][:1]),('runs',[['A',float('nan')]]+p['runs'][1:]),
                    ('result',dict(p['result'],wins=3))]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                check_preview(dict(p,**{k:v}))
    def test_slots(self):
        for phase in ('baseline','candidate'):
            self.assertEqual(sum(len(schedule(s,1,phase)) for s in 'AB'),14)
    def test_changes(self):
        for k,v in [('input','b'*64),('status','unknown'),('quota_block',True),('charged',True),
                    ('fast',True),('subscription_only',False),('attempts',2),('cache_hit',True),
                    ('side','B'),('observed_model','fallback'),('effort','medium'),('part',281),
                    ('output',''),('finish',0),('start',float('nan'))]:
            rows=sample()
            rows[1][k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):
                assess(rows,'A',1,'baseline','base','high')
    def test_duplicates(self):
        r=sample()
        for rows in (r[:-1],r+r[:1],r[:2]+r[1:2]+r[3:],sample(2)):
            with self.assertRaises(ValueError):
                assess(rows,'A',1,'baseline','base','high')
    def test_barrier(self):
        r=sample(2)
        r[3]['finish']=3.1
        with self.assertRaises(ValueError):
            assess(r,'A',2,'baseline','base','high')
    def test_two(self):
        a=assess(sample(),'A',1,'baseline','base','high')
        b=assess(sample(2,'candidate'),'A',2,'candidate','base','high')
        self.assertEqual(compare(a,b),dict(raw_ratio=1.5,approved=False))
        with self.assertRaises(ValueError):
            compare(a,dict(b,model='other'))
        with self.assertRaises(ValueError):
            assess(sample(),'A',2,'baseline','base','high')
    def test_budget(self):
        self.assertTrue(all(x['slack_with_10pct_slowdown_s']<0 for x in projection()))

class LongSegment(unittest.TestCase):
    def test_early_link(self):
        from long_part import trial
        for n in (3999,4000,4001,102900):
            lost, names=trial(n,[0,n-1])
            self.assertEqual(lost,[] if n<4000 else [0])
            self.assertEqual(names,[(0,0),(0,n-1)])

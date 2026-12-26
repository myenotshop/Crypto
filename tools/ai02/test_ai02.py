"""After-the-fact checks for the open simulation. Never imported by the reader."""
import json
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from enot import decide
from replay import raw, bars, packet, append, open_db, export, encode, answer


def events(out, side):
    return {(v['first'],v['second']):v['state'] for v in out['sides'][side]['comparisons']}


def route(offset=0, overshoot=0):
    highs = [504]*offset+[505,509,512,518,513,509,508,514,517+overshoot,511,520]
    return bars(highs,[482]*len(highs))


def trail(db):
    data=route()
    for t in (9,10,11):
        append(db,'a',packet(data,t,11))
    late=[dict(b,received=12) if b['end']==10 else
          dict(b,received=13) if b['end']==11 else b for b in data]
    for t in (10,11,12,13):
        append(db,'b',packet(late,t,11))
    late[-1]=dict(late[-1],h=514)
    for t in (12,13):
        append(db,'c',packet(late,t,11))
    for name,rows,t,tol,shelf in [
            ('d',raw(7135,12),12,2,True),('e',raw(7135,12),12,2,False),
            ('f',raw(7131,12),12,None,True),('g',raw(7131,12),12,0,True)]:
        append(db,name,packet(rows,t,12,tol,shelf))


class Reader(unittest.TestCase):
    def test_early_breach(self):
        for seed,side,anchor,price in [(6044,'l',9,483),(7136,'h',10,516),(7136,'l',7,483)]:
            result=decide(raw(seed,12),12,12,2)['sides'][side]
            self.assertEqual(result['latest_anchor_breach'],
                             dict(first=anchor,price=price,slot=12,known=12))
            self.assertFalse(result['pending'])
            self.assertNotIn(12,[v['start'] for v in result['groups']])

    def test_new_results(self):
        with (ROOT/'new.jsonl').open() as f:
            saved=[json.loads(line) for line in f]
        self.assertEqual([r['answer']['action'] for r in saved],
                         ['mark']*4+['candidate','no_match'])
        for seed,item in enumerate(saved,7131):
            self.assertEqual(item['input'],packet(raw(seed,12),12,12))
            self.assertEqual(item['answer'],decide(**item['input']))
        self.assertEqual(events(saved[0]['answer'],'h')[7,10],'pair')
        self.assertEqual(events(saved[0]['answer'],'l')[7,9],'crossed')
        self.assertEqual(events(saved[4]['answer'],'l')[6,8],'shelf_candidate')
        self.assertEqual(events(saved[5]['answer'],'l')[4,7],'breached_later')
        self.assertEqual(saved[5]['previous_pair_t'][1],['l',4,7,None])

    def test_ablation(self):
        d=raw(7135,12)
        self.assertEqual(answer(packet(d,12,12))['action'],'candidate')
        off=answer(packet(d,12,12,shelf=False))
        self.assertNotIn((6,8),events(off,'l'))
        self.assertEqual(off['action'],'wait')
        for flag in (True,False):
            self.assertEqual(answer(packet(raw(7131,12),12,12,shelf=flag))['action'],'mark')

    def test_mirror_offset_cross_and_cut(self):
        for offset,reverse,change in product(range(7),(False,True),(0,2)):
            data=route(offset,change)
            if reverse:
                data=[dict(b,h=1000-b['l'],l=1000-b['h'],o=1000-b['o'],c=1000-b['c'])
                      for b in data]
            side='l' if reverse else 'h'
            key=(4+offset,9+offset)
            t=offset+10
            self.assertNotIn(key,events(decide(data,t-1,t+1,2),side))
            out=decide(data,t,t+1,2)
            self.assertEqual(events(out,side)[key],'crossed' if change else 'pair')
            self.assertEqual(out['sides'][side]['comparisons'][0]['known'],t)
            if not change:
                self.assertEqual(events(decide(data,t+1,t+1,2),side)[key],'breached_later')

    def test_unknown_and_tolerance(self):
        for tol in (True,None,2.0,-1,'2'):
            o=decide(route(),10,11,tol)
            self.assertEqual(o['issues'],[['tolerance',None]])
            self.assertEqual(o['action'],'abstain')
            self.assertEqual(len(o['sides']['h']['groups']),2)
        self.assertEqual(events(decide(route(),10,11,0),'h')[4,9],'outside')

    def test_incomplete(self):
        d=route()
        for changes in (dict(final=False),dict(received=None),dict(received=11)):
            rows=d[:5]+[dict(d[5],**changes)]+d[6:]
            out=decide(rows,10,11,2)
            self.assertEqual(out['issues'],[['missing',[6]]])
            self.assertEqual(out['sides'],{})
        for extra in (dict(d[5]),dict(d[5],h=522),dict(d[5],stream='x'),
                      dict(d[5],final='true'),dict(d[5],end=6.0),dict(d[5],label='pair'),
                      dict(d[5],o=0),dict(d[5],received=4)):
            self.assertEqual(decide(d+[extra],10,11,2)['action'],'abstain')

    def test_no_future(self):
        for seed,t in product(range(7000,7100),range(1,12)):
            d=raw(seed,12)
            prefix=decide(d[:t],t,12,2)
            self.assertEqual(decide(d[::-1],t,12,2),prefix)
            changed=d[:t]+[dict(b,h=None,final='bad',end=1) for b in d[t:]]
            self.assertEqual(decide(changed,t,12,2),prefix)
            self.assertEqual(packet(changed,t,12),packet(d[:t],t,12))
        d=route()
        # Deliberately bypassing the clock by one bar must change the actual claim.
        self.assertNotEqual(decide(d,9,11,2)['action'],decide(d,10,11,2)['action'])
        late=dict(d[4],received=12,h=555)
        self.assertEqual(decide(d+[late],11,11,2),decide(d,11,11,2))
        self.assertEqual(decide(d+[late],12,11,2)['action'],'abstain')

    def test_real_history(self):
        db=open_db(':memory:')
        trail(db)
        entries=[json.loads(line) for line in export(db).splitlines()]
        self.assertEqual([r['answer']['action'] for r in entries[:9]],
            ['wait','mark','no_match','abstain','abstain','abstain','no_match','abstain','mark'])
        self.assertEqual(entries[2]['previous_pair_t'],[['h',4,9,10]])
        self.assertEqual(entries[6]['previous_pair_t'],[['h',4,9,None]])
        self.assertEqual(entries[5]['answer']['issues'],[['missing',[11]]])
        self.assertEqual(entries[8]['answer']['complete_at'],13)
        self.assertEqual(entries[8]['answer']['sides']['h']['comparisons'][0]['known'],12)

    def test_no_rewrite(self):
        db=open_db(':memory:')
        append(db,'a',packet(route(),10,11))
        original=export(db)
        for d,t in [(route(),10),(route(),9),(route(0,2),11)]:
            with self.assertRaises(ValueError):
                append(db,'a',packet(d,t,11))
        self.assertEqual(export(db),original)

    def test_oracle_separate_enumeration(self):
        # Enumerate all interior spans, not runs of equal values. Fixed tolerance 2.
        for seed,field in product(range(6041,7041),'hl'):
            d=raw(seed,12)
            sign=1 if field=='h' else -1
            x=[sign*b[field] for b in d]
            expected={}
            strict=[]
            for j in range(1,11):
                for i in range(1,j+1):
                    if not (x[i-1]<x[i]>x[j+1] and len(set(x[i:j+1]))==1):
                        continue
                    if strict:
                        a=strict[-1]
                        state='pair' if i==j else 'shelf_candidate'
                        if max(x[a+1:j+2])>x[a]:
                            state='crossed'
                        elif x[a]-x[i]>2:
                            state='outside'
                        elif max(x[j+2:],default=0 if sign==1 else -1000)>x[a]:
                            state='breached_later'
                        expected[a+1,i+1]=state
                    if i==j:
                        strict.append(i)
            self.assertEqual(events(decide(d,12,12,2),field),expected)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='trail':
        db=open_db(sys.argv[2])
        trail(db)
        sys.stdout.write(export(db))
    else:
        unittest.main()

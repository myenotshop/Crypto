"""Independent acceptance cases for SCR-005. Synthetic data only."""
import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch

import check2
import loader
import path6h as p
import run
import test_path6h as fixture

T = fixture.T0
M, D = p.MIN, p.DAY


class Safety(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = self.root/'cfg.json'
        self.args = dict(start='2025-10-02', end='2025-10-02', stop_pct='1',
                         fee_pct_per_side='0.04', min_effect_pp=5, by='test', date='2026-12-24')

    def make(self,**kw):
        self.cfg.write_text(json.dumps({'approved':self.args|kw}))
        return loader.Loader(self.root,self.cfg,lambda url:self.fail('unexpected network'))

    def calc(self, obj):
        with patch.object(loader,'Loader',return_value=obj), contextlib.redirect_stdout(io.StringIO()):
            return run.main(['calc',str(self.root)])

    def test_reversed_adjacent_dates(self):
        with self.assertRaises(loader.Refused):
            loader.plan(date(2025,10,2),date(2025,10,1))

    def test_bad_params(self):
        for field, value in [('min_effect_pp',True),('min_effect_pp',101),('by',' '),
                             ('date','2026-02-30'),('stop_pct','-1'),('fee_pct_per_side','inf'),
                             ('fee_pct_per_side','-0.04'),('stop_pct','100')]:
            with self.subTest(field=field), self.assertRaises(loader.Refused):
                self.make(**{field:value})

    def test_calc_cannot_request_listing(self):
        with self.assertRaises(loader.Refused):
            self.calc(self.make())

    def test_symbol_lock(self):
        names=['AUSDT','BUSDT']
        f=self.root/'symbols.json'
        loader.save_json(f,names)
        with self.assertRaises(loader.Refused):
            self.make().universe()
        self.make().freeze(names)
        self.assertEqual(self.make().universe(),names)
        with self.assertRaises(loader.Refused):
            self.make(start='2025-09-02',end='2025-09-03').universe()
        loader.save_json(f,['AUSDT'])
        with self.assertRaises(loader.Refused):
            self.make().universe()

    def test_duplicates(self):
        for row in [[], ['AUSDT','AUSDT'],['AUSDC'],['BUSDT','AUSDT']]:
            with self.assertRaises(ValueError):
                loader.valid_symbols(row)
        self.assertEqual(loader.valid_symbols(['1TESTUSDT','测试USDT']),['1TESTUSDT','测试USDT'])

    def test_manifest_and_mismatch_do_not_replace_good_result(self):
        obj=self.make()
        names=['AUSDT']
        obj.freeze(names)
        loader.save_json(self.root/'symbols.json',names)
        manifest={f'AUSDT-1m-{label}.zip':None for _,label,_,_ in obj.files}
        loader.save_json(self.root/'manifest.json',manifest|{'EXTRA.zip':None})
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.calc(obj)
        loader.save_json(self.root/'manifest.json',manifest)
        out=self.root/'result.json'
        out.write_text('previous')
        with patch.object(check2,'compare',return_value=['test']):
            self.assertEqual(self.calc(obj),1)
        self.assertEqual(out.read_text(),'previous')
        self.assertTrue((self.root/'mismatch.json').exists())


class Maths(unittest.TestCase):
    def test_clipped_background_positive(self):
        b=fixture.bars(fixture.flat(before=3200,after=400))
        st={t:'low_5m' for t in range(T-D,T+D,p.M5)}
        st[T-D+10*M]='active'
        self.assertEqual(p.classify_move(b,st,T+15*M,T+30*M),('none',None))
        self.assertEqual(p.classify_move(b,st,T+60*M,T+75*M),('none',True))

    def test_matched_denominators(self):
        samples=[dict(group=g,background=bg,way='up') for g,bg in
                 [('before',None),('before',False),('during',True),('none',False),('unknown',True)]]
        x=p.moves_summary(samples)['up']
        self.assertEqual((x['before'],x['before_matched'],x['background_known'],x['matched_diff_pp']),
                         (2,1,3,0))
        self.assertIsNone(p.moves_summary(samples)['down']['matched_diff_pp'])

    def test_equally_weighted_events_not_individual_controls(self):
        # One signal against 5 controls (one hit), one against 1 (one hit), one unpaired.
        a,b,c=(fixture.setup(high='100.4') for _ in range(3))
        fixture.bar(a,12,h='103')
        pa,pb,pc=[p.outcome(fixture.bars(rows),T,F(1),F('0.04')) for rows in (a,b,c)]
        events=[dict(T=T,path=pa,controls=list('ABCDE'),diff=F(4,5)),
                dict(T=T+D,path=pb,controls=['A'],diff=F(-1)),
                dict(T=T+2*D,path=pc,controls=[],diff=None)]
        x=p.summary(events,5,True)
        self.assertEqual((x['paired_touch_pct'],x['control_touch_pct'],x['effect_pp']),(50,60,-10))
        self.assertEqual(x['verdict'],'не решено')

    def test_fees_and_gap_fill(self):
        rows=fixture.flat()
        rows[T+2*M]=('97','98','96','97','100000')
        x=p.outcome(fixture.bars(rows),T,F(1),F('0.04'))
        self.assertEqual(x['long']['net'],F('-3.0788'))
        self.assertEqual(x['short']['net'],F('2.9212'))
        self.assertEqual(x['down3'],2)
        rows[T+2*M]=('103','104','102','103','100000')
        x=p.outcome(fixture.bars(rows),T,F(1),F('0.04'))
        self.assertEqual(x['short']['net'],F('-3.0812'))
        self.assertEqual(x['long']['net'],F('2.9188'))

    def test_entry_delay_and_window_over_midnight(self):
        t=T+D-p.M5
        for offset,expected in [(0,None),(1,1),(360,360),(361,None)]:
            rows=fixture.flat(T=t,after=365)
            rows[t+offset*M]=('100','103','100','100','1')
            x=p.outcome(fixture.bars(rows),t,F(1),F('0.04'))
            self.assertEqual(x['up3'],expected)
            self.assertEqual(x['long']['minute'],expected)
            self.assertEqual(x['short']['minute'],expected)

    def test_known_first_signal_shared_pause(self):
        x=[(T,'active'),(T+5*M,'narrow_range'),(T+360*M,'narrow_range')]
        self.assertEqual(p.without_repeats(x),x[::2])

    def test_whole_utc_days_zero(self):
        rows=[(0,F(1,3)),(1,F(-1,2)),(2,F(1,6))]
        self.assertEqual(p.bootstrap(rows)[0],0)

    def test_no_control_data_kept_distinct(self):
        a=fixture.setup(high='100.4')
        b=fixture.setup(base='60000',high='100.4')
        del b[T+360*M]
        x=p.run(['A','B'],lambda s: fixture.bars(a if s=='A' else b),T,T+p.M5,F(1),F('0.04'),5)
        self.assertEqual(x['events'][0]['control_hits'],[None])
        self.assertEqual(x['groups']['narrow_range']['pairs'],0)
        self.assertNotIn('effect_pp',x['groups']['narrow_range'])


class Reverse(unittest.TestCase):
    def test_three_methods_cross_gaps_and_pruning(self):
        # 900 flat minutes force heap compaction. Later include ties, gaps, invalid records.
        raw=fixture.flat(after=2200)
        for i in (901, 925, 1131, 1803, 2199):
            fixture.bar(raw,i,h='103',l='97' if i%3==0 else '100')
        del raw[T+924*M]
        raw[T+1130*M]=('100','99','100','100','1000')
        rows={t:check2.parse(r) for t,r in raw.items()}
        gold=check2.moves_of(rows,T,T+2200*M)
        self.assertEqual([((s-T)//M,(m-T)//M,w) for s,m,w in gold],[(900,901,'up'), (1131,1132,'up'), (1802,1803,'unclear'), (2198,2199,'unclear')])
        self.assertEqual(check2.moves_heap(rows,T,T+2200*M),gold)
        self.assertEqual(p.find_moves(fixture.bars(raw),T,T+2200*M),gold)

    def test_detect_mismatched_background_and_controls(self):
        raw={'A':fixture.setup(high='100.4'),'B':fixture.setup(high='100.4',base='60000')}
        fixture.bar(raw['A'],10,h='103')
        a=p.run(raw,lambda s:fixture.bars(raw[s]),T,T+15*M,F(1),F('0.04'),5)
        b=check2.recompute(raw,raw.get,T,T+15*M,F(1),F('0.04'))
        self.assertEqual(check2.compare(a,b),[])
        a['moves'][0]['background']=True
        a['events'][0]['control_hits']=[True]
        self.assertEqual(len(check2.compare(a,b)),2)

    def test_zero_median_with_turnover(self):
        for val,exp in [('12000000','unknown'),('10','low_24h')]:
            raw=fixture.setup(base='0',day='12000000')
            raw[T-D]=('100','100','100','100',val)
            fixture.bar(raw,2,h='103')
            a=p.run(['A'],lambda s:fixture.bars(raw),T,T+5*M,F(1),F('0.04'),5)
            b=check2.recompute(['A'],lambda s:raw,T,T+5*M,F(1),F('0.04'))
            self.assertEqual(a['moves'][0]['group'],exp)
            self.assertEqual(check2.compare(a,b),[])


class Diagnostics(unittest.TestCase):
    def test_drop_stress_and_carry_in(self):
        import diagnostics
        start=loader.day_ms(date(2025,10,10))
        def event(t,hit):
            return dict(status='narrow_range',T=t,symbol='X',path={'touched':hit},
                        controls=['A','B','C'],control_hits=[True,False,None],
                        control_recent_signal=[True,False,False], diff=int(hit)-F(1,2))
        rows=[event(start-2*D,True),event(start-2*M,False),event(start,True),
              event(start+D,False),event(start+2*D,True)]
        r=dict(events=rows,groups={'narrow_range':dict(pairs=5,days=5,effect_pp=10)})
        out=diagnostics.diagnostics(r)
        self.assertEqual(out['exclude_stress_windows'],dict(n=2,pp=50))
        self.assertEqual(out['no_recent_signal'],dict(n=5,pp=60))
        self.assertEqual(out['complete_controls'],dict(n=0,pp=None))
        self.assertEqual(out['days']['2025-10-10']['without_pp'],0)
        self.assertEqual(out['unknown_slots'],5)
        self.assertEqual(out['recent_slots'],5)
        rows[-1]['diff']=0
        with self.assertRaises(ValueError):
            diagnostics.diagnostics(r)

    def test_recent_control_and_shared_cooldown(self):
        data={'A':fixture.setup(high='100.4',base='60000'),
              'B':fixture.setup(high='100.4',base='60000')}
        for name in data:
            row=data[name]
            for t in range(T-D,T+380*M,M):
                row[t]=('100','100','100','100','20000')
        for t in range(T-5*M,T,M):
            data['B'][t]=('100','101','100','100','40000')
        for t in range(T,T+5*M,M):
            data['A'][t]=('100','100','100','100','40000')
        for t in range(T+5*M,T+10*M,M):
            data['B'][t]=('100','100','100','100','40000')
        result=p.run(data,lambda s:fixture.bars(data[s]),T,T+15*M,F(1),F('0.04'),5)
        self.assertEqual(result['events'][1]['control_recent_signal'],[True])
        self.assertEqual(result['suppressed_by'],{'active->narrow_range':1})
        self.assertEqual(len(result['events']),2)

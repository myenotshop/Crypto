"""Регрессии приёмки и правила связи. Кандидат нигде не считается подтверждением."""
import copy,tempfile,unittest
from pathlib import Path
from kit import World,EMPTY,build,cue,review
import engine,links,sequence,readers
from video_memory import clean

ETH=dict(EMPTY,symbol='ETHUSDT',tf='M15',labels=['FVG 3120'],change='')
BTC=dict(EMPTY,symbol='BTCUSDT',tf='M15',labels=['FVG 3120'],change='')
TALK=dict(symbols=['ETHUSDT'],tf='M15',labels=['FVG 3120'],change='')

def lesson(charts,speech,times,cues,**kw):
    with tempfile.TemporaryDirectory() as d:
        folder,meta=build(Path(d),times,cues,**kw)
        world=World(charts,speech)
        answers,_=review(folder,meta,world)
        for r in answers.values():assert r['ok'],r['text']
        return links.combine(meta,{n:r['links'] for n,r in answers.items()}),world,answers,meta

class Sync(unittest.TestCase):
    def test_future_frame_is_never_chosen(self):
        rows=[(t,0.) for t in (0,.04,.08,1.60,1.64,1.68)]
        c=cue(1,1130,1320)
        picks=engine.choose(rows,[c])
        self.assertEqual(c['frame'],2)
        self.assertEqual(c['screen'],[2,2])
        self.assertEqual(c['age_ms'],1050)
        self.assertNotIn(3,picks)
    def test_cue_before_first_frame_has_no_picture(self):
        c=cue(1,0,400)
        engine.choose([(1.,0.),(2.,0.)],[c])
        self.assertIsNone(c['frame'])
        self.assertIsNone(c['screen'])
        with tempfile.TemporaryDirectory() as d:
            engine.lesson(Path(d),dict(title='x',count=2,note='',cues=[c],picks=[dict(i=0,t=1.),dict(i=1,t=2.)]))
            self.assertIn('на экране ещё нет кадра',(Path(d)/'index.html').read_text(encoding='utf8'))
    def test_long_phrase_is_main_in_every_part_it_sounds(self):
        for mode in ('native','all','study'):
            times=[i/10 for i in range(25)]
            meta=dict(mode=mode,count=25,picks=[dict(i=i,t=t,change=0.) for i,t in enumerate(times)],cues=[cue(1,750,2150)])
            with tempfile.TemporaryDirectory() as d:
                (Path(d)/'timeline.csv').write_text('h\n'+''.join(f'{i},{t},0\n' for i,t in enumerate(times)))
                blocks=sequence.plan(Path(d),meta)
            heard=[[c['number'] for c in b['lines']+b['sounding']] for b in blocks]
            if mode=='study':self.assertEqual(heard,[[1]])
            else:
                self.assertEqual(heard,[[1],[1],[1],[]])
                # Счёт реплик для записи Штаба не удваивается.
                self.assertEqual([len(b['lines']) for b in blocks],[1,0,0,0])
                self.assertTrue(all(1 not in [x[0] for x in b['context']] for b in blocks[1:3]))
    def test_reader_must_account_for_carried_phrase(self):
        times=[i/10 for i in range(25)]
        with tempfile.TemporaryDirectory() as d:
            folder,meta=build(Path(d),times,[cue(1,750,2150)],mode='native')
            world=World({i:ETH for i in range(25)},{1:TALK})
            answers,_=review(folder,meta,world)
            self.assertTrue(all(r['ok'] for r in answers.values()))
            sent=[p for c in world.calls if c['stage']=='native' and c['side']=='A' for p in c['body']['parts']]
            self.assertEqual([[x[0] for x in p['lines']+p['sounding']] for p in sorted(sent,key=lambda p:p['first'])],[[1],[1],[1],[]])
            self.assertEqual([c['lines'] for c in answers['Codex']['links']],[[1],[1],[1]])

class Meaning(unittest.TestCase):
    """Кадр раз в секунду, части по 48 кадров."""
    times=[float(i) for i in range(120)]
    def test_chart_forty_seconds_later_in_another_part(self):
        cues=[cue(1,30000,33000,'зараз покажу FVG 3120 на ефірі'),cue(2,70000,72000,'далі')]
        book,world,_,_=lesson({i:ETH for i in range(73,80)},{1:TALK},self.times,cues)
        c=book['claims']['Codex'][0]
        x=c['links'][0]
        self.assertEqual(book['cues'][0]['status'],'confirmed')
        self.assertEqual((x['relation'],x['status']),('later','confirmed'))
        self.assertGreaterEqual(x['offset_ms'],40000)
        # Факт показа хранится отдельно: во время слов на экране были другие кадры.
        self.assertEqual(book['cues'][0]['screen'],[30,32])
        self.assertTrue(all(f>32 for f,_ in x['frames']))
        self.assertTrue(book['complete'])
    def test_explanation_after_chart_is_closed(self):
        cues=[cue(1,5000,7000,'дивіться'),cue(2,80000,83000,'на тому ефірі був FVG 3120')]
        book,_,_,_=lesson({i:ETH for i in range(10,20)},{2:TALK},self.times,cues)
        x=book['claims']['Claude Code'][0]['links'][0]
        self.assertEqual((x['relation'],x['status']),('earlier','confirmed'))
        self.assertLess(x['offset_ms'],-60000)
    def test_lookalike_of_another_instrument_is_refuted(self):
        cues=[cue(1,30000,33000,'FVG 3120 на ефірі')]
        book,world,_,_=lesson({i:BTC for i in range(28,40)},{1:TALK},self.times,cues)
        c=book['claims']['Codex'][0]
        self.assertEqual(c['links'][0]['status'],'refuted')      # был кандидатом: та же подпись и то же время
        self.assertEqual(c['status'],'not_shown')
        self.assertEqual(c['text'],'о графике')                  # описание не потеряно
        self.assertEqual(book['cues'][0]['status'],'not_shown')
        self.assertIn('Реплики без найденного изображения: 1',links.brief(book))
    def test_right_chart_wins_over_nearer_lookalike(self):
        charts={**{i:BTC for i in range(28,40)},**{i:ETH for i in range(100,110)}}
        book,_,_,_=lesson(charts,{1:TALK},self.times,[cue(1,30000,33000)])
        good=[x for x in book['claims']['Codex'][0]['links'] if x['status']=='confirmed']
        self.assertTrue(good and all(100<=f<110 for x in good for f,_ in x['frames']))
    def test_no_evidence_is_listed_not_guessed(self):
        book,world,_,_=lesson({},{1:TALK},self.times,[cue(1,30000,33000)])
        c=book['claims']['Codex'][0]
        self.assertEqual((c['status'],c['links']),('not_shown',[]))
        self.assertEqual(world.count('link'),0)
        self.assertEqual(book['cues'][0]['screen'],[30,32])      # ближайший кадр известен, но связью не стал
    def test_many_to_many(self):
        charts={**{i:ETH for i in range(10,15)},**{i:dict(ETH) for i in range(90,95)}}
        book,_,_,_=lesson(charts,{1:TALK,2:TALK},self.times,[cue(1,30000,33000),cue(2,60000,61000)])
        for c in book['claims']['Codex']:
            self.assertEqual({x['relation'] for x in c['links'] if x['status']=='confirmed'},{'earlier','later'})
    def test_far_showing_is_not_crowded_out_by_split_near_views(self):
        # Каждый кадр ближнего графика описан отдельным отрезком с разной подписью изменения.
        near={i:dict(ETH,change=f'шаг {i}') for i in range(35,45)}
        book,_,_,_=lesson({**{i:ETH for i in range(3,6)},**near},{1:TALK},self.times,[cue(1,30000,33000)])
        c=book['claims']['Codex'][0]
        self.assertEqual({x['relation'] for x in c['links'] if x['status']=='confirmed'},{'earlier','later'})
        self.assertTrue(c['unchecked'])          # остаток виден, а не потерян
    def test_one_showing_across_part_border(self):
        views=[dict(ETH,id='1.1',frames=[46,47]),dict(ETH,id='2.1',frames=[48,49]),dict(ETH,id='2.2',frames=[60])]
        self.assertEqual([v['frames'] for v in links.joined(views,range(120))],[[46,47,48,49],[60]])
    def test_spoken_number_differs_and_is_corrected_later(self):
        # Учебный аналог случая 3.2: сказано 0.75, на экране 0.705, поправка звучит в другой части.
        chart=dict(EMPTY,symbol='EURUSD',labels=['середина 0.705'])
        said=lambda x:dict(symbols=['EURUSD'],labels=['середина '+x])
        book,_,_,_=lesson({i:chart for i in range(28,36)},{1:said('0.75'),2:said('0.705')},self.times,
                          [cue(1,30000,33000,'середина 0.75'),cue(2,80000,83000,'не 0.75, а 0.705')])
        first,second=book['claims']['Codex']
        self.assertNotIn('confirmed',[x['status'] for x in first['links']])
        self.assertEqual((second['status'],second['links'][0]['relation']),('confirmed','earlier'))
        self.assertEqual(first['labels'],['середина 0.75'])       # сказанное не исправлено молча
    def test_silent_frames_are_listed(self):
        book,_,_,_=lesson({},{},self.times,[cue(1,30000,33000)])
        self.assertEqual([(x['first'],x['last']) for x in book['no_speech']],[(0,29),(33,119)])

class Verdict(unittest.TestCase):
    base=dict(id='1.1',lines=[1],text='т',symbols=['ETHUSDT'],tf='M15',labels=['FVG 3120'],change='пробой вверх 3120',frames=[])
    good=dict(verdict='confirmed',frames=[5],symbol='ETHUSDT.P',tf='15m',labels=['FVG 3120'],change='цена ушла вверх через 3120',against='')
    def check(self,want,claim=(),**answer):
        r=links.judge(dict(self.base,**dict(claim)),[4,5],dict(self.good,**answer),clean)
        self.assertEqual(r['status'],want,r['why'])
    def test_full_evidence(self):self.check('confirmed')
    def test_wrong_instrument(self):self.check('refuted',symbol='BTCUSDT')
    def test_unread_instrument(self):self.check('unclear',symbol='')
    def test_wrong_timeframe(self):self.check('refuted',tf='H1')
    def test_unread_timeframe(self):self.check('unclear',tf='')
    def test_opposite_change(self):self.check('refuted',change='цена ушла вниз от 3120')
    def test_negation(self):self.check('unclear',change='вверх 3120 не пробили')
    def test_other_number(self):self.check('unclear',change='цена ушла вверх через 3480')
    def test_change_not_seen(self):self.check('unclear',change='')
    def test_contradiction_named_by_reader(self):self.check('unclear',against='на кадре другой уровень')
    def test_no_frame(self):self.check('unclear',frames=[])
    def test_general_features_prove_only_a_general_statement(self):
        plain=dict(labels=[],change='')
        self.check('confirmed',dict(plain,text='дивимося ETHUSDT на M15'))
        self.check('refuted',dict(plain,text='дивимося ETHUSDT на M15'),symbol='BTCUSDT')
        self.check('unclear',dict(plain,text='дивимося ETHUSDT на M15'),tf='')
        self.check('unclear',dict(plain,text='ETHUSDT на M15 біля 3120'))         # сказано больше, чем прочитано
        self.check('unclear',dict(plain,text='ціна не дійшла до зони',symbols=[],tf=''))
    def test_same_name_other_number(self):
        self.check('unclear',dict(labels=['FVG','3120'],change=''),labels=['FVG','0.5310'],change='')
        self.check('unclear',dict(labels=['FVG','3120']),labels=['FVG 0.5310'])
    def test_foreign_frame_rejected(self):
        with self.assertRaises(ValueError):links.judge(self.base,[4,5],dict(self.good,frames=[6]),clean)
    def test_names(self):
        same=links.same_symbol
        self.assertTrue(same('биткоин','BINANCE:BTCUSDT.P') and same('ETH/USDT','ethusdt'))
        self.assertIs(same('BTCUSDT','BTCUSD'),False)
        self.assertIs(same('BTC','BTC.D'),False)
        self.assertIsNone(same('фунт','GBPUSD'))
        self.assertTrue(links.same_tf('М15','15') and links.same_tf('4H','H4') and links.same_tf('дневка','1D'))
        self.assertIs(links.same_tf('M15','H1'),False)
        self.assertEqual(links.shared(['3 120,5'],['3120.5']),['3 120,5'])
        self.assertEqual(links.shared(['312'],['3120']),[])

    def test_evidence_only_from_cited_frames(self):
        rows=[dict(frame=4,symbol='BTCUSDT',tf='M15',labels=['3120']),dict(frame=5,symbol='ETHUSDT',tf='M15',labels=[])]
        self.assertEqual(links.reading(rows,[5]),dict(symbol='ETHUSDT',tf='M15',labels=[]))
        self.assertEqual(links.reading(rows,[4,5])['symbol'],'')      # кадры спорят, инструмент не подтверждён

class Evidence(unittest.TestCase):
    def test_frame_near_the_words_is_checked(self):
        view=dict(frames=list(range(7,32)))
        self.assertEqual(links.sample(dict(frames=[]),view,20),[20,31])
        self.assertEqual(links.sample(dict(frames=[9,10,11]),view,20),[9,20])
        self.assertEqual(links.sample(dict(frames=[9,10]),view,9),[9,10])
    def test_other_instrument_refutes_without_cited_frame(self):
        # Настоящий ответ: про DOGEUSDT модель сказала unclear и не назвала кадр, хотя прочитала EURUSD.
        claim=dict(id='3.7',lines=[1],text='т',symbols=['DOGEUSDT'],tf='',labels=['0.1234'],change='',frames=[])
        raw=dict(seen=[dict(frame=96,symbol='EURUSD',tf='H4',labels=[])],checks=[['3.7','3.1','unclear',[],'','']])
        r=readers.Reader.judged(None,('x',claim,[('3.1',[96])]),raw)['3.7','3.1']
        self.assertEqual((r['status'],r['frames']),('refuted',[]))
        raw=dict(seen=[dict(frame=96,symbol='DOGEUSDT',tf='H4',labels=['0.1234'])],checks=[['3.7','3.1','confirmed',[],'','']])
        self.assertEqual(readers.Reader.judged(None,('x',claim,[('3.1',[96])]),raw)['3.7','3.1']['status'],'unclear')

class RealReply(unittest.TestCase):
    """real_window.json — настоящий ответ Claude Code на синтетический фрагмент из measure.py.
    Чтение кадров при сверке здесь имитировано по известной истине."""
    def test_real_window_is_accounted_and_linked(self):
        import json,measure as m
        ts,cues=m.times(),m.cues()
        for c in cues:c.update(links.sync(ts,c))
        claims,views,heard=[],[],[]
        for n,p in enumerate(json.loads((Path(__file__).parent/'real_window.json').read_text(encoding='utf8'))['parts'],1):
            lines=[c['number'] for c in cues if ts[p['first']]*1000<c['end_ms'] and (p['last']==191 or c['start_ms']<ts[p['last']+1]*1000)]
            v=links.inventory(p,lines,list(range(p['first'],p['last']+1)),clean)
            heard+=lines
            claims+=[dict(c,id=f'{n}.{k}') for k,c in enumerate(v['claims'])]
            views+=[dict(x,id=f'{n}.{k}') for k,x in enumerate(v['views'])]
        self.assertEqual(set(heard),set(range(1,94)))
        queue=links.propose(claims,views,cues,ts)
        where,answers={v['id']:v for v in views},{}
        def seen(f):
            s,tf,name,level=m.CHARTS[m.chart(ts[f])]
            return dict(frame=f,symbol=s,tf=tf,labels=[f'{name} {level}'] if ts[f]%40>8 else [])
        for c in claims:
            for v in (v for w in queue[c['id']] for v in w):
                fs=links.sample(c,where[v])
                r=links.reading([seen(f) for f in fs],fs)
                ok=all(x in ' '.join(r['labels']) for x in c['labels']) and (not c['symbols'] or r['symbol'] in c['symbols'])
                answers[c['id'],v]=links.judge(c,fs,dict(r,verdict='confirmed' if ok else 'refuted',frames=fs,change=c['change'] if ok else '',against=''),clean)
        for c in links.settle(claims,views,queue,answers,cues,ts):
            named=c['symbols'] or c['tf'] or c['labels'] or c['change']
            want='not_shown' if 'DOGEUSDT' in c['symbols'] else 'confirmed' if named else 'ambiguous'
            self.assertEqual(c['status'],want,c)
            for x in c['links']:
                if x['status']=='confirmed' and c['labels']:
                    self.assertTrue(all(any(l in y for y in seen(f)['labels']) for f,_ in x['frames'] for l in c['labels']),c)

class Search(unittest.TestCase):
    def setup(self,n):
        claim=dict(id='1.1',lines=[1],text='т',symbols=['ETHUSDT'],tf='',labels=['777'],change='',frames=[])
        views=[dict(EMPTY,id=f'v{i}',symbol='ETHUSDT',frames=[i]) for i in range(n)]
        c=cue(1,0,1000);c['screen']=None
        return claim,views,c,{i:float(i) for i in range(n)}
    def test_all_weak_candidates_are_reached_and_overflow_is_reported(self):
        claim,views,c,times=self.setup(200)
        waves=links.propose([claim],views,[c],times)['1.1']
        self.assertEqual(sorted(v for w in waves for v in w),sorted(v['id'] for v in views))
        checked=[v for w in waves[:-1] for v in w]
        self.assertEqual((len(checked),len(waves[-1])),(128,72))
        no=dict(status='refuted',why='',frames=[],symbol='',tf='',labels=[],change='',against='')
        r=links.settle([claim],views,{'1.1':waves},{('1.1',v):no for v in checked},[c],times)[0]
        self.assertEqual((r['status'],len(r['unchecked'])),('ambiguous',72))
        r=links.settle([claim],views,{'1.1':waves},{('1.1',v['id']):no for v in views},[c],times)[0]
        self.assertEqual(r['status'],'not_shown')

class Books(unittest.TestCase):
    def claim(self,status,frame=1,symbol='ETHUSDT',**kw):
        x=dict(status='confirmed',symbol=symbol,tf='',labels=['a1b'],frames=[[frame,0]])
        return dict(id='1.1',lines=[1],status=status,links=[x] if status=='confirmed' else [],**kw)
    def book(self,a,b,**meta):
        c=cue(1,0,1000)
        c['screen']=[0,1]
        return links.combine(dict(picks=[dict(i=0,t=0.),dict(i=1,t=1.)],cues=[c],**meta),{'Codex':a,'Claude Code':b})
    def test_states(self):
        ok,no,maybe=self.claim('confirmed'),self.claim('not_shown'),self.claim('ambiguous')
        for a,b,want,done in ((ok,ok,'confirmed',True),(ok,None,'single',True),(ok,no,'disputed',False),(no,no,'not_shown',True),
                              (ok,maybe,'ambiguous',False),(None,None,'speech',True),
                              (ok,self.claim('confirmed',9,'BTCUSDT'),'disputed',False)):
            r=self.book([a] if a else [],[b] if b else [])
            self.assertEqual((r['cues'][0]['status'],r['complete']),(want,done))
    def test_unnamed_instrument_with_two_charts_is_ambiguous(self):
        claim=dict(id='1.1',lines=[1],text='т',symbols=[],tf='',labels=['3120'],change='',frames=[])
        views=[dict(EMPTY,id='1.1',frames=[0]),dict(EMPTY,id='1.2',frames=[1])]
        c=cue(1,0,1000)
        c['screen']=[0,0]
        ok=lambda s,f:dict(status='confirmed',why='',frames=[f],symbol=s,tf='',labels=['3120'],change='',against='')
        r=links.settle([claim],views,{'1.1':[['1.1','1.2']]},{('1.1','1.1'):ok('ETHUSDT',0),('1.1','1.2'):ok('BTCUSDT',1)},[c],{0:0.,1:1.})
        self.assertEqual(r[0]['status'],'ambiguous')
    def test_unchecked_candidates_block_completion(self):
        claim=dict(id='1.1',lines=[1],text='т',symbols=[],tf='',labels=['3120'],change='',frames=[])
        c=cue(1,0,1000)
        c['screen']=[0,0]
        r=links.settle([claim],[dict(EMPTY,id='1.1',frames=[0])],{'1.1':[['1.1']]},{},[c],{0:0.})
        self.assertEqual((r[0]['status'],r[0]['unchecked']),('ambiguous',['1.1']))
        self.assertFalse(self.book(r,r)['complete'])
    def test_missed_interval_blocks_completion(self):
        c=cue(1,0,90000)
        c['screen']=[0,1]
        r=links.combine(dict(sampled=True,picks=[dict(i=0,t=0.),dict(i=1,t=50.)],cues=[c]),{'Codex':[],'Claude Code':[]})
        self.assertEqual((r['missed'],r['complete']),([[0,50000],[50000,90000]],False))

class Account(unittest.TestCase):
    """Опись части. Ни реплика, ни кадр не исчезают молча."""
    raw=dict(claims=[dict(lines=[1],text='т',labels=['a'])],plain=[[2,3]],views=[dict(frames=[[0,4]])],idle=[[8,8]])
    def run_it(self,**kw):return links.inventory(dict(copy.deepcopy(self.raw),**kw),[1,2,3],[0,4,8],clean)
    def test_full(self):self.assertEqual(self.run_it()['views'][0]['frames'],[0,4])
    def test_losses(self):
        for kw in (dict(plain=[[2,2]]),dict(idle=[]),dict(plain=[[1,3]]),dict(idle=[[4,8]]),dict(plain=[[2,7]]),dict(claims=None),
                   dict(views=[dict(frames=[[0,5]])]),dict(claims=[dict(lines=[9],text='т')])):
            with self.subTest(kw),self.assertRaises(ValueError):self.run_it(**kw)

if __name__=='__main__':unittest.main()

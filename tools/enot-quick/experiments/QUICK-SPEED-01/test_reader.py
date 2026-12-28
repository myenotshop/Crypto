"""Чтение урока целиком: охват, независимость, повторы, возобновление, очередь и передача. Клиенты имитируются."""
import json,tempfile,unittest
from pathlib import Path
from unittest import mock
from kit import World,EMPTY,build,cue,png,review,srt
import budget,delivery,engine,frames_import,links,quick,readers,resume_queue,sequence,video_memory_v2

CHART=dict(EMPTY,symbol='ETHUSDT',tf='M15',labels=['FVG 3120'],change='')
TALK=dict(symbols=['ETHUSDT'],tf='M15',labels=['FVG 3120'],change='')
quiet=mock.patch('builtins.print')

class Case(unittest.TestCase):
    def setUp(self):
        quiet.start();self.addCleanup(quiet.stop)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.root=Path(d.name).resolve()
    def make(self,n=200,cues=None,**kw):
        cues=cues or [cue(k+1,k*4000+500,k*4000+3500,f'репліка {k+1} не входити') for k in range(n//4)]
        return build(self.root,[float(i) for i in range(n)],cues,**kw)
    def world(self,n=200):return World({i:CHART for i in range(n)},{5:TALK})

class Flow(Case):
    def test_every_cue_and_frame_reaches_both(self):
        for mode in ('study','native'):
            with self.subTest(mode),tempfile.TemporaryDirectory() as d:
                self.root=Path(d)
                folder,meta=self.make(mode=mode)
                w=self.world()
                answers,limit=review(folder,meta,w)
                blocks=sequence.plan(folder,meta)
                for side,name in readers.NAMES.items():
                    self.assertTrue(answers[name]['ok'],answers[name]['text'])
                    sent=[p for c in w.calls if c['side']==side and c['stage'] in ('board','native') for p in c['body']['parts']]
                    self.assertEqual(sorted(s[0] for p in sent for s in p['shots']),list(range(200)))
                    self.assertEqual(sorted(r[0] for p in sent for r in p['lines']),list(range(1,51)))
                    # Полный текст с отрицанием и время кадра доходят дословно.
                    self.assertTrue(all('не входити' in r[2] and '-->' in r[1] for p in sent for r in p['lines']))
                    self.assertTrue(all(s[1]==engine.stamp(s[0]) for p in sent for s in p['shots']))
                self.assertEqual(w.count('board')+w.count('native'),2*len(list(readers.windows(blocks,mode))))
                self.assertLess(w.count(None,'A'),len(blocks)+1)
                obj=delivery.compose(meta,delivery.source_id(folder,meta)[1],answers)
                self.assertEqual(video_memory_v2.validate(obj),delivery.source_id(folder,meta)[0])
    def test_readers_never_see_each_other(self):
        folder,meta=self.make()
        w=self.world()
        review(folder,meta,w)
        for c in w.calls:
            foreign='B' if c['side']=='A' else 'A'
            for tag in ('Наблюдение ','Условие ','Пробел ','Уточнено '):self.assertNotIn(tag+foreign,c['prompt'])
        self.assertTrue(any('Наблюдение' in c['prompt'] for c in w.calls))
    def test_identical_pictures_sent_once_all_numbers_kept(self):
        twins={i:i-i%4 for i in range(200)}
        folder,meta=self.make(twins=twins)
        w=World({i:CHART for i in range(200)},{},twins)
        answers,_=review(folder,meta,w)
        self.assertTrue(all(r['ok'] for r in answers.values()),[r['text'] for r in answers.values()])
        sent=[c for c in w.calls if c['stage']=='board' and c['side']=='A']
        self.assertEqual(sum(len(p['shots']) for c in sent for p in c['body']['parts']),200)
        self.assertLess(sum(c['pics'] for c in sent),20)     # 50 разных картинок вместо 200
        self.assertEqual(sum(len(p['shown']) for p in answers['Codex']['review']['parts']),200)
    def test_zoom_patch_keeps_unchanged_fields(self):
        folder,meta=self.make()
        w=self.world()
        plain=w.part
        w.part=lambda p,side:dict(plain(p,side),detail=[p['shots'][3][0]])
        answers,_=review(folder,meta,w)
        self.assertTrue(answers['Codex']['ok'],answers['Codex']['text'])
        for p in answers['Codex']['review']['parts']:
            self.assertEqual(p['observations'],f"Уточнено A{p['first']}")
            self.assertEqual(p['rules'],f"Условие A{p['first']}")
            self.assertTrue(p['zoom'])
        zooms=[c for c in w.calls if c['side']=='A' and c['stage']=='zoom']
        self.assertEqual(sum(len(c['body']['parts']) for c in zooms),len(answers['Codex']['review']['parts']))
        before=len(w.calls)
        review(folder,meta,w)
        self.assertEqual(len(w.calls),before)

class Forecast(Case):
    def test_forecast_covers_fresh_half_and_full_cache(self):
        folder,meta=self.make()
        w=self.world()
        for stop in (3,None,None):
            _,limit=review(folder,meta,w,cap=stop)
            plan=limit.forecast
            # Две проверки подключения в тесте подменены и запусков не тратят.
            if stop is None:self.assertTrue(plan['low']-plan['probes']<=limit.used<=plan['high'],(plan,limit.used))
        self.assertEqual(limit.used,0)

class Refusals(Case):
    def test_only_bad_part_is_asked_again(self):
        folder,meta=self.make()
        w=self.world()
        board,done=w.board,[]
        def spoil(body,seen,side):
            reply=board(body,seen,side)
            if side=='A' and len(reply['parts'])>1 and not done:
                done.append(1)
                reply['parts'][1]['plain']=[]
            return reply
        w.board=spoil
        answers,_=review(folder,meta,w)
        self.assertTrue(answers['Codex']['ok'],answers['Codex']['text'])
        asked=[[p['first'] for p in c['body']['parts']] for c in w.calls if c['side']=='A' and c['stage']=='board']
        full=max(asked,key=len)
        self.assertIn([full[1]],asked)
        self.assertEqual(sum(map(len,asked)),len(answers['Codex']['review']['parts'])+1)
    def test_unreadable_answer_falls_back_to_single_parts(self):
        folder,meta=self.make()
        w=self.world()
        w.break_once['B','board']='text'
        answers,_=review(folder,meta,w)
        self.assertTrue(answers['Claude Code']['ok'],answers['Claude Code']['text'])
    def test_second_failure_stops_reader_and_keeps_progress(self):
        folder,meta=self.make()
        w=self.world()
        board=w.board
        def broken(body,seen,side):
            r=board(body,seen,side)
            if side=='A':
                for p in r['parts']:
                    if p['first']==0:p['views']=[]
            return r
        w.board=broken
        answers,_=review(folder,meta,w)
        self.assertFalse(answers['Codex']['ok'])
        self.assertIn('Не учтены кадры',answers['Codex']['text'])
        self.assertTrue(answers['Claude Code']['ok'])
        w.board,seen=board,len(w.calls)
        answers,_=review(folder,meta,w)
        self.assertTrue(answers['Codex']['ok'],answers['Codex']['text'])
        again=[p['first'] for c in w.calls[seen:] if c['stage']=='board' for p in c['body']['parts']]
        self.assertIn(0,again)
        self.assertFalse([c for c in w.calls[seen:] if c['side']=='B'])
    def test_quota_is_not_retried_as_a_bad_answer(self):
        folder,meta=self.make(cues=[cue(1,0,900)],n=30)
        w=self.world()
        w.break_once['A','board']='quota'
        answers,_=review(folder,meta,w)
        self.assertFalse(answers['Codex']['ok'])
        self.assertEqual(w.count('board','A'),1)
    def test_oversize_is_split_before_sending(self):
        folder,meta=self.make()
        w=self.world()
        real=readers.boards
        def heavy(folder,shots,tmp):
            files=real(folder,shots,tmp)
            for f in files:f.write_bytes(f.read_bytes()+b'\0'*1000000)
            return files
        with mock.patch.object(readers,'boards',heavy):answers,limit=review(folder,meta,w)
        self.assertTrue(answers['Claude Code']['ok'],answers['Claude Code']['text'])
        self.assertTrue(all(c['pics']<=22 for c in w.calls if c['side']=='B'))
        self.assertGreater(w.count('board','B'),w.count('board','A'))
        self.assertEqual(limit.used,len(w.calls))      # разделение до отправки не расходует запуски
    def test_damaged_cache_is_rejected(self):
        folder,meta=self.make()
        w=self.world()
        review(folder,meta,w)
        path=next(self.root.glob('cache/hq-v3a-*/A/part-0.json'))
        obj=json.loads(path.read_bytes());obj['reply']['rules']='подмена'
        path.write_text(json.dumps(obj),encoding='utf8')
        answers,_=review(folder,meta,w)
        self.assertFalse(answers['Codex']['ok'])
    def test_limit_stops_and_resumes(self):
        folder,meta=self.make()
        w=self.world()
        answers,limit=review(folder,meta,w,cap=2)
        self.assertEqual((limit.used,len(w.calls)),(2,2))
        self.assertFalse(all(r['ok'] for r in answers.values()))
        answers,_=review(folder,meta,w)
        self.assertTrue(all(r['ok'] for r in answers.values()))
        total=len(w.calls)
        _,limit=review(folder,meta,w)
        self.assertEqual((len(w.calls),limit.forecast['high']),(total,0))
    def test_changed_binding_invalidates_old_answers(self):
        folder,meta=self.make()
        w=self.world()
        review(folder,meta,w)
        n=len(w.calls)
        meta['cues'][3]['screen']=[0,0]
        review(folder,meta,w)
        self.assertGreater(len(w.calls),n)

class Queue(Case):
    """Полный проход очереди с готовыми кадрами. GitHub подменён хранилищем в памяти."""
    def folder(self,n=60,step=1):
        d=self.root/'10.2 Лекція'
        d.mkdir()
        for i in range(n):png(d/f'00-{i*step//60:02}-{i*step%60:02}.png',i)
        (d/'уроки.srt').write_text(srt([cue(1,5000,8000,'покажу FVG 3120'),cue(2,20000,21000,'далі')]),encoding='utf8')
        return d
    def run_it(self,d,world,**kw):
        sent=[]
        store={}
        def publish(api,obj):
            sent.append(obj);store[video_memory_v2.validate(obj)]=obj;return '1'*40
        with mock.patch.object(readers,'request',world),mock.patch.object(readers.Limit,'_client',lambda s,side:'x'),\
             mock.patch.object(delivery,'GitHub',lambda:None),mock.patch.object(delivery,'existing',lambda api,key:('1'*40,store.get(key))),\
             mock.patch.object(delivery,'publish',publish):
            report,rows,limit=quick.execute(self.root,[frames_import.FrameSet(d)],True,None,True,**kw)
        return rows[0],sent,resume_queue.load(self.root/'EnotQuick'),report
    def test_complete_lesson_is_delivered_with_summary(self):
        w=World({i:CHART for i in range(40,50)},{1:TALK})
        row,sent,jobs,report=self.run_it(self.folder(),w)
        self.assertIn('url',row,row['state'])
        self.assertEqual(jobs,[])
        for r in sent[0]['reviews'].values():self.assertIn('[Редактор] Связь слов и кадров. Подтвердили оба 1',r['summary']['gaps'])
        self.assertNotIn('покажу FVG',json.dumps(sent[0],ensure_ascii=False))       # исходный SRT не уходит
        book=json.loads((Path(row['folder'])/'links-study.json').read_bytes())
        self.assertEqual(book['cues'][0]['screen'],[5,7])
        self.assertIn('Слова и кадры',report.read_text(encoding='utf8'))
    def test_ambiguous_lesson_stays_unfinished_and_unsent(self):
        w=World({i:CHART for i in range(40,50)},{1:TALK})
        honest=w.verdict
        w.verdict=lambda c,f:dict(honest(c,f),tf='')          # ТФ на кадре не прочитан
        d=self.folder()
        row,sent,jobs,_=self.run_it(d,w)
        self.assertIn('Разобран не полностью',row['state'])
        self.assertEqual((sent,'url' in row,len(jobs[0]['rows'])),([],False,1))
        self.assertEqual(resume_queue.choice(jobs[0])[0],[frames_import.FrameSet(d)])
        # Продолжение не тратит запросов на уже полученное и не объявляет урок готовым.
        n=len(w.calls)
        row,sent,jobs,_=self.run_it(d,w)
        self.assertEqual((len(w.calls),sent,len(jobs)),(n,[],1))
    def test_missing_interval_is_not_studied(self):
        w=World({i:CHART for i in range(4)},{})
        row,sent,_,_=self.run_it(self.folder(4,30),w)
        self.assertIn('интервалов без кадров',row['state'])
        self.assertEqual(sent,[])
    def test_old_record_is_labelled(self):
        plain=lambda t:dict(reviews={'Codex':dict(summary=dict(gaps=t))})
        self.assertIn('не проверялась',quick.unlinked(plain('нет')))
        self.assertEqual(quick.unlinked(plain('[Редактор] Связь слов и кадров. ')),'')
    def test_every_frame_mode_needs_video(self):
        with self.assertRaises(engine.IntakeError):self.run_it(self.folder(4),None,mode='all')

if __name__=='__main__':unittest.main()

import runpy,sys,json,threading,tempfile,os,time,zipfile,hashlib
from pathlib import Path
from unittest.mock import patch
def check(package,tasks,strategy,movie,zero):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        os.environ['LOCALAPPDATA']=str(root)
        with zipfile.ZipFile(package) as z:z.extractall(root)
        n=runpy.run_path(str(root/'Енот.pyw'))
        s=n['service']
        view=n['main_view']({n['TASKS']:tasks.read_text('utf8'),n['STRATEGY']:strategy.read_text('utf8')},'a'*40)
        print('dashboard rows',len(view['cards']))
        assert 'HM-DEV-TWIN' in [x[0] for x in view['cards']]
        movie=movie.resolve()
        f=dict(path=str(movie),name=movie.name,identity=[movie.stat().st_size,movie.stat().st_mtime_ns])
        content=dict(text='Проверить идею',links=['https://example.org'],files=[f])
        with tempfile.TemporaryDirectory() as tmp:
            prompt,images,limits=s.prepare_idea(content,Path(tmp),root)
            assert len(images)==16 and content['links'][0] in prompt and content['text'] in prompt
            print('video',len(images),limits)
        def idle(h):
            for _ in range(1000):
                if not h.worker:return
                time.sleep(.01)
            raise AssertionError('timeout')
        h=s.Hub(root)
        seen=[]
        def fake(job,home,mark):
            seen.append(job['text']);mark();time.sleep(.05)
            return 'ok'
        with patch.object(s,'analyze',fake):
            obj=dict(text='Первая',links='https://example.org',tokens=[])
            assert h.add(obj)['number']==1 and h.add(obj)['duplicate']
            assert h.add(dict(obj,text='Вторая'))['number']==2
            idle(h)
            h=s.Hub(root);idle(h)
            assert [x['result'] for x in h.state()['rows']]==['ok','ok']
            assert seen==['Первая','Вторая']
            with patch.object(s,'analyze',side_effect=s.IntakeError('offline')):
                h.add(dict(obj,text='Третья'));h.add(dict(obj,text='Четвёртая'));idle(h)
            assert [x['status'] for x in h.state()['rows']][-2:]==['error','wait']
            h.action(dict(cmd='retry',id=3));idle(h)
            assert seen==['Первая','Вторая','Третья','Четвёртая']
            print('FIFO, duplicate, reboot and error recovery passed')
        plan=s.unpack_plan();calls=[]
        ff=s.binary('ffmpeg')
        with zipfile.ZipFile(zero) as z,tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);found={}
            for p in z.namelist():
                if not p.endswith('.png'):continue
                dst=tmp/Path(p).name;dst.write_bytes(z.read(p))
                found[int(dst.stem[1:])]=dst
            some=[x for t in plan['tasks'] for x in t['chosen'] if x[0] in found]
            assert len(s.boards(ff,dict(chosen=some[:7],zoom=[]),found,tmp))==2
            print('real boards OK, 00 overlap',len(some))
        chunks=root/'parts';chunks.mkdir()
        for k in range(1,9):
            with zipfile.ZipFile(chunks/('L1-%02d-of-08.zip'%k),'w') as z:z.writestr('video.bin',bytes([k]))
        stop=threading.Event()
        s.verify(s.inputs(chunks),s.sha(bytes(range(1,9))),stop,print,limit=1)
        def invoke(side,exe,prompt,images,tmp):
            data=json.loads(prompt.splitlines()[-1]);calls.append(side)
            if side!='C':
                assert 'previous' not in data
                x=dict(links=[[v,None] for v in data['core']],facts='fact',rules='...',exceptions='...',gaps='na')
            else:
                x=dict(episodes=[dict(id=e['id'],status='open',skills=[1],lesson='<script>',conflict='...',check='...') for e in data['materials']])
            return json.dumps(x),'test'
        test=root/'test';test.mkdir()
        noop=lambda *a:None
        def run():return s.study(plan,{},ff,test,{'A':'fake','B':'fake'},stop,noop,noop,noop)
        with patch.object(s,'invoke',invoke),patch.object(s,'boards',lambda *a:[]):
            a=run();b=run()
            assert a==b and len(b)==137 and len(calls)==302
            assert '<script>' not in (test/'L1.html').read_text('utf8')
            print('137 end-to-end test fixture, 302 simulated, 0 repeated')
        with s.exclusive(root):
            try:
                with s.exclusive(root):raise AssertionError()
            except s.IntakeError:pass
        print('Lock OK')
if __name__=='__main__':check(*map(Path,sys.argv[1:]))

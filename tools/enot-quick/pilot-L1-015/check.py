"""Run offline with PYTHONPATH pointing at the extracted candidate. No remote writes."""
from pathlib import Path
from unittest.mock import patch
import tempfile, hashlib, json, os, sys, subprocess, base64, math
import quick, watch, readers, engine, sequence, delivery
from contextlib import ExitStack
raw=Path(sys.argv[1]).read_bytes()
srt,c=engine.normalized(raw)
assert len(c)==2324
def test_edges():
    # Force the boundary after the original two-part definition, before the illustration.
    local=[dict(x,number=n) for n,x in enumerate(c[1276:1306],1)]
    picks=[dict(i=i,t=3955+i,change=0) for i in range(110)]
    blocks=sequence.plan(None,dict(cues=local,picks=picks,count=len(picks)))
    b=next(b for b in blocks if picks[51] in b['shots'])
    assert {11,12} <= {x[0] for x in b['context']} and all(x['number']>12 for x in b['lines'])
    assert 15 in [x[0] for x in blocks[0]['context']]
    assert sum(len(b['lines']) for b in blocks)==30
    data=dict(lines=[[13]],context=b['context'])
    assert readers.evidence([[11,51],[12,51]],data,[51])==[[11,51],[12,51]]
    for invalid in ([[999,51]],[[11,47]],[[True,51]],[[11,'51']],None):
        try:readers.evidence(invalid,data,[51])
        except readers.RangeError:continue
        raise AssertionError(invalid)
    for pts in (b'',b'frame:0 pts:4000000001 pts_time:4000'):
        try:engine.verify_pts(pts,[0],[(4000,0)])
        except engine.IntakeError:continue
        raise AssertionError(pts)
    print('OK boundary, reverse context, invalid links and shifted PTS')
def reply(side,exe,prompt,images,tmp):
    fmt,data=map(json.loads,prompt.splitlines()[-2:])
    assert len(prompt)<=64000
    fmt.update(observations='Тест',rules='Условие',gaps='Проверка')
    if images:
        assert all(f.is_file() and f.stat().st_size>0 for f in images)
        ids=[x[0] for x in data['shots']]
        assert len(images)==(math.ceil(len(ids)/4) if 'detail' in fmt else len(ids))
        rows=data['lines']+data['context']
        fmt.update(links=[[rows[0][0],ids[0]]] if rows else [],anchors=[ids[0]])
        if 'detail' in fmt:fmt['detail']=[ids[-1]]
    return fmt
def main():
    test_edges()
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as st:
        root=Path(tmp)
        movie=root/'проба.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=320x180:r=30:d=14','-vf',"select='not(mod(n,3))+not(mod(n,7))'",'-fps_mode','vfr','-threads','2',str(movie)],check=True)
        movie.with_suffix('.srt').write_text(''.join(f'{n+1}\n00:00:{n:02d},000 --> 00:00:{n:02d},900\nТест {n}\n\n' for n in range(14)),encoding='utf8')
        st.enter_context(patch.dict(os.environ,{'ENOT_FIRST_TEST':'0'}))
        st.enter_context(patch.object(readers,'check',lambda s:'stub'))
        st.enter_context(patch.object(readers,'probe',lambda s,e:None))
        st.enter_context(patch.object(readers,'request',reply))
        st.enter_context(patch.object(delivery,'GitHub',lambda:None))
        store={}
        st.enter_context(patch.object(delivery,'snapshot',lambda api:('a'*40,store.get)))
        def accept(api,pending):
            obj=json.loads(pending.read_bytes())
            import video_memory_v2 as vm
            key=vm.validate(obj)
            store.update(vm.pack(obj))
            assert vm.read_lesson(key,store.get)==obj
            pending.unlink()
            return 'a'*40
        st.enter_context(patch.object(delivery,'deliver',accept))
        for repeat in [False,True]:
            store.clear()
            page,rows,limit=quick.benchmark(root,[movie],True,None,True,False,'study',send_metrics=False)
            assert 'url' in rows[0],rows[0]['state']
            assert 'Проверка привязок' in page.read_text()
            run=json.loads(max(root.glob('EnotQuick/L1-*.json'),key=lambda f:f.stat().st_mtime_ns).read_bytes())
            print(run)
            assert run['fresh']!=repeat and run['cached']==repeat and run['cues']==14
            if repeat:assert not limit.used
        print('OK VFR, both reviews/zoom, HQ serialization + read-back with mocked clients, resume')
if __name__=='__main__':main()
def extra():
    # A short burst and its removal both survive; no false timing claim.
    video=[(i/60,.624 if i in (12,35) else 0.) for i in range(120)]
    assert {11,12,34,35}<=set(engine.choose(video,[]))
    store={}
    def api(method,path,data):
        from urllib.parse import unquote
        assert method=='PUT'
        name=unquote(path.split('/contents/')[1])
        assert name not in store and data['branch']=='main'
        store[name]=base64.b64decode(data['content'])
    with patch.object(delivery,'snapshot',lambda api:('c'*40,store.get)):
        for _ in range(2):quick.publish_stats(api,dict(calls=123),'f'*32)
        assert len(store)==1
    print('OK pulse before/after, measurement read-back and idempotent retry')
if __name__=='__main__':extra()

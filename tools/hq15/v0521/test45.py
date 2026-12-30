"""Offline release tests with in-memory timelines and fixture PNGs. No video or client launched."""
from pathlib import Path
import sys,zipfile,runpy,io,base64,tempfile,os,json,random,hashlib,copy,contextlib,importlib.util
from unittest.mock import patch
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    with zipfile.ZipFile(sys.argv[1]) as z:z.extractall(root)
    s=runpy.run_path(str(root/'Енот.pyw'))['service']
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(s.EDITOR))) as z:z.extractall(root)
    sys.path.insert(0,str(root))
    import engine as e,evidence45 as ev, quick,delivery,legacy_delivery,video_worker,auto_subs
    assert delivery.read_lesson.__module__=='fast_video_memory_v2' and legacy_delivery.read_lesson.__module__=='fast_video_memory'
    baseline=Path(sys.argv[2])
    for n in ('video_memory.py','video_memory_v2.py'):assert (baseline/n).read_bytes()==(root/n).read_bytes()
    spec=importlib.util.spec_from_file_location('baseline',baseline/'engine.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    rnd=random.Random(45)
    for count in range(1,601):
        t=rnd.choice([0,.25,1.1])
        rows=[]
        for i in range(count):
            t+=rnd.choice([0,.016,.033,.4,1,1.75]);rows.append((t,rnd.choice([0,0,.02,.15,1,3.6])))
        a=[dict(start_ms=300*k,end_ms=300*k+200) for k in range(10)]
        b=copy.deepcopy(a)
        orig=old.choose(rows,a);picks=e.choose(rows,b)
        assert a==b and set(orig)<=set(picks)
        assert {int(rows[i][0]) for i in picks}=={int(x) for x,y in rows}
    assert ev.coverage([(0.,0),(2.,0)],[0,1],4)['missing_seconds']==[[1,2],[3,4]]
    print('600 timelines, every event and original cue/frame mapping preserved')
    src=root/'fixture.mp4';src.write_bytes(b'fixture only')
    sub=src.with_suffix('.srt')
    sample='1\n00:00:00,100 --> 00:00:00,900\nОдин два три\n\n2\n00:00:01,100 --> 00:00:01,900\nДалі <тест> і цифра 3.\n\n'
    sub.write_bytes(sample.encode())
    second=root/'independent.srt'
    second.write_bytes(sample.replace('три','чотири').replace('01,100','01,240').encode())
    rows=[(k*.05,0.0) for k in range(120)]
    base=root/'test';base.mkdir()
    calls=[];spoken=[]
    def transcribe(*args):
        spoken.append(1)
        return second,dict(caption_sha256=e.fingerprint(second),model_sha256=auto_subs.DIGEST)
    def scan(src,v,d,cache):
        (cache/'timeline.csv').write_bytes(repr(rows).encode())
        return rows
    def extract(src,v,indices,out,rows):
        calls.append(1)
        for i in indices:(out/e.pic(i)).write_bytes(str(i).encode()*1000)
    def run():
        with contextlib.redirect_stdout(io.StringIO()):
            return quick.prepare_next(src,root,base)[:2]
    os.environ['ENOT_COMPARE_VOICE']='1'
    os.environ.pop('ENOT_FIRST_TEST',None)
    with patch.object(e,'probe',return_value=({'index':0},6,True)),patch.object(e,'scan',scan),patch.object(e,'extract',extract),patch.object(auto_subs,'create',transcribe):
        p,m=run();assert len(spoken)==len(calls)==1
        assert m['comparison']['times']==[[2,2,140,0]] and len(m['comparison']['differences'])==1
        assert (p/'subtitles.srt').read_bytes()==sub.read_bytes() and b'&lt;' in (p/'index.html').read_bytes()
        assert m['coverage']['covered']==6 and run()[0]==p and len(spoken)==len(calls)==1
        sub.write_bytes(sample.replace('три','п’ять').encode())
        q,n=run()
        assert len(calls)==1 and q!=p and n['cues'][0]['text']!=m['cues'][0]['text']
        for pic in p.glob('*.png'):
            assert pic.read_bytes()==(q/pic.name).read_bytes() and not pic.samefile(q/pic.name)
        sub.write_bytes(sample.replace('00,100','00,101').encode());h,_=run();assert len(calls)==2
        next(h.glob('*.png')).write_bytes(b'bad')
        sub.write_bytes(sub.read_bytes().replace(b'3.',b'7.'));run();assert len(calls)==3
        assert len(spoken)==1
        cache=p.parent
        for name in ('check45.srt','check45.json'):(cache/name).unlink()
        e.dump(cache/'whisper.json',dict(movie=e.fingerprint(src),sha=e.fingerprint(second)))
        (cache/'whisper.srt').write_bytes(second.read_bytes())
        assert run()[1]['comparison']['seconds'] is None and len(spoken)==1
        os.environ['ENOT_COMPARE_VOICE']='0'
        (cache/'whisper.srt').write_bytes(b'bad')
        assert run()[1]['comparison'] is None and len(spoken)==1
    print('SRT, timing, reuse, invalidation, legacy cache, corrupted PNG, HTML escaping OK')
    a=e.normalized(sample.encode())[1]
    b=e.normalized(sample.replace('\n\n2\n00:00:01,100 --> 00:00:01,900\n',' ').encode())[1]
    assert not ev.compare(a,b)['differences'] and not ev.compare(a,b)['times']
    assert ev.compare(a,[])['differences']==[[[1,2],[]]]

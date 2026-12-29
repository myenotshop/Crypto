"""Offline fault injection. No local client, GitHub, network or private images."""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack,redirect_stdout
import tempfile,threading,io,sys,json,time,hashlib,os
import readers as r, engine,watch,delivery,video_memory_v2 as vm,quick

def input_data(p):
    data,cues=engine.normalized(Path(sys.argv[1]).read_bytes())
    assert len(cues)==2324
    (p/'subtitles.srt').write_bytes(data)
    # Match cardinalities, not unknown positions. 41x45 + 337x44.
    shots=[dict(i=round(k*411613/16672),t=k*6860.216667/16672,change=0.) for k in range(16673)]
    blocks=[]
    start=0
    for j in range(378):
        count=45 if j<41 else 44
        end=start+count
        lines=cues[len(cues)*j//378:len(cues)*(j+1)//378]
        blocks.append(dict(first=shots[start]['i'],last=shots[end]['i']-1 if end<len(shots) else 411613,shots=shots[start:end],lines=lines,context=[]))
        # Only the zoom is opened. Board generation is stubbed here.
        (p/engine.pic(shots[start]['i'])).write_bytes(b'STUB')
        start=end
    assert start==len(shots)
    return dict(cues=cues,count=411614,picks=shots,source_sha256='b'*64),blocks

def scenario(root,baseline,migration=None):
    p=root/'test'
    p.mkdir(exist_ok=True)
    meta,blocks=input_data(p)
    def run(fail,measured=False):
        a27,b27,halt=[threading.Event() for _ in range(3)]
        requested=[]
        original=watch.emit
        def observe(kind,*args):
            if kind=='side' and args[:2]==('Claude Code','Остановлено'):halt.set()
            original(kind,*args)
        def request(side,exe,prompt,images,tmp):
            fmt,data=map(json.loads,prompt.splitlines()[-2:])
            n=indices[fmt['first']]
            step='overview' if 'detail' in fmt else 'zoom' if 'links' in fmt else 'merge'
            requested.append((side,n,step))
            if fail and n==27 and step=='overview':
                if side=='A':
                    a27.set()
                    assert halt.wait(30)
                if side=='B':
                    b27.set()
                    assert a27.wait(30)
                    raise TimeoutError('do-not-publish-any-of-this')
            if fail and side=='A' and n==358 and step=='overview':
                raise r.IntakeError('fault injection')
            if 'links' in fmt:
                fmt['links']=[[data['lines'][0][0],data['shots'][0][0]]]
                if 'detail' in fmt:fmt['detail']=[fmt['first']]
            fmt.update(observations='Наблюдение',rules='Условие',gaps='Проверка')
            return fmt
        indices={b['first']:i+1 for i,b in enumerate(blocks)}
        with ExitStack() as st:
            for k,f in dict(plan=lambda *a:blocks,lanes=lambda *a:1,check=lambda s:'stub',probe=lambda *a:None,request=request).items():
                st.enter_context(patch.object(r,k,f))
            st.enter_context(patch.object(r.SheetPool,'materialize',lambda *a:[]))
            st.enter_context(patch.object(watch,'emit',observe))
            st.enter_context(redirect_stdout(io.StringIO()))
            limit=r.Limit()
            journal=watch.Run(root/'run.json') if measured else None
            token=watch.audit.set(journal)
            try:
                results=r.review(p,meta,limit)
            finally:watch.audit.reset(token)
        counts=[v['progress']['parts'] for v in results.values()]
        print('failure' if fail else 'resume',counts,'calls',limit.used,'hits',limit.forecast['hits'])
        if fail:
            assert a27.is_set() and b27.is_set()
            assert not any(v['ok'] for v in results.values())
            try:delivery.compose(meta,delivery.source_id(p,meta)[1],results)
            except ValueError:pass
            else:raise AssertionError('partial publication')
            assert (counts,limit.used)==(([357,26],770) if baseline else ([26,26],108))
            if not baseline:
                assert journal.raw['failure']['code']=='timeout' and journal.raw['failure']['side']=='Claude Code'
                assert 'do-not-publish' not in str(journal.raw)
                assert journal.raw['failure']['unit']=='part-26'
                assert journal.raw['failure']['attempt']==1
        else:
            assert all(v['ok'] for v in results.values())
            obj=delivery.compose(meta,delivery.source_id(p,meta)[1],results)
            assert vm.read_lesson(vm.validate(obj),vm.pack(obj).get)==obj
            assert counts==[378,378]
            if migration:
                assert limit.used==(1600 if migration=='old/work' else 0)
                assert limit.forecast['hits']==(0 if migration=='old/work' else 1598)
            print('complete SHA256',hashlib.sha256(vm.encoded(obj)).hexdigest())
        return set(requested)
    if migration:
        run(False)
        return
    first=run(True,not baseline)
    second=run(False)
    assert first&second==({('B',27,'overview'),('A',358,'overview')} if baseline else {('B',27,'overview')})
    assert not run(False)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:scenario(Path(tmp),'--before' in sys.argv)

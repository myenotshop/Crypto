"""One real block, changed context, then original context. Offline clients."""
import io,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack,redirect_stdout
from paired_test import input_data
import readers as r,watch

def test(root):
    p=root/'test'
    p.mkdir()
    meta,blocks=input_data(p)
    block=blocks[0]
    def run(change,fail=False):
        block['context']=[[500,'00:00:00',change]]
        calls=[]
        def reply(side,exe,prompt,images,tmp):
            fmt,data=map(json.loads,prompt.splitlines()[-2:])
            calls.append((side, 'board' if 'detail' in fmt else 'zoom'))
            if fail and side=='B' and 'detail' not in fmt:
                fmt['last']+=1
            fmt.update(observations='Наблюдение',rules='Условие',gaps='Проверка',
                       links=[[data['lines'][0][0],data['shots'][0][0]]])
            if 'detail' in fmt:fmt['detail']=[fmt['first']]
            return fmt
        with ExitStack() as st:
            for k,v in dict(plan=lambda *a:[block],check=lambda s:'stub',probe=lambda *a:None,request=reply).items():
                st.enter_context(patch.object(r,k,v))
            st.enter_context(patch.object(r.SheetPool,'materialize',lambda *a:[]))
            st.enter_context(redirect_stdout(io.StringIO()))
            limit=r.Limit()
            out=r.review(p,meta,limit)
        if fail:
            assert not out['Claude Code']['ok']
            assert limit.pair.first['attempt']==2 and limit.pair.first['code']=='bounds'
            assert calls.count(('B','zoom'))==2
        else:assert all(x['ok'] for x in out.values())
        return calls
    assert len(run('old'))==4
    originals={f:f.read_bytes() for f in root.rglob('*.json')}
    assert len(originals)==4
    assert run('old')==[]
    run('changed',True)
    resumed=run('changed')
    assert ('B','zoom') in resumed and ('B','board') not in resumed
    assert all(f.read_bytes()==data for f,data in originals.items())
    assert run('old')==run('changed')==[]
    assert len(list(root.rglob('*.json')))==8
    original=next(f for f in originals if f.name.startswith('part-0-') and f.parent.name=='A')
    broken=json.loads(original.read_bytes())
    broken['reply']['links']=[[99999999,0]]
    import hashlib
    broken['output']=hashlib.sha256(r.flatten(broken['reply']).encode()).hexdigest()
    for payload in [b'{',b'null',json.dumps(broken).encode()]:
        original.write_bytes(payload)
        assert run('old')==[('A','board')]
        assert original.read_bytes()==originals[original]
        assert any(f.read_bytes()==payload for f in original.parent.glob('*.invalid'))
        assert not run('old')
    print('OK malformed or invalid evidence retained, one miss only')
    print('OK bounded retry on zoom, changed input, both cache generations intact')
with tempfile.TemporaryDirectory() as tmp:test(Path(tmp))

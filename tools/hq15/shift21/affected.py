"""Trace editorial annotations into OLD request inputs. No edits, live queries or predictions of new replies."""
import json,sys,hashlib,zipfile,copy
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'shift20'))
from context20b import parse
from timing20 import digest,encode
KEY='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
def source(p,h):
    b=p.read_bytes()
    if digest(b)!=h:raise ValueError(p)
    return json.loads(b)
def main():
    srt,archive,manifest,chunks=map(Path,sys.argv[1:5])
    assert sys.argv[5:] in ([],['--prefix'])
    prefix=bool(sys.argv[5:])
    c=parse(srt.read_bytes())
    lines=[None]+[[int(n),t,w] for n,t,w in (s.split('\n',2) for s in srt.read_text().strip().split('\n\n'))]
    assert [x[0] for x in lines[1:]]==list(c)
    meta=source(manifest,'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
    assert len(set(meta['chunks']))==len(meta['chunks'])==14 and meta['status']=='candidate'
    blocks=[q for h in meta['chunks'] for q in source(chunks/(h+'.json'),h)]
    assert len(blocks)==378
    with archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
    with zipfile.ZipFile(archive) as z:
        cache={side:{q['label']:q for q in json.loads(z.read('notes/'+side+'.json'))} for side in 'AB'}
    T=source(here.parents[1]/'hq14/template.json','cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49')
    def stamp(ms):return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    def footprint(side,lo,hi,data,previous=None,revision=KEY):
        shots=data['shots']
        if previous is not None:
            shots=[s for s in shots if s[0] in previous['detail']]
            data=dict(data,shots=shots,previous=previous)
        fmt=dict(T['fmt'],first=lo,last=hi,anchors=[shots[0][0]],links=[])
        if previous is None:fmt['detail']=[]
        text=T['bounds'].format(lo=lo,hi=hi)+T['guide']+T['board' if previous is None else 'zoom']+T['links']
        p=text.encode()+b'\n'+encode(fmt)+b'\n'+encode(data)
        assert len(p.decode())<=64000
        return digest(side.encode()+revision.encode()+p)
    pos=1
    inputs=[]
    valid=set()
    for i,q in enumerate(blocks):
        a,b=q['Codex'],q['Claude Code']
        assert all(a[k]==b[k] for k in ('first','last','shown','lines'))
        lo,hi=a['first'],a['last']
        shots=[[n,stamp(t)] for n,t in a['shown']]
        end=pos+len(a['lines'])
        assert a['lines']==list(range(pos,end))
        left,right=pos,end
        while left>1 and c[left-1][2]>=a['shown'][0][1]-30000:left-=1
        while right<len(lines) and c[right][1]<=a['shown'][-1][1]+30000:right+=1
        left=max(1,min(left,pos-1))
        right=max(right,end+1)
        data=dict(lines=lines[pos:end],context=lines[left:pos]+lines[end:right],shots=shots)
        inputs.append((lo,hi,data))
        pos=end
        for side in 'AB':
            parent=cache[side][f'part-{i}']['reply']
            for stage,prev in [('part',None)]+([('zoom',parent)] if parent['detail'] else []):
                key=f'{stage}-{i}'
                r=cache[side][key]
                assert r['side']==side and r['input']==footprint(side,lo,hi,data,prev)
                assert r['input']!=footprint(side,lo,hi,data,prev,revision='fixture-v2')
                assert digest(encode(r['reply']))==r['output']
                assert r['images']==[n for n,t in shots if prev is None or n in prev['detail']]
                valid.add((side,key))
    assert pos==2325 and len(valid)==1507 and valid=={(s,k) for s in 'AB' for k in cache[s]}
    print('old template, source key, 14 chunks, 378 parts, 2324 owned cues, 1507 input/output hash pairs match')
    print('changed lesson key alone invalidates all 1507 old request hashes')
    def impacted(items,verbose=True):
        selected=set()
        for n in items:
            core=[i for i,(_,_,d) in enumerate(inputs) if any(r[0]==n for r in d['lines'])]
            nearby=[i for i,(_,_,d) in enumerate(inputs) if any(r[0]==n for r in d['context'])]
            assert len(core)==1 and not set(core)&set(nearby)
            selected.update(core+nearby)
            if verbose:print(n,'core',core,'other inputs via context',nearby)
        return selected
    assert impacted([1233,1645,1647],False)|{152}==set(source(here.parents[1]/'hq14/delta_result.json',
        '935e796e2d7c5dfb14d5726bd1b32305a55f7bdf11f255ccf76305cd06047006')['parts_with_changes'])
    for events in [(1777,1782),(402,403,1453,1691,1697,1934,1943)]:
        expected=impacted(events)
        hits=set()
        stages=Counter()
        for i,(lo,hi,d) in enumerate(inputs):
            variant=copy.deepcopy(d)
            for field in ('lines','context'):
                for row in variant[field]:
                    if row[0] in events:row[2]='[fixture] '+row[2] if prefix else row[2]+' [fixture]'
            for side in 'AB':
                key=f'part-{i}'
                if footprint(side,lo,hi,variant)!=cache[side][key]['input']:
                    hits.add((i,side));stages['part']+=1
                    parent=cache[side][key]['reply']
                    if parent['detail']:
                        assert footprint(side,lo,hi,variant,parent)!=cache[side][f'zoom-{i}']['input']
                        stages['zoom']+=1
        assert hits=={(i,s) for i in expected for s in 'AB'}
        print('unique parts',len(expected),'changed part inputs',stages['part'],'old zoom held',stages['zoom'],'unmodified inputs',1507-sum(stages.values()))
    print('part indices 0-based. Each scenario independent.', 'Prefix preserves terminal punctuation,' if prefix else 'Changed text is a marker,', 'no corrections applied.')
    print('Same key only. No approval, summary hits, future zoom behavior or media compatibility inferred.')
if __name__=='__main__':main()

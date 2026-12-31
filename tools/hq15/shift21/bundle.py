"""Strict retrospective bundle of archived answers. Not for live or blind analysis."""
import sys,hashlib,zipfile,json
from pathlib import Path
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
from timing20 import encode,digest,FIELDS
class Incomplete(ValueError):pass
def pin(path):
    with open(path,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5':raise Incomplete()
    with zipfile.ZipFile(path) as z:
        rows=[r for s in 'AB' for r in json.loads(z.read('notes/'+s+'.json'))]
    archive={(r['side'],r['label']):encode(r) for r in rows}
    if len(archive)!=len(rows) or len(rows)!=1507:raise Incomplete()
    return archive
def address(ref,s,i):
    if s not in ('A','B') or type(i)!=int or not 1<=i<=378:raise Incomplete()
    key=(s,'part-'+str(i-1))
    try:board=json.loads(ref[key])
    except KeyError:raise Incomplete('missing overview') from None
    if board['reply']['detail']:return (key,(s,'zoom-'+str(i-1)))
    return (key,)
def layout(ref,s,part,extra):
    address(ref,s,part)
    ids={part}
    ids.update(i for i in [part-1,part+1] if 1<=i<=378)
    for n in extra:
        address(ref,s,n)
        ids.add(n)
    return tuple(k for i in sorted(ids) for k in address(ref,s,i))
def read(ref,expected,packet):
    if type(packet)!=tuple or len(packet)!=len(expected):raise Incomplete('incomplete')
    for key,raw in zip(expected,packet,strict=True):
        if type(raw)!=bytes or ref.get(key)!=raw:raise Incomplete('changed, reordered or missing')
        r=json.loads(raw)
        if (r['side'],r['label'])!=key or digest(encode(r['reply']))!=r['output']:raise Incomplete('wrong output')
        if not all(isinstance(r['reply'].get(f),str) and r['reply'][f].strip() for f in FIELDS):raise Incomplete('empty field')
    return packet
if __name__=='__main__':
    ref=pin(sys.argv[1])
    source_hash=digest(b''.join(ref.values()))
    tested=0
    keep=set()
    for s in 'AB':
        for i in range(1,379):
            extras={226:(222,),247:(249,),249:(247,),292:(294,295),295:(292,)}.get(i,())
            expected=layout(ref,s,i,extras)
            batch=tuple(ref[k] for k in expected)
            assert read(ref,expected,batch)==batch
            keep.update(expected)
            def reject(pack):
                try:read(ref,expected,pack)
                except Incomplete:return 1
                raise AssertionError()
            tested+=reject(batch[:-1])+reject(batch[1:])+reject(batch[::-1])+reject(batch+(batch[-1],))
            key=address(ref,s,i)[-1]
            pos=expected.index(key)
            for field in FIELDS:
                r=json.loads(batch[pos])
                r['reply'][field]=''
                r['output']=digest(encode(r['reply']))
                tested+=reject(batch[:pos]+(encode(r),)+batch[pos+1:])
            if key[1].startswith('zoom-'):
                tested+=reject(batch[:pos]+batch[pos+1:])
            other=('A' if s=='B' else 'B',key[1])
            if other in ref:tested+=reject(batch[:pos]+(ref[other],)+batch[pos+1:])
    assert keep==set(ref) and source_hash==digest(b''.join(ref.values()))
    print('756 retrospective bundles, 1507 unique full immutable records. Bad transfers rejected',tested)
    for s in 'AB':print(s,'board only, 1-based',[i for i in range(1,379) if len(address(ref,s,i))==1])
    print('No fallback from missing zoom. Selected distant dependencies are illustrative, not a completeness proof.')
    print('Trusted reference and expected layout required. Semantic quality and provenance of model execution unknown.')

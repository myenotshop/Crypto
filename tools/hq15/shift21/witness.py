"""Offline witness for a complete batch of editorial notes, independent of mutable lookups."""
import io,contextlib,runpy,sys,json
from pathlib import Path
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    a=runpy.run_path(str(base/'annotations.py'))
from bundle import address,read,digest,encode,Incomplete
m=a['m']
reg=a['ref']
parts=m['original']['e']['parts']
names={'A':'Codex','B':'Claude Code'}
def require(b):
    if not b:raise Incomplete()
def freeze():
    # Take a second reference from the pinned input bytes. Never trust caller-supplied metadata.
    import zipfile
    blob=Path(sys.argv[4]).read_bytes()
    require(digest(blob)=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        frozen={(s,x['label']):encode(x) for s in 'AB' for x in json.loads(z.read('notes/'+s+'.json'))}
    require(len(frozen)==1507 and frozen==reg)
    return tuple(sorted(frozen.items()))
archive=freeze()
def stage(row,source):
    _,s,num,level,field,phrase,*rest=row
    i=int(num)
    chain=address(source,s,i)
    read(source,chain,tuple(source[k] for k in chain))
    addr=s,f'{level}-{i-1}'
    require(addr in chain)
    target=json.loads(source[addr])
    last=json.loads(source[chain[-1]])
    final=parts[i-1][names[s]]
    for key in ['first','last','rules','observations','gaps']:
        x,y=last['reply'][key],final[key]
        if key=='observations':y=y.split('\nСвязи SRT → кадр (гипотезы): ')[0]
        if key=='gaps':y=y.removesuffix('\nНет проверяемой связи SRT с кадром в этой части.')
        require(encode(x)==encode(y))
    body=target['reply'][field]
    require(body.count(phrase)==1)
    return (addr,chain[-1],target['input'],target['output'],last['input'],last['output'],
            body.index(phrase),phrase in final[field])
# Independent snapshot of all supporting records, SRT rows and already verified spans.
frozen_cues=tuple(m['c'][n] for n in range(1,len(m['c'])+1))
frozen_spans=tuple(tuple(pair) for pair in m['spans'])
def authenticated(packet,claim,row):
    # Reconstruct the packet from the snapshot, without the live ref, c or span dictionaries.
    source=dict(archive)
    expected=stage(row,source)
    require(m['strict'](claim,expected))
    serial,s,num,level,field,phrase,cues,support,*rest=row
    key,_,inp,out,_,_,start,_=expected
    blocks=a['parse'](support)
    ranges=tuple(frozen_cues[l-1:h] for l,h in blocks)
    holes=tuple((b+1,c-1) for (_,b),(c,_) in zip(blocks,blocks[1:]) if b+1<c)
    views=[]
    for i,(l,h) in enumerate(frozen_spans,1):
        seen=tuple((max(l,u),min(h,v)) if max(l,u)<=min(h,v) else () for u,v in blocks)
        if any(seen):
            pairs=tuple((k,source[k]) for k in address(source,s,i))
            views.append((i,(l,h),seen,pairs))
    wanted=(row,key,inp,out,(start,start+len(phrase)),(s,blocks,ranges,holes,tuple(views)))
    require(m['strict'](packet,wanted))
baseline=tuple(stage(r,dict(archive)) for r in a["rows"])
def check(issued,packets,claims):
    expected=baseline
    require(type(issued)==dict and len(issued)==len(archive))
    require(all(type(v)==bytes and issued.get(k)==v and type(issued.get(k))==bytes for k,v in archive))
    require(m['strict'](expected,claims))
    require(type(packets)==tuple and len(packets)==len(expected))
    for i,(p,r) in enumerate(zip(packets,expected,strict=True),1):
        authenticated(p,r,a['rows'][i-1])
        require(a['check'](p,i,True))
        require(m['strict'](r,stage(p[0],issued)))
def main():
    trusted=dict(archive)
    rows=a['rows']
    specs=baseline
    packets=tuple(a['match'](r) for r in rows)
    def verify(p,c,source=reg):
        check(source,p,c)
    verify(packets,specs)
    bad={}
    def reject(tag,*args):
        try:verify(*args)
        except Incomplete:bad[tag]=bad.get(tag,0)+1
        else:raise AssertionError(tag)
    for j,(r,c) in enumerate(zip(rows,specs,strict=True)):
        print(j+1,*c[:2],c[6],'terminal' if c[0]==c[1] else 'prior','literal in final',c[7])
        reject('missing',packets[:j]+packets[j+1:],specs)
        reject('duplicate',packets[:j]+(packets[(j+1)%len(rows)],)+packets[j+1:],specs)
        for k in range(len(c)):
            claim=c[:k]+(None,)+c[k+1:]
            reject('field',packets,specs[:j]+(claim,)+specs[j+1:])
        for addr in set(c[:2]):
            copy=trusted.copy()
            del copy[addr]
            reject('stage lost',packets,specs,copy)
            for mode in ['input','reply']:
                orig=reg[addr]
                try:
                    obj=json.loads(orig)
                    if mode=='input':obj['input']='a'*64
                    else:obj['reply']['gaps']+='.'
                    obj['output']=digest(encode(obj['reply']))
                    reg[addr]=encode(obj)
                    altered=tuple(a['match'](row) for row in rows)
                    reject('changed manifest and data '+mode,altered,specs)
                finally:reg[addr]=orig
    verify(packets,specs)
    print('previous rows',sum(c[0]!=c[1] for c in specs),'including still literal',sum(c[0]!=c[1] and c[7] for c in specs))
    print(sum(bad.values()),bad)
if __name__=='__main__':main()

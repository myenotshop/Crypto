"""Read-only editorial layer. Does not change any archived or candidate records."""
from pathlib import Path
import csv,io,contextlib,runpy,collections,json
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    m=runpy.run_path(str(base/'excerpts.py'))
from bundle import read,Incomplete,digest
ref,spans=m['ref'],m['spans']
def load(raw):
    if digest(raw)!='5ac0e5ad8b7614c00b6c3dbb2b1c1260a76c1c7e8a012900d978af2735517d41':raise Incomplete()
    rows=list(csv.DictReader(io.StringIO(raw.decode()),delimiter='\t'))
    return tuple(tuple(row.values()) for row in rows)
data=(base/'annotations.tsv').read_bytes()
rows=load(data)
def parse(spec):return tuple(tuple(map(int,item.split('-'))) for item in spec.split(','))
def match(row):
    serial,side,part,stage,field,phrase,cues,support,state,reading=row
    index=int(part)-1
    addr=(side,f'{stage}-{index}')
    if addr not in ref:raise Incomplete()
    original=json.loads(ref[addr])
    body=original['reply'][field]
    if not phrase or body.count(phrase)!=1:raise Incomplete()
    i=body.index(phrase)
    focus,context=parse(cues),parse(support)
    m['inputs'](side,focus)
    m['inputs'](side,context)
    if any(not (spans[index][0]<=a<=b<=spans[index][1] and any(l<=a<=b<=r for l,r in context)) for a,b in focus):raise Incomplete()
    evidence=m['tagged'](side,context)
    return row,addr,original['input'],original['output'],(i,i+len(phrase)),evidence
def check(packet,ordinal,deep=False):
    if type(ordinal)!=int or not 1<=ordinal<=len(rows):raise Incomplete()
    if type(packet)!=tuple or len(packet)!=6:raise Incomplete()
    expected=rows[ordinal-1]
    if not m['strict'](packet[:1],(expected,)):raise Incomplete()
    row,addr,inp,out,offset,ev=packet
    if not m['strict'](packet[:5],match(expected)[:5]):raise Incomplete()
    if deep:read(ref,(addr,),(ref[addr],))
    m['verify'](ev,row[1],parse(row[7]),deep)
    if not any(addr==k and ref[k]==raw for _,_,_,items in ev[-1] for k,raw in items):raise Incomplete()
    return True
def test():
    before=digest(b''.join(ref.values()))
    assert len(rows)==17 and len(set(rows))==len(rows)
    tested=collections.Counter()
    def reject(p,i,tag):
        try:check(p,i)
        except Incomplete:tested[tag]+=1
        else:raise AssertionError(tag)
    seen=set()
    for i,r in enumerate(rows,1):
        assert int(r[0])==i
        p=match(r)
        assert check(p,i,True)
        key=p[1],r[4],p[4]
        assert key not in seen
        seen.add(key)
        addr=p[1]
        lo,hi=spans[int(r[2])-1]
        missing=[(a,b) for a,b in parse(r[7]) if not lo<=a<=b<=hi]
        print(i,*addr,r[4],*p[4],'input',p[2][:12],'output',p[3][:12],'support not fully in window',missing)
        for j in range(len(r)):
            wrong=r[:j]+(r[j]+'!',)+r[j+1:]
            reject((wrong,)+p[1:],i,'row field')
        for j in range(1,5):reject(p[:j]+(None,)+p[j+1:],i,'address or signature')
        reject(p,i%len(rows)+1,'other annotation')
        reject(p[:-1]+(p[-1][:-1]+(p[-1][-1][1:],),),i,'dropped source part')
    for bad in [data[:-1],data+data,data.replace(b'zoom',b'part',1),data.replace(b'117',b'118',1)]:
        try:load(bad)
        except Incomplete:tested['changed file']+=1
        else:raise AssertionError()
    assert digest(b''.join(ref.values()))==before and (base/'annotations.tsv').read_bytes()==data
    print('annotations',len(rows),'stages',len({s for s,f,p in seen}),'negative controls',sum(tested.values()),dict(tested))
    print('Only evidence identity and coverage checked. No automatic approval of interpretations.')
if __name__=='__main__':test()

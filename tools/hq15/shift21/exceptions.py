"""Frozen editorial inventory across both sets. Do not apply these to the learner."""
import io,runpy,csv,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
w=runpy.run_path(str(base/'witness.py'))
a,m,stage,archive,require=(w[k] for k in ('a','m','stage','archive','require'))
from bundle import digest,Incomplete
data=(base/'exceptions.tsv').read_bytes()
require(digest(data)=='9161c8301d75a7281894d1469c1471564d36b728f8cae8bf609d04f6070f1698')
require(data.splitlines()[0]==a['data'].splitlines()[0])
rows=a['rows']+tuple(tuple(x) for x in list(csv.reader(io.StringIO(data.decode()),delimiter='\t'))[1:])
require(len(rows)==30 and len({(x[1:5],x[5]) for x in rows})==30)
def issue(row):
    ref=dict(archive)
    packet=a['match'](row)
    claim=stage(row,ref)
    w['authenticated'](packet,claim,row)
    require(claim[:1]==(packet[1],) and claim[2:4]==packet[2:4] and claim[6]==packet[4][0])
    return (packet,claim)
sealed=tuple(issue(row) for row in rows)
def check(batch,full=False):
    require(type(batch)==tuple and len(batch)==len(sealed))
    for j,(entry,original) in enumerate(zip(batch,sealed,strict=True),1):
        require(m['strict'](entry,original))
        if full:
            packet,claim=entry
            row=packet[0]
            require(int(row[0])==j)
            m['verify'](packet[-1],row[1],a['parse'](row[7]),True)
            require(stage(row,dict(archive))==claim)
def main():
    check(sealed,True)
    bad=collections.Counter()
    def reject(change,tag):
        try:check(change)
        except Incomplete:bad[tag]+=1
        else:raise AssertionError(tag)
    missing=0
    for j,(p,c) in enumerate(sealed):
        row=p[0]
        lo,hi=a['spans'][int(row[2])-1]
        short=any(l<lo or r>hi for l,r in a['parse'](row[7]))
        missing+=short
        if j>=17:print(j+1,*p[1],row[4],*p[4],'final',c[1][1],'outside',short)
        def swap(v):return sealed[:j]+(v,)+sealed[j+1:]
        reject(sealed[:j]+sealed[j+1:],'omission')
        reject(swap(sealed[j-1]),'substitution')
        reject(swap((p[:-1]+(p[-1][:-1]+(p[-1][-1][1:],),),c)),'truncated evidence')
        reject(swap((p,c[:1]+(p[1][1],)+c[2:])),'stage dropped side')
        reject(swap((p,c[:-1]+(int(c[-1]),))),'int for bool')
    print('total',len(rows),'outside',missing,'unique records',len({p[1] for p,c in sealed}))
    print('negative',sum(bad.values()),dict(bad))
if __name__=='__main__':main()

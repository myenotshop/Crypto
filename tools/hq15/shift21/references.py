"""Lossless reverse lookup for retrospective L1 notes. Keeps raw stages and empty cases."""
from pathlib import Path
import io,contextlib,runpy,re,collections
if not __debug__:raise RuntimeError("assertions required")
base=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):e=runpy.run_path(str(base/'linkage.py'))
from bundle import address,read,Incomplete
parts,c,ref=e['parts'],e['c'],e['ref']
sides=dict(zip('AB',('Codex','Claude Code')))
owner={n:i for i,p in enumerate(parts,1) for n in p['Codex']['lines']}
assert set(owner)==set(c)
def checked(s,n):
    if type(s)!=str or s not in sides or type(n)!=int or n not in c:raise Incomplete('unknown')
def build():
    idx={(s,n):[] for s in sides for n in c}
    for s,who in sides.items():
        for i,pair in enumerate(parts,1):
            # Read literal, generated footer from the final note, not all numbers in prose.
            p=pair[who]
            marker='\nСвязи SRT → кадр (гипотезы): '
            if marker not in p['observations']:
                assert p['gaps'].endswith('\nНет проверяемой связи SRT с кадром в этой части.')
                continue
            assert p['observations'].count(marker)==1
            for item in p['observations'].split(marker)[1].split(', '):
                assert re.fullmatch('[1-9][0-9]*→[0-9]+',item)
                n,k=map(int,item.split('→'))
                idx[s,n].append((i,k))
    return {key:tuple(v) for key,v in idx.items()}
index=build()
def assemble(s,n,m):
    checked(s,n)
    links=m[s,n]
    relevant=sorted({owner[n]}|{i for i,k in links})
    keys=tuple(k for i in relevant for k in address(ref,s,i))
    return (s,n,c[n],owner[n],links,keys,tuple(ref[k] for k in keys))
def validate(pack,s,n,truth):
    checked(s,n)
    if type(pack)!=tuple or len(pack)!=7:raise Incomplete()
    side,num,cue,core,links,keys,packet=pack
    checked(side,num)
    if type(cue)!=tuple or tuple(map(type,cue))!=(int,int,int,str):raise Incomplete()
    if (side,num)!=(s,n) or type(core)!=int or core!=owner[n] or cue!=c[n]:raise Incomplete()
    if type(links)!=tuple or any(type(row)!=tuple or len(row)!=2 or any(type(x)!=int for x in row) for row in links):raise Incomplete()
    if links!=truth[s,n]:raise Incomplete('lost, added, changed or shuffled links')
    expected=tuple(k for i in sorted({owner[n]}|{i for i,k in truth[s,n]}) for k in address(ref,s,i))
    if keys!=expected:raise Incomplete('wrong stages')
    read(ref,expected,packet)
    return True
if __name__=='__main__':
    # Oracle from the archived stages, independent of the saved footer.
    truth={(s,n):[] for s in sides for n in c}
    for s,who in sides.items():
        for i in range(378):
            links,_=e['projection'](i,s,who)
            for n,k in links:truth[s,n].append((i+1,k))
    truth={k:tuple(v) for k,v in truth.items()}
    assert index==truth
    bad=collections.Counter()
    def reject(label,packet,s,n):
        try:validate(packet,s,n,truth)
        except Incomplete:bad[label]+=1
        else:raise AssertionError((label,s,n))
    for s in sides:
        empty=remote=total=0
        stages=set()
        for n in c:
            pack=assemble(s,n,index)
            assert validate(pack,s,n,truth)
            links,keys,raw=pack[-3:]
            stages.update(keys)
            total+=len(links)
            empty+=not links
            reject('coerced',pack[:2]+((float(n),*c[n][1:]),)+pack[3:],s,n)
            reject('side',('A' if s=='B' else 'B',)+pack[1:],s,n)
            reject('last missing',pack[:-1]+(raw[:-1],),s,n)
            if links:
                reject('duplicate',pack[:4]+(links+links[-1:],keys,raw),s,n)
            if len(raw)>1:reject('order',pack[:-1]+(raw[::-1],),s,n)
            adj=tuple(row for row in links if abs(row[0]-owner[n])<=1)
            if adj!=links:
                assert adj
                remote+=len(links)-len(adj)
                reject('far removed',assemble(s,n,{(s,n):adj}),s,n)
        print(s,'links, empty cues, remote links, stages referenced by these queries',total,empty,remote,len(stages))
        print('stages not touched',sorted(k for k in ref if k[0]==s and k not in stages))
        assert remote==dict(A=1277,B=189)[s]
    for n in [False,True,1.,0,2325,'1']:reject('invalid id',pack,s,n)
    print('4648 lookups match, rejected',sum(bad.values()),dict(bad))
    print('Retrospective link lookup only. No equivalence to a whole episode or replacement for model input.')

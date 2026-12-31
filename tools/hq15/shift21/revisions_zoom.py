"""Account for each link before and after review with native resolution images."""
from pathlib import Path
import io,contextlib,runpy,json,collections
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('references.py')))
ref,parts,sides,index=(e[k] for k in ('ref','parts','sides','index'))
def pairs(obj):
    raw=obj['reply']['links']
    links=set(map(tuple,raw))
    assert len(raw)==len(links)
    assert {k for n,k in links}<=set(obj['images'])
    return links
def audit(side):
    raw=collections.Counter()
    final=collections.Counter()
    old=collections.Counter()
    new=collections.Counter()
    stats=collections.Counter()
    cases=collections.defaultdict(list)
    for i,pair in enumerate(parts,1):
        note=pair[sides[side]]
        stage=[json.loads(ref[k]) for k in e['address'](ref,side,i)]
        board=stage[0]
        previous=pairs(board)
        detail=set(board['reply']['detail'])
        assert bool(detail)==(len(stage)==2)
        extra=pairs(stage[1]) if detail else set()
        rechecked={(n,k) for n,k in previous if k in detail}
        retained=previous-rechecked
        assert not extra&retained
        lost=rechecked-extra
        added=extra-rechecked
        confirmed=rechecked&extra
        current=retained|extra
        assert current==(previous-lost)|added
        assert current=={(n,k) for n in e["c"] for j,k in index[side,n] if j==i}
        assert set(note['anchors'])==set().union(*(r['reply']['anchors'] for r in stage))
        assert {k for n,k in previous|extra}<=set(note['anchors'])
        for tag,values in [('board',previous),('retained',retained),('removed',lost),('added',added),('repeated',confirmed),('final',current)]:
            stats[tag]+=len(values)
            stats[tag+' parts']+=bool(values)
        for key,values in [(raw,previous),(final,current),(old,lost),(new,added)]:key.update(n for n,k in values)
        if not detail:continue
        stats['zooms']+=1
        for k in detail:
            x={n for n,m in previous if k==m}
            y={n for n,m in extra if k==m}
            category=('empty both' if not x and not y else 'unchanged nonempty' if x==y else
                      'removed all' if not y else 'new only' if not x else
                      'reassigned' if not x&y else 'partial')
            stats['images '+category]+=1
            if x and not y and k in note['anchors']:stats['anchors after all removed']+=1
            if len(x)==len(y) and x!=y:cases['image same count'].append((i,k,sorted(x),sorted(y)))
        for tag,cond in [('empty zoom losing links',not extra and lost),('empty zoom retaining links',not extra and retained),
                         ('no final but had links',not current and previous),('equal changed count',len(previous)==len(current) and current!=previous),
                         ('same ids different links',{n for n,k in previous}=={n for n,k in current} and previous!=current)]:
            if cond:cases[tag].append((i,len(previous),len(current)))
    assert stats['board']==stats['retained']+stats['removed']+stats['repeated']
    assert stats['final']==stats['retained']+stats['added']+stats['repeated']
    print(side,dict(sorted(stats.items())))
    print('cues linked before/after, disappeared, appeared, affected by removal, affected by addition',len(raw),len(final),len(raw.keys()-final.keys()),len(final.keys()-raw.keys()),len(old),len(new))
    for tag in ("empty zoom losing links","empty zoom retaining links","no final but had links"):print(tag,len(cases.get(tag,[])))
    for tag,v in sorted(cases.items()):print(tag,len(v),v[:2])
    print('lost last link (first 20)',sorted(raw.keys()-final.keys())[:20])
    print('first link added (first 20)',sorted(final.keys()-raw.keys())[:20])
    return set(raw)-set(final),set(final)-set(raw)
A,B=map(audit,sides)
print('lost last link on both sides',sorted(A[0]&B[0]))
print('first gained on both sides',sorted(A[1]&B[1]))
print('A and B independent. Absence after zoom is not a proof that the pair is false.')

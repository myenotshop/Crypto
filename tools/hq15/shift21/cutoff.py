"""Historical exposure to later SRT. Return counts only, never a prefix prediction."""
import sys,io,contextlib,runpy,statistics
from collections import Counter
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('linkage.py')))
c,parts,spans=e['c'],e['parts'],e['spans']
def admissible(lines,photos,cut):
    if type(cut)!=int or cut<0:raise ValueError('invalid cutoff')
    return max([c[n][2] for n in lines]+list(photos.values()))<=cut
lead=[]
for side,key in zip('AB',('Codex','Claude Code')):
    count=Counter()
    for i,part in enumerate(parts):
        links,photos=e['projection'](i,side,key)
        a,b=spans[i]
        core=part[key]['lines']
        window=range(a,b+1)
        last=max(photos.values())
        ends=[c[n][2] for n in window]
        limit=max(max(ends),last)
        assert admissible(window,photos,limit) and not admissible(window,photos,limit-1)
        if side=='A':lead.append(limit-last)
        risks={n for n in window if c[n][2]>last}
        early=[(n,k) for n,k in links if n not in risks]
        at_frame=[(n,k) for n,k in links if c[n][2]<=photos[k]]
        assert all((n,k) in early for n,k in at_frame)
        if risks:
            count['after last sample']+=1
            count['core also late']+=int(bool(risks.intersection(core)))
            count['at least one link left']+=int(bool(early))
            count['no explicit late link']+=int(len(early)==len(links))
            count['nonempty all links early']+=int(len(early)==len(links)>0)
            count['total left']+=len(early)
            count['complete even by own frame']+=len(at_frame)
        else:count['time compatible']+=1
        count['own frame full window']+=sum(admissible(window,photos,photos[k]) for n,k in links)
        if i==308:
            assert core==[]
            print(side,'309',a,b,'sample range',min(photos.values()),last,'window end',limit,
                  'shots',len(photos),'links',len(links),'early',len(early))
    print(side,dict(sorted(count.items())))
print('ms from last sample to complete inputs min/median/max',min(lead),statistics.median(lead),max(lead))
print('compatible parts', [i for i,v in enumerate(lead,1) if v==0])
for i in (60,236,306,309,369,378):
    a,b=spans[i-1]
    last=parts[i-1]['Codex']['shown'][-1][1]
    print('part',i,'end ms',last,'first late cue',next((n for n in range(a,b+1) if c[n][2]>last),None),'last cue',b,'lead ms',lead[i-1])
print('Rounded timestamps only. Complete inputs at cutoff are necessary, not sufficient. Excludes selection lookahead, rollups and provenance.')

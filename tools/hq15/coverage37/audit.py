"""Offline, immutable L1 0.5.15 journal. Do not treat coverage as comprehension."""
import sys,json
from bisect import bisect_left
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'hq14'))
from checkpoint import source,map_parts,links,PEOPLE,require

def stamp(t):
    return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02}.{t%1000:03}'

def bounds(ts):
    require(ts and ts[0]==0 and all(a<b for a,b in zip(ts,ts[1:])), 'timestamps')
    end=ts[-1]//1000+1
    present={t//1000 for t in ts}
    missing=sorted(set(range(end))-present)
    runs=[]
    for sec in missing:
        if not runs or runs[-1][1]!=sec:runs.append([sec,sec+1])
        else:runs[-1][1]+=1
    require([s for a,b in runs for s in range(a,b)]==missing,'missing seconds')
    return end,missing,runs

def audit():
    m,parts,cues,_,stats=source(here.parents[2])
    owners,shown,_=map_parts(parts,m,cues)
    ts=[t for t,_,_ in shown]
    secs,missing,runs=bounds(ts)
    a,b=[links(parts,person,cues) for person in PEOPLE]
    no_link=[n for n in cues if not (a[n] or b[n])]
    require(len(no_link)==stats['audit']['unlinked'],'link count')
    by_sec={}
    for n,(start,end) in cues.items():
        for i in range(start//1000,(end-1)//1000+1):by_sec.setdefault(i,[]).append(n)
    gap_ms,left,right=max((y-x,x,y) for x,y in zip(ts,ts[1:]))
    no_pic=[];neighbor=[]
    for n,(start,end) in cues.items():
        matches=shown[bisect_left(ts,start):bisect_left(ts,end)]
        if not matches:no_pic.append(n)
        elif all(j!=owners[n] for _,_,j in matches):neighbor.append(n)
    # A time bin without a selected image is a candidate for inspection, not a lost event.
    result=dict(source_sha=m['video'],total_frames=m['frames'],selected=len(ts),
                seconds_including_tail=secs,seconds_with_picture=secs-len(missing),
                absent_bins=len(missing),absent_bins_with_some_srt=sum(k in by_sec for k in missing),
                runs=len(runs),longest_spacing_ms=gap_ms,between=[stamp(left),stamp(right)],
                all_srt=len(cues),without_any_frame_at_cue_time=len(no_pic),
                frame_only_in_adjacent_part=len(neighbor),neither_reader_proposed_link=len(no_link),
                full_audio_correspondence_verified=False,complete=False)
    lines=['start_included\tend_excluded\tseconds\toverlapping_srt_numbers']
    for start,stop in runs:
        numbers=sorted({n for s in range(start,stop) for n in by_sec.get(s,[])})
        lines.append('\t'.join([stamp(start*1000),stamp(stop*1000),str(stop-start),','.join(map(str,numbers)) or '-']))
    return {'counts.json':result,'flags.json':dict(no_picture=no_pic,adjacent_only=neighbor,no_link=no_link)},'\n'.join(lines)+'\n'
if __name__=='__main__':
    assert bounds([0,999,1000,3000,5000])==(6,[2,4],[[2,3],[4,5]])
    assert bounds([0,3000])==(4,[1,2],[[1,3]])
    data,rows=audit()
    for name,obj in data.items():
        (here/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (here/'seconds.tsv').write_text(rows,encoding='utf8')
    print(data['counts.json'])

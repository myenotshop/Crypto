"""Alternative study packets. Raw transcript and frame indices only, no candidate answers."""
from checkpoint import source,HERE,read,CAPTIONS,require,map_parts
from bisect import bisect_left
from pathlib import Path
import json,sys

def build(root):
    meta,parts,cues,intervals,_=source(root)
    owners,shown,_=map_parts(parts,meta,cues)
    times=[t for t,_,_ in shown]
    blocks=read(root,CAPTIONS).strip().split('\n\n')
    packets=[]
    for i,(lo,hi,_) in enumerate(intervals,1):
        a,b=cues[lo][0],cues[hi][1]
        # Index the full lead-in and the tails without silently discarding pauses.
        start=bisect_left(times,a) if i>1 else 0
        end=bisect_left(times,cues[hi+1][0]) if hi<len(cues) else len(shown)
        u,v=lo,hi
        while u>1 and cues[u-1][1]>=a-30000:u-=1
        while v<len(cues) and cues[v+1][0]<=b+30000:v+=1
        frames=[[f,t] for t,f,_ in shown[start:end]]
        packets.append(dict(interval=i,core=list(range(lo,hi+1)),srt=blocks[lo-1:hi],
                      prior_context=blocks[u-1:lo-1],next_context=blocks[hi:v],
                      indexed_frames=frames))
    require([s for p in packets for s in p['srt']]==blocks,'words')
    require([f for p in packets for f in p['indexed_frames']]==[[f,t] for t,f,j in shown],'pictures')
    gaps=[]
    previous=0
    for n,(a,b) in cues.items():
        if a>previous:gaps.append([previous,a])
        previous=max(previous,b)
    if previous<times[-1]:gaps.append([previous,times[-1]+1])
    pauses=[[a,b,bisect_left(times,b)-bisect_left(times,a)] for a,b in gaps if b-a>=5000]
    spill=[n for n in cues if not any(cues[n][0]<=t<cues[n][1] for f,t in parts[owners[n]-1]['Codex']['shown'])]
    current={n:p for p in packets for n in p['core']}
    fixed=[n for n in spill if any(cues[n][0]<=t<cues[n][1] for f,t in current[n]['indexed_frames'])]
    summary=dict(lesson=meta['video'],indexed_only=True,accepted=False,training=False,
                 intervals=len(packets),cues=len(blocks),pictures=len(shown),
                 gaps_ge5s=pauses,frames_in_gaps_ge5s=sum(n for a,b,n in pauses),
                 original_boundary=len(spill),with_frame_in_same_episode=len(fixed),
                 unresolved_time=[n for n in spill if n not in fixed],
                 largest_interval_frames=max(len(p['indexed_frames']) for p in packets))
    return packets,summary

if __name__=='__main__':
    packets,summary=build(HERE.parents[1])
    if len(sys.argv)>1:
        dest=Path(sys.argv[1])
        dest.mkdir(exist_ok=False)
        for row in packets:
            (dest/f"{row['interval']:03d}.json").write_text(json.dumps(row,ensure_ascii=False),encoding='utf8')
    print(json.dumps(summary,indent=2))

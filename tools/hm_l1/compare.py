"""Offline ENOT-HM L1 evidence index. No model, network, or trading calls."""
from bisect import bisect_left
from pathlib import Path
import csv
import hashlib
import json
import re
import sys

KEY = '03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
DIR = Path('учебная-база/видео-разборы/v2')
CAPTIONS = Path('курс-транскрипции/1. Лекція Структура ринку.srt')
R37 = Path('внешние-материалы/енот-исследования/обучение-енота/Хомяк-1-реплики.md')
STATS = Path('отчёты/замеры-редактора/L1-50d9250a8ef049709218b1354a91fe1d.json')
PEOPLE = ('Codex', 'Claude Code')
PIN = {
    R37: '6e91d1c67b9f6fa7f3f492015817f2b8ef64599e9d5c699d86d05dac7ff1acfb',
    CAPTIONS: '1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c',
    STATS: 'd7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b',
    DIR/(KEY+'.json'): '48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa',
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read(root, name, digest=None):
    data = (root / name).read_bytes()
    require(hashlib.sha256(data).hexdigest() == (digest or PIN[name]), 'source mismatch '+str(name))
    return data.decode('utf8')

def ms(stamp):
    h,m,s,fract = map(int,re.split('[:,]',stamp))
    return ((h*60+m)*60+s)*1000+fract

def clock(t):
    return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02}'

def source(root):
    meta = json.loads(read(root, DIR/(KEY+'.json')))
    require(meta['status']=='candidate' and len(meta['chunks'])==len(set(meta['chunks']))==14, 'manifest')
    require(all(meta['summary'][who][k].strip() for who in PEOPLE
                for k in ('rules','observations','gaps')), 'summary')
    parts = []
    for digest in meta['chunks']:
        parts.extend(json.loads(read(root,DIR/'parts'/KEY/(digest+'.json'),digest)))
    stats = json.loads(read(root, STATS))
    require(len(parts)==378 and all(stats[who][:2]==[378,378] for who in PEOPLE), 'coverage')
    cues = {}
    for i,block in enumerate(read(root,CAPTIONS).strip().split('\n\n'),1):
        n,timing,*body=block.splitlines()
        start,stop=map(ms,timing.split(' --> '))
        require(int(n)==i and start<stop and body,'subtitle')
        cues[i]=start,stop
    require(len(cues)==meta['cues']==2324,'cue count')
    intervals = []
    prev = 0
    for line in read(root,R37).splitlines():
        if not line.startswith('| [') or '.srt' not in line:
            continue
        a,b = map(int,re.search(r'\[(\d+)–(\d+)\]',line).groups())
        time = line.split('|')[2].strip()
        require(a==prev+1 and b>=a and time==clock(cues[a][0])+'–'+clock(cues[b][0]),'R37 '+str(a))
        intervals.append((a,b,time))
        prev=b
    require(len(intervals)==137 and prev==len(cues),'R37 count')
    return meta,parts,cues,intervals,stats

def map_parts(parts,meta,cues):
    owners = {}
    shown = []
    empty = []
    end = -1
    for j,part in enumerate(parts,1):
        x,y = (part[w] for w in PEOPLE)
        for key in ('lines','first','last','shown'):
            require(x[key]==y[key],f'input disagreement in {key} at {j}')
        require(x['first']==end+1 and x['first']<=x['last'],'frame gap')
        end=x['last']
        require(x['shown'] and all(x['first']<=n<=end for n,_ in x['shown']), 'frame bounds')
        for v in (x,y):
            require(all(v[k].strip() for k in ('rules','observations','gaps')), 'no response')
            for k in ('anchors','zoom'):
                require(set(v[k])<=set(dict(x['shown'])),'outside selection')
        if not x['lines']:
            empty.append(j)
        for cue in x['lines']:
            require(cue==len(owners)+1, 'missing or repeated cue')
            owners[cue]=j
        shown.extend((t,n,j) for n,t in x['shown'])
    require(end+1==meta['frames']==411614 and len(owners)==len(cues),'input coverage')
    require(len(shown)==meta['pictures']==16673 and all(t1<t2 and f1<f2
            for (t1,f1,_),(t2,f2,_) in zip(shown,shown[1:])), 'nonmonotone frame index')
    return owners,shown,empty

def bridge(cues, owners, shown):
    times=[r[0] for r in shown]
    matches={}
    corrections=[]
    for key,(start,stop) in cues.items():
        candidates=shown[bisect_left(times,start):bisect_left(times,stop)]
        local=[r for r in candidates if r[2]==owners[key]]
        matches[key]=len(local),len(candidates)
        if candidates and not local:
            t,n,j=candidates[0]
            corrections.append([key,start,stop,owners[key],j,n,t,len(candidates)])
    return matches,corrections

def table(path,header,rows):
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def main(root,dest):
    meta,parts,cues,groups,stats=source(root)
    owners,shown,empty=map_parts(parts,meta,cues)
    matches,bridge_rows=bridge(cues,owners,shown)
    evidence=[]
    for i,(a,b,t) in enumerate(groups,1):
        ids=range(a,b+1)
        first,last=owners[a],owners[b]
        local=sum(matches[n][0]>0 for n in ids)
        global_count=sum(matches[n][1]>0 for n in ids)
        subset=parts[first-1:last]
        zooms=[sum(len(p[w]['zoom']) for p in subset) for w in PEOPLE]
        evidence.append([i,a,b,t,first,last,b-a+1,local,global_count,*zooms,
                         ' '.join(str(n) for n in ids if not matches[n][0])])
    zoom_sets = {w:{n for p in parts for n in p[w]['zoom']} for w in PEOPLE}
    result=dict(zoom_images={w:len(ids) for w,ids in zoom_sets.items()},
                zoom_shared=len(set.intersection(*zoom_sets.values())),
                zoom_union=len(set.union(*zoom_sets.values())),
                parts_without_common_zoom=sum(not set(p['Codex']['zoom']).intersection(p['Claude Code']['zoom']) for p in parts),
                intervals=len(evidence),cues=len(cues),parts_per_client=len(parts),
                frames_shown_per_client=len(shown),without_assigned_cues=empty,
                cues_with_local_time_match=sum(v[0]>0 for v in matches.values()),
                cues_with_global_time_match=sum(v[1]>0 for v in matches.values()),
                cross_part_matches=len(bridge_rows),
                adjacent_matches=sum(abs(r[3]-r[4])==1 for r in bridge_rows),
                affected_intervals=sum(bool(r[-1]) for r in evidence),
                unlinked_in_original_audit=stats['audit']['unlinked'],
                right_edge_without_image=sum(p['Codex']['last']!=p['Codex']['shown'][-1][0] for p in parts),
                semantic_quality_verified=False,lesson_accepted=False)
    dest.mkdir(exist_ok=False)
    table(dest/'intervals.csv','id cue_first cue_last r37_start_times part_first part_last cues matched_local matched_global zoom_codex_in_parts zoom_claude_in_parts missing_local_ids',evidence)
    table(dest/'neighbours.csv','cue start_ms end_ms assigned_part image_part image_id image_ms candidates',bridge_rows)
    (dest/'summary.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf8')
    return result

if __name__=='__main__':
    print(main(*map(Path,sys.argv[1:])))

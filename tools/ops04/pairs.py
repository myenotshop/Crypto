"""Offline pair timing and bounded immutable reads. No publication or decision API."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
import re
from statistics import median
import sys

from prepare import git_blob, require

LANES = {'SKR5': ('enot-ask-', r'[A-Z0-9-]{1,48}'),
         'HM': ('enot-hm-ask-', r'HM-[A-Z0-9-]+'),
         'VIDEO': ('enot-video-ask-', r'V(?:1[6-9]|[2-9][0-9]|[1-9][0-9]{2,})')}
GUIDES = {'SKR5':'обмен','VIDEO':'видеолаборатория','HM':'обучение'}
HEX = re.compile('[0-9a-f]{40}')


def read_batch(lane, commit, pins, read, parallel=True):
    """One call per participant and revision. Caller supplies trusted pins and a pure reader.
    Only common instructions and that lane's guide. Never request replies, diffs or live state.
    """
    require(lane in LANES and HEX.fullmatch(commit),'scope')
    allowed={'AGENTS.md','ПРОЧТИ-МЕНЯ-ИИ.md','карта-проекта.md',
             'обсуждения/'+GUIDES[lane]+'/README.md'}
    require(0<len(pins)<=4 and set(pins)<=allowed,'unexpected path')
    tasks=tuple(pins.items())
    require(all(HEX.fullmatch(pin) for _,pin in tasks),'missing pin')
    def verified(pair):
        path,expected=pair
        raw=read(commit,path)
        require(type(raw) is bytes and git_blob(raw)==expected,'changed or partial '+path)
        return path,raw
    if len(tasks)==1 or not parallel:
        return dict(map(verified,tasks))
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        futures=[pool.submit(verified,p) for p in tasks]
        out={}
        retry=[]
        for p,f in zip(tasks,futures):
            try:
                k,v=f.result()
                out[k]=v
            except (TimeoutError, ConnectionError):
                retry.append(p)
    for p in retry:
        k,v=verified(p)
        out[k]=v
    return {name:out[name] for name,_ in tasks}


def summarize(rows):
    """Preverified, sequential PR windows ending with a boundary ASK. No bodies."""
    seen, events=set(),{}
    for lane,n,title,created,head,branch in rows:
        require(lane in LANES and type(n) is int and n>0 and n not in seen,'PR number or lane')
        seen.add(n)
        prefix,pat=LANES[lane]
        match=re.fullmatch(fr'ENOT-{lane}-(ASK|ACK) ({pat})',title)
        require(match and HEX.fullmatch(head),'title or head')
        kind,key=match.groups()
        # COM-003 also used matching svet-ack-* names. This is a timing report, never admission.
        branch_ok = branch==prefix+key if kind=='ASK' else (
            re.fullmatch(r'claude/[^\s]+',branch) or (lane=='SKR5' and branch=='svet-ack-'+key))
        require(branch_ok,'branch')
        t=datetime.fromisoformat(created)
        require(t.tzinfo is not None and t.microsecond==0,'time')
        events.setdefault(lane,[]).append((n,kind,key,int(t.timestamp())))
    require(events,'empty window')
    result={}
    for lane,records in sorted(events.items()):
        records.sort()
        require(len(records)>=3 and len(records)%2==1,'incomplete window')
        require(len({r[2] for r in records[::2]})==len(records[::2]),'duplicate ASK')
        intervals=[]
        for a,b,c in zip(records[::2],records[1::2],records[2::2]):
            require(a[1]==c[1]=='ASK' and b[1]=='ACK' and a[2]==b[2],'not a single chain')
            require(a[3]<=b[3]<=c[3] and a[3]<c[3],'bad order')
            if lane=='VIDEO':
                require(int(c[2][1:])==int(a[2][1:])+1,'video gap')
            intervals.append((a[0],b[0],c[0],b[3]-a[3],c[3]-b[3]))
        before=[x[3] for x in intervals]
        after=[x[4] for x in intervals]
        result[lane]=dict(cycles=len(intervals),reply_s=sum(before),after_s=sum(after),
                          median_after_s=median(after),median_cycle_s=median(a+b for a,b in zip(before,after)),
                          share_after=round(sum(after)/sum(before+after),5),intervals=intervals)
    return result


if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('pairs.json')
    print(json.dumps(summarize(json.loads(source.read_text(encoding='utf-8'))),indent=2))

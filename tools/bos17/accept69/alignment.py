"""Compare ledger boundaries with originals, not judging speech by word count."""
from pathlib import Path
from audit import audit,spans,need,rows,N
from collections import Counter
from bisect import bisect_left,bisect_right
import sys,re,hashlib
def sources(src):
    raw=src.read_bytes()
    need(hashlib.sha256(raw).hexdigest()=='c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c','subtitle revision')
    cues=[]
    for i,p in enumerate(raw.decode().strip().split('\n\n'),1):
        num,t,_=p.split('\n')
        a,b=[list(map(int,re.split('[:,]',x))) for x in t.split(' --> ')]
        x,y=[((h*60+m)*60+s)*16000+ms*16 for h,m,s,ms in (a,b)]
        need(int(num)==i and (not cues or cues[-1][1]<=x) and 0<=x<y<=N,'subtitle time')
        cues.append((x,y))
    need(len(cues)==2324,'cue count')
    return cues
def read(notes):
    links={}
    for line in notes.splitlines():
        m=re.match(r'^(\S+) \[?(\d+)(?:, |–)(\d+)\)? (.+)',line)
        if not m: continue
        code,a,b,t=m.groups()
        need(code not in links,'duplicate note')
        links[code]=(int(a),int(b),t)
    return links
def align(heard,notes,src,strict=False):
    cues=sources(src)
    hits=read(notes.read_text(encoding='utf-8'))
    parts=[]
    for a,b,k in rows(heard):
        need(k in hits and hits[k][:2]==(int(a),int(b)),'note mismatch '+k)
        if not k.startswith('S'):parts.append((int(a),int(b),k))
        # In two repeats the right flank had never been presented. Take that flank only.
        elif k in ('S5','S11'):
            edge={'S5':62510880,'S11':107437120}[k]
            need(int(a)<edge<int(b),'invalid flank')
            parts.append((edge,int(b),k+'-tail'))
    axis=spans((a,b) for a,b,k in parts)
    if strict:need(axis==[[0,N]],'missing audio')
    at=0
    stats=Counter()
    for i,(a,b) in enumerate(cues+[(N,N)],1):
        for tag,left,right in [('edge' if i in [1,2325] else 'join',at,a),('cue',a,b)]:
            if tag=='cue' and i>2324:continue
            # Touching cues are tested on one sample on each side.
            x,y=(left-1,right+1) if left==right else (left,right)
            if not any(l<=x and y<=r for l,r in axis):continue
            ids=[k for u,v,k in parts if u<y and x<v]
            stats[tag]+=1
            if tag=='cue' and len(ids)>1:stats['multi']+=1
        at=b
    print('first pass',len(parts),'samples',sum(b-a for a,b in axis),'rows covered',stats)
    return stats
if __name__=='__main__':
    root=Path(sys.argv[1])
    align(root/'heard.tsv',root/'notes.md',Path(sys.argv[2]),'--complete' in sys.argv[3:])

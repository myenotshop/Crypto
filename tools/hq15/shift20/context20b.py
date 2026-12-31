"""Read-only supplements to review, never feed these to a blind test or live trading."""
import csv,hashlib,io,json,re,sys
from pathlib import Path
if not __debug__:raise RuntimeError("checks disabled")
root=Path(__file__).resolve().parents[1]
def pinned(data,digest):
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError("changed source")
    return data.decode('utf-8-sig')
def parse(data):
    s=pinned(data,'1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c')
    timeline=pinned((root/'school79/timeline.tsv').read_bytes(),'c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')
    tab=list(csv.DictReader(io.StringIO(timeline),delimiter='\t'))
    def ms(t):
        h,m,s,f=map(int,re.split('[:,]',t))
        return ((h*60+m)*60+s)*1000+f
    cues={}
    for i,(part,row) in enumerate(zip(re.split(r'\r?\n\r?\n',s.strip()),tab,strict=True),1):
        num,t,text=part.split('\n',2)
        a,b=map(ms,t.strip().split(' --> '))
        if (int(num),int(row['cue']),int(row['start_ms']),int(row['end_ms']))!=(i,i,a,b) or not text.strip():raise ValueError(i)
        cues[i]=(i,a,b,text)
    assert len(cues)==2324
    return cues
ZONES=((615,618),(619,634),(733,757),(758,773),(774,810),(890,891),(981,1002),(1035,1038),(2084,2091),(2170,2173))
def prepare(cues,a,b,zones=ZONES):
    if type(a)!=int or type(b)!=int or not 1<=a<=b<=2324:raise ValueError("target")
    spans=[(a,b)]+[(x,y) for x,y in zones if x<=b and y>=a]
    lo=min(x for x,y in spans)
    hi=max(y for x,y in spans)
    return (a,b),tuple(cues[i] for i in range(lo,hi+1))
def verify(expected,received):
    if expected!=received:raise ValueError("incomplete or mismatched material")
def rejected(fn,*args):
    try:fn(*args)
    except ValueError:return 1
    raise AssertionError("fault not caught")
def test(path):
    src=path.read_bytes()
    cues=parse(src)
    rejected(parse,src.replace(b'97.',b'98.',1))
    # Declared separately from planner, including both outer limits of each expected answer.
    reference={617:(615,618),624:(619,634),736:(733,757),768:(758,773),
               782:(774,810),796:(774,810),890:(890,891),995:(981,1002),
               1036:(1035,1038),2085:(2084,2091),2172:(2170,2173)}
    n=bad=0
    for lo,hi in sorted(set(reference.values())):
        print('targets',lo,'through',hi,'expected context',lo,hi)
        for addr in range(lo,hi+1):
            n+=1
            key=(addr,addr)
            body=tuple(cues[i] for i in range(lo,hi+1))
            expected=(key,body)
            verify(expected,prepare(cues,*key))
            for j,record in enumerate(body):
                bad+=rejected(verify,expected,(key,body[:j]+body[j+1:]))
                modified=record[:3]+(record[3]+'?',)
                bad+=rejected(verify,expected,(key,body[:j]+(modified,)+body[j+1:]))
            for revised in ((lo+1,hi),(lo,hi-1)):
                zones=tuple(revised if z==(lo,hi) else z for z in ZONES)
                if revised[0]<=addr<=revised[1]:bad+=rejected(verify,expected,prepare(cues,*key,zones))
    for a,b,lo,hi in [(617,624,615,634),(768,782,758,810),(733,746,733,757)]:
        verify(((a,b),tuple(cues[i] for i in range(lo,hi+1))),prepare(cues,a,b))
    print('checked',len(cues),'SRT addresses,',n,'single targets, 3 intervals, rejected',bad,'packet changes plus altered SRT')
    print('after cue 1220: do not infer missing question. No automated answer grading or model calls.')
if __name__=='__main__':test(Path(sys.argv[1]))

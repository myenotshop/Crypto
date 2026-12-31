"""Cross-check 1.7 delivered timestamps and identify cuts, without transcribing audio."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from argparse import ArgumentParser
from check_listening_103ya20 import (need, union, length, minus, timeline, END, SNAP,
                                      first_rows, HERE)

DIGEST={
 'complete.tsv':'1c8e6b76ae013fae13079381dabbf9e41e1936de0a89a43dfb13b6f4433166b8',
 'intervals.tsv':'eb881634f8b4d2232c39f6d3ed877b370ce76fe4dec25023a30b7d4b8562e119',
 'addressed.tsv':SNAP,
 'quotes-g71.tsv':'51b2571392fd38c310f5bc1d536518338ed2ed1ac320445bab5a989b3d339832',
}


def load(root,name):
    raw=(root/name).read_bytes()
    need(sha256(raw).hexdigest()==DIGEST[name],name)
    return raw


def table(raw):
    return [s.split('\t') for s in raw.decode().splitlines()[1:]]


def match(windows,notes,cues):
    seen=set()
    primary=[]
    extras=[]
    delivered=[]
    j=0
    for key,a,b,p,start,end in windows:
        need(key not in seen and p in ('1','2'),'id or pass')
        seen.add(key)
        need(j<len(notes) and notes[j][:3]==[p,a,b],'mismatch '+key)
        j+=1
        a,b=int(a),int(b)
        need(0<=a<b<=END,'bounds')
        indices=[str(i) for i,(x,y) in enumerate(cues,1) if a<y and b>x] or ['-']
        need([start,end]==[indices[0],indices[-1]],'cue '+key)
        if p=='1':
            primary.append((a,b))
        else:
            # Reconstruct only what had never been delivered up to this point.
            for left,right in minus([(a,b)],delivered):
                need(j<len(notes) and notes[j][:3]==['1',str(left),str(right)]
                     and key in notes[j][3],'tail '+key)
                j+=1
                extras.append((key,left,right))
        delivered.append((a,b))
    need(j==len(notes),'unmatched notes')
    need(union(delivered)==[(0,END)],'missing')
    need(minus([(0,END)],primary)==[(a,b) for k,a,b in extras],'extra accounting')
    return delivered,extras


def classify(t,cues):
    for i,((x,y),(a,b)) in enumerate(zip(cues,cues[1:]),1):
        if x<t<y:
            return 'внутри',i
        if y==t==a:
            return 'стык',i
        if y<t<a:
            return 'промежуток',i
        if t==y or t==a:
            return 'край',i
    if cues[-1][0]<t<cues[-1][1]:
        return 'внутри',len(cues)
    return 'вне',0


def cuts(spans,cues,quotes):
    # A time is not a cut when ANY recorded presentation includes both sides.
    rows=[]
    for t in sorted({b for a,b in spans if b<END}):
        if not any(x<t<y for x,y in spans):
            tag,num=classify(t,cues)
            planned=','.join(k for k,a,b in quotes if a<t<b) or '-'
            rows.append((t,tag,num,planned))
    return rows


def build(root,quotes):
    cues=timeline()[0]
    full=load(root,'complete.tsv')
    need(full.startswith(load(root,'addressed.tsv')),'edited prefix')
    first=first_rows(root/'complete.tsv',DIGEST['complete.tsv'])
    windows=table(load(root,'intervals.tsv'))
    spans,extra=match(windows,table(full),cues)
    q=[(n,int(a),int(b)) for n,_,a,b in table(load(quotes,'quotes-g71.tsv'))]
    need(union([(a,b) for a,b,*_ in first])==union(spans),'union')
    rows=cuts(spans,cues,q)
    print('delivered',len(spans),'union',length(union(spans)),'first rows',len(first),
          'unique tails',extra)
    print('cuts',Counter(k for _,k,*_ in rows))
    print('within quote bounds only',Counter(k for _,k,_,q in rows if q!='-'))
    return 'отсчёт\tвид\tномер_внутри_или_слева\tинтервал_Г71\n'+''.join(
        '\t'.join(map(str,row))+'\n' for row in rows)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('accept69',type=Path)
    parser.add_argument('school103_g71',type=Path)
    a=parser.parse_args()
    need(build(a.accept69,a.school103_g71)==
         (HERE/'stitches-103ya23.tsv').read_text(encoding='utf8'),'cut table')

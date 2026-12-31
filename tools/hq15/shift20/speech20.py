"""Check addresses and coverage of logged windows. Does not check what was heard."""
import csv, io, hashlib, sys
from pathlib import Path
here=Path(__file__).resolve().parent
def load(name,digest):
    raw=(here.parent/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    return list(csv.DictReader(raw.decode().splitlines(),delimiter='\t'))
if not __debug__:raise ValueError("checks disabled")
timeline=load('school79/timeline.tsv','c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')
links=load('shift17/links.tsv','594b2b4f399769dc5fe69d8cd4a84953ef5c4aa12fdc51186c1b375aa16db5d8')
cuts=[1902,1920,1938,1956,1974,1990,2004]
clips=list(zip(cuts,cuts[1:]))+[(2003.4,2015),(2015,2028),(2027.7,2041),(2041,2051.3),(2051,2067),(2067,2083),(2082.7,2097)]
clips.extend((t,t+17) for t in range(2097,2369,17))
clips.extend([(2368,2380),(2580,2597.5),(2596,2609.5),(2608,2625),(2624,2642)])
clips.extend((t,t+17) for t in range(2379,2583,17))
clips.sort()
windows=[(round(p*16000),round(q*16000)) for p,q in clips]
def build(rows,spans):
    out=io.StringIO()
    w=csv.writer(out,delimiter='\t',lineterminator='\n')
    w.writerow('after_cue gap_start gap_end_exclusive left_note right_note both_cues_start both_cues_end listening_intervals second_audio'.split())
    for start,end in [(575,807)]:
        count=0
        for i in range(start,end+1):
            a,b=timeline[i-1:i+1]
            row=rows[i]
            x,l,h,y=[int(r[k+'_ms'])*16 for r,k in [(a,'start'),(a,'end'),(b,'start'),(b,'end')]]
            assert int(row['after_cue'])==i==int(a['cue'])==int(b['cue'])-1
            assert x<l<=h<y and (l,h)==(int(row['start_sample']),int(row['end_exclusive']))
            left,right=row['left_note'],row['right_note']
            assert (left,right)==(a['school/note'],b['school/note']) and row['second_audio']=='open'
            count+=int(left!=right)
            hits=sorted((p,q) for p,q in spans if p<y and q>x)
            edge=x
            for p,q in hits:
                assert p<=edge,(i,p,edge)
                edge=max(q,edge)
            assert edge>=y,(i,edge,y)
            w.writerow([i,l,h,left,right,x,y,','.join(f'{p}-{q}' for p,q in hits),'open'])
        if rows is links and spans is windows:print(start,end,end-start+1,'seams',count,'between notes',end-start+1-count,'inside a note')
    return out.getvalue()
tab=build(links,windows)
def reject(rows,spans):
    try:build(rows,spans)
    except AssertionError:return
    raise AssertionError('missed corruption')
for i in [575,617,621,624,634,687,721,795,798,807]:
    for k,v in [('end_exclusive',int(links[i]['end_exclusive'])+1),('right_note','unknown'),('second_audio','closed')]:
        copy=links.copy()
        copy[i]=dict(links[i],**{k:v})
        reject(copy,windows)
for i in range(len(windows)):reject(links,windows[:i]+windows[i+1:])
path=here/'speech20.tsv'
if '--write' in sys.argv:
    with path.open('x') as f:f.write(tab)
else:assert path.read_text()==tab
print('30 wrong links or statuses and',len(windows),'missing clips rejected. Units: 16 kHz samples, right edge excluded. No second listening.')

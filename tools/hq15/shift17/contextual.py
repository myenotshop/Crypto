"""One row per boundary. Context pointers are continuous, never an approval."""
from pathlib import Path
import csv,sys
from speech import out,size,timeline,merge
here=Path(__file__).resolve().parent
samples=lambda x:round(x*16000)
heard=[(0,10.2),(13.5,17),(37.9,43.7),(52.5,59.8),(63.4,78.5),(100.8,104),(140,146.5),(151,164),(170,174.8),(181.9,191.9),(212.7,229.4),(239.5,247.3),(262.3,268.5),(277.3,283.6),(294.2,302.1),(6854,6860.203),(0,0.47),(183.72,188.07),(104.01,105.87),(204.92,207.3),(6857.02,6860.203),(229.4,239.5),(164,170)]
heard=[(samples(a),min(samples(b),size)) for a,b in heard]
meaning={0:'right',2:'unclear',5:'unclear',15:'transition',20:'unclear',24:'unclear',25:'unclear',33:'transition',34:'unclear',44:'transition',47:'right',50:'transition',54:'transition',58:'unclear',63:'right',70:'transition',79:'transition',88:'unclear',94:'transition',99:'transition',1134:'disputed',2039:'right',2140:'left',2288:'unclear',2324:'left'}
def context(i,a,b):
    lo,hi=max(0,a-32000),min(size,b+32000)
    return lo,hi
union=merge(context(i,a,b) for i,a,b,*rest in out)
inside=sum(any(int(row['start_ms'])*16<p<int(row['end_ms'])*16 for row in timeline) for pair in union for p in pair)
print('raw cuts within cues',inside,'of',len(union)*2)
notes={}
for r in timeline:
    k=r['school/note']
    notes.setdefault(k,[]).extend([16*int(r['start_ms']),16*int(r['end_ms'])])
expanded=[]
records=[]
for i,a,b,left,right,kind,typ,logs,source,status in out:
    lo,hi=context(i,a,b)
    edges=[v for k in (left,right) if k!='-' for v in notes[k]]
    start=min(lo,min(edges));stop=max(hi,max(edges))
    expanded.append((start,stop))
    where=[]
    if 'in00' in source:where.append(f'in00@{lo}-{hi}')
    if 'shift17' in source:
        where+= [f'shift17@{x}-{y}' for x,y in heard if x<=a<=b<=y]
        assert any(s.startswith('shift17@') for s in where)
    if 'source' in source:where.append('source@limits_unknown')
    records.append([i,start,stop,','.join(where) or '-',meaning.get(i,'unassigned'),status])
assert merge(expanded)==[[0,size]] and len(records)==2325
print('whole neighboring notes plus +/-2s are one continuous track',size,'samples')
print('10974.469 s repeated vs',size/16000,'s continuous, saved pct',round(100*(1-size/sum(y-x for x,y in (context(i,a,b) for i,a,b,*rest in out))),3))
if '--write' in sys.argv:
    with (here/'context.tsv').open('x',encoding='utf8') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow('after_cue context_start context_end_exclusive listening_reference attribution second_audio'.split())
        writer.writerows(records)

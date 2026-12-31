"""Audit previously reported intervals, not the correctness of the listening."""
import sys,runpy,csv
from pathlib import Path
if not __debug__:raise ValueError()
here=Path(__file__).resolve().parent
s=runpy.run_path(str(here/'seams.py'))
a=runpy.run_path(str(here/'early.py'))
links=s['links']
spans=list(a['old'])+a['new']
for folder,filename,first,last in [('shift17','all19.tsv',306,574),('shift20','speech20.tsv',575,807)]:
    rows=list(csv.DictReader((here.parent/folder/filename).read_text().splitlines(),delimiter='\t'))
    assert [int(r['after_cue']) for r in rows]==list(range(first,last+1))
    for i,r in enumerate(rows,first):
        l=links[i]
        assert (r['gap_start'],r['gap_end_exclusive'],r['second_audio'])==(l['start_sample'],l['end_exclusive'],'open')
        spans.extend(tuple(map(int,x.split('-'))) for x in r['listening_intervals'].split(','))
zeros=[tuple(map(int,r['zero_only_interval'].split('-'))) for r in a['read']('all19.tsv') if r['zero_only_interval']!='-']
assert zeros==[(21829460,22109706),(23596538,26335653)]
spans.append((2633*16000,2647*16000))
for name in ('w','more','mid','last','end_spans'):
    spans.extend((x*16,y*16) for x,y in s[name])
spans.append((6856*16000,109763243))
def merge(xs):
    out=[]
    for x,y in sorted(xs):
        assert 0<=x<y<=109763243
        if out and x<=out[-1][1]:out[-1]=(out[-1][0],max(y,out[-1][1]))
        else:out.append((x,y))
    return out
assert merge(spans)==[(0,23600000),(26334400,109763243)]
print("digital silence only 23600000..26334400, per all19")
spans.extend(zeros)
print('union',merge(spans))
assert merge(spans)==[(0,109763243)]
assert all(int(l['after_cue'])==i and l['second_audio']=='open' for i,l in enumerate(links))
def visit(rows):
    assert [int(l['after_cue']) for l in rows]==list(range(2325))
    for i,l in enumerate(rows):
        x=int(l['start_sample'])
        y=int(l['end_exclusive'])
        assert x==(s['c'][i][2]*16 if i else 0)
        assert y==(s['c'][i+1][1]*16 if i<2324 else 109763243)
visit(links)
for i in [0,1,99,305,306,574,575,807,808,809,810,1104,1252,1340,1668,2323,2324]:
    edited=links.copy()
    edited[i]=dict(edited[i],start_sample=str(int(edited[i]['start_sample'])+1))
    try:visit(edited)
    except AssertionError:continue
    raise AssertionError(i)
print('2323 internal seams, 2 edges, 17 displaced samples rejected; second audio open at all 2325 addresses')

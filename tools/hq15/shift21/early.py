"""Complement previously documented windows only. Times in 16 kHz samples."""
import csv,re,sys
from pathlib import Path
if not __debug__:raise ValueError()
root=Path(__file__).resolve().parent.parent
def read(name):return list(csv.DictReader((root/'shift17'/name).read_text().splitlines(),delimiter='\t'))
old=set()
for row in read('whole.tsv')[:306]:
    old.update((int(a),int(b)) for a,b in re.findall(r'shift17@(\d+)-(\d+)',row['listening_reference']))
old.update((int(r['window_start']),int(r['window_end_exclusive'])) for r in read('gaps18.tsv'))
old.update((round(x*16000),round(y*16000)) for x,y in [(441.1,461.9),(487.2,503.3),(517,536.9),(537,546),(817,832),(862.4,873)])
left=0
new=[]
for x,y in sorted(old):
    while left<x:
        end=min(x,left+17*16000)
        new.append((left,end))
        left=end
    left=max(left,y)
assert left>=864420*16
assert not any(x<b and y>a for x,y in old for a,b in new)
links=read('links.tsv')
def covered(intervals,x,y):
    for a,b in sorted(intervals):
        if a<=x:x=max(x,b)
    return x>=y
n=m=0
for i,r in enumerate(links[1:306],1):
    assert i==int(r['after_cue']) and r['second_audio']=='open'
    a,b=int(r['start_sample'])-1,int(r['end_exclusive'])+1
    assert covered(list(old)+new,a,b)
    if not covered(old,a,b):
        n+=1
        m+=r['left_note']!=r['right_note']
print('seams with missing samples',n,'between notes',m,'within',n-m,'new windows',len(new),'seconds',sum(y-x for x,y in new)/16000)
for i,(x,y) in enumerate(new):
    assert not covered(list(old)+new[:i]+new[i+1:],0,864420*16)
    print(x,y)

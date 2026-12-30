"""Audit listening windows against the exact archive, SRT and note map. Does not grade speech."""
import sys,hashlib,csv,zipfile,io
from pathlib import Path
if not __debug__:raise ValueError('assertions required')
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'shift20'))
from context20b import parse
c=parse(Path(sys.argv[1]).read_bytes())
def digest(v):return hashlib.sha256(v).hexdigest()
with zipfile.ZipFile(sys.argv[2]) as z:
    assert digest(z.read('audio.flac'))=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'
    assert digest(z.read('index.json'))=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'
links=(base.parent/'shift17/links.tsv').read_bytes()
assert digest(links)=='594b2b4f399769dc5fe69d8cd4a84953ef5c4aa12fdc51186c1b375aa16db5d8'
links=list(csv.DictReader(io.StringIO(links.decode()),delimiter='\t'))
notes=list(csv.DictReader((base.parent/'school79/timeline.tsv').read_text().splitlines(),delimiter='\t'))
def windows(a,b):
    while a<b:
        yield a*1000,min(a+17,b)*1000
        if a+17>=b:return
        a+=16
seq=[2640,2656,2797,2909,3054,3198,3330,3484]
w=[(2640000,2657000)]+[p for i,j in zip(seq[1:],seq[2:]) for p in windows(i,j)]
def check(w,first,last):
    cross=0
    split=[]
    for i in range(first,last+1):
        a,b=c[i][1:3]
        if not any(x<=a<b<=y for x,y in w):split.append(i)
        if i==last:break
        d,e=c[i+1][1:3]
        l=links[i]
        assert (int(l['after_cue']),int(l['start_sample']),int(l['end_exclusive']),l['left_note'],l['right_note'],l['second_audio'])==(i,b*16,d*16,notes[i-1]['school/note'],notes[i]['school/note'],'open')
        cross+=l['left_note']!=l['right_note']
        edge=a
        for x,y in sorted(w):
            if x<=edge:edge=max(edge,y)
        assert edge>=e,i
    return cross,split
def test(w,first,last):
    n,s=check(w,first,last)
    for k in range(len(w)):
        try:check(w[:k]+w[k+1:],first,last)
        except AssertionError:continue
        raise AssertionError(k)
    print(first,last,'seams',last-first,'between notes',n,'within',last-first-n,'missing window tests',len(w),'split cues',s)
test(w,810,1104)
test([(3795000,3812000),(3811000,3828000)],1219,1224)
# Use the already heard separate check as the bridge.
more=list(windows(3478,3623))+list(windows(3622,3801))[:-1]+[(3795000,3812000),(3811000,3828000)]+list(windows(3822,3892))
test(more,1104,1252)
mid=list(windows(3886,4015))+list(windows(4014,4134))
test(mid,1252,1340)
last=list(windows(4128,4305))+list(windows(4303,4479))+list(windows(4477,4510))+list(windows(4509,4530))+list(windows(4528,4662))+list(windows(4660,4821))+list(windows(4820,4990))
test(last,1340,1668)
end=[(4985,5162),(5161,5354),(5353,5530),(5529,5710),(5709,5918),(5917,6100),(6099,6206),(6222,6410),(6424,6584),(6583,6730),(6729,6860)]
# 6205-6223 reused from shift20 reading20b, 6408-6425 from reading2.
end_spans=sorted([p for x,y in end for p in windows(x,y)]+[(6205000,6223000),(6408000,6425000)])
assert end_spans.pop()==(6857000,6860000)  # redundant after the last cue
test(end_spans,1668,2324)
assert int(links[2324]["start_sample"])==c[2324][2]*16==109712320
assert int(links[2324]["end_exclusive"])==109763243
print("tail 6856 s to EOF reviewed separately",109763243-109712320,"samples after 2324")

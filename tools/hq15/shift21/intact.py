"""Target only cues split across original listening clips."""
import sys,ast,hashlib,csv
from pathlib import Path
if not __debug__:raise ValueError()
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'shift20'))
from context20b import parse
c=parse(Path(sys.argv[1]).read_bytes())
selected=[]
for line in (base/'seams.txt').read_text().splitlines():
    if ' split cues ' in line and not line.startswith('1219 '):
        selected.extend(ast.literal_eval(line.split(' split cues ')[1]))
assert len(set(selected))==len(selected)==111
windows=[]
for i in selected:
    a,b=c[i][1:3]
    if windows and b+1000<=windows[-1][0]*1000+17000:
        windows[-1][1]=max(windows[-1][1],(b+1999)//1000)
        windows[-1][2].append(i)
    else:windows.append([a//1000-1,(b+1999)//1000,[i]])
for x,y,ids in windows:
    reuse={"818":(2663,2680),"858,862":(2778,2804),"966":(3076,3092),"1096":(3450,3466),"1037":(3273,3290),"1026":(3241,3258),"1708":(5139,5156)}
    if ids==[858,862]:
        for n,start in [(858,2778),(862,2788)]:
            assert 1000*start<=c[n][1]<c[n][2]<=1000*(start+16)
            print(start,start+16,n,"prior")
        continue
    reused=str(ids[0]) in reuse
    if reused:x,y=reuse[str(ids[0])]
    assert y-x<=17 and all(x*1000<c[i][1]<c[i][2]<y*1000 for i in ids)
    print(x,y,','.join(map(str,ids)),"prior" if reused else "extra")

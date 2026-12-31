"""Cross-reference the existing listening logs. Every row remains open to a second listener."""
from pathlib import Path
import csv,hashlib,json,sys
from collections import Counter
here=Path(__file__).resolve().parent
base=here.parent
if not __debug__:raise RuntimeError("run with assertions")
def rows(path):
    with (base/path).open(encoding="utf8") as f:return list(csv.DictReader(f,delimiter='\t'))
def checksum(p):return hashlib.sha256((base/p).read_bytes()).hexdigest()
assert checksum('in00/gaps.tsv')=='d661a00928ac8744892ccb1932d9a5f6c10000d979fa3329867ec7d2ecc73650'
timeline=rows('school79/timeline.tsv')
gaps=rows('in00/gaps.tsv')
size=109763243
def merge(pairs):
    result=[]
    for a,b in sorted(pairs):
        if result and a<=result[-1][1]:result[-1][1]=max(result[-1][1],b)
        else:result.append([a,b])
    return result
def span(pairs):return sum(y-x for x,y in pairs)
logs=[]
for n in [65,66,67,69,70,72,74,75,76,78,79]:
    idx=json.loads((base/f'school{n}/cue_index.json').read_bytes())
    assert idx['subtitles']=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c'
    assert idx['audio']=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'
    for j,(a,b) in enumerate(idx['windows_ms'],1):logs.append((a*16,min(size,b*16),f'{n}/{j}'))
for j,(a,b) in enumerate(json.loads((base/'school80/windows.json').read_bytes()),1):
    logs.append((a*16000,min(size,b*16000),f'80/{j}'))
assert merge((a,b) for a,b,_ in logs)==[[0,size]]
old={i-1 for i in (35,64,249,250,492,494,630,635,948,1035,1285,1506,1670,1680,1695,1720,2129,2249)}
in00={1134,1483,1518,1589,1808,1873,1949,2039,2055,2140,2274,2288}
now={0,2,5,15,20,24,25,33,34,44,47,50,54,58,63,70,79,88,94,99,2324}
def index(t,g):
    assert len(t)==2324 and len(g)==2325
    out=[]
    for i,r in enumerate(g):
        a,b=int(r['start_sample']),int(r['end_exclusive'])
        assert i==int(r['after_cue']) and 0<=a<=b<=size and b-a==int(r['samples'])
        assert a==(int(t[i-1]['end_ms'])*16 if i else 0)
        assert b==(int(t[i]['start_ms'])*16 if i<len(t) else size)
        left=t[i-1]['school/note'] if i else '-'
        right=t[i]['school/note'] if i<len(t) else '-'
        if i<len(t):assert int(t[i]['cue'])==i+1 and '/' in right
        kind='edge' if i in (0,len(t)) else 'same' if left==right else 'change'
        x,y=(a,b) if a<b else (a-1,b+1)
        hits=[(max(x,l),min(y,h),ref) for l,h,ref in logs if l<y and x<h]
        assert merge((l,h) for l,h,_ in hits)==[[x,y]]
        refs=','.join(str(ref) for l,h,ref in hits)
        evidence=','.join(k for k,values in [('source',old),('in00',in00),('shift17',now)] if i in values) or '-'
        out.append([i,a,b,left,right,kind,'gap' if b>a else 'join',refs,evidence,'open'])
    return out
out=index(timeline,gaps)
assert {r[0] for r in out if 1<=r[0]<100 and r[5]=='change'}==now-{0,2324}
print('all rows',len(out),'internal',Counter((r[5],r[6]) for r in out[1:-1]))
print('prior distinct',len(old|in00),'plus shift17',len(now-old-in00),'total explicitly indexed',len(now|old|in00))
for name,ids in [('source',old),('in00',in00),('now',now)]:
    print(name,'would miss with change-only',sorted(i for i in ids if out[i][5]=='same'))
for i in [58,1134,2039,2140,2288]:print(*out[i])
for pad in (1,2,3):
    pairs=[(max(0,a-pad*16000),min(size,b+pad*16000)) for i,a,b,*_ in out]
    joined=merge(pairs)
    assert all(any(l<=a<=b<=h for l,h in joined) for a,b in pairs)
    print('pad',pad,'input_s',span(pairs)/16000,'union_s',span(joined)/16000,'windows',len(joined),'avoided_pct',round(100*(1-span(joined)/span(pairs)),2))
for corrupt in [gaps[:-1],gaps[:9]+[gaps[8]]+gaps[10:],[dict(gaps[0],end_exclusive='7519')]+gaps[1:]]:
    try:index(timeline,corrupt)
    except AssertionError:pass
    else:raise AssertionError('mutant')
print('rejected dropped edge, duplicate, shortened interval')
if '--export' in sys.argv:
    w=csv.writer((here/'links.tsv').open('x',encoding='utf8'),delimiter='\t',lineterminator='\n')
    w.writerow('after_cue start_sample end_exclusive left_note right_note relation type windows explicit_reference second_audio'.split())
    w.writerows(out)

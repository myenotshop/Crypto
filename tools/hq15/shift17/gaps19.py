"""Join earlier and current listening windows. Preserve sample-exact holes."""
from pathlib import Path
import sys,csv,hashlib,itertools,io,subprocess
from decimal import Decimal
from array import array
here=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('assertions required')
def sample(x):
    y=Decimal(str(x))*16000
    assert y==int(y)
    return int(y)
spans=[
(862.4,873),(876.8,893.6),(913.5,925.8),(925.8,944.8),(944.8,960),(959.7,977),(977,994),
(994,1007),(1007,1023),(1023,1037),
(1033.2,1051.4),(1051,1069),(1068,1083),(1082,1100.7),(1100.7,1114.5),(1114,1117.3),
(1117,1133),(1133,1149),(1149,1168),(1168,1183),(1183,1200),(1200,1216),(1216,1235),
(1235,1252),(1252,1268),(1268,1286),(1285.5,1303),(1303,1319.8),(1319.8,1335),
(1335,1351),(1351,1369),(1369,1387.5),(1387.5,1403),(1402.8,1416.5),(1416.5,1432),
(1432,1449),(1448.7,1463),(1463,1475),(1645.9,1664),(1664,1682.8),(1682.8,1701.3),
(1701,1717),(1717,1734),(1734,1751),(1751,1768),(1768,1777)]
spans=[(sample(a),sample(b)) for a,b in spans]
rows=list(csv.DictReader((here/'links.tsv').read_text().splitlines(),delimiter='\t'))
assert [int(r['after_cue']) for r in rows]==list(range(2325))
zeros={474:(21829460,22109706),487:(23596538,26335653)}
def scan(flac):
    with open(flac,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'
    for i in (474,479,487):
        l,r=(int(rows[i][key]) for key in ['start_sample','end_exclusive'])
        raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(l/16000),'-i',flac,'-t',str((r-l)/16000),'-f','s16le','-'])
        pcm=array('h',raw)
        assert len(pcm)==r-l
        cur=l;found=[]
        for z,values in itertools.groupby(pcm,key=lambda x:x==0):
            n=sum(1 for _ in values)
            if z and n>=16000:found.append((cur,cur+n))
            cur+=n
        print('after',i,'gap',l,r,'whole zero runs >=1s',found)
        assert found==([zeros[i]] if i in zeros else [])
def emit():
    result=io.StringIO()
    w=csv.writer(result,delimiter='\t',lineterminator='\n')
    w.writerow('after_cue gap_start gap_end_exclusive listening_intervals zero_only_interval left_note right_note second_audio'.split())
    counts=[]
    for i in range(306,523):
        item=rows[i]
        if item['left_note']==item['right_note']:continue
        a,b=[int(item[k]) for k in ['start_sample','end_exclusive']]
        clips=[(x,y) for x,y in spans if x<b and y>a]
        if not clips or min(x for x,y in clips)>=a or max(y for x,y in clips)<=b:
            clips=[(x,y) for x,y in spans if x<=b and y>=a]
        combined=sorted(clips+([zeros[i]] if i in zeros else []))
        assert combined[0][0]<a<=b<combined[-1][1],i
        assert all(y>=p for (x,y),(p,q) in zip(combined,combined[1:])),i
        w.writerow([i,a,b,','.join(f'{x}-{y}' for x,y in clips),('%s-%s'%zeros[i]) if i in zeros else '-',item['left_note'],item['right_note'],'open'])
        counts.append(i)
    assert sum(i<=447 for i in counts)==22 and sum(i<=474 for i in counts)==27
    print('cross-note addresses',len(counts),'through 447:22, through 474:27, second listener pending')
    return result.getvalue()
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]!='--write':scan(sys.argv[1])
    tab=emit()
    dst=here/'gaps19.tsv'
    if '--write' in sys.argv:
        with dst.open('x') as f:f.write(tab)
    else:assert dst.read_text()==tab

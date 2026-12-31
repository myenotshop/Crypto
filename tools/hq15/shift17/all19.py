"""Both kinds of seam, including subtitle boundaries inside a single note."""
import csv,sys,hashlib,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gaps19 import spans,rows,sample,zeros
here=Path(__file__).resolve().parent
path=here.parent/'school79/timeline.tsv'
if not __debug__:raise RuntimeError('assertions required')
assert hashlib.sha256(path.read_bytes()).hexdigest()=='c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65'
timeline=list(csv.DictReader(path.read_text().splitlines(),delimiter='\t'))
added=[(872,877.5),(893,904),(904,914),(1774,1791.5),(1791.5,1809.5),(1809.5,1827),(1827,1845),(1845,1862),(1862,1878),(1878,1894),(1894,1902),(1899,1908)]
windows=sorted(spans+[(sample(x),sample(y)) for x,y in added])
def build(source):
    cross=0
    output=io.StringIO()
    writer=csv.writer(output,delimiter='\t',lineterminator='\n')
    writer.writerow('after_cue gap_start gap_end_exclusive left_note right_note both_cues_start both_cues_end listening_intervals zero_only_interval second_audio'.split())
    for i in range(306,575):
        r=source[i]
        a,b=timeline[i-1:i+1]
        def at(row,key):return int(row[key+'_ms'])*16
        x,l,h,y=at(a,'start'),at(a,'end'),at(b,'start'),at(b,'end')
        assert int(r['after_cue'])==int(a['cue'])==i==int(b['cue'])-1
        assert (l,h)==(int(r['start_sample']),int(r['end_exclusive']))
        assert r['left_note']==a['school/note'] and r['right_note']==b['school/note']
        assert x<l<=h<y and r['second_audio']=='open'
        cross+=int(r['left_note']!=r['right_note'])
        clips=[(p,q) for p,q in windows if p<y and q>x]
        series=sorted(clips+[z for z in zeros.values() if z[0]<y and z[1]>x])
        end=x
        for p,q in series:
            assert p<=end,(i,end,p)
            end=max(q,end)
        assert end>=y,(i,end,y)
        writer.writerow([i,l,h,r['left_note'],r['right_note'],x,y,','.join(f'{p}-{q}' for p,q in clips),('%s-%s'%zeros[i]) if i in zeros else '-','open'])
    assert cross==50
    return output.getvalue()
tab=build(rows)
for i in (306,332,387,402,432,456,474,487,574):
    test=rows.copy()
    test[i]=dict(rows[i],end_exclusive=str(int(rows[i]['end_exclusive'])+1))
    try:build(test)
    except AssertionError:pass
    else:raise AssertionError('missed shift')
p=here/'all19.tsv'
if '--write' in sys.argv:
    with p.open('x') as f:f.write(tab)
else:assert p.read_text()==tab
print('306..574: 269 seams, 50 different notes, 219 same note, both cues covered by window unions including measured zero spans; 9 shifted boundaries rejected; no second listener')

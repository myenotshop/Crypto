"""Compare the same generated source at both revisions. No media leaves temp."""
from pathlib import Path
import hashlib,subprocess,tempfile,sys
import engine,readers,sequence

def test(folder):
    movie=folder/'chart.mkv'
    vf=("color=c=black:s=1280x720:r=20:d=4,format=rgb24,"
        "drawgrid=w=80:h=60:t=1:c=gray:enable='lt(n,45)',"
        "drawgrid=w=160:h=120:t=1:c=gray:enable='gte(n,45)',"
        "drawbox=x=12:y=31:w=720:h=1:t=fill:c=white:enable='between(n,9,14)+between(n,60,65)'")
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',vf,'-c:v','ffv1','-threads','2',str(movie)],check=True)
    v,d,_=engine.probe(movie)
    rows=engine.scan(movie,v,d,folder)
    assert len(rows)==80 and all(t==i/20 for i,(t,_) in enumerate(rows))
    cues=[dict(number=1,stamp='1s',text='x',start_ms=1000,end_ms=2000)]
    ids=engine.choose(rows,cues)
    print('selected',ids)
    print('changes',[(i,d) for i,(_,d) in enumerate(rows) if d])
    assert {8,9,14,15,45,59,60,65,66}<=set(ids)
    assert (44 in ids)==('--before' not in sys.argv)
    # For a pixel-for-pixel comparison also decode the missing frame on baseline.
    ids=sorted(set(ids)|{44})
    engine.extract(movie,v,ids,folder,rows)
    picks=[dict(i=i,t=rows[i][0],change=rows[i][1]) for i in ids]
    blocks=sequence.plan(folder,dict(cues=cues,count=len(rows),picks=picks))
    assert [c for b in blocks for c in b['lines']]==cues
    assert [x['i'] for b in blocks for x in b['shots']]==ids
    def png(i):return (folder/engine.pic(i)).read_bytes()
    assert png(8)==png(15)!=png(9)==png(14)
    assert png(59)==png(66)!=png(60)==png(65)
    assert png(44)!=png(45)
    with tempfile.TemporaryDirectory() as tmp:
        sheets=readers.boards(folder,picks,Path(tmp))
        print('native',hashlib.sha256(b''.join(map(png,ids))).hexdigest())
        print('sheets',hashlib.sha256(b''.join(f.read_bytes() for f in sheets)).hexdigest())
with tempfile.TemporaryDirectory() as tmp:test(Path(tmp))

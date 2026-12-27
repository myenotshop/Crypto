"""Synthetic 60-second regression, including last frame. Run without -O."""
import tempfile,time,json,subprocess
from pathlib import Path
import review,verify
with tempfile.TemporaryDirectory() as td:
 d=Path(td);src=d/'synthetic.mp4'
 v="color=c=0x122536:s=1280x720:r=25:d=60,drawgrid=w=40:h=40:t=1:c=white@0.3,drawbox=x=1060:y=335:w=3:h=25:t=fill:c=red:enable='eq(n,1)+eq(n,750)+eq(n,1499)'"
 base='0.18*sin(2*PI*300*t)'
 change='0.08*sin(2*PI*900*t)*between(t,29.8,30.2)'
 subprocess.run(['ffmpeg','-v','error','-n','-f','lavfi','-i',v,'-f','lavfi','-i',f"aevalsrc='{base}+{change}|{base}-{change}':s=16000:d=60",'-c:v','libx264','-qp','0','-preset','veryfast','-c:a','alac',str(src)],check=True)
 start=time.monotonic()
 ready=review.build(src,d)
 verify.verify(ready,src)
 print("build_verify",round(time.monotonic()-start,3))
 for side in 'AB':
    s=ready/side
    f=[json.loads(row) for row in (s/'screen/frames.jsonl').read_text().splitlines()]
    found=[r['index'] for r in f if r['hits']]
    diff=json.loads((s/'speech/result.json').read_text())['sound']['separate_review']
    print(side,len(f),found,diff)
    assert len(f)==1500 and found==[1,2,750,751,1499] and any(a<=29.81 and b>=30.19 for a,b in diff)
 print('PASS')

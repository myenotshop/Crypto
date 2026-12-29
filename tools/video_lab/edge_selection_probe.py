"""V104. Fixed candidate oracle, not an end-to-end detector or lesson score."""
import subprocess
from collections import Counter
from time import perf_counter
import numpy as np

W,H=256,160
w,h=14,16
PANEL=[(18+30*i,20+22*j) for j in range(5) for i in range(7)]
EDGES=[(0,66),(242,66),(108,0),(108,144),(0,0),(242,144)]
LONE=(212,142)


def codec(data):
    def run(args,raw):
        return subprocess.run(['ffmpeg','-nostdin','-v','error',*args,'pipe:1'],
            input=raw,capture_output=True,check=True,timeout=20).stdout
    encoded=run(['-f','rawvideo','-s','256x160','-pix_fmt','yuv420p','-i','pipe:0',
                 '-c:v','libx264','-threads','1','-crf','34','-g','1','-f','h264'],data)
    return run(['-f','h264','-i','pipe:0','-pix_fmt','yuv420p','-f','rawvideo'],encoded)


def frame(boxes,level,seed):
    y=np.random.default_rng(seed).integers(63,82,(H,W),dtype=np.uint8)
    for x,t in boxes:y[t:t+h,x:x+w]=level
    return y.tobytes()+bytes([128])*(W*H//2)


def choose(mask,positions):
    scores={}
    def count(x,y,g):
        cut=mask[max(0,y-g):y+h+g,max(0,x-g):x+w+g]
        return int(cut.sum()),cut.size
    for x,y in sorted(positions,key=lambda p:p[::-1]):
        n,_=count(x,y,0)
        if n*5<3*w*h:continue
        near,_=count(x,y,3)
        far,size=count(x,y,16)
        raw=n/(w*h)-.5*(near-n)/((w+6)*(h+6)-w*h)
        sparse=raw+1-(far-n)/(size-w*h)
        scores[x,y]=(raw,sparse,min(x,y,W-x-w,H-y-h)<3)
    order=sorted(scores,key=lambda p:-scores[p][0])
    frozen=order[:8]
    rest=order[8:]
    isolated=sorted(rest,key=lambda p:-scores[p][1])[:8]
    reserve=next((p for p in rest if scores[p][2]),None)
    trial=isolated.copy()
    if reserve is not None and reserve not in trial:
        trial=trial[:7]+[reserve]
    return [frozen+tail for tail in (rest[:8],isolated,trial)]


def main():
    cases=[]
    for seed in range(4):
        for level in (100,135,205):
            for edge in EDGES:
                extra={(0,66):(0,46),(242,66):(242,86),(108,0):(126,0),(108,144):(90,144),(0,0):(18,0),(242,144):(242,124)}
                cases.append((edge,level,PANEL+[edge,LONE]+([extra[edge]] if seed%2 else []),seed))
            cases.append((None,level,PANEL+[LONE],seed))
    data=b''.join(frame(p,l,s) for _,l,p,s in cases)
    stride=W*H*3//2
    for name,raw in [('raw',data),('crf34',codec(data))]:
        assert len(raw)==stride*len(cases)
        stats=[Counter() for _ in range(3)]
        start=perf_counter()
        for i,(edge,level,positions,_) in enumerate(cases):
            y=np.frombuffer(raw,dtype=np.uint8,count=W*H,offset=i*stride).reshape(H,W)
            for a,(x,t) in enumerate(positions):
                assert all(abs(x-u)>=w or abs(t-v)>=h for u,v in positions[:a])
            outputs=choose(abs(y.astype(int)-level)<=14,positions)
            assert outputs[0][:8]==outputs[1][:8]==outputs[2][:8]
            for c,shown in zip(stats,outputs):
                assert len(shown)==len(set(shown))==16
                c['lone']+=LONE in shown
                if edge is None:
                    c['false_edge']+=len(set(shown)&set(EDGES))
                    c['no_target_boxes']+=len(shown)
                else:
                    c['edge']+=edge in shown
                    c['panel']+=len(set(shown)&set(PANEL))
            stats[2]['lost_vs_sparse']+=len(set(outputs[1])-set(outputs[2]))
        print(name,len(cases),round(perf_counter()-start,4),stats)


if __name__=='__main__':main()

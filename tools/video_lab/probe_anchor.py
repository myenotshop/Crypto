"""Synthetic V62 experiment. Run separately with NumPy and ffmpeg/libx264."""
from collections import Counter
import subprocess
import numpy as np
from anchor_trace import trace

W,H,N = 320,180,40


def make(seed, x, t, n, horizontal=False):
    rng = np.random.default_rng(seed)
    a = np.full((N,H*3//2,W),128,'u1')
    y = a[:,:H]
    y[:] = 64
    y[:,::16] = 88
    y[:,:,::20] = 91
    for col in range(8,W-6,9):
        mid = rng.integers(25,155)
        y[:,mid-20:mid+21,col] = 170
        y[:,mid-7:mid+8,col-2:col+3] = rng.integers(102,166)
    y[5:,40] += 40
    view = y if horizontal else y.transpose(0,2,1)
    for i in range(N):
        view[i,x+20*int(t<=i<t+n),32:138] += 20
    return a


def codec(a):
    def pipe(buf,args):
        return subprocess.run(['ffmpeg','-nostdin','-v','error',*args,'pipe:1'],
                              input=buf,stdout=subprocess.PIPE,check=True,timeout=20).stdout
    data = pipe(a.tobytes(),['-f','rawvideo','-pix_fmt','yuv420p','-s','320x180',
                             '-r','25','-i','pipe:0','-c:v','libx264','-preset','veryfast',
                             '-crf','28','-threads','1','-f','h264'])
    return np.frombuffer(pipe(data,['-i','pipe:0','-f','rawvideo','-pix_fmt','yuv420p']),
                         'u1').reshape(a.shape)


def observe(a,x,horizontal):
    # Independent oracle at known coordinates, not a blind line tracker.
    def locate(ref,now,size):
        def plane(b):
            y = np.frombuffer(b,'u1',W*H).reshape(H,W)
            return y if horizontal else y.T
        diff = plane(now).astype('i2')-plane(ref)
        result = []
        for pos,sign in [(x,-1),(x+20,1)]:
            section = diff[pos-3:pos+4,:diff.shape[1]//16*16]*sign
            m = section.reshape(7,-1,16).mean(axis=2)
            good = m[3]-np.maximum(0,np.maximum(m[0],m[6])) > 10
            if np.convolve(good,[1,1,1,1],'valid').max()==4:
                result.append(pos)
        return dict(positions=result)
    report = trace([(i/25,(i+1)/25) for i in range(N)],
                   dict(state="local_only",busy=[],breaks=[],checked_transitions=N-1),
                   lambda i:a[i].tobytes(),(W,H),locate)
    return {r["frame"] for r in report["rows"][1:] if len(r["segments"]["positions"])==2}


def main():
    for n in [0,1,2,7]:
        counts = Counter()
        for j in range(32):
            x,t,h = 100+j%3, 11+j%8, j>=16
            truth = set(range(t,t+n))
            a = make(j,x,t,n,h)
            assert observe(a,x,h)==truth
            found = observe(codec(a),x,h)
            repeat = {i for i in found if {i-1,i+1}&found}
            counts.update(dict(exact=int(found==truth),miss=len(truth-found),
                               hit=int(bool(found&truth)),early=sum(i<t for i in found),
                               late=sum(i>=t+n for i in found),repeat_hit=int(bool(repeat&truth)),
                               repeat_extra=len(repeat-truth)))
        print(n,dict(counts))


if __name__ == "__main__":
    main()

"""Compare independently extracted audio windows with the L1 source pack.
Standalone offline measurement. Requires numpy, scipy, ffmpeg. Does not call the editor.
"""
from zipfile import ZipFile
from concurrent.futures import ThreadPoolExecutor
import json,subprocess,sys
import numpy as np
from scipy.signal import correlate
from pathlib import Path
from hashlib import sha256

def align(x,y,pad):
    # reference x spans [nominal-pad, nominal+len(y)+pad)
    if len(x)!=len(y)+2*pad or not len(y):raise ValueError('window')
    y=y.astype(float); x=x.astype(float)
    y-=y.mean()
    def sums(a):
        inc=np.r_[0.,np.cumsum(a)]
        return inc[len(y):]-inc[:-len(y)]
    variance=sums(x*x)-sums(x)**2/len(y)
    if np.dot(y,y)<=0 or np.min(variance)<=0: raise ValueError('silent')
    c=correlate(x,y,mode='valid',method='fft')/np.sqrt(variance*np.dot(y,y))
    k=int(np.argmax(c))
    return dict(lag_samples=k-pad,lag_ms=(k-pad)/16,correlation=round(float(c[k]),6))

def run(old,pcm):
    signal=np.memmap(pcm,mode='r',dtype='<i2')
    if len(signal)!=109763243:raise ValueError('length')
    with ZipFile(old) as z:
        d=json.loads(z.read('index.json'))
        clips=[(n,a,z.read('audio/srt-'+n+'.flac')) for n,(a,b) in d['audio_s'].items()]
    def measure(clip):
        n,start,raw=clip
        data=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-f','flac','-i','pipe:0',
              '-ac','1','-ar','16000','-f','s16le','pipe:1'],input=raw,stdout=subprocess.PIPE,
              timeout=90,check=True).stdout
        y=np.frombuffer(data,dtype='<i2')
        at=round(start*16000)
        pad=8000
        return dict(clip=int(n),**align(signal[at-pad:at+len(y)+pad],y,pad))
    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(measure,clips))
    return dict(pcm_sha256=sha256(signal).hexdigest(),samples=len(signal),count=len(rows),min_r=min(r['correlation'] for r in rows),
                  worst_offset_ms=max(abs(r['lag_ms']) for r in rows),search_radius_ms=500,windows=rows,proves_transcription=False)
if __name__=='__main__':print(json.dumps(run(*sys.argv[1:]),indent=2))

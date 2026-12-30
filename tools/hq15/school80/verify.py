"""Check union of declared listening windows and sample-exact digital silence."""
from pathlib import Path
import sys,hashlib,json,subprocess,io,contextlib
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school79'))
from timeline import main,merge,must
src,audio,pack=map(Path,sys.argv[1:])
with audio.open('rb') as f:
    must(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio id')
tsv=io.StringIO()
with contextlib.redirect_stdout(tsv):main(src,pack)
must(tsv.getvalue()==(here.parent/'school79/timeline.tsv').read_text(),'old index')
rows=[r.split('\t') for r in tsv.getvalue().splitlines()[1:]]
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',audio]))['streams']
must(len(probe)==1 and probe[0]['sample_rate']=='16000' and probe[0]['channels']==1 and probe[0]['sample_fmt']=='s16','stream')
pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',audio,'-f','s16le','-']),dtype='<i2')
size=len(pcm)
must(size==probe[0]['duration_ts']==109763243,'samples')
print('samples',size,'rate',16000,'seconds',size/16000)
# Look for runs of at least 5s. Split on sample boundaries, never on individual bytes.
zeros=[]
start=None
for i in range(0,size,1600000):
    x=pcm[i:i+1600000]==0
    edges=np.flatnonzero(x[1:]!=x[:-1])+1
    if x[0]!=(start is not None):edges=np.r_[0,edges]
    for e in edges:
        pos=i+int(e)
        if start is None:start=pos
        else:
            if pos-start>=80000:zeros.append([start,pos])
            start=None
if start is not None and size-start>=80000:zeros.append([start,size])
print('zero_spans_at_least_5s',[(a/16000,b/16000,(b-a)/16000) for a,b in zeros])
prior=merge([a*16,b*16] for i in (65,66,67,69,70,72,74,75,76,78,79) for a,b in json.loads((here.parent/f'school{i}/cue_index.json').read_bytes())['windows_ms'])
new=merge([a*16000,min(size,b*16000)] for a,b in json.loads((here/'windows.json').read_bytes()))
combined=merge(prior+new)
def length(seq):return sum(b-a for a,b in seq)/16000
print('prior',length(prior),'added listening',round(length(combined)-length(prior),7))
miss=[[b,c] for (_,b),(c,_) in zip(combined,combined[1:])]
print('outside registered listening',[(a/16000,b/16000) for a,b in miss])
must(combined==[[0,size]],'uncovered clock')
must(merge(prior+[w for w in new if w[0]!=0])!=[[0,size]],'missing first window')
must(merge([[0,10],[11,21]])!=[[0,21]],'lost sample')
for k,a,b,ref,old,frames in rows:
    must(any(p<=int(a)*16<int(b)*16<=q for p,q in combined),'cue '+k)
    must(old=='full' or any(p<int(b)*16 and q>int(a)*16 for p,q in new),'no new overlap '+k)
print('prior wholly covered',sum(r[4]=='full' for r in rows),'new',sum(r[4]!='full' for r in rows),'total',len(rows))
print('cues with timed sample',sum(r[5]!='-' for r in rows),'cues with no frame',sum(r[5]=='-' for r in rows))
print('audio reviewer 2 pending, uncaptioned speech inventory pending, no learner admission')

"""Address every join on the source audio clock. No speech recognition or media export."""
import csv,hashlib,json,subprocess,sys,re
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent.parent
srt,flac=map(Path,sys.argv[1:])
def check(ok):
    if not ok:raise ValueError('source or timing mismatch')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
check(digest(srt)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c')
check(digest(flac)=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08')
check(hashlib.sha256(srt.read_bytes()+b'\n').hexdigest()==json.loads((root.parent/'hq14/pack_result.json').read_text())['srt'])
meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',flac]))['streams']
check(len(meta)==1 and meta[0]['sample_rate']=='16000' and meta[0]['channels']==1 and meta[0]['sample_fmt']=='s16')
pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',flac,'-f','s16le','-']),dtype='<i2')
check(len(pcm)==meta[0]['duration_ts']==109763243)
def stamp(v):
    h,m,s,ms=map(int,re.split('[:,]',v))
    return ((h*60+m)*60+s)*1000+ms
rows=list(csv.DictReader((root/'school79/timeline.tsv').read_text().splitlines(),delimiter='\t'))
blocks=srt.read_text().strip().split('\n\n')
check(len(rows)==len(blocks)==2324)
bounds=[]
prev=inside=0
for i,(row,block) in enumerate(zip(rows,blocks),1):
    n,t,*words=block.splitlines()
    a,b=map(stamp,t.split(' --> '))
    check(i==int(n)==int(row['cue']) and words and a==int(row['start_ms']) and b==int(row['end_ms']))
    a*=16;b*=16
    check(prev<=a<b<=len(pcm))
    bounds.append((i-1,prev,a))
    inside+=b-a
    prev=b
bounds.append((len(rows),prev,len(pcm)))
check(inside+sum(b-a for _,a,b in bounds)==len(pcm))
print('after_cue\tstart_sample\tend_exclusive\tsamples\tnonzero\tpeak_abs\tstatus')
for i,a,b in bounds:
    signal=pcm[a:b].astype(np.int32)
    count=np.count_nonzero(signal)
    state='join' if a==b else ('inspect' if count else 'digital_zero')
    print(i,a,b,b-a,count,np.max(np.abs(signal),initial=0),state,sep='\t')

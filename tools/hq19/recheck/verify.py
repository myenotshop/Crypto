from pathlib import Path
from hashlib import sha256
import sys,csv,json,subprocess,collections,re
import numpy as np
v=Path(sys.argv[1]);out=Path(__file__).resolve().parent
g=v/'tools/hq15/school103';s=g.parent/'speech68';a=v/'tools/bos17/accept69'
def rows(p):return list(csv.reader(p.read_text().splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE))[1:]
def h(p):return sha256(p.read_bytes()).hexdigest()
D=json.loads((v/'frameset/index.json').read_text())
raw=(v/'l1.srt').read_text().strip()+'\n\n'
assert sha256(raw.encode()).hexdigest()==D['captions']
cuts=raw.strip().split('\n\n'); assert len(cuts)==2324
audio=v/'frameset/audio.flac'
z=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(audio),'-f','s16le','-']),dtype='<i2')
assert len(z)==D['audio_samples']==109763243 and D['rate']==16000
print('FLAC',h(audio),'samples',len(z),'SRT',D['captions'])
print('zero samples in 1475..1645.9',np.count_nonzero(z[1475*16000:16459*1600]==0),'of',1709*1600)
images={}
for part in ['frameset/frames','evid/frames','stills/cache']:
 for p in (v/part).glob('*.png'):
  i=int(p.stem[1:]);assert h(p)==D['frame_hashes'][str(i)],p;images[i]=p
print('PNG',len(images),'unique, in source index',len(D['frame_hashes']))
clips=json.loads((v/'clips/report.json').read_text())
assert clips['source_sha256']==D['video'] and len(clips['files'])==11
for c in clips['files']:
 p=v/'clips'/c['file'];assert h(p)==c['sha256'] and p.stat().st_size==c['size'] and c['check']['status']=='TIMES_OK'
print('clips',len(clips['files']),'frames in report',sum(c['check']['frames'] for c in clips['files']))
m=rows(s/'map.tsv');r=rows(s/'corrections.tsv');other=rows(s/'second-g71.tsv')
assert len(m)==2343 and len(r)==len(other)==128
by=collections.defaultdict(list);ids={x[0] for x in r}
for x,y in zip(r,other):
 assert x[:1]+[x[2],x[11]]==y[:3];by[int(x[2])].append(x)
assert set(x[4] for x in m)-{'-'}=={x[0] for x in r if x[1]!='сверено'}
print('records',collections.Counter(x[1] for x in r),'readings',collections.Counter(x[7] for x in r),'vs second',collections.Counter(x[11] for x in r))
w=rows(a/'intervals.tsv'); end=0
for left,right in sorted((int(k[1]),int(k[2])) for k in w):
 assert left<=end;end=max(end,right)
assert end==len(z)
print('prior exposure spans',len(w),'covered',end)
co,le,sp,tx=[rows(g/f'{u}.tsv') for u in ('coverage','lesson','speech','text-cues')]
assert all(len(t)==len(cuts) for t in (co,le,sp,tx))
cs=collections.defaultdict(list)
for k in m:cs[int(k[1].split()[-1])].append(k)
ts=lambda x:sum(i*j for i,j in zip(map(int,re.split('[:,]',x)),[3600000,60000,1000,1]))
seen=set();n=0;tot=0
with (out/'trace.tsv').open('w') as f:
 print('SRT','мс','конец','слов_пробел','рабочие','проверки','карточки','эпизод','контекст','сцена','PNG_в_реплике','клип','статус_журнала',sep='\t',file=f)
 for i,b in enumerate(cuts,1):
  num,t,*txt=b.splitlines();x,y=map(ts,t.split(' --> '));key=[num,str(x),str(y)]
  assert i==int(num) and all(k[i-1][:3]==key for k in (co,le,sp,tx))
  assert cs[i][0][2:4]==key[1:] and cs[i][0][1]==num
  assert y<=len(z)/16 and y>=x
  t=le[i-1];seen.update(re.findall('[0-9]+',t[9]));fix=by[i]
  frames=[str(j) for j in sorted(images) if x<=j*1000/60<y]
  clip=[str(j) for j,c in enumerate(clips['files'],1) if c['start_ms']<y and c['end_ms_exclusive']>x]
  count=len(' '.join(txt).split());tot+=count
  n+=bool(frames or clip)
  print(*key,count,','.join(u[0] for u in cs[i]),','.join(u[0] for u in fix) or '-',t[4],t[9],t[10],co[i-1][9],','.join(frames) or '-',','.join(clip) or '-',','.join(u[7] for u in fix) or '-',sep='\t',file=f)
print('cues',len(cuts),'space tokens incl service',tot,'episodes',len(seen),'cues with temporally concurrent image/clip',n)
assert seen==set(map(str,range(1,138)))
print('12 token joins',len(rows(g/'text-joins.tsv')))

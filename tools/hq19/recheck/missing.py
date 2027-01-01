from pathlib import Path
import csv,json
D=Path(__file__).parent
def table(name):return list(csv.reader((D/name).read_text().splitlines(),delimiter='\t'))[1:]
trace={int(r[0]):r for r in table('trace.tsv')}
frames={int(k):v for k,v in json.load(open('vault/frameset/index.json'))['frame_hashes'].items()}
todo=[]
for num,addr,context,cards,png,clip,_ in table('episodes.tsv'):
 if png!='-' or clip!='-':continue
 for cue in map(int,addr.split(',')):
  r=trace[cue];a,b=map(int,r[1:3]);mid=(a+b)*.03
  seen=[k for k in frames if a*60<=k*1000<b*60]
  k=min(seen or frames,key=lambda x:abs(mid-x))
  todo.append([num,cue,a,b,cards,k,frames[k],'в реплике' if seen else 'только рядом'])
assert len(set(r[0] for r in todo))==65
with (D/'missing.tsv').open('w') as f:
 print('эпизод','№','начало_мс','конец_мс','карточки','кандидат_кадр_60fps','SHA256_из_описи','положение',sep='\t',file=f)
 for r in todo:print(*r,sep='\t',file=f)
print(len(todo),'addresses',len(set(r[5] for r in todo)),'frames',sum(r[7]=='в реплике' for r in todo),'inside')

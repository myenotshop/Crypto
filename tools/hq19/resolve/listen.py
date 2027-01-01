"""Только локальная модель, без отправки или загрузки данных. Перед запуском указать локальный каталог модели."""
import csv,subprocess,sys,hashlib,numpy as np
from pathlib import Path
from faster_whisper import WhisperModel
d=Path(__file__).resolve().parent
p=Path(sys.argv[1]);m=Path(sys.argv[2]);assert m.is_dir()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'
model=WhisperModel(str(m.resolve()),device='cpu',compute_type='int8',cpu_threads=5,local_files_only=True)
rows=list(csv.reader((d/'first.tsv').open(),delimiter='\t'))[1:]
for variant,(margin,fx) in enumerate([(3300,'anull'),(6200,'highpass=f=85,afftdn=nf=-34,atempo=0.9')]):
 for n,a,b,*_ in rows:
  start=int(a)-margin;end=int(b)+margin
  x=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-ss',str(start/1000),'-t',str((end-start)/1000),'-i',str(p),'-af',fx,'-f','f32le','-']),dtype='<f4')
  segs,info=model.transcribe(x,language='uk',task='transcribe',beam_size=5,temperature=0,condition_on_previous_text=False,vad_filter=False)
  print(n,variant,start,end,' '.join(s.text.strip() for s in segs),sep='\t',flush=True)

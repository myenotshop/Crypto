"""Ordered lesson planning and streaming original-size images without a frame dump."""
import bisect
import contextlib
import json
import subprocess
import tempfile
from pathlib import Path
from engine import command, probe, IntakeError, fingerprint, stamp


def full_shots(folder, meta):
    with (folder/'timeline.csv').open('r',encoding='ascii') as f:
        next(f)
        for i,line in enumerate(f):
            n,t,diff=line.split(',')
            if i!=int(n):raise IntakeError('Разрыв журнала кадров.')
            yield dict(i=i,t=float(t),change=float(diff))


# The image belongs to one block. Speech can explain images on both sides.
# Adjacent context is read-only and never counted as new subtitles.
CONTEXT_MS=30000
def bridge(cues,starts,pos,size,a,b):
    end=pos+size
    left=pos
    while left and cues[left-1]['end_ms']>=a-CONTEXT_MS:left-=1
    right=max(end,bisect.bisect_right(starts,b+CONTEXT_MS))
    if pos:left=min(left,pos-1)
    if end<len(cues):right=max(right,end+1)
    nearby=cues[left:pos]+cues[end:right]
    return [[c['number'],c['stamp'],c['text']] for c in nearby]

def plan(folder, meta):
    mode=meta.get('mode','study')
    shots=meta['picks'] if mode!='all' else list(full_shots(folder,meta))
    if not shots or shots[0]['i']!=0 or shots[-1]['i']!=meta['count']-1 or (mode=='all' and len(shots)!=meta['count']):
        raise IntakeError('Неполная шкала кадров.')
    cap=48 if mode=='study' else 8
    cues=meta['cues']
    times=[x['t'] for x in shots]
    # An utterance belongs to one part. Adjacent text is sent separately as context.
    starts=[c['start_ms'] for c in cues]
    if any(x>y for x,y in zip(starts,starts[1:])):raise IntakeError("Нарушен порядок SRT.")
    slots={}
    for index,cue in enumerate(cues):
        if cue['number']!=index+1:raise IntakeError('Неверная последовательность SRT.')
        idx=max(0,bisect.bisect_right(times,cue['start_ms']/1000)-1)
        slots.setdefault(idx,[]).append(cue)
    blocks=[]
    i=0
    pos=0
    while i<len(shots):
        j=i
        weight=0
        best=None
        while j<len(shots) and j-i<cap and (j==i or times[j]-times[i]<180):
            extra=sum(len(json.dumps(c,ensure_ascii=False)) for c in slots.get(j,()))
            if weight+extra>34000:
                if j==i:raise IntakeError('Слишком много текста у одной метки времени. Сохранён исходный SRT.')
                break
            if j>i and (j-i)>=cap*0.75 and mode=='study':
                score=0
                if j in slots:
                    n=slots[j][0]['number']-1
                    if n>0:
                        gap=cues[n]['start_ms']-cues[n-1]['end_ms']
                        score=4 if gap>=900 else 2 if cues[n-1]['text'].rstrip().endswith(('.','!','?')) else 0
                if shots[j]['change']>=2.5:score+=1
                if score and (best is None or score>=best[0]):best=score,j
            weight+=extra
            j+=1
        if best and j<len(shots) and j-i==cap:j=best[1]
        here=[x for t in range(i,j) for x in slots.get(t,())]
        context=bridge(cues,starts,pos,len(here),round(times[i]*1000),round(times[j-1]*1000))
        if len(json.dumps(context,ensure_ascii=False))>18000:
            raise IntakeError("Слишком плотное окно SRT. Контекст не обрезан, разбор остановлен.")
        hi=shots[j]['i']-1 if j<len(shots) else meta['count']-1
        blocks.append(dict(first=shots[i]['i'],last=hi,shots=shots[i:j],lines=here,context=context))
        pos+=len(here)
        i=j
    if pos!=len(cues):raise IntakeError('Часть субтитров не привязана.')
    if [c['number'] for b in blocks for c in b['lines']]!=list(range(1,len(cues)+1)):
        raise IntakeError('Нарушен порядок реплик.')
    if [x['i'] for b in blocks for x in b['shots']]!=[x['i'] for x in shots]:
        raise IntakeError('Нарушен порядок иллюстраций.')
    return blocks


def png(pipe):
    def take(n):
        raw=pipe.read(n)
        if len(raw)!=n:raise IntakeError('FFmpeg не передал полный PNG.')
        return raw
    raw=bytearray(take(8))
    if raw!=b'\x89PNG\r\n\x1a\n':raise IntakeError('Неверный формат потока кадров.')
    while True:
        chunk=take(8)
        size=int.from_bytes(chunk[:4],'big')
        if size>64*1024**2:raise IntakeError('Слишком большой PNG.')
        raw+=chunk+take(size+4)
        if chunk[4:]==b'IEND':return raw


class Frames:
    def __init__(self,meta):
        self.meta=meta
        self.p=None
        self.next=None

    def begin(self,frame):
        self.close()
        src=Path(self.meta['_src'])
        if fingerprint(src)!=self.meta['source_sha256']:raise IntakeError('Исходный файл изменился.')
        v,_,_=probe(src)
        args=command(src,v)+['-vf',f"select='gte(n,{frame})',format=rgb24",'-fps_mode','passthrough',
                             '-c:v','png','-compression_level','2','-threads','2','-f','image2pipe','pipe:1']
        self.p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
        self.next=frame

    def read(self,idx):
        if self.p is None or idx!=self.next:self.begin(idx)
        data=png(self.p.stdout)
        self.next+=1
        if self.next==self.meta['count']:
            if self.p.stdout.read(1) or self.p.wait(timeout=30)!=0:raise IntakeError('Конец видеоряда не совпал.')
            if fingerprint(Path(self.meta['_src']))!=self.meta['source_sha256']:raise IntakeError('Видео изменено при чтении.')
        return data

    def close(self):
        if self.p:
            if self.p.poll() is None:self.p.kill()
            self.p.stdout.close()
            self.p.wait()
            self.p=None

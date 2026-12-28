"""Общие средства тестов: путь к проверяемому коду, учебный урок, имитация клиентов.

Имитация читает номер кадра из переданного изображения, а не из текста запроса.
Поэтому тест падает, если редактор приложил не ту картинку или перепутал место.
"""
import json,os,struct,subprocess,sys,zlib
from functools import lru_cache
from pathlib import Path
SRC=Path(os.environ.get('ENOT_SRC') or Path(__file__).resolve().parent/'build').resolve()
if not (SRC/'readers.py').is_file():raise SystemExit('Сначала: python apply.py. Либо задайте ENOT_SRC.')
sys.path.insert(0,str(SRC))
sys.dont_write_bytecode=True

def ts(ms):return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def cue(n,a,b,text='слова'):return dict(number=n,start_ms=a,end_ms=b,text=text,stamp=f'{ts(a)} --> {ts(b)}')
def srt(cues):return '\n\n'.join(f"{c['number']}\n{c['stamp']}\n{c['text']}" for c in cues)+'\n'

def color(i):return bytes((i%8*32+16,i//8%8*32+16,i//64%8*32+16))
def number(rgb):return rgb[0]//32+rgb[1]//32*8+rgb[2]//32*64
def png(path,i,w=64,h=36):
    def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
    raw=(b'\0'+color(i)*w)*h
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
def look(path,n):
    return read(path.read_bytes(),n)
@lru_cache(maxsize=4096)
def read(data,n):
    """n×n ячеек, цвет середины каждой."""
    raw=subprocess.run(['ffmpeg','-v','error','-f','png_pipe','-i','-','-vf',f'scale={n}:{n}:flags=area,format=rgb24','-f','rawvideo','-'],input=data,capture_output=True,check=True).stdout
    return [number(raw[k:k+3]) for k in range(0,3*n*n,3)]

EMPTY=dict(symbol='',tf='',labels=[],change='')

class World:
    """charts: кадр → что нарисовано. speech: реплика → высказывание о графике."""
    def __init__(self,charts,speech,twins=()):
        self.charts,self.speech=charts,speech
        self.twins=dict(twins)      # номер кадра → номер изображения
        self.calls=[]
        self.break_once={}
    def seen(self,pics,stage):
        return [x for p in pics for x in look(p,2)] if stage=='board' else [look(p,1)[0] for p in pics]
    def __call__(self,side,exe,prompt,pics,tmp):
        import readers
        body=json.loads(prompt.rsplit('\n',1)[1])
        stage='link' if 'pairs' in body else 'merge' if isinstance(body,list) else 'zoom' if 'previous' in body['parts'][0] else 'board' if 'ячейка' in prompt else 'native'
        self.calls.append(dict(side=side,stage=stage,prompt=prompt,body=body,pics=len(pics)))
        hook=self.break_once.pop((side,stage),None)
        if hook=='text':raise readers.Rejected('Ответ не в формате JSON.')
        if hook=='quota':raise readers.IntakeError('Клиент сообщил о лимите. Повторите после восстановления.')
        reply=getattr(self,stage)(body,self.seen(pics,stage),side)
        return hook(reply) if callable(hook) else reply
    def attached(self,shots,seen,stage):
        """Номер → изображение по указанному месту. Сверяем с тем, что реально приложено."""
        for i,_,at in shots:
            k=at-1 if type(at) is int else (int(at.split('.')[0])-1)*4+int(at.split('.')[1])-1
            assert seen[k]==self.twins.get(i,i),('не та картинка',i,at,seen[k])
    def fields(self,tag):return dict(observations='Наблюдение '+tag,rules='Условие '+tag,gaps='Пробел '+tag)
    def part(self,p,side):
        ids=[s[0] for s in p['shots']]
        nums=[r[0] for r in p['sounding']+p['lines']]
        claims=[dict(EMPTY,symbols=[],frames=[],text='о графике',lines=[n],**{}) for n in nums if n in self.speech]
        for c in claims:
            c.pop('symbol')
            c.update(self.speech[c['lines'][0]])
        views,last=[],None
        for i in ids:
            v=self.charts.get(i)
            if v is None:continue
            if last is not None and views[-1][1] is v and ids.index(i)==ids.index(last)+1:views[-1][0][1]=i
            else:views.append(([i,i],v))
            last=i
        return dict(self.fields(side+str(p['first'])),first=p['first'],last=p['last'],anchors=[ids[0]],detail=[],claims=claims,
                    plain=[[n,n] for n in nums if n not in self.speech],views=[dict(v,frames=[r]) for r,v in views],
                    idle=[[i,i] for i in ids if self.charts.get(i) is None])
    def board(self,body,seen,side):
        for p in body['parts']:self.attached(p['shots'],seen,'board')
        return dict(parts=[self.part(p,side) for p in body['parts']])
    native=board
    def zoom(self,body,seen,side):
        rows=[]
        for p in body['parts']:
            self.attached(p['shots'],seen,'zoom')
            rows.append(dict(first=p['first'],last=p['last'],observations='Уточнено '+side+str(p['first']),rules=None,gaps=None,claims=None,
                             plain=None,views=None,idle=None,anchors=[p['shots'][0][0]]))
        return dict(parts=rows)
    def verdict(self,claim,frame):
        """Честное чтение кадра. Совпадение решает сравнение признаков, не время."""
        v=self.charts.get(frame) or EMPTY
        same=(not claim['symbols'] or v['symbol'] in claim['symbols']) and (not claim['tf'] or v['tf']==claim['tf'])
        hit=bool(set(claim['labels'])&set(v['labels']))
        return dict(v,frames=[frame],against='',verdict='confirmed' if same and hit else 'refuted')
    def link(self,body,seen,side):
        self.attached(body['shots'],seen,'link')
        by={c['id']:c for c in body['claims']}
        rows=[]
        seen_rows={}
        for claim,view,frames in body['pairs']:
            tried=[self.verdict(by[claim],f) for f in frames]
            best=next((t for t in tried if t['verdict']=='confirmed'),tried[0])
            rows.append([claim,view,best['verdict'],best['frames'],best['change'],best['against']])
            for f,t in zip(frames,tried):seen_rows[f]=dict(frame=f,symbol=t['symbol'],tf=t['tf'],labels=t['labels'])
        return dict(seen=[seen_rows[s[0]] for s in body['shots']],checks=rows)
    def merge(self,body,seen,side):return dict(self.fields('итог'+side),first=body[0]['first'],last=body[-1]['last'])
    def count(self,stage=None,side=None):return sum((stage in (None,c['stage'])) and side in (None,c['side']) for c in self.calls)

def build(root,times,cues,mode='study',twins=(),count=None,**extra):
    """Готовая папка урока без нарезки: каждый кадр — цвет с номером."""
    import engine,links
    twins=dict(twins)
    folder=root/'cache'/'lesson'
    folder.mkdir(parents=True)
    for i in range(len(times)):png(folder/engine.pic(i),twins.get(i,i))
    for c in cues:
        c.update(links.sync(times,c))
        c['frame']=links.visible(times,(c['start_ms']+c['end_ms'])/2000)
    (folder/'subtitles.srt').write_text(srt(cues),encoding='utf8')
    engine.dump(folder/'receipt.json',dict(key='k',hashes={p.name:engine.fingerprint(p) for p in folder.iterdir()}))
    meta=dict(title='урок',key='k',source_sha256='a'*64,count=len(times),note='тест',cues=cues,mode=mode,
              picks=[dict(i=i,t=t,change=0.) for i,t in enumerate(times)],**extra)
    return folder,meta

def review(folder,meta,world,cap=None):
    import readers
    from unittest import mock
    limit=readers.Limit(cap)
    with mock.patch.object(readers,'request',world),mock.patch.object(readers.Limit,'_client',lambda self,side:'fake'):
        return readers.review(folder,meta,limit),limit

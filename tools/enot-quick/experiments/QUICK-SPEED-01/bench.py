"""Сравнение 0.5.14 и правки на одинаковом синтетическом уроке. Модели не вызываются.

Реально измеряется: число обращений, состав запросов, охват. Время — РАСЧЁТ, не замер:
обращение длится T0·(F + P·картинки/средние + (1-F-P)·знаки_ответа/средние). Средние взяты у 0.5.14,
T0 подобран так, чтобы 0.5.14 одним потоком дала исходный прогноз 9 часов на участника.
Доли F и P неизвестны, поэтому печатается несколько вариантов. Расписание повторяет readers.ordered.
Запуск: python bench.py КОД_0.5.14 КОД_ПРАВКИ [КИЛОБАЙТ_В_ЛИСТЕ] [measured]
"""
import json,random,sys,tempfile,threading
from pathlib import Path
from unittest import mock
import heapq,subprocess
KB=int(sys.argv[3]) if len(sys.argv)>3 else 400
REAL=sys.argv[-1]=='measured'          # длины и время из measure.py: 37.8 с на часть, 114.7 с на окно
if sys.argv[1]!='--one':
    runs=[subprocess.Popen([sys.executable,'-B',__file__,'--one',c,str(KB),*(['measured'] if REAL else [])],stdout=subprocess.PIPE,text=True,encoding='utf8') for c in sys.argv[1:3]]
    old,new=[json.loads(r.communicate()[0].splitlines()[-1]) for r in runs]
    for r in (old,new):print(json.dumps({k:v for k,v in r.items() if k!='phases'},ensure_ascii=False))
    flat=[c for ph in old['phases']['A'] for item in ph for c in item]
    pics,out=sum(c[0] for c in flat)/len(flat),sum(c[1] for c in flat)/len(flat)
    T0=37.8 if REAL else 9*3600/len(flat)
    if REAL:out=4001;pics=1
    def plan(r,F,P,lanes):
        cost=lambda c:T0*(F+P*c[0]/pics+(1-F-P)*c[1]/out)
        ends=[]
        for side in 'AB':
            total=0
            for phase in r['phases'][side]:                  # следующий этап ждёт весь предыдущий
                heap=[0.]*lanes
                for item in phase:heapq.heappush(heap,heapq.heappop(heap)+sum(map(cost,item)))
                total+=max(heap)
            ends.append(total)
        return max(ends)/60
    print('РАСЧЁТ времени двух участников вместе, минут (0.5.14 → правка)')
    print('доля постоянная/картинки/ответ · потоков 1 · 4 · 8')
    for F,P in ((.2,0),) if REAL else ((.2,.2),(.5,.2),(.2,.5),(.7,.2),(0,0)):
        print(f'{F:.1f}/{P:.1f}/{1-F-P:.1f}',*(f'{plan(old,F,P,n):.0f} → {plan(new,F,P,n):.0f}' for n in (1,4,8)),sep=' · ')
    sys.exit()
src=sys.argv[2]
sys.path.insert(0,str(Path(src).resolve()));sys.dont_write_bytecode=True
import engine,readers,sequence
NEW=hasattr(readers,'Reader')
PICS,CUES,SECONDS=4822,2324,6000
TEXT,EXTRA,PATCH,PAIR,SEEN=3000,1200,1000,60,120     # знаков в ответе: разбор части, опись, правка после увеличения, вердикт пары, прочитанное на кадре
if REAL:TEXT,EXTRA,PATCH,PAIR,SEEN=4001,-379,1640,150,100    # токены из двух замеров. Увеличение 0.5.14 не измерено, принято равным чтению части
rnd=random.Random(7)
def ts(ms):return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
times=sorted({0.,float(SECONDS),*(round(rnd.uniform(0,SECONDS),2) for _ in range(PICS*2))})
times=[times[0],*sorted(rnd.sample(times[1:-1],PICS-2)),times[-1]]
step=SECONDS*1000/CUES
cues=[]
for n in range(CUES):
    a=int(n*step);b=int(a+step*rnd.uniform(.6,1.4))
    cues.append(dict(number=n+1,start_ms=a,end_ms=min(b,SECONDS*1000),text=f'Репліка {n+1} про графік і рівень, не входити без підтвердження',stamp=f'{ts(a)} --> {ts(b)}'))
chart=lambda t:int(t//40)                    # новый график каждые 40 с
told={}
for c in rnd.sample(cues,CUES//4):           # четверть реплик описывает график
    k=chart(c['start_ms']/1000);r=rnd.random()
    told[c['number']]=k if r<.85 else min(149,k+rnd.randint(1,5)) if r<.95 else 999
frames={i:t for i,t in enumerate(times)}
face=lambda k:dict(symbol=['BTCUSDT','ETHUSDT','SOLUSDT'][k%3],tf=['M5','M15','H1'][k//3%3],labels=[f'L{1000+k}'],change='')
calls=[];got={s:[set(),set(),set()] for s in 'AB'};lock=threading.Lock();phases={'A':[],'B':[]};here=threading.local()
def fields(n):return dict(observations='н'*(n//3),rules='у'*(n//3),gaps='п'*(n//3))
def part(p,side):
    ids=[s[0] for s in p['shots']];nums=[x[0] for x in p.get('sounding',[])+p['lines']]
    with lock:
        got[side][0].update(ids);got[side][1].update(x[0] for x in p['lines']);got[side][2].update((ids[0],n) for n in nums)
    row=dict(fields(TEXT),anchors=[ids[0]],detail=ids[1:3])
    if NEW:
        views=[]
        for i in ids:
            k=chart(frames[i])
            if views and views[-1][0]==k:views[-1][1][1]=i
            else:views.append([k,[i,i]])
        row.update(first=p['first'],last=p['last'],plain=[[n,n] for n in nums if n not in told],idle=[],views=[dict(face(k),frames=[r]) for k,r in views],
                   claims=[dict(lines=[n],text='о графике',symbols=[face(told[n])['symbol']],tf=face(told[n])['tf'],labels=face(told[n])['labels'],change='',frames=[]) for n in nums if n in told])
    return row
def fake(side,exe,prompt,pics,tmp):
    body=json.loads(prompt.rsplit('\n',1)[1])
    if isinstance(body,list):kind,out,reply='сводка',TEXT,dict(fields(TEXT),first=body[0]['first'],last=body[-1]['last'])
    elif 'pairs' in body:
        by={c['id']:c for c in body['claims']};rows=[]
        for claim,view,fs in body['pairs']:
            v=face(chart(frames[fs[-1]]))
            rows.append([claim,view,'confirmed' if v['labels']==by[claim]['labels'] else 'refuted',fs[-1:],'',''])
        seen=[]
        for i,_,_ in body['shots']:
            v=face(chart(frames[i]));seen.append(dict(frame=i,symbol=v['symbol'],tf=v['tf'],labels=v['labels']))
        kind,out,reply='связи',PAIR*len(rows)+SEEN*len(seen),dict(seen=seen,checks=rows)
    elif 'previous' in body:                   # 0.5.14 переписывает часть целиком
        ids=[s[0] for s in body['shots']];p=body['previous']
        kind,out,reply='увеличение',TEXT,dict(fields(TEXT),first=p['first'],last=p['last'],anchors=ids[:1])
    elif 'parts' in body and 'previous' in body['parts'][0]:
        rows=[dict(first=p['first'],last=p['last'],observations='о'*PATCH,rules=None,gaps=None,claims=None,plain=None,views=None,idle=None,anchors=[p['shots'][0][0]]) for p in body['parts']]
        kind,out,reply='увеличение',PATCH*len(rows),dict(parts=rows)
    elif 'parts' in body:
        kind,out,reply='разбор',(TEXT+EXTRA)*len(body['parts']),dict(parts=[part(p,side) for p in body['parts']])
    else:
        kind,out,reply='разбор',TEXT,part(body,side)
        lo,hi=prompt.split('first=',1)[1].split(', last=',1);reply.update(first=int(lo),last=int(hi.split('.',1)[0]))
    with lock:calls.append((side,kind,len(pics),out))
    here.item.append((len(pics),out));here.side=side
    return reply
def sheets(folder,shots,tmp):
    files=[tmp/f'sheet{k:03}.png' for k in range(1,(len(shots)+3)//4+1)]
    for f in files:f.write_bytes(b'0'*KB*1000)
    return files
def ordered(items,func,width,stop,gate):
    """Последовательное исполнение с записью, что входило в каждый элемент этапа."""
    out,phase=[],[]
    for x in items:
        here.item=[];out.append(func(x));phase.append(here.item)
    if any(phase):phases[here.side].append(phase)
    return out
with tempfile.TemporaryDirectory() as d,mock.patch('builtins.print'),mock.patch.object(readers,'request',fake),\
     mock.patch.object(readers.Limit,'_client',lambda s,side:'x'),mock.patch.object(readers,'boards',sheets),mock.patch.object(readers,'ordered',ordered):
    folder=Path(d)/'c'/'lesson';folder.mkdir(parents=True)
    for i in frames:(folder/engine.pic(i)).write_bytes(str(i).encode())
    (folder/'subtitles.srt').write_text('x')
    if NEW:
        import links
        for c in cues:c.update(links.sync(times,c),frame=None)
    meta=dict(source_sha256='a'*64,count=PICS,cues=cues,mode='study',picks=[dict(i=i,t=t,change=rnd.choice((0,0,3.))) for i,t in frames.items()])
    blocks=sequence.plan(folder,meta)
    sound={(b['shots'][0]['i'],c['number']) for k,b in enumerate(blocks) for c in cues
           if c['start_ms']/1000<(blocks[k+1]['shots'][0]['t'] if k+1<len(blocks) else 1e9) and c['end_ms']/1000>b['shots'][0]['t']}
    answers=readers.review(folder,meta,readers.Limit())
assert all(r['ok'] for r in answers.values()),[r['text'] for r in answers.values()]
def tally(side):
    r={}
    for c in calls:
        if c[0]==side:r[c[1]]=r.get(c[1],0)+1
    return dict(r,всего=sum(r.values()))
out=dict(код='правка' if NEW else '0.5.14',частей=len(blocks),обращений_A=tally('A'),обращений_B=tally('B'),картинок_A=sum(c[2] for c in calls if c[0]=='A'),
         знаков_ответа_A=sum(c[3] for c in calls if c[0]=='A'),кадров=len(got['A'][0]),реплик=len(got['A'][1]),
         звучащих_пар_основными=f"{len(got['A'][2]&sound)}/{len(sound)}",phases=phases)
if NEW:out['связи']=links.combine(meta,{n:r['links'] for n,r in answers.items()})['counts']
print(json.dumps(out,ensure_ascii=False))

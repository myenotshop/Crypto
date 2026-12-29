"""РЕАЛЬНЫЙ замер Claude Code: четыре обращения 0.5.14 против одного окна правки на одном фрагменте.

python measure.py make ПАПКА            — синтетический фрагмент: 192 кадра, 240 с, 93 реплики. Материалов курса нет.
python measure.py run КОД ПАПКА ПРЕДЕЛ  — первое чтение частей настоящим клиентом, не больше ПРЕДЕЛ запусков.
                                          Увеличение, сверка связей и сводка подменены, модель для них не вызывается.
python measure.py full КОД ПАПКА ПРЕДЕЛ — вся цепочка правки без подмен, ответы остаются в ПАПКА-full.
python measure.py show ПАПКА            — сравнение.
"""
import json,random,re,subprocess,sys,time
from pathlib import Path
from unittest import mock
sys.dont_write_bytecode=True
N,SEC,CUES=192,240,93
CHARTS=[('BTCUSDT','M15','FVG','64250'),('ETHUSDT','H1','Order Block','3120.5'),('SOLUSDT','M5','Liquidity','148.30'),
        ('EURUSD','H4','Fibo 0.705','1.0842'),('BNBUSDT','M1','BOS','612.4'),('XRPUSDT','D1','FVG','0.5310')]
def times():return [round(i*SEC/N,3) for i in range(N)]
def chart(t):return min(5,int(t//40))
def script():
    """Реплики и заложенные факты. Есть отрицания, упоминание другого графика и того, чего не показали."""
    say=[]
    for k in range(CUES):
        t=k*SEC/CUES;s,tf,name,level=CHARTS[chart(t)];j=k%8
        say.append([f'дивимося {s} на {tf}',f'ось тут зона {name} на рівні {level}','ціна ще не дійшла до цієї зони','тому поки не входимо, чекаємо',
                    'без підтвердження вхід заборонений','якщо свічка закриється нижче, ідея скасована','ризик на угоду не більше одного відсотка','ідемо далі'][j])
    say[14]='на біткоїні була зона FVG на рівні 64250, пам\'ятаєте'
    say[20]='пізніше покажу EURUSD, там середина 0.705'
    say[60]='на DOGEUSDT рівень 0.1234 я вам сьогодні не показую'
    return say
def make(root):
    from PIL import Image,ImageDraw,ImageFont
    f=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',n)
    big,mid,small=f(26),f(18),f(14)
    root.mkdir(parents=True)
    for i,t in enumerate(times()):
        k=chart(t);s,tf,name,level=CHARTS[k];rnd=random.Random(k)
        im=Image.new('RGB',(1280,720),(19,23,34));d=ImageDraw.Draw(im)
        for y in range(60,700,64):d.line((0,y,1180,y),fill=(38,43,56))
        d.text((16,14),f'{s}  {tf}  BINANCE',font=big,fill=(220,224,232))
        shown=40+int((t%40)*1.4);y=560.        # цена ниже зоны и до неё не доходит
        for c in range(shown):
            o=y;y=max(470,min(660,y+rnd.gauss(0,18)));hi,lo=min(o,y)-rnd.random()*14,max(o,y)+rnd.random()*14;x=20+c*11.6
            color=(38,166,154) if y<o else (239,83,80)
            d.line((x+4,hi,x+4,lo),fill=color);d.rectangle((x,min(o,y),x+8,max(o,y)+1),fill=color)
        z=379                                           # середина зоны ровно на отметке уровня (y=402)
        if t%40>8:                                      # зона появляется через 8 с
            d.rectangle((560,z,1180,z+46),outline=(120,144,220),fill=(35,45,80));d.text((900,z+12),f'{name} {level}',font=mid,fill=(200,210,255))
        for n in range(8):d.text((1188,90+n*76),f'{float(level)*(1.02-n*.005):.5g}',font=small,fill=(150,156,170))
        x=300+(i*37)%700;d.line((x,60,x,700),fill=(90,95,110))
        im.save(root/f'f{i:08d}.png')
def cues():
    ts=lambda ms:f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    out=[]
    for k,text in enumerate(script()):
        a=int(k*SEC*1000/CUES);b=int((k+.9)*SEC*1000/CUES)
        out.append(dict(number=k+1,start_ms=a,end_ms=b,text=text,stamp=f'{ts(a)} --> {ts(b)}'))
    return out
def run(code,root,cap,full=False):
    import shutil,tempfile
    sys.path.insert(0,str(Path(code).resolve()))
    import engine,readers,sequence
    new=hasattr(readers,'Reader');log=[];real=readers.request;spawn=subprocess.run
    def request(side,exe,prompt,pics,tmp):
        body=json.loads(prompt.rsplit('\n',1)[1]);F=('observations','rules','gaps')
        if full:pass
        elif isinstance(body,list):return dict({k:'x' for k in F},first=body[0]['first'],last=body[-1]['last'])
        elif 'pairs' in body:
            return dict(seen=[dict(frame=s[0],symbol='',tf='',labels=[]) for s in body['shots']],checks=[[c,v,'unclear',[],'',''] for c,v,_ in body['pairs']])
        elif 'previous' in body:
            p=body['previous'];return dict({k:p[k] for k in F},first=p['first'],last=p['last'],anchors=[s[0] for s in body['shots']])
        elif 'parts' in body and 'previous' in body['parts'][0]:
            return dict(parts=[dict(first=p['first'],last=p['last'],anchors=[p['shots'][0][0]],**{k:None for k in (*F,'claims','plain','views','idle')}) for p in body['parts']])
        if len(log)>=cap:raise readers.IntakeError('Достигнут предел замера.')
        raw=[]
        def keep(*a,**k):
            p=spawn(*a,**k)
            if 'stream-json' in a[0]:raw.append(p)
            return p
        kind='сводка' if isinstance(body,list) else 'связи' if 'pairs' in body else 'увеличение' if 'previous' in body or 'previous' in body.get('parts',[{}])[0] else 'разбор'
        row=dict(этап=kind,знаков_запроса=len(prompt),картинок=len(pics),МБ_картинок=round(sum(p.stat().st_size for p in pics)/1e6,2))
        began=time.monotonic()
        try:
            with mock.patch.object(readers.subprocess,'run',keep):reply=real(side,exe,prompt,pics,tmp)
            row['ответ']=reply
            return reply
        except Exception as exc:
            row['ошибка']=type(exc).__name__+' · '+str(exc)
            if raw:row['хвост']=(raw[-1].stdout[-600:]+raw[-1].stderr[-300:]).decode(errors='replace')
            raise
        finally:
            row['секунд']=round(time.monotonic()-began,1)
            try:
                ev=[json.loads(x) for x in raw[-1].stdout.decode().splitlines() if x.strip()]
                end=next(e for e in reversed(ev) if e.get('type')=='result')
                row.update(api_с=round(end.get('duration_api_ms',0)/1000,1),usage={k:v for k,v in end.get('usage',{}).items() if type(v) is int},
                           модели=sorted(end.get('modelUsage',{})),ходов=end.get('num_turns'),знаков_ответа=len(end.get('result','')))
            except Exception:pass
            log.append(row);print({k:v for k,v in row.items() if k not in ('ответ','хвост')},flush=True)
    with tempfile.TemporaryDirectory() as d:
        folder=(Path(str(root)+'-full') if full else Path(d))/'c'/'lesson'
        if not folder.exists():shutil.copytree(root,folder,ignore=shutil.ignore_patterns('*.json'))
        rows=cues()
        if new:
            import links
            for c in rows:c.update(links.sync(times(),c),frame=None)
        (folder/'subtitles.srt').write_text('x')
        meta=dict(title='x',key='k',source_sha256='a'*64,count=N,cues=rows,mode='study',picks=[dict(i=i,t=t,change=0.) for i,t in enumerate(times())])
        blocks=sequence.plan(folder,meta);print('частей',len(blocks),[(b['first'],b['last'],len(b['lines'])) for b in blocks],flush=True)
        limit=readers.Limit();exe=readers.program('B');error='';found=None;began=time.monotonic()
        progress=dict(parts=0,pictures=0,cues=0,total=len(blocks))
        with mock.patch.object(readers,'request',request),mock.patch.object(readers.Limit,'_client',lambda s,side:exe):
            try:
                if new:out,found=readers.Reader(folder,meta,'B',limit,blocks,None,progress).run()
                else:out=readers.review_one(folder,meta,'B',limit,blocks,None,progress)
            except Exception as exc:out,error=None,type(exc).__name__+' · '+str(exc)
    (root/f"result-{'full' if full else 'new' if new else 'old'}.json").write_text(json.dumps(dict(обращения=log,связи=found,сводка=out['summary'] if out else None,всего_секунд=round(time.monotonic()-began,1),принято=out['parts'] if out else None,ошибка=error),ensure_ascii=False,indent=1),encoding='utf8')
    print('итог','принято' if out else error)
def facts(first,last):
    """Что было на кадрах части: инструмент, ТФ и уровень каждого графика."""
    out=set()
    for t in times()[first:last+1]:
        s,tf,name,level=CHARTS[chart(t)];out|={s,tf}
        if t%40>8:out.add(level)
    return out
def show(root):
    for kind in ('old','new','full'):
        p=root/f'result-{kind}.json'
        if not p.is_file():continue
        r=json.loads(p.read_text(encoding='utf8'));L=r['обращения']
        print('==',kind,'обращений',len(L),'секунд',round(sum(x['секунд'] for x in L),1),'токенов ответа',sum(x.get('usage',{}).get('output_tokens',0) for x in L),r['ошибка'])
        for q in r['принято'] or []:
            text=' '.join(q[k] for k in ('observations','rules','gaps')).replace(',','.');need=facts(q['first'],q['last'])
            hit={x for x in need if re.search(r'(?<![\w.])'+re.escape(x.rstrip('0') if '.' in x else x)+r'0*(?![\d])',text)}
            print(' ',q['first'],q['last'],f'фактов {len(hit)}/{len(need)}','нет:',sorted(need-hit),'знаков',{k:len(q[k]) for k in ('observations','rules','gaps')})
if __name__=='__main__':
    a=sys.argv
    if a[1]=='make':make(Path(a[2]))
    elif a[1] in ('run','full'):run(a[2],Path(a[3]),int(a[4]),a[1]=='full')
    else:show(Path(a[2]))

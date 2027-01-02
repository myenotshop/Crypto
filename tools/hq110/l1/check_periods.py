"""python3 -IB check_periods.py РИСУНОК POINTS_JSON RUN_TXT. Проверяет привязку и журнал, не котировки."""
import re, json, sys
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timedelta
from PIL import Image
import numpy as np

def require(ok, why):
    if not ok: raise ValueError(why)

img, points, run = map(Path, sys.argv[1:])
require(sha256(img.read_bytes()).hexdigest()=='bd301f646fd7913e90a07577fdbd3edf88a41bc17b436f7dfba06a4b6883107f','рисунок')
a=np.array(Image.open(img).convert('RGB'),int)
data=json.loads(points.read_text(encoding='utf8'))
for h,k,x,y,c,n in [(6,'рост',875,378,1,286),(8,'снижение',1811,451,0,216)]:
    p=data['02.5 '+k]
    start,end=(datetime.fromisoformat(p[key].replace('Z','+00:00')) for key in ('начало','конец'))
    require(end-start==timedelta(hours=(n-1)*h) and p['перевёрнут']==(h==6),'границы')
    # Замеры сетки digitize.py на оригинале. Отрезки от центра первой до центра последней свечи.
    first,last=(28.70,1082.63) if h==6 else (1136.99,1995.27)
    step=(last-first)/(n-1)
    b=a[y-11:y+12,x-11:x+12]
    yy,xx=np.where((b[:,:,c]-b[:,:,1-c]>8)&(b.min(2)>161)&(b.max(2)<240))
    require(len(xx)>175,'метка')
    cx=xx.mean()+x-11
    i=round((cx-first)/step)
    t=start+timedelta(hours=h*i)
    at=t.strftime('%Y-%m-%dT%H:%MZ')
    price=[v for _,tm,v,_ in p['точки'] if tm==at]
    require(abs(cx-first-i*step)<step/2 and price==[27394.4],'опора')
    print(h,'ч',n,'x',round(float(cx),2),'i',i,at,price[0])
log=run.read_text(encoding='utf8').split('## начало 01.04')[0]
blocks=re.split(r'(?m)^(?=\d+ ч · свечей)',log)[1:]
require(len(blocks)==4,'периоды')
for h,block in zip((4,6,8,12),blocks):
    require(block.startswith(str(h)+' ч ·'),'порядок')
    count=int(re.search('«каждая дальше» (\\d+)',block)[1])
    rows=re.findall(r'\| CONF (\S+ \S+) по [\d.]+, LH ([\d.]+) от .*?\| BOS (\S+ \S+)',block)
    require(len(rows)==3 and len({row[0] for row in rows})==1,'CONF')
    control=dict(re.findall(r'([\d.]+) → BOS (\S+ \S+?)(?:;|\n)',block))
    require(len(set(control.values()))==2 and all(control[lh]==bos for _,lh,bos in rows),'BOS')
    require((count>=3)==(rows[0][1]=='27394.4'),'рабочая LH')
    for time in [rows[0][0],*control.values()]:
        require(datetime.strptime(time+'.2023','%d.%m %H:%M.%Y').hour%h==0,'сетка UTC')
    print(h,'ч',count,rows[0],control)

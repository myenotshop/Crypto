"""Г80. Independent, chronological OHLC reader. No answer files used."""
import json, sys, collections
from pathlib import Path
from prices import tasks
from fast80 import read, index

WAIT={'ждать':'направление'}
NO={'нет':True}
CONT='продолжение'
BREAK='слом'
PIVOT='точка хода'

def extreme(row,d):
    return row[2 if d==1 else 3]

def edge(rows,a,b,d):
    return max(range(a,b+1),key=lambda i:(d*extreme(rows[i],d),i))

def pivot(rows,start,end,d):
    """d=1 looks for high, -1 low. Reset at a new extreme."""
    best=None
    count=0
    previous=None
    for i in range(start,end+1):
        row=rows[i]
        if best is None or d*extreme(row,d)>=d*extreme(rows[best],d):
            best=i
            count=0
            previous=None
        if d*(row[4]-row[1])<0 and count<3:
            count=count+1 if previous is not None and d*(row[4]-previous)<0 else 1
            previous=row[4]
    return best if count>=3 else None

def over(row,d,level):
    return row[1]!=row[4] and max(d*row[1],d*row[4])>d*level

class Walk:
    def __init__(self,rows):
        self.rows=rows
        self.d=0
        self.top=self.stop=self.last=self.base=None
        self.tops,self.bases=[],[]
        self.points,self.events=[],[]
        self.ever=False
        self.direction=0
        self.leg=None
        self.a=self.b=0
        self.changes=[]
        for i,row in enumerate(rows):
            self.i=i
            self.current=None
            self.take(i,row)
            self.changes.append(self.current or {'установлено':'нового нет','сторона':self.d})
            if self.d:
                self.direction=self.d if all(len(seq)>1 and (seq[-1][1]-seq[-2][1])*self.d>0 for seq in [self.tops,self.bases]) else 0
                self.ever |= bool(self.direction)
    def point(self,j,d):
        return (j,extreme(self.rows[j],d))
    def pair(self,p):
        return [self.rows[p[0]][0],p[1]]
    def start(self,p,protect):
        self.base=p
        self.bases.append(p)
        self.stop=p if protect else None
        self.since=self.i
        self.top=None
        self.a=self.b=0
    def take(self,i,row):
        d=self.d
        if not d:
            for s in (1,-1):
                k=pivot(self.rows,0,i,s)
                if k is not None:
                    self.d=-s
                    self.start(self.point(k,s),True)
                    return
            return
        if self.top and over(row,d,self.top[1]): self.a+=1
        if self.stop and over(row,-d,self.stop[1]): self.b+=1
        if self.a==3:
            k=edge(self.rows,self.top[0]+1,i,-d)
            p=self.point(k,-d)
            self.leg=(self.base,self.top,p)
            self.record(CONT,self.top[1],p,'HL' if d==1 else 'LH')
            self.start(p,True)
        elif self.b==3:
            self.record(BREAK,self.stop[1],None,None)
            anchor=self.top or self.point(edge(self.rows,self.base[0],i,d),d)
            self.d=-d
            self.tops,self.bases=[],[]
            self.leg=None
            self.start(anchor,self.top is not None)
        elif not self.top and i>self.since:
            j=pivot(self.rows,self.base[0],i,d)
            if j is not None and j>self.base[0]:
                self.last=self.top=self.point(j,d)
                self.tops.append(self.top)
                self.recognized=i
                self.record(PIVOT,None,self.top,'HH' if d==1 else 'LL')
    def record(self,kind,level,p,role):
        when=self.rows[self.i][0]
        if level is not None:self.events.append([kind,level,when])
        if p:self.points.append([role,p[1],self.rows[p[0]][0],when])
        self.current={'установлено':kind,'уровень':level,'цена':p[1] if p else None}
    def line(self,cont):
        p=self.top if cont else self.stop
        return {'цена':p[1],'от':self.rows[p[0]][0]} if p else {'ждать':'точка' if cont else 'опора'}
    def trend(self):
        return {'направление':self.direction} if self.direction else WAIT
    def movement(self):
        if not self.ever:return {'ждать':'напрямок'}
        if self.top and self.stop and self.i-self.recognized>=30:
            lo,hi=sorted((self.top[1],self.stop[1]))
            side=self.d
            n=0
            for r in self.rows[self.top[0]:]:
                up=3*r[2]>=2*hi+lo
                down=3*r[3]<=2*lo+hi
                if up!=down and side==(1 if up else -1):
                    n+=1
                    side=-side
            if n>=4:return {'тип':'боковик','межі':[lo,hi]}
        if self.leg is None:return {'ждать':'відкат'}
        a,b,c=self.leg
        x,y=abs(b[1]-c[1])*100,abs(b[1]-a[1])
        if y and x<=30*y:kind='імпульсний'
        elif y and 45*y<=x<=75*y:kind='класичний'
        else:return {'ждать':'відкат'}
        return {'тип':kind,'опори':dict(zip(('початок','кінець','відкат'),map(self.pair,self.leg)))}
    def answer(self,t):
        q=t['вопрос']
        if q=='02.3':return self.movement()
        if q=='12':
            h=Walk(hours(self.rows)).trend()
            return {'периоды':{'15m':self.trend(),'1h':h},'старший':h}
        if not self.ever:return WAIT
        cont=t.get('вид')=='линия продолжения'
        if q=='1':return self.trend()
        if q=='2':return {'цена':self.last[1],'свеча':self.pair(self.last)[0]}
        if q in ('3','4'):
            if not self.current or self.current['установлено']!=(PIVOT if q=='3' else CONT):return NO
            return dict(zip(('роль','цена','свеча','известно'),self.points[-1]))
        if q=='5.1':return self.line(cont)
        if q in ('5.2','6','7'):
            wanted=CONT if q=='6' or (q=='5.2' and cont) else BREAK
            if not self.current or self.current['установлено']!=wanted:return NO
            return {'уровень':self.current['уровень'],'свеча':self.rows[-1][0]}
        if q=='8':
            return {**self.line(False),'с':self.rows[self.since][0]} if self.stop else self.line(False)
        if q=='9':
            a,b=self.base,self.top
            if not b:return {'ждать':'точка'}
            left=max(b[0]+1,next(i for i,r in enumerate(self.rows) if r[0]>=t['начало']))
            c=self.point(edge(self.rows,left,self.i,-self.d),-self.d)
            return {'начало':self.pair(a),'конец':self.pair(b),'откат':self.pair(c),'доля':[abs(b[1]-c[1]),abs(b[1]-a[1])]}
        if q=='10':return self.changes[-2:]
        if q=='11':return {'достаточно':t['вид']} if self.direction else WAIT
        if q=='график':
            return {'направление':self.trend(),'точки':[p for p in self.points if p[3]>=t['начало']],
                    'события':[e for e in self.events if e[2]>=t['начало']],
                    'линия продолжения':self.line(True),'линия слома':self.line(False),'движение':self.movement()}
        raise ValueError(q)

def hours(rows):
    forcheck=collections.defaultdict(list)
    for r in rows:forcheck[r[0]//3600*3600].append(r)
    out=[]
    for t,rs in forcheck.items():
        if [r[0] for r in rs]==[t,t+900,t+1800,t+2700]:
            out.append([t,rs[0][1],max(r[2] for r in rs),min(r[3] for r in rs),rs[-1][4]])
    return out

def main(folder):
    result={}
    jobs=tasks()
    for t in sorted(jobs,key=lambda t:t['файл']):
        if not (folder/t['файл']).is_file():continue
        rows=read(folder,t)
        if any(b[0]-a[0]!=900 for a,b in zip(rows,rows[1:])):raise ValueError(t['id'])
        result[t['id']]=Walk(rows).answer(t)
        if index.cache_info().currsize>12:index.cache_clear()
    print('computed',len(result),'of',len(jobs))
    dest=Path('answers.jsonl' if len(jobs)==len(result)==1087 else 'partial.jsonl')
    with dest.open('w',encoding='utf8') as f:
        for key in jobs:
            if key['id'] in result:f.write(json.dumps({'id':key['id'],'ответ':result[key['id']]},ensure_ascii=False)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))

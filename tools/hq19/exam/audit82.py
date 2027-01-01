"""Run only AFTER replay82.py. Read-only post-check using the E82 historical answer format."""
from pathlib import Path
import hashlib,sys,random
from collections import Counter,defaultdict
base,root,folder,calc=map(Path,sys.argv[1:])
sys.path[:0]=[str(base)]+[str(root/('practice'+n)) for n in ('82','81','79','78','75','74/move','73')]
from verify80 import require, read, canonical, graded
from replay_a9 import Revised, Far, BREAK
from independent80 import hours, edge, pivot
from prices import candles, load
import second, ask79, ask78, mover77, pupil

def passed(a,n):
    return n>0 and a*100>=n*99

def controls(p):
    require(passed(99,100) and not passed(98,99),'threshold')
    try: read([p,p])
    except ValueError as err: require('duplicate' in str(err),str(err))
    else: raise ValueError('duplicate input')
    x={'движение':None,'точки':[['LL',1,0,900]]}
    require(not graded('график',x,dict(x,точки=[['LL',1,0,1800]])),'time')
    require(not graded('график',x,dict(x,точки=[])),'omission')
    require(not graded('график',x,dict(x,точки=x['точки']*2)),'extra')

def eye(path,tasks,keys):
    sample=random.Random(8212).sample([i for i,t in tasks.items() if t.get('вопрос')=='график'],12)
    lines=path.read_text(encoding='utf8').splitlines()[1:]
    require([s.split('\t')[0] for s in lines]==sample,'eye selection')
    counts=Counter()
    for s in lines:
        i,words=s.split('\t')
        k=keys[i]['ответ']
        def pos(u):
            n,r=divmod(u-tasks[i]['с'],900)
            require(not r and 0<=n<200,i)
            return n
        items=[{1:'рост',-1:'снижение'}.get(k['направление'].get('направление'),'ждать')]
        items.extend(f'{role} {pos(time)}' for role,p,time,rec in k['точки'])
        items.extend(f'{ev} {pos(time)}' for ev,p,time in k['события'])
        if 'от' in k['линия слома']:items.append(f"линия слома {pos(k['линия слома']['от'])}")
        if k['движение'] and 'тип' in k['движение']:items.append(k['движение']['тип'])
        require(Counter(words.split('; '))==Counter(items),i)
        counts[i]=len(items)
    print('Eye',len(sample),sum(counts.values()),dict(counts))

class History(Revised):
    def __init__(self,rows):
        self.journal=[]
        super().__init__(rows)
    def record(self,kind,level,p,role):
        super().record(kind,level,p,role)
        if p: self.journal.append(self.points[-1][:])
    def answer(self,t):
        out=super().answer(t)
        if t['вопрос']=='график':
            out['точки']=[p for p in self.journal if p[3]>=t['начало']]
        return out

class HistoryFar(History):
    use_unconfirmed=True

def original(t,rows):
    q=t['вопрос']
    if q=='02.3': return mover77.solve(rows)
    if q in ('12','график'): return ask79.solve(dict(t,свечи=rows))
    one=lambda rs:ask78.solve(dict(вопрос=q,вид=t.get('вид'),начало=rs[max(0,len(rs)-21)][0],свечи=rs))
    return [one(rows[:-1]),one(rows)] if q=='10' else one(rows)

def b3(t,rows):
    i=t['id']
    for span,rr in [('M15',rows)]+([('H1',hours(rows))] if t['вопрос']=='12' else []):
        for ts in Revised(rr).early:
            n=next(j for j,r in enumerate(rr) if r[0]==ts)
            cut=rr[:n+1]
            prev=Revised(cut[:-1])
            v,w=Revised(cut),Far(cut)
            # Compare the two choices at this event, keeping previous events on their original branch.
            j=edge(cut,prev.top[0],n,prev.d)
            guard=pupil.read(cut)
            ans=ask79.ask('5.1',cut,'линия слома')
            require(guard['guard']['price']==prev.top[1] and not guard['clear'],i)
            print('B3',i,span,ts,'index',n,'old',prev.top,'far',v.point(j,prev.d),
                  'confirmed_now',pivot(cut,prev.base[0],n,prev.d) is not None,
                  'pupil_line',ans,'break',v.events[-1])
            if i=='Э78-273':
                require(v.stop==(prev.top[0],prev.top[1]) and w.stop!=v.stop,'SAGA')
                print('SAGA',t,'visible end',rows[-1][0],'before',prev.line(False),
                      'bodies before break',prev.b,'new extreme index',j,'extreme timestamp',cut[j][0])
                print('SAGA branches at end',Revised(rows).answer(t),Far(rows).answer(t))
                for pos in range(n,len(rows)):
                    prefix=rows[:pos+1]
                    if Revised(prefix).answer(t)!=Far(prefix).answer(t):
                        print('SAGA first different direction',pos,rows[pos][0])
                        break

def run():
    e=root/'practice82/e'
    controls(e/'77/tasks.jsonl')
    def get(stem):return read(sorted(e.glob('*/'+stem+'.jsonl')))
    tasks,key,first,extra=map(get,('tasks','expected','first','second'))
    before=read([calc],'7f7a9bd20a04de98aa3ca5fa9ae84814b115c19c21ce8f6fab58ec85434b7804')
    require(len(tasks)==1209 and all(list(tasks)==list(x) for x in [key,first,extra,before]),'IDs/order')
    for p in sorted(e.glob('*/expected.jsonl')):
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        require(h==p.with_suffix('.sha256').read_text().split()[0],str(p))
        print(p.parent.name,'expected',h)
    eye(e/'79/eye-first.tsv',tasks,key)
    need={'02.2':60,'02.3':200,'02.4–02.6':300,'02.7':80}
    counts,groups,skills,errors,raw,overlaps,prior=Counter(),Counter(),Counter(),defaultdict(list),Counter(),Counter(),defaultdict(list)
    totals=Counter()
    for i,t in sorted(tasks.items(),key=lambda it:(it[1]['файл'],it[1]['с'])):
        k=key[i]['ответ']
        q=t.get('вопрос','02.3')
        s={'график':'02.7','12':'02.2','02.3':'02.3'}.get(q,'02.4–02.6')
        counts[q]+=1
        groups[q,key[i]['группа']]+=1
        skills[s]+=1
        v=before[i]
        unit={a:b for a,b in t.items() if a!='срез' and b is not None}
        unit.update(вопрос=q,свечей=v['n'])
        if q=='9':unit['начало']=t['с']+900*max(0,v['n']-21)
        require(unit==extra[i] and q==key[i].get('вопрос','02.3')==v['q'],i)
        if load.cache_info().currsize>3:load.cache_clear()
        rows=candles(folder,unit)
        require(hashlib.sha256(canonical(rows).encode()).hexdigest()==v['prefix'],i)
        if q=='12':
            require((rows[-1][0]+900)%3600 and len(hours(rows))==179,'hour '+i)
            require(Revised(rows).ever and Revised(hours(rows)).ever,'trend '+i)
        if q=='график':
            require((rows[-1][0]-t['начало'])//900+1>=60 and len(k['точки'])+len(k['события'])>=4,i)
            totals['masked']+=int(k['движение'] is None)
        for j,hi in prior[t['файл']]:
            if hi>=rows[0][0]: overlaps[tuple(sorted((q,before[j]['q'])))]+=1
        prior[t['файл']].append((i,rows[-1][0]))
        opts=dict(second.BASE,moving='замена')
        model=History(rows)
        y=model.answer(unit)
        old=v['answer']
        if not graded(q,k,old):
            require(q=='график' and y==dict(old,точки=y['точки']),i)
            totals['extra journal points']+=len(y['точки'])-len(old['точки'])
        one=first[i]['ответ']
        student=original(unit,rows)
        other=second.answer(rows,unit,opts)
        require(canonical(student)==canonical(one),'first replay '+i)
        require(canonical(second.answer(rows,unit,dict(opts,tie='first')))==canonical(other),'equal extremes '+i)
        if v['early']:
            b3(unit,rows)
            totals['B3 questions']+=1
            totals['B3 events']+=len(v['early'])
        far=HistoryFar(rows).answer(unit) if v['early'] else y
        for name,got in [('first',one),('second',other),('before',old),('journal',y),('far',far)]:
            raw[name]+=int(canonical(k)!=canonical(got))
            if not graded(q,k,got):errors[name].append(i)
    print('counts',dict(sorted(counts.items())),'skills',dict(skills),'totals',dict(totals))
    for q,g in sorted(groups):print(q,g,groups[q,g])
    print('raw',dict(raw),'graded errors',dict(errors))
    print('overlap pairs',sum(overlaps.values()),'between groups',sum(v for a,v in overlaps.items() if '12' not in a or 'график' not in a),'12 vs chart',overlaps['12','график'])
    require(all(skills[s]>=n for s,n in need.items()) and min(counts.values())>=15 and len(counts)==15,'minima')
    require(not errors['first'] and not errors['second'] and not errors['journal'],'graded error')
    require(len(errors['before'])==36 and errors['far']==['Э78-273'],'scope')
    for k,n in sorted(counts.items()):
        print('score',k,n,n,passed(n,n))
    seq=list(tasks)
    bad=sum(not graded(before[i]['q'],key[i]['ответ'],first[j]['ответ']) for i,j in zip(seq,seq[1:]+seq[:1]))
    require(not passed(len(seq)-bad,len(seq)),'shift')
    print('shift errors',bad,'duplicate, time, threshold, omissions, extras controls OK')
    for n in [counts['1'],skills['02.4–02.6'],len(seq)]:
        print('B3 minus one',n-1,n,'pass',passed(n-1,n))

if __name__=='__main__':run()

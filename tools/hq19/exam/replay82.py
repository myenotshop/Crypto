"""Post-hoc E82 replay. Reads only tasks and the matching Binance files. No keys."""
from pathlib import Path
import hashlib, json, sys, re
from collections import Counter

sys.path.insert(0,sys.argv[1])
from replay_a9 import Revised, Far, Strict, hours, BREAK
from independent80 import Walk
from verify80 import read, require, canonical
from fast80 import index

def valid(f,coins):
    return f.split('-')[0] in coins and re.fullmatch(r'[A-Z0-9]+-15m-(2025-(0[1-9]|1[0-2])|2026-0[1-6])\.zip',f)

def controls(coins):
    require(not valid('XYZ-15m-2026-03.zip',coins),'foreign')
    require(not valid('SAGAUSDT-15m-2026-07.zip',coins),'time')
    seed=[(92,95,90,94),(94,97,93,96),(96,100,95,99),
          (108,110,104,106),(106,108,102,104),(104,105,100,102)]
    tail=[(108,109,89,89),(108,114,87,88),(105,105,86,87)]
    for d in (1,-1):
        seq=[[i*900,o,h,l,c] if d==1 else [i*900,200-o,200-l,200-h,200-c]
             for i,(o,h,l,c) in enumerate(seed+tail)]
        require(len(hours(seq[:3]))==0 and len(hours(seq[1:]))==1,'partial hour')
        for i in range(3):
            a=Revised(seq[:6+i])
            require(a.top==(3,100+10*d) and not a.events and a.b==i,'premature')
        a,b=Revised(seq),Far(seq)
        require(a.early==[7200] and a.events==b.events==[[BREAK,100-10*d,7200]],'timing')
        require(a.stop==(3,100+10*d) and b.stop==(7,100+14*d),'branch')
        # At the decision point the learner should wait, even if later both answers converge.
        require(a.line(False)!=b.line(False),'uninformative split')
    print('controls: B3 HH/LL 0/1/2/3, H1, foreign coin, date OK')

def replay(root,folder,dst):
    reserve=(root/'practice81/coins-reserve.txt').read_text().split()
    exam=(root/'practice81/coins-exam.txt').read_text().split()
    coins=(root/'practice82/coins-exam.txt').read_text().split()
    require(coins==reserve and len(coins)==87 and len(exam)==170 and len(set(coins+exam))==257,'split')
    controls(coins)
    tasks=read(sorted((root/'practice82/e').glob('*/tasks.jsonl')))
    require(len(tasks)==1209,'task count')
    evidence,stats,sources={},Counter(),{}
    end={}
    for i,t in sorted(tasks.items(),key=lambda it:(it[1]['файл'],it[1]['с'])):
        f=t['файл']
        require(valid(f,coins),i)
        if f not in sources:
            index.cache_clear()
            sources[f]=hashlib.sha256((folder/f).read_bytes()).hexdigest()
        raw,bytime,k=index(folder/f)
        a=bytime[t['с']]
        t=dict(t)
        q=t.setdefault('вопрос','02.3')
        n={'график':200,'12':720,'02.3':160}.get(q,t.get('срез',-1)+1)
        require(n>=16 and a+n<=len(raw),i)
        if q=='9': t['начало']=t['с']+900*max(0,n-21)
        def value(x):
            whole,_,frac=x.partition(b'.')
            return int(whole+frac.ljust(k,b'0'))
        rows=[[int(r[0])//1000,*map(value,r[1:])] for r in raw[a:a+n]]
        require(all(r[0]==t['с']+900*j and r[3]<=min(r[1],r[4])<=max(r[1],r[4])<=r[2]
                    for j,r in enumerate(rows)),i)
        if end.get(f,0)>a: stats['overlaps']+=1
        end[f]=max(a+n,end.get(f,0))
        stats['M15']+=n
        if q=='12': stats['H1']+=len(hours(rows))
        model=Revised(rows)
        y=model.answer(t)
        alt=Far(rows).answer(t) if model.early else y
        tie=Strict(rows).answer(t) if model.moves else y
        original=Walk(rows).answer(t)
        evidence[i]=dict(id=i,q=q,n=n,prefix=hashlib.sha256(canonical(rows).encode()).hexdigest(),
            answer=y,moves=len(model.moves),early=model.early,far=alt,strict=tie,old=original)
    require(len(sources)==510,'archive count')
    print('archives',len(sources),'symbols',len({f.split('-')[0] for f in sources}),
          'digest',hashlib.sha256(canonical(sources).encode()).hexdigest(),dict(stats))
    dst.write_text(''.join(json.dumps(evidence[i],sort_keys=True,ensure_ascii=False)+'\n' for i in sorted(tasks)),encoding='utf8')
    print('cases',len(evidence),'replay sha256',hashlib.sha256(dst.read_bytes()).hexdigest())
    print('B3',[(i,x['early'],x['answer']!=x['far']) for i,x in sorted(evidence.items()) if x['early']])

if __name__=='__main__': replay(*map(Path,sys.argv[2:]))

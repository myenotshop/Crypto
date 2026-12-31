"""Рецензия на 520d8f2. Чтение без модели и без запуска ученика. Вывод TSV."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from sys import argv
import re
from check_transfer_103ya15 import ms, require, table

HERE = Path(__file__).resolve().parent
SUMS = {
    'L1-work.srt':'7af29b836cd4c54ecbdc9c94880134f3592e00ef6dd79362b93d7b3353213962',
    'L1-work.txt':'35f97f9434c767c2b920e7d78e80f93d1cd9097c6794314a837387913f26624c',
    'corrections.tsv':'216826caa58f6008770324099844cee9e6b8ba745fa35a05890e6387170ad455',
    'map.tsv':'8dc693024372fc5cd90ba3e1bcac196304afa9eac08719066d7d5994faa2bfd6',
    'pairs-g69.tsv':'6aaa4abef9412099a25528dd3fa87b3d65bfb16c5b40fd4c6201523d7da2e9c5',
    'lesson.md':'5c7adc888a7f9b69a6d01e5c7992e790ebb7598551772bfd9c7399e8725c6a36',
    'map-updates.tsv':'49cfe49b6ba3847c77a33bdacc2b4b591d7d10d6275c63c8dbf54af41bac67cd',
    'g69.md':'86f2bfef8c4cb4921e4b18825f28d5bf86c51b92095ea9fc96597bb093bb4f90',
    'g69_count.py':'8aea4d6fde30b6e68646f7ad8af591f3e2220db33d7a9606fe7471e48b7f5ba2'
}


def read(p):
    return p.read_text(encoding='utf8')


def inputs(root):
    out={}
    for name,digest in SUMS.items():
        group='speech68' if name in ('L1-work.srt','L1-work.txt','corrections.tsv','map.tsv') else 'school103'
        value=read(root/'tools/hq15'/group/name)
        require(sha256(value.encode()).hexdigest()==digest,name)
        out[name]=value
    out['srt']=read(root/'курс-транскрипции/1. Лекція Структура ринку.srt')
    require(sha256((out['srt']+'\n').encode()).hexdigest()=='c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c','source')
    for i in range(1,7):
        out[f'02.{i}']=read(root/f'учебная-база/уроки/02.{i}.md')
    return out


def parse(block):
    n,t,*w=block.splitlines()
    return int(n),*map(ms,t.split(' --> ')),' '.join(w)


def audit(d):
    src=list(map(parse,d['srt'].strip().split('\n\n')))
    new=list(map(parse,d['L1-work.srt'].strip().split('\n\n')))
    plain=d['L1-work.txt'].splitlines()[2:]
    log=table(d['corrections.tsv'])
    mapping=table(d['map.tsv'])
    windows=table(read(HERE/'windows-103ya17.tsv'))
    require(len(src)==2324 and len(new)==len(plain)==len(mapping)==2342,'length')
    require(len(windows)==70 and [r[0] for r in log]==[f'R{i:03}' for i in range(1,119)],'journal')
    require(Counter(r[7] for r in log)=={'отчётливо':69,'вероятно':32,'спорно':17},'statuses')
    by_key={(r[1]=='вставка',int(r[2])):r for r in log}
    require(len(by_key)==118,'duplicate')
    seen={}
    cues={}
    n=0
    for j,((index,a,b,line),txt,m) in enumerate(zip(new,plain,mapping),1):
        gap=m[1].startswith('после ')
        n+=int(not gap)
        label=('после ' if gap else '')+str(n)
        require(index==j and m[:4]==[str(j),label,str(a),str(b)] and 0<=a<b,'map')
        time=f'{a//3600000:02}:{a//60000%60:02}:{a//1000%60:02}'
        require(txt==f'[{time} · {label.replace(str(n),"№"+str(n))}] {line}','plain')
        i,x,y,old=src[n-1]
        require(i==n and (a,b)==((y,src[n][1]) if gap else (x,y)),'clock')
        if not gap:
            cues[n]=line
        r=by_key.get((gap,n))
        if not r:
            require(not gap and old==line and m[4]=='-','untouched')
            continue
        code,kind,_,start,end,before,after,level=r[:8]
        require((int(start),int(end))==(a,b) and r[10:12]==['Людочка','нет'],'origin')
        links=[k for k,l,h,hz in windows if hz=='16000' and int(l)<=16*a<16*b<=int(h)]
        require(len(links)==1,'window')
        if gap:
            expected=('‹+~ ' if level=='вероятно' else '‹+ ')+after+'›'
        else:
            require(old.count(before)==1,'original words')
            if kind=='сверено':
                word=before
            elif kind=='помета':
                word=before+'‹*›'
            elif code=='R001':
                word=''
            elif level=='спорно':
                word=before+'‹≈'+after+'›'
            else:
                word=('‹~' if level=='вероятно' else '‹')+after+'›'
            expected=old.replace(before,word)
        require(expected==line and m[4]==('-' if kind=='сверено' else code),'change '+code)
        seen[code]=(code,label,str(j),m[4],links[0],level,kind)
    require(len(seen)==118 and len(cues)==2324,'all')
    pairs=table(d['pairs-g69.tsv'])
    require(len(pairs)==21 and sum(p[2]!='-' for p in pairs)==17,'pairs')
    for i,p in enumerate(pairs,1):
        lo,hi=map(int,p[5].split('-'))
        require(int(p[0])==i and (p[2]=='-' or p[3] in d[p[2]]),'written')
        require(p[6].lower() in ' '.join(cues[n] for n in range(lo,hi+1)).lower(),'speech')
        require(all(f'id="r{n}"' in d['lesson.md'] for n in p[-1].split(',')),'card')
    changes=[r for r in table(d['map-updates.tsv']) if 'g69.md#' in r[2]]
    require(len(changes)==9,'paragraphs')
    for i,_,p in changes:
        body=d['lesson.md'].split(f'<a id="r{i}"></a>')[1].split('<a id="r')[0]
        anchor=re.search(r'g69.md#(\w+)',p)[1]
        require(p in body and f'id="{anchor}"' in d['g69.md'],'paragraph '+i)
    return [seen[k] for k in sorted(seen)]


if __name__=='__main__':
    data=inputs(Path(argv[1]))
    result=audit(data)
    for name,a,b in [('L1-work.txt','п’ятнадцятихвилин…','…'),('map.tsv','R118','-'),
                     ('corrections.tsv','Людочка\tнет','Людочка\tда'),('pairs-g69.tsv','найвища точка','нет цитаты')]:
        try:
            audit({**data,name:data[name].replace(a,b,1)})
        except ValueError:
            continue
        raise ValueError('mutation '+name)
    print('запись\tисточник\tрабочий_№\tпомета_в_map\tотрезок_103Я17\tчтение\tтип')
    for r in result:
        print(*r,sep='\t')

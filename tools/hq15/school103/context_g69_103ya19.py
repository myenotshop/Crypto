"""Только проверка адресов и открытой функции преподавателей в закреплённой Г69."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
from pathlib import Path
from sys import argv
import re
from audit_g69_103ya19 import audit,inputs,read,table,parse,HERE,require


def count(d):
    # Только ранее просмотренный открытый тест Г69. Не запускаем другие файлы из внешней копии.
    from hashlib import sha256
    code=d['g69_count.py']
    require(sha256(code.encode()).hexdigest()=='8aea4d6fde30b6e68646f7ad8af591f3e2220db33d7a9606fe7471e48b7f5ba2','code')
    with redirect_stdout(StringIO()):
        g={}
        exec(compile(code,'g69_count.py','exec'),g)
    stats=Counter()
    for size in range(1,7):
        for values in product((-2,-1,1,2),repeat=size):
            bars=g['row'](values)
            if any(o==c for o,c in bars):
                continue
            stats['rows']+=1
            for before in (False,True):
                first=None
                for n in range(1,size+1):
                    result,_=g['status'](bars[:n],1,before)
                    if result in (g['BACK'],g['PAUSE']) and first is None:
                        first=result
                    if result==g['YES'] and first:
                        stats[before,first]+=1
                        break
    require(stats=={'rows':1092,(False,g['PAUSE']):416,(False,g['BACK']):192,
                   (True,g['BACK']):192},'prefix')
    for flag in (False,True):
        require(g['status'](g['row']([1,2,-1]),1,flag)==(g['BACK'],None),'return')
        require(g['status'](g['row']([1,2,-1,1]),1,flag)==(g['YES'],4),'later')


def context(d):
    audit(d)
    count(d)
    cues=list(map(parse,d['srt'].strip().split('\n\n')))
    windows={}
    for row in table(read(HERE/'evidence-103ya18.tsv')):
        m=re.fullmatch(r'2/clip-(\d+)-(\d+)-(\d+)\.mkv',row[0])
        if m:
            k,a,b=map(int,m.groups())
            windows[k]=(a,b)
    require(len(windows)==11,'clips')
    frames={int(i):int(t) for i,t,*_ in table(read(HERE/'../school81/frames.tsv'))}
    for k,i,_,t,*_ in table(read(HERE/'anchors-103ya18.tsv')):
        frames[int(i)]=int(t)
    # These two PNG stamps come from the verified Windows report and 00.
    frames.update({245723:4095383,264071:4401183})
    print('пара\tречь_№\tпоказ\tот_мс\tдо_искл_или_точка\tвнутри_титров\tотношение_к_речи')
    def emit(pair,lo,hi,name,a,b):
        ids=[n for n,x,y,_ in cues if (x<=a<y if a==b else a<y and b>x)]
        require(ids,'no caption')
        role='пересекается' if any(lo<=n<=hi for n in ids) else 'сопоставление'
        print(pair,f'{lo}–{hi}',name,a,b,','.join(map(str,ids)),role,sep='\t')
    used=set()
    for p in table(d['pairs-g69.tsv']):
        lo,hi=map(int,p[5].split('-'))
        for i in re.findall(r'\b\d{6}\b',p[7]):
            t=frames[int(i)]
            emit(p[0],lo,hi,'PNG '+i,t,t)
        if 'клип' in p[7]:
            for i in re.findall(r'\b\d{2}\b',p[7]):
                emit(p[0],lo,hi,'клип '+i,*windows[int(i)])
                used.add(int(i))
    for i in sorted(set(windows)-used):
        lo,hi={2:(1509,1510),9:(1938,1943)}[i]
        emit('-',lo,hi,f'клип {i:02}',*windows[i])
    for i in (290007,290045,290072,290073):
        emit('6 доп.',1603,1614,'PNG '+str(i),frames[i],frames[i])


if __name__=='__main__':
    context(inputs(Path(argv[1])))

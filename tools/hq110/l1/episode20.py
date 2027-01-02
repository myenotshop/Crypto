"""Восстановление ссылок на копии. Не изменяет кадр, ответы, реплики или эталон."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import sys,csv
from PIL import Image

def load(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def numbers(s):
    return set() if s=='-' else set(map(int,s.split(',')))

def require(expr):
    if not expr: raise ValueError('Несовпадение источника или связей')

root,frame=map(Path,sys.argv[1:])
digest=sha256(frame.read_bytes()).hexdigest()
require(digest=='1dec0adde3d3c3195ad9dc1d09016b6bdd612b19f19395dd4c6575987766be07')
a=Image.open(frame).convert('L')
require(a.size==(2560,1376))
print('frame',74919,digest)
for threshold in (159,185,205):
    lines=[y for y in range(400,1080) if sum(a.getpixel((x,y))<threshold for x in range(1003,1220))>150]
    require(len(lines)==6)
    top,mid,*_,bottom=lines
    require(abs(2*mid-top-bottom)<=1)
    # Отрезок от касания 0 до большой свечи, которая вышла выше нулевой линии.
    # Отдельный контроль перекрестия на графике. Пунктир проходит через весь экран.
    ys0={y for x in range(1093,1124) for y in range(top+1,mid) if a.getpixel((x,y))<threshold}
    overlay={y for y in ys0 if sum(a.getpixel((x,y))<210 for x in range(100,2300))>600}
    print('raw y',max(ys0),'overlay',sorted(overlay))
    require(overlay=={719})
    low=max(ys0-overlay)
    ys=[100*(low+p-top-t)/(bottom+b-top-t) for p,t,b in product(range(-2,3),repeat=3)]
    print('ink',threshold,lines,'low',low,'depth %.2f%% [%.2f,%.2f]'%(100*(low-top)/(bottom-top),min(ys),max(ys)))
    require(max(ys)<20)

trace=load(root/'trace.tsv')
cards=load(root/'cards.tsv')
require([int(t['SRT']) for t in trace]==list(range(1,2325)))
require([int(c['карточка']) for c in cards]==list(range(1,90)))
forward={int(c['карточка']):numbers(c['SRT']) for c in cards}
inverse={int(t['SRT']):numbers(t['карточки']) for t in trace}
def validate(fwd,inv):
    require({(c,s) for c in fwd for s in fwd[c]}=={(c,s) for s in inv for c in inv[s]})
    require(set(range(426,433))<=fwd[34])
    require(all(34 in inv[s] for s in range(426,433)))
new={34:set(range(426,433))}
print('original direct',[(n,sorted(inverse[n])) for n in range(426,433)])
require(not any(inverse[n] for n in range(426,433)))
require(inverse[437]=={40})
for c,nums in new.items():
    forward[c].update(nums)
    for s in nums:inverse[s].add(c)
validate(forward,inverse)
print('proposed additions',[(c,sorted(ss)) for c,ss in new.items()])
print('context only: 437 -> 426..432 via episode 20; no reassignment of the frame time')
for mode in ['forward','reverse','both']:
    f={c:v.copy() for c,v in forward.items()}
    i={s:v.copy() for s,v in inverse.items()}
    if mode!='reverse':f[34].discard(431)
    if mode!='forward':i[431].discard(34)
    try: validate(f,i)
    except ValueError:print('missing 431 detected',mode)
    else: raise RuntimeError(mode)

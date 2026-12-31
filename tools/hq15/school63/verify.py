"""Reproduce the four records, then test the revised practice code separately."""
import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from relations import predict
from checks import verify

def check(ok,info):
    if not ok:raise RuntimeError(info)

for g,script in zip('abcd',['pupil','evidence','frames','context']):
    raw=Path(g+'.txt').read_bytes()
    old=Path(g+'.jsonl').read_bytes()
    actual=subprocess.check_output([sys.executable,'-I','-B',script+'.py'],input=raw)
    check(old==actual,('first answer changed',g))
    key=json.loads(Path('key-'+g+'.json').read_bytes())
    qs=raw.decode().splitlines()
    check(len(qs)==len(key)==len(old.splitlines()),g)
    first=sum(json.loads(x)[0]==k for x,k in zip(old.splitlines(),key))
    check(first==json.loads(Path('score-'+g+'.json').read_bytes())['correct'],g)
    hits=0
    for i,(q,k) in enumerate(zip(qs,key),1):
        y=predict(q)
        verify(q,y)
        if g=='c' and i==12:check(y[0]==0 and 'цел' in y[1],y)
        else:check(y[0]==k,(g,i,y))
        if g=='d' and i in (1,2,7,12):
            feature,part={1:('ordering','вверх'),2:('width_unknown','Ширина'),7:('unknown_finish','конечная'),12:('lower_target','противоречит')}[i]
            check(feature in y[2] and part in y[1],(i,y))
        hits+=y[0]==k
    print(g,'first mirrored',first,'reviewed labels',hits,'of',len(qs))
for order in ('початком','кінцем'):
    for direction in ('угору','униз'):
        other='кінцем' if order=='початком' else 'початком'
        text=f'Фаза накопичення була {order} руху {direction}, а {other} була фаза розподілу.'
        y=predict(text)
        verify(text,y)
        expected=(2 if direction=='угору' else 0) if order=='початком' else (3 if direction=='униз' else 0)
        check(y[0]==expected and (expected or 'противоречит' in y[1]),(text,y))
for ending,n,required in [('щоб продати актив дорожче',4,'дороже'),('щоб продати актив дешевше',0,'противоречит'),('',0,'Не подтверждена')]:
    text='У вузькому діапазоні великий гравець набирає позицію '+ending+'.'
    y=predict(text)
    verify(text,y)
    check(y[0]==n and required in y[1],(text,y))
print('7 teacher contrasts passed')

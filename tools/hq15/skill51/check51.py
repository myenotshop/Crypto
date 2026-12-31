"""Открытая часть ENOT-HM-51. Ключа здесь нет.
python3 check51.py inputs                          — целостность входов
python3 check51.py answers ответы.json             — формат и отпечаток ответов ДО раскрытия
python3 check51.py compare ответы.json ОТПЕЧАТОК ключ.json — сверка после обмена"""
import json,sys,os,hashlib
H=os.path.dirname(os.path.abspath(__file__)); INPUTS='8a04114a79896358f705520d81b36e7295868cfca22f6810376de6f504d4149c'; KEY='54413c7c728077ff19d56ea84c24fac55de4360274f1aa1a4a27ee7b9ef7e77d'; IDS=[f'П{i}' for i in range(1,9)]
INT=('level','level_bar','pullback_bar','pullback','local_at','close1_at','close3_at'); FIELDS=('trend','level','level_bar','pullback_bar','pullback','local_at','inner_bars','close1_at','close3_at','role1','role3')
def sha(b): return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x: raise ValueError(m)
def unique(p):
    need(len({k for k,_ in p})==len(p),'повтор ключа'); return dict(p)
def load(b): return json.loads(b,object_pairs_hook=unique)
def bars(b):
    need(sha(b)==INPUTS,'входы изменены'); D=load(b); need(list(D)==IDS,'состав рядов')
    for X in D.values():
        for o,h,l,c in X: need(all(type(v) is int for v in(o,h,l,c)) and h>=max(o,c) and l<=min(o,c),'свеча')
    return D
def answers(b,D):
    A=load(b); need(type(A) is dict and list(sorted(A))==sorted(D),'нужны все восемь рядов')
    for i,a in A.items():
        n=len(D[i]); need(type(a) is dict and set(a)==set(FIELDS),i+': поля'); need(a['trend'] in('вверх','вниз','не определено'),i+': trend')
        for f in INT: need(a[f] is None or type(a[f]) is int,i+': '+f)
        for f in('level_bar','pullback_bar','local_at','close1_at','close3_at'): need(a[f] is None or 1<=a[f]<=n,i+': номер свечи '+f)
        v=a['inner_bars']; need(v is None or type(v) is list and all(type(x) is int and 1<=x<=n for x in v) and v==sorted(set(v)),i+': inner_bars')
        for f in('role1','role3'): need(a[f] in('HL','LH','локальная',None),i+': '+f)
    return A
def compare(b,seal,k,D):
    need(sha(b)==seal,'ответы изменены после печати'); need(sha(k)==KEY,'это не тот ключ'); K=load(k); need(K['inputs']==INPUTS,'ключ от других входов'); A=answers(b,D)
    return {i:[f for f in FIELDS if A[i][f]!=K['key'][i][f]] for i in IDS}
def main(a):
    D=bars(open(H+'/входы.json','rb').read())
    if a[:1]==['inputs']: print('входы целы, рядов',len(D),'отпечаток ключа',KEY)
    elif a[:1]==['answers'] and len(a)==2: b=open(a[1],'rb').read(); answers(b,D); print('формат верен, отпечаток ответов',sha(b))
    elif a[:1]==['compare'] and len(a)==4:
        R=compare(open(a[1],'rb').read(),a[2],open(a[3],'rb').read(),D)
        for i,x in R.items(): print(i,'совпало' if not x else 'расходится: '+', '.join(x))
        print('рядов без расхождений',sum(not x for x in R.values()),'из',len(R),'· открытая практика, не зачёт')
    else: raise SystemExit(__doc__)
if __name__=='__main__': main(sys.argv[1:])

"""Append-only meeting records. No acceptance of work, no launch."""
from pathlib import Path
import json,runpy,sys,re,hashlib
P=Path(__file__).resolve().parent
a=runpy.run_path(str(P/'audit.py'))
read=a['read'];need=a['need']
def events(p):
    return [json.loads(s) for s in read(p/'minutes.jsonl').splitlines() if s.strip()]
def verify(prior,work,old,new):
    need(len(old)>0 and new[:len(old)]==old,'переписана история или потеряно решение')
    index=json.loads(read(prior/'snapshot.json'))
    universe=set(index['nodes'])|set(index['items'])
    prev={}
    for i,e in enumerate(new):
        need(set(e)==set('case ids owner reviewer sha evidence hash result challenge next return_if state'.split()),'состав записи')
        key=e['case']
        need(re.fullmatch('[A-Z0-9-]+',key) and e['state'] in ('open','test','dispute','hold','reviewed','reopen'),key)
        need(isinstance(e['ids'],list) and e['ids'] and set(e['ids'])<=universe,key+' нет связи с Пультом')
        need({e['owner'],e['reviewer']}=={'Л','С'},key+' независимость')
        need(re.fullmatch('[0-9a-f]{40}',e['sha']) and e['sha']!='0'*40,key+' срез')
        for field in ['result','challenge','next','return_if']:
            need(len(e[field].strip())>=12,key+' нет '+field)
        ref=e['evidence']
        need(re.fullmatch(r'[\w.-]+\.(md|log|json|txt)',ref) and ref not in ('minutes.jsonl','snapshot.json'),key+' адрес')
        target=work/ref
        need(target.is_file() and not target.is_symlink() and target.stat().st_size>0,key+' файл')
        need(hashlib.sha256(target.read_bytes()).hexdigest()==e['hash'],key+' подмена доказательства')
        if key in prev:
            last=prev[key]
            need(set(last['ids'])<=set(e['ids']),key+' потеря связи')
            need(last!=e and last['hash']!=e['hash'],key+' нет нового свидетельства')
            if last['sha']!=e['sha']:need(e['state']=='reopen',key+' смена версии требует возврата')
        else:need(e['state']!='reviewed',key+' нет первичной позиции')
        if e['state']=='reviewed':need(e['owner']==prev[key]['reviewer'],key+' нельзя сверить себя')
        prev[key]=e
    return prev
def current(prev,heads):
    if len(heads)!=len(set(heads)) or not heads:raise ValueError('нужны проверенные версии срезов без повторов')
    missing=[k for k,v in prev.items() if v['sha'] not in heads]
    need(not missing,'нет подтверждения версии. Вернуть на сверку '+', '.join(missing))
if __name__=='__main__':
    prior=Path(sys.argv[1])
    old=events(prior);new=events(P)
    prev=verify(prior,P,old,new)
    current(prev,sys.argv[2:])
    for k,e in prev.items():print(k,e['state'],e['owner'],'→',e['reviewer'],e['next'])
    if len(new)>len(old):print('Новых записей для независимого чтения',len(new)-len(old))
    print('Открытых тем',len(prev),'Зачёт и допуск не выдаются')

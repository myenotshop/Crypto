"""Practice only. Preserve explicit roles, negative targets and missing evidence."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context import BOOK,extract as previous,reason as base
from frames import A,D

def extract(s):
    f,e=previous(s)
    def note(k,m):
        e[k]=[m.start(),m.end(),m.group()]
    def flag(k,p):
        m=re.search(p,s,re.I)
        if m:
            f[k]=True
            note(k,m)
    if f.get('series') or f.get('inside') or f.get('two_regions'):return f,e
    if f.get('actor') and (f.get('build') or f.get('release')):
        flag('width_unknown',r'\b(?:ширин\w*|широк\w* чи вузьк\w*)[^.,]{0,35}(?:не (?:вказан|назван|зазначен|описан)\w*|невідом\w*)')
        flag('lower_target',r'\b(?:продати|перепродати|продаж\w*)\b[^.,]{0,30}\b(?:дешевше|нижч\w* цін\w*|менш\w* цін\w*)\b')
    if f.get('narrow') or f.get('wide') or not (f.get('rise') or f.get('fall')):return f,e
    marks=list(re.finditer(r'\b(?:'+A+'|'+D+r')\b',s,re.I))
    def role(k,m):
        note(k,m)
        f[k]='A' if re.fullmatch(A,m.group(),re.I) else 'D'
    if len(marks)==2:
        left,right=marks
        # Predicate of the first noun, followed by the role of the second.
        middle=s[left.end():right.start()]
        match=re.search(r'^\s+(?:стала|була|є|слугувала|виявилася)\s+(кінцем|фінішем|початком|стартом)\b[^.]*?\b(кінцем|фінішем|початком|стартом)\b',middle,re.I)
        if match:
            roles=['start' if x.lower() in ('початком','стартом') else 'end' for x in match.groups()]
            e['ordering']=[left.end()+match.start(),left.end()+match.end(),match.group()]
            if roles[0]==roles[1]:f['duplicate_role']=True
            else:
                role(roles[0],left)
                role(roles[1],right)
    elif len(marks)==1:
        m=marks[0]
        if re.search(r'\b(?:почався|почалася|стартував|стартувала|розпочався)\s+(?:у|в|із|зі|з)\s+(?:фаз\w*\s+)?$',s[:m.start()],re.I):
            role('start',m)
            flag('unknown_finish',r'(?:закінчи\w*|заверши\w*|кінець|кінцев\w* фаз\w*)[^.]{0,26}невідом\w*')
    return f,e

def predict(s):
    f,e=extract(s)
    if f.get('duplicate_role'):return [0,'Обеим фазам приписана одна роль. Нельзя установить начало и конец.',e]
    if f.get('lower_target') and f.get('build'):
        return [0,'Цель продать дешевле прямо противоречит цели продать дороже из определения накопления.',e]
    if f.get('width_unknown'):
        return [0,'Ширина диапазона прямо обозначена как неизвестная. Для фазы нужен узкий диапазон.',e]
    if f.get('unknown_finish'):
        return [0,'Начало и направление даны, конечная фаза неизвестна.',e]
    n,why=base(f)
    return [n,why,e]+([BOOK[n]['contrast'],BOOK[n]['limit']] if n else [])

if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(predict(line.strip()),ensure_ascii=False))

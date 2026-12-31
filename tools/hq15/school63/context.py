"""02.1 educational extension. Identify the object of the statement before choosing an event."""
import re,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frames import BOOK,extract as lexical,reason as basic, A
def extract(text):
    f,e=lexical(text)
    def add(k,rx):
        m=re.search(rx,text,re.I)
        if not m:return False
        e[k]=[m.start(),m.end(),m.group()]
        f[k]=True
        return True
    if not f.get('unknown_orientation'):
        add('fall',r'\b(?:втрач\w* (?:у )?(?:вартість|ціну|ціні)|втрат\w* (?:у )?(?:вартість|ціну|ціні)|піш\w* донизу|спадал\w*|просіда\w*|падал\w*|стала дешевшою)\b')
        add('rise',r'\b(?:дода\w* (?:у |в )?(?:вартості|ціні)|стала дорожчою|підіймал\w*|піш\w* догори|зростал\w*)\b')
    add('series',r'\b(?:ланк\w* (?:разом|становлять)|всі (?:етапи|фази) (?:разом|як)|усю (?:систему|сукупність|чергу)|сукупн\w* (?:змін|етапів)|фази та рухи разом|зміна фаз одна за одною)\b')
    if f.get('linked') and 'start' not in f and not f.get('same') and ('rise' in f or 'fall' in f) and 'phase1' in e and 'phase2' in e:
        left,right=e['phase1'],e['phase2']
        if re.search(r'\b(?:від|після|зі|з|із|спочатку|почат\w*)\b',text[:left[0]],re.I):
            e['start'],e['end']=left,right
            f['start']='A' if re.fullmatch(A,left[2],re.I) else 'D'
            f['end']='A' if re.fullmatch(A,right[2],re.I) else 'D'
    if f.get('series'):
        for k in ('start','end'):
            f.pop(k,None)
            e.pop(k,None)
        return f,e
    across=add('link_phrase',r'\b(?:між (?:\w+ ){0,3}(?:фазами|стадіями)|від (?:однієї|першої) фази до (?:іншої|другої)|з однієї фази в іншу)\b')
    if across and f.get('movement') and not f.get('inside'):f['linked']=True
    if f.get('build') and f.get('release') and f.get('narrow') and (f.get('rise') or f.get('fall')):
        add('two_regions',r'\b(?:почал\w*|почат\w*|від |зі |із |після ).+?(?:діапазон|коридор|зон|меж)\w*.+?(?:заверш\w*|закінч\w*|\bдо |друг\w*|інш\w*).+?(?:діапазон|коридор|зон|меж)\w*')
    if not f.get('linked') and (f.get('rise') or f.get('fall')):
        add('timing',r'\b(?:після (?:цього|цієї|такого) (?:падіння|зростання|руху|підйому|спаду)|лише після (?:нього|неї)|перед початком фази)\b')
    return f,e

def reason(f):
    if f.get('timing'):return 0,'Не указана начальная фаза. Названная фаза появляется лишь после описанного движения.'
    if f.get('two_regions') and not (f.get('resell') and f.get('profit')):
        return 0,'Указаны действия в двух зонах, но нет полного описания целей для установления обеих фаз.'
    if f.get('series') and f.get('rise') and f.get('fall') and f.get('build') and f.get('release') and f.get('actor'):
        return 6,'Вся последовательность включает набор, распределение и вызванные ими движения вверх и вниз.'
    if f.get('linked') and not f.get('same') and not f.get('start') and not f.get('end') and f.get('movement') and not f.get('rise') and not f.get('fall'):
        return 1,'Движение связывает фазы, направление не задано.'
    return basic(f)
def predict(t):
    f,e=extract(t)
    k,why=reason(f)
    return [k,why,e]+([BOOK[k]['contrast'],BOOK[k]['limit']] if k else [])
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(predict(line.strip()),ensure_ascii=False))

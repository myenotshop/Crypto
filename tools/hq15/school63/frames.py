"""02.1, 1-6. Extract stated relations from Ukrainian sentences, not from the order of nouns."""
import re,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evidence import BOOK,BUILD,RELEASE,UP,DOWN
BUILD+=r'|збільш\w*|нагромад\w*|форму\w*|докуп\w*|збиру\w*|придба\w*|поповн\w*|продовжу\w* набор\w*'
RELEASE+=r'|переда\w*|продаж\w* позиці\w*|позбува\w*|скида\w*|скорочу\w*|зменшу\w*|розосереджу\w*'
UP+=r'|подорожча\w*|злет\w*|підскоч\w*|здій\w*|піднес\w*|набрал\w* висот\w*|вищ\w* ніж|пішл\w* уверх'
DOWN+=r'|сповз\w*|обвал\w*|просіл\w*|спуст\w*|знецін\w*|зниже\w*|скороти\w*ся|здешев\w*|рухнул\w*|пониж\w*|нижч\w* ніж'
A=r'накопич\w*|набор\w*|акумуляці\w*|нагромаджен\w*'
D=r'розподіл\w*|роздач\w*|розвантаженн\w*'
def extract(t):
    found={}
    def find(name,pattern):
        m=re.search(r'\b(?:'+pattern+r')\b',t,re.I)
        if m:found[name]=[m.start(),m.end(),m.group()]
        return m
    def phase(match):return 'A' if re.fullmatch(A,match.group(),re.I) else 'D'
    marks=list(re.finditer(r'\b(?:'+A+'|'+D+r')\b',t,re.I))
    def note(role,x):found[role]=[x.start(),x.end(),x.group()]
    f={}
    def take(key,pattern):
        if find(key,pattern):f[key]=True
    take('actor',r'(?:велик|крупн|потужн)\w*\s+(?:грав|учасни|оператор|капітал|інвестор)\w*|учасник\w* з великим капітал\w*')
    take('absent',r'(?:велик|крупн)\w*\s+(?:грав|учасни)\w*.{0,25}(?:нема\w*|не було|відсутн\w*|не бере участі)|(?:немає|без|відсутній|не було|жодн\w*)\s+(?:велик|крупн)\w*\s+(?:грав|учасни)\w*|лише дрібні\w*')
    take('unknown_actor',r'чи велик\w*|розмір\w* (?:гравц|учасник)\w*.{0,30}невідом\w*|невідом\w*.{0,20}хто|хтось')
    take('narrow',r'(?:вузьк|тісн|близьк|невелик)\w*.{0,19}(?:діапазон|меж|коридор|сму|проміж|інтервал|рамк)\w*|(?:діапазон|межі|коридор|смуга|проміжок|коливан|інтервал)\w*.{0,19}(?:вузьк|тісн|невелик)\w*')
    take('wide',r'широк\w*|розлог\w*')
    take('resell',r'дорожч[еі]|дорожчою\s+ціною|вищ\w*\s+цін\w*|цін\w*\s+вищ\w*|більш\w*\s+цін\w*|продат\w* дорож\w*')
    take('profit',r'прибут\w*|зароб\w*|зиск\w*|вигод\w*|нажив\w*|профіт\w*')
    take('series',r'ланцю\w*|послідовн\w*|чергуван\w*|чергую\w*|одна\s+одну|одна\s+за\s+одною|низк\w*\s+фаз\w*|повторю\w*|одне ціле|всю сукупність|цілісн\w*|зміню\w*\s+одн\w*|по черзі|одна змінює іншу|сукупність фаз|круговер\w*')
    take('inside',r'всередині|усередині|у\s+межах\s+одн\w*\s+фаз\w*|протягом однієї фази')
    take('movement',r'рух\w*|хід|шлях\w*|перехід\w*|переміщ\w*|перейш\w*|переход\w*|пройш\w*|зруш\w*|увійш\w*|дійш\w*|з’єдн\w*|відріз\w*|переміст\w*|прямув\w*|прийш\w*|діста\w*|коливан\w*')
    take('build',BUILD)
    take('release',RELEASE)
    take('rise',UP)
    take('fall',DOWN)
    take('unknown_orientation',r'(?:без\s+(?:зазначення|уточнення)|не\s+(?:зазначено|вказано|уточнено|записано|названо)|невідом\w*).{0,45}(?:угору|вгору|вниз|напрям\w*|поряд\w*)|(?:бік|напрям\w*|порядок|фініш|орієнтаці\w*).{0,32}(?:не\s+\w+|невідом\w*|невизначен\w*)|(?:угору|вгору).{0,14}чи (?:униз|вниз)')
    if f.get('unknown_orientation'):
        for k in ['rise','fall']:f.pop(k,None)
    if f.get('absent') or f.get('unknown_actor'):f.pop('actor',None)
    # Adjacent words alone establish neither time order nor direction.
    if f.get('series') or f.get('wide') or f.get('narrow') or f.get('inside'):return f,found
    if len(marks)>=2:
        a,b=marks[0],marks[1]
        note('phase1',a);note('phase2',b)
        f['linked']=True
        if phase(a)==phase(b):f['same']=True
        elif not f.get('unknown_orientation') and (f.get('rise') or f.get('fall')):
            before=t[:a.start()].lower()
            mid=t[a.end():b.start()].lower()
            # Direction by syntax only. The first mentioned endpoint may be the destination.
            rev=bool(re.search(r'кінцев|кінц[еія]|фініш|завершил|завершив|закінчи\w*ся\s+(?:у|в|на)|\bдо\s+(?:фаз\w*\s+)?$',before) or
                     re.search(r'кінцев|фініш.+від|бере почат|почал\w*.{0,10}(?:у|з|в|від)\b|\bвід\s+(?:самої )?(?:фаз\w*\s+)?$',mid))
            forward=bool(re.search(r'\b(?:від|зі?|із|після|почат\w*|старт\w*|спершу|спочатку|вихідн\w*)\b',before) or
                     re.search(r'фініш|заверш|кінцев|\bдо\b|прийш\w*|приве\w*|перейш\w*|закінч\w*|змінил\w*|дійш\w*|перерос\w*|потім|далі|згодом|опинил\w*|увійш\w*',mid))
            if rev or forward:
                start,end=(b,a) if rev else (a,b)
                note('start',start);note('end',end)
                f.update(start=phase(start),end=phase(end))
    elif marks:
        m=marks[0]
        pre=t[:m.start()]
        if re.search(r'\bдо\s+(?:\w+\s+){0,2}$',pre,re.I):
            f['end']=phase(m);note('end',m)
        elif re.search(r'\b(?:від|після|зі?|із)\s+(?:\w+\s+){0,2}$',pre,re.I):
            f['start']=phase(m);note('start',m)
    elif find('between',r'між (?:двома )?(?:фазами|стадіями)'):f['linked']=True
    return f,found

def reason(f):
    motion=f.get('rise') or f.get('fall') or f.get('movement')
    if f.get('inside'):return 0,'Описано движение внутри одной фазы. Нет перехода ко второй.'
    if f.get('absent'):return 0,'Участие крупного игрока прямо исключено.'
    if f.get('unknown_actor'):return 0,'Неизвестно, крупный ли это участник.'
    if f.get('series'):
        if not f.get('actor'):return 0,'Для цепочки не установлен крупный участник.'
        if not (f.get('build') or f.get('release')):return 0,'Не установлено действие участника в цепочке фаз.'
        if not motion:return 0,'Не указано порождённое фазами движение.'
        return 6,'Фазы и движения рассматриваются вместе.'
    if f.get('wide'):return 0,'Явно задан широкий диапазон, в определении узкий.'
    if f.get('narrow'):
        if not f.get('actor'):return 0,'Не установлен крупный участник.'
        if f.get('build')==f.get('release'):return 0,'Не различены набор и распределение позиции.'
        if f.get('build'):
            if not f.get('resell'):return 0,'Не подтверждена цель перепродажи дороже.'
            if f.get('fall'):return 0,'Указанное снижение расходится с итогом набора из словаря.'
            return 4,'Заданы узкий диапазон, крупный участник, набор и цель продать дороже.'
        if f.get('resell') and not f.get('profit'):return 0,'Распределение позиции противоречит указанной цели будущей перепродажи дороже.'
        if not f.get('profit'):return 0,'Не указана цель получить прибыль от распределения.'
        if f.get('rise'):return 0,'Рост расходится с описанным итогом распределения.'
        return 5,'Заданы узкий диапазон, крупный участник, распределение и цель получить прибыль.'
    if f.get('same'):return 0,'Обе названные фазы одного вида. Нет подтверждения перехода между накоплением и распределением.'
    if f.get('end') and not f.get('start'):return 0,'Не установлена начальная фаза.'
    if f.get('start') and not f.get('end'):return 0,'Не установлена конечная фаза.'
    if not f.get('linked') or not motion:return 0,'Не удалось выделить движение и связь фаз.'
    if not f.get('rise') and not f.get('fall'):return 1,'Движение между фазами установлено, направление не подтверждено.'
    if f.get('rise') and f.get('fall'):return 0,'Названы оба направления без ясной последовательности.'
    if not f.get('start') or not f.get('end'):return 0,'Не распознан порядок фаз.'
    if f.get('rise') and (f['start'],f['end'])==('A','D'):return 2,'Из накопления вверх к распределению.'
    if f.get('fall') and (f['start'],f['end'])==('D','A'):return 3,'Из распределения вниз к накоплению.'
    return 0,'Указанный порядок фаз противоречит направлению.'
def predict(text):
    facts,evidence=extract(text)
    n,why=reason(facts)
    result=[n,why,evidence]
    if n:result.extend([BOOK[n]['contrast'],BOOK[n]['limit']])
    return result
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(predict(line.strip()),ensure_ascii=False))

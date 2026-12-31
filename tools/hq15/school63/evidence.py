"""Conservative extraction of short Ukrainian descriptions in a vocabulary exercise.
Each finding keeps its span. Failure to parse is different from explicit absence."""
import re,json,sys
from pathlib import Path
BOOK={row['n']:row for row in json.loads(Path(__file__).with_name('cards.json').read_bytes())}
BUILD=r'накопич\w*|набор\w*|набир\w*|набрав\w*|набрала|скуп\w*|купу\w*|нарощ\w*|збира\w*|акумул\w*|поповню\w*'
RELEASE=r'розподіл\w*|розда\w*|роздан\w*|відда\w*|розвантаж\w*|збува\w*|розпрода\w*|продає\w*|вивантаж\w*'
UP=r'вгору|угору|вверх|вирос\w*|росте|зрост\w*|зрос\w*|зріс|підйом\w*|підня\w*|здорож\w*|дорожча\w*|підвищ\w*|висхід\w*|підніма\w*|підрост\w*'
DOWN=r'вниз|униз|впав|упав|пада\w*|падін\w*|впал\w*|упал\w*|зниж\w*|зниз\w*|спад\w*|дешевша\w*|подешев\w*|спуск\w*|опуст\w*|опуска\w*|низхід\w*'
def extract(t):
    spans={}
    def pick(name,pattern):
        m=re.search(r'\b(?:'+pattern+r')\b',t,re.I)
        if m:spans[name]=[m.start(),m.end(),m.group()]
        return m is not None
    b=pick('build',BUILD)
    r=pick('release',RELEASE)
    up=pick('rise',UP)
    dn=pick('fall',DOWN)
    actor=pick('actor',r'(?:велик|крупн)\w*\s+(?:грав|учасни|оператор|капітал)\w*')
    narrow=pick('narrow',r'(?:вузьк|тісн|невелик)\w*\s+(?:цінов\w*\s+)?(?:діапазон|меж|коридор|сму|проміж|інтервал)\w*')
    wide=pick('wide',r'широк\w*|розлог\w*')
    sell=pick('resell',r'дорожч[еі]|дорожчою\s+ціною|вищ\w*\s+цін\w*|цін\w*\s+вищ\w*|більш\w*\s+цін\w*')
    gain=pick('profit',r'прибут\w*|зароб\w*|зиск\w*|вигод\w*')
    series=pick('series',r'ланцю\w*|послідовн\w*|чергуван\w*|чергую\w*|одна\s+одну|одна\s+за\s+одною|низк\w*\s+фаз\w*|повторю\w*|зміню\w*\s+одн\w*')
    inside=pick('inside',r'всередині|усередині|у\s+межах\s+одн\w*\s+фаз\w*|однієї\s+фаз\w*')
    absent=pick('absence',r'(?:велик|крупн)\w*\s+(?:грав|учасни)\w*.{0,16}(?:немає|не\s+було|відсутн\w*)|(?:немає|без|відсутній|не\s+було)\s+(?:велик|крупн)\w*\s+(?:грав|учасни)\w*')
    leg=pick('link',r'між|поміж|від\s+.+?\s+до|(?:із|з)\s+.+?\s+до|старт\w*.+?фініш\w*|поч\w*.+?(?:закінч|заверш|кінц|кінец)\w*|після\s+.+?\s+до|до\s+(?:фаз\w*|стаді\w*|етап\w*)|аж\s+до')
    phase=pick('phase',r'фаз\w*|етап\w*|стаді\w*')
    mot=pick('movement',r'рух\w*|хід|шлях\w*|перехід\w*|переміщ\w*|перейш\w*|переход\w*|пройш\w*|зруш\w*') or up or dn
    unspecified=pick('orientation_missing',r'(?:без\s+(?:зазначення|уточнення)|не\s+(?:зазначено|вказано|уточнено|записано|названо)|невідом\w*).{0,45}(?:угору|вгору|вниз|напрям\w*)|(?:бік|напрям\w*|фініш).{0,30}(?:не\s+\w+|невідом\w*)')
    reverse=pick('reverse_order',r'до\s+\w+.{1,35}від\s+\w+|фініш\w*.{1,45}старт\w*')
    if b and r and not unspecified:
        build_first=(spans['build'][0]<spans['release'][0])!=reverse
        for name,role in [('build','start' if build_first else 'end'),('release','end' if build_first else 'start')]:
            spans[role]=spans[name]
    return spans

def reply(t):
    e=extract(t)
    def no(msg):return [0,msg,e]
    def answer(n):
        row=BOOK[n]
        return [n,row['why'],e,row['contrast'],row['limit']]
    both={'build','release'}<=e.keys()
    up='rise' in e
    down='fall' in e
    if 'inside' in e and not both:return no('Внутри одной фазы. Нет перехода ко второй.')
    if 'absence' in e:return no('Прямо указано отсутствие крупного участника.')
    if 'series' in e:
        if 'actor' not in e:return no('Для цепочки не установлен крупный участник.')
        if not ('build' in e or 'release' in e):return no('Для цепочки не установлено действие участника и вызванное им движение.')
        if not (up or down or 'movement' in e):return no('Не установлено порождённое фазами движение.')
        return answer(6)
    if 'wide' in e:return no('Указан широкий диапазон, в определении требуется узкий.')
    if 'narrow' in e:
        if 'actor' not in e:return no('В узком диапазоне не установлен крупный участник.')
        if both:return no('Не выделено одно действие участника в диапазоне.')
        if 'build' in e:
            if 'resell' not in e:return no('Не подтверждена цель набора — последующая продажа дороже.')
            if down and not up:return no('Указано снижение после набора, что расходится с описанием в словаре.')
            return answer(4)
        if 'release' in e:
            if 'resell' in e and 'profit' not in e:return no('Распределение позиции и цель последующей перепродажи дороже относятся к разным определениям.')
            if 'profit' not in e:return no('Не указано получение прибыли как цель распределения.')
            if up and not down:return no('Указан рост после распределения, что расходится с описанием в словаре.')
            return answer(5)
        return no('Не указано действие участника в узком диапазоне.')
    if 'link' in e and ('phase' in e or both) and ('movement' in e or up or down):
        if 'orientation_missing' in e or not (up or down):return answer(1)
        if not both:
            if 'link' in e and e['link'][2].lower().startswith('до'):return no('Конечная фаза известна, нет подтверждённой начальной фазы.')
            return no('Недостаточно данных об обеих фазах и порядке перехода.')
        if up and down:return no('Указаны разные направления одного участка.')
        start=e['start']==e['build']
        if up and start:return answer(2)
        if down and not start:return answer(3)
        return no('Направление противоречит порядку фаз.')
    if both and (up or down):return no('Не распознано, от какой фазы к какой относится движение.')
    if 'build' in e or 'release' in e:return no('Не установлены обе границы движения или узкий диапазон для одной фазы.')
    return no('Недостаточно распознанных признаков фаз.')
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(reply(line.strip()),ensure_ascii=False))

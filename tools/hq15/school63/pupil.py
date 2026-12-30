"""Small, explainable Ukrainian vocabulary exercise. No forecasts or order interface."""
import json,re,sys
from pathlib import Path
CARDS=json.loads(Path(__file__).with_name('cards.json').read_bytes())
def parse(t):
    t=' '.join(re.findall("[а-яіїєґ0-9]+",t.lower()))
    def has(regex):return bool(re.search(regex,t))
    def pos(regex):
        m=re.search(regex,t)
        return m.start() if m else -1
    b=pos(r'накопич|набир|набрав|набра|набор|закуп|скуп|наповн|акумул|збира|купує|нарощ|збільш.{0,12}позиці')
    r=pos(r'розподіл|розда|відда|вивантаж|реаліз|розпрод|розвантаж|збува|продає|фіксує')
    actor=has(r'велик.{1,9}(грав|учасни|оператор|капітал)|крупн.{1,9}(грав|учасни|оператор)|гравець')
    up=has(r'вгору|угору|росте|вирос|зрост|зрос|підня|підвищ|підйом|висхід|підійм|дорожчає|підніма|рух.{0,8}вверх')
    dn=has(r'вниз|униз|пада|падін|впал|зниж|зниз|спад|низхід|дешевшає|опуска|опуст|впала')
    narrow=has(r'вузьк|тісн|малому діапаз|невеликому діапаз|у тісному|обмеженому коридор')
    series=has(r'ланцю|послідовн|чергуван|чергую|низка|змінюють одна|круговер|кругообіг|вся істор|повторю|ціл[ауий].{0,9}сукуп|одна за одною|одну за одною')
    phases=(b>=0 and r>=0) or (has(r'фаз|стаді|етап') and (b>=0 or r>=0))
    motion=up or dn or has(r'рух|відріз|переміщ|переход|перехід|шлях|переходить|пройшла|рушила')
    between=has(r'між|поміж|від .+ до |із .+ до |з .+ до |поч.{1,30}закінч|поч.{1,30}заверш|після .+ до ')
    ends=has(r'фаз|стаді|етап') or (b>=0 and r>=0)
    unknown=has(r'невідом.{0,12}(дії|що|фаз)|бракує даних про фаз|фази не|фаз не|невказан.{0,10}фаз|не (вказано|названо|відомо).{0,15}фаз')
    leg=bool(motion and between and ends and not unknown)
    f={'leg':leg,'actor':actor,'build':b>=0,'release':r>=0,
       'narrow':narrow,'gain':has(r'прибут|зароб|вигод|зиску|профіт'),
       'sell_higher':has(r'дорожч|вищ.{0,9}цін|ціною вище|більшою цін'),
       'rise':up,'fall':dn,'build_first':0<=b<r,'release_first':0<=r<b,
       'series':series,'phases':phases,'motion':motion}
    return {k for k,v in f.items() if v}
def reply(query):
    facts=parse(query)
    def wait(why):return [0,why,sorted(facts)]
    if 'series' in facts:
        choices=[6]
    elif 'leg' in facts:
        if {'rise','fall'}<=facts:return wait('Описано два направления. Неясно, какой участок оценивается.')
        ordered=bool(facts & {'build_first','release_first'})
        if ordered and facts & {'rise','fall'}:
            choices=[2,3]
        elif not facts & {'rise','fall'}:choices=[1]
        else:return wait('Не установлены обе фазы и их порядок.')
    elif 'narrow' in facts:
        if {'build','release'}<=facts:return wait('Нельзя выделить одно действие участника.')
        choices=[4,5]
    else:return wait('Не подтверждены движение между двумя фазами, действие в узкой зоне или цепочка фаз.')
    matched=[x for x in CARDS if x['n'] in choices and set(x['require'])<=facts]
    if len(matched)!=1:
        if 6 in choices:return wait('Для цепочки не указаны действия участника или вызванные ими движения.')
        if 4 in choices:return wait('Нужны действия крупного участника и их цель. Сам диапазон недостаточен.')
        return wait('Направление движения и указанный порядок фаз не согласованы.')
    row,=matched
    return [row['n'],row['why'],sorted(facts),row['contrast'],row['limit']]
if __name__=='__main__':
    for s in sys.stdin:print(json.dumps(reply(s),ensure_ascii=False))

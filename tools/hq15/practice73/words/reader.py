"""Ученик, чтение свободных фраз по 02.1. Ответ [термин, причина] и опорные слова. Настроен на открытых фразах 64А и 64Б.

Порядок: предмет фразы, затем статус утверждения (вопрос, отрицание, неизвестность), затем недостающее условие.
"""
import json, re, sys


def has(s, *ps):
    return any(re.search(p, s) for p in ps)


UP = r'вгору|угору|рост|росл|зрост|підн[іяи]|підйом|підійм|висхідн'
DOWN = r'вниз|униз|пада|падін|впал|спад|спуст|спуск|сповз|опуск|опуст|відкотил|знизил|знижу|н[иі][зс]хідн'
MOVE = UP + '|' + DOWN + r'|\bрух|пройш|шлях|перехід|переміст|діста|дійш|подола|вийшл|зрушил|зв.яз|сполуч|пов.язу'
A, D = r'накопиченн', r'розподіл'
ACT_A = r'набира|набрав|набор|набір|скуп|накопичує|накопичував|збира'
ACT_D = r'розподіляє|розподіляв|розподілив|розпрода|розда|розподілом|а її розподіл|розподіл\w* (?:ним |нею )?позиц|(?:і|та|й) розподіл\w* позиц'
BIG = r'велик\w* (?:грав|учас|інвес)|крупн\w* (?:грав|учас)'
CHAIN = r'ланцюг|послідовніст|усі (?:ринкові )?фази|всі (?:ринкові )?фази|одна одну|всіх фаз|фази разом'
ASK = r'\?|^чи |, чи (?:був|була|було|є|виклика|велик|продовж|це|тренд)|питання'
UNKNOWN = r'невідом|не відом|не встановл|не з.ясован|неясно|незрозуміло|можливо|підтвердження цьому немає|не сказано, чи'


def status(s):
    if has(s, ASK) and not has(s, r'невідом|не встановл|не з.ясован'):
        return 'питання'
    if has(s, UNKNOWN):
        return 'невідомо'
    return None


def phases(s):
    """Термин о фазах и цикле."""
    chain, st = has(s, CHAIN), status(s)
    if chain:
        if not has(s, BIG) or has(s, r'чи велик\w+'):
            return 0, 'невідомо' if st else 'бракує'
        if st:
            return 0, st
        if has(s, r'новин|не вплину|не виклика|жодного руху|не спричин|а не велик|незалежно', r'рухи? .{0,40}змушу'):
            return 0, 'ні'
        if has(s, ACT_A, ACT_D, A + r'|' + D) and has(s, UP) and has(s, DOWN) and has(s, r'через|спричин|виклика|запуск|ініцію|наслід|штовха|змушу|чере?з це|цим'):
            return 6, 'так'
        return 0, 'бракує'
    if has(s, r'вузьк|діапазон') and has(s, ACT_A, ACT_D, r'позиц|актив'):
        if st:
            return 0, st
        if has(s, r'\bне (?:набира|набрав|скуп|розпрод|розподіл|накопич)'):
            return 0, 'ні'
        if not has(s, BIG) or not has(s, r'вузьк'):
            return 0, 'бракує'
        if has(s, ACT_A) and has(s, r'дорожч|вищ\w* цін'):
            return 4, 'так'
        if has(s, ACT_D) and has(s, r'прибут'):
            return 5, 'так'
        return 0, 'бракує'
    pa, pd = re.search(A, s), re.search(D, s)
    if has(s, r'межах (?:тієї|однієї)|усередині|не вийшл'):
        return 0, 'ні'
    if pa or pd:
        if has(s, r'руху .{0,25}не було', r'не зрушил', r'без руху', r'жодного руху'):
            return 0, 'ні'
        if not (pa and pd):
            return 0, 'бракує'
        if st:
            free = has(s, r'чи (?:був|було|дійшл|пройшл|відбу)') or st == 'питання'
            if free:
                return 0, st
        if not has(s, MOVE):
            return 0, 'бракує'
        first = 'A' if pa.start() < pd.start() else 'D'
        ordered = has(s, r'\b(?:з|із|від) (?:фази )?(?:накопиченн|розподіл)') and has(s, r'\bдо (?:фази )?(?:накопиченн|розподіл)')
        if has(s, r'від (?:фази )?\w+ .{0,25}до|з фази \w+ до') and ordered:
            if first == 'A':
                return (2, 'так') if has(s, UP) else (0, 'ні') if has(s, DOWN) else (2, 'так')
            return (3, 'так') if has(s, DOWN) else (0, 'ні') if has(s, UP) else (3, 'так')
        return 1, 'так'
    return None


def structure(s):
    st = status(s)
    brk = has(s, r'злам|зламан|break of structure|\bбос\b|\bbos\b')
    fake = has(s, r'фейк|маніпул|фальшив|несправжн')
    held = has(s, r'не (?:підтверд|закріпил|відбу)|не став')
    if has(s, r'чоч|choch') and st:
        return 0, st
    if fake and held:
        return 15, 'так'
    if brk:
        if st:
            return 0, st
        return (0, 'ні') if held or has(s, r'зламу? (?:структури )?(?:немає|не було)') else (14, 'так')
    if has(s, r'винос|прокол|тінню') and held:
        return 0, 'ні'
    if has(s, r'конфірм|\bconf|продовжен|продовжил|продовжен\w* тренд|оновлен\w* структур|структур\w* підтвердж'):
        if st:
            return 0, st
        return (0, 'ні') if has(s, r'не (?:продовж|підтверд|оновл)') else (16, 'так')
    return None


def points(s):
    st = status(s)
    if has(s, r'структурн\w* (?:точк|рол)|свінг|swing'):
        if has(s, r'структурн\w* рол\w* не ма|не (?:є|структурн)'):
            return 0, 'ні'
        if has(s, r'верхня чи нижня|верхня або нижня|не сказано|невідомо, (?:верх|чи верх)'):
            return 17, 'так'
        if st:
            return 0, st
        return (18 if has(s, r'верхн') else 19 if has(s, r'нижн') else 17), 'так'
    return None


def extremes(s):
    names = (('hover high|хавер хай|higher high', 10), ('hover low|хавер лоу|higher low', 11), ('lower high|ловер хай', 12), ('lower low|ловер лоу', 13))
    for p, n in names:
        if has(s, p):
            return (0, status(s)) if status(s) else (n, 'так')
    words = re.findall(r'максимум|вершин|мінімум', s)
    if not words:
        return None
    if status(s):
        return 0, status(s)
    kinds = {'L' if w == 'мінімум' else 'H' for w in words}
    if len(kinds) > 1:
        return 0, 'різні ролі'
    if has(s, r'дорівню|однаков|рівн|не вищ|не нижч'):
        return 0, 'ні'
    high = kinds == {'H'}
    if has(s, r'вищ|вище'):
        return (10 if high else 11), 'так'
    if has(s, r'нижч|нижче'):
        return (12 if high else 13), 'так'
    return 0, 'бракує'


def leg(s):
    """Импульс или коррекция: направление тренда и движение цены - разные части фразы."""
    m = re.search(r'тренд\w*(?: зараз)? (висхідн|зростаюч|низхідн|спадн)|(висхідн|зростаюч|низхідн|спадн)\w* тренд', s)
    rest = re.sub(r'(?:висхідн|зростаюч|низхідн|спадн)\w*', ' ', s)
    up, down = has(rest, UP), has(rest, DOWN)
    if not (up or down) or not has(s, r'тренд'):
        return None
    if status(s) == 'питання':
        return 0, 'питання'
    if not m or has(s, r'тренд\w* (?:не визнач|невідом)'):
        return 0, 'бракує'
    trend = 1 if re.match(r'висх|зрост', m[1] or m[2]) else -1
    if up and down:
        return 0, 'бракує'
    return (7 if (1 if up else -1) == trend else 8), 'так'


NAMED = r'назива|називається|визначаємо|визначати це|позначаємо|позначається|значить|– це|це (?:буде|було|є)|у нас буде|відбу|зроби|робить|сформува|отримала'
TALK = (r'треба|потріб|повин|можемо|можна|може бути|для того|тільки (?:після|коли|тоді)|скоріш|вірогідн|будемо|будуть|буду |готові|виставля|накин|складно'
        r'|подобаєт|працювати|торгувати|поставити|покаж|говори|шука|вивча')


def spoken(s):
    """Живая речь: сначала узнаваемые утверждения, затем простое упоминание термина."""
    st = status(s)
    if has(s, r'чув |кажуть|хтось каже'):
        return 0, 'невідомо'
    if st or has(s, r'на якому .*(?:працює|ні)'):
        return 0, st or 'питання'
    if has(s, r'зміна тренду або|або конфірм'):
        return 0, 'бракує'
    if has(s, r'(?:був|робить|зробил\w*|це) .{0,25}фейков|фейков\w* (?:винос|пробій)'):
        return 15, 'так'
    if has(s, r'проти (?:вашого |нашого )?тренд') and has(s, r'свіч') or has(s, r'визнача\w+ (?:це )?як корекц'):
        return 8, 'так'
    if has(s, r'продовжен\w* .{0,30}оновлен|вихід вище конфірм|закріп\w* .{0,30}(?:конфірм|продовжен)'):
        return 16, 'так'
    if has(s, r'(?:вийде|виходить|закріп\w*) (?:вище|нижче) .*злам'):
        return 14, 'так'
    if has(s, TALK) and not has(s, NAMED):
        return 0, 'згадка'
    return None


def read(text):
    s = re.sub(r'\s+', ' ', text.lower().replace('’', "'").replace("'", '.')).strip()
    s = s.replace('нисхідн', 'низхідн')
    live = has(s, r'\bми\b|\bя\b|\bми\b|\bнам\b|\bнас\b|\bвам\b|\bви\b|\bвас\b|\bмені\b|\bтут\b|трейдер|тренду|трендов|конфірм|confirm|break of')
    if live and not has(s, A, D):
        r = spoken(s)
        if r:
            return list(r)
    for f in (phases, points, structure, extremes, leg):
        if f is points and has(s, r'злам|break of'):
            continue
        r = f(s)
        if r:
            return [r[0], r[1]]
    return [0, 'бракує']


if __name__ == '__main__':
    for line in sys.stdin:
        print(json.dumps(read(line.strip()), ensure_ascii=False), flush=True)

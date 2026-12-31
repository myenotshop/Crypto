"""Ученик, чтение речи 02.1, редакция 74. Бесплатно и локально: словарь pymorphy3 для украинского, без сети и моделей.

Ответ: термин, вид высказывания, причина, опорный фрагмент.
Порядок: предмет -> вид высказывания -> отрицание и его область -> решение. Термин ставится только при означенні, називанні или події.
"""
import json, re, sys
from functools import lru_cache
import pymorphy3

MORPH = pymorphy3.MorphAnalyzer(lang='uk')
NAMES = [(10, r'h[oi][vg]\w*[- ]?high|хавер[- ]?ха\w*|\bhh\b'), (11, r'h[oi][vg]\w*[- ]?low|хавер[- ]?ло\w*|\bhl\b'),
         (12, r'lo[vw]er[- ]?high|ловер[- ]?ха\w*|\blh\b'), (13, r'lo[vw]er[- ]?low|ловер[- ]?ло\w*|\bll\b'),
         (16, r'конфірм\w*|confirm\w*'), (14, r'\bбос+\w{0,3}\b|\bboss?\b|break of structure|злам\w* (?:структур|тренд)\w*|структур\w* зламан\w*|зламан\w* структур\w*'),
         (15, r'фейк\w* (?:винос|пробій|бос)\w*|fake'), (17, r'структурн\w* точк\w*|свінг\w*|swing')]
FUTURE = {'бути'}
MODAL = {'можна', 'треба', 'потрібно', 'повинен', 'могти', 'хотіти', 'мусити', 'варто', 'цікаво', 'складно', 'любити', 'подобатися', 'важко'}
CALL = {'називати', 'називатися', 'позначати', 'позначатися', 'визначати', 'визначатися', 'відмічати', 'підписувати', 'виступати', 'вважати'}
PUT = {'виставляти', 'виставити', 'ставити', 'поставити', 'накидати', 'накидувати', 'відмітити'}
DONE = {'закріпитися', 'сформуватися', 'відбутися', 'отримати', 'сформувати', 'продовжитися', 'змінитися', 'з\'явитися', 'оновити', 'вийти'}


@lru_cache(None)
def lemma(w):
    p = MORPH.parse(w)[0]
    return p.normal_form, str(p.tag)


def clean(text):
    s = re.sub(r'\s+', ' ', text.lower().replace('’', "'").replace('«', '').replace('»', '').replace('"', '')).strip()
    for a, b in (('нисхідн', 'низхідн'), ('низькідн', 'низхідн'), ('не східн', 'низхідн'), ('рук вгору', 'рух вгору'), ('рук вниз', 'рух вниз'), ('hover', 'hover')):
        s = s.replace(a, b)
    return s


def act(s, words, lem):
    """Вид высказывания и его признак."""
    if '?' in s or re.search(r'^(?:і |а |ну |але )?(?:чи|чому|куди|де|як|навіщо|на якому)\b', s) or re.search(r'\bчи (?:можуть|може|буде|є|був|була|ні)\b|, чому б |на якому .*ні\.?$', s):
        return 'питання', 'чи / ?'
    if re.search(r'\b(?:невідомо|не визначено|неясно|чув десь|десь чув)\b', s):
        return 'невідомо', 'невідомо'
    return None, None


def names(s):
    out = []
    for n, p in NAMES:
        out += [(m.start(), n, m.group()) for m in re.finditer(p, s)]
    return sorted(out)


def negated(s, at):
    """Отрицание относится к названию, если стоит в той же части фразы до него и не снято словом «тільки»."""
    part = re.split(r'[,;:–]| але | а ', s[:at])[-1]
    return bool(re.search(r'\b(?:не|ні|ніяк\w*|немає|без|жодн\w*)\b', part)) and 'тільки' not in part


def read(text):
    s = clean(text)
    words = re.findall(r"[\w']+", s)
    lem = [lemma(w)[0] for w in words]
    tags = [lemma(w)[1] for w in words]
    kind, sign = act(s, words, lem)
    reply = lambda n, k, why, frag: {'термін': n, 'вид': k, 'причина': why, 'фрагмент': frag}
    if kind:
        return reply(0, kind, kind, sign)
    if re.search(r'накопиченн|розподіл|ланцюг', s) or re.search(r'вузьк\w* діапазон', s):
        import reader                                    # фазы и цикл остаются на прежнем чтении
        n, why = reader.read(text)
        return reply(n, 'означення' if n else why, why, s[:60])
    found = names(s)
    L = set(lem)
    first_person = any('1per' in t for t in tags)
    plan = bool(L & MODAL) or any(a == 'бути' and '1per' in t and i + 1 < len(tags) and 'INFN' in ' '.join(tags[i + 1:i + 4]) for i, (a, t) in enumerate(zip(lem, tags)))
    condition = re.match(r'(?:а |і |тобто |ну )?(?:якщо|коли|щоб|тільки після|тільки коли)', s)
    calls = bool(L & CALL) and not re.search(r'\bпо\b .*(?:максимум|мінімум)', s) or re.search(r'\w+ (?:–|-) це |це (?:буде |є )?(?:так зван|наш|у нас)|, це (?:буде )?(?:боc|босс)', s)
    call_words = [w for w, l in zip(words, lem) if l in CALL]
    # движение против или по тренду
    trend = re.search(r'(висхідн|зростаюч|низхідн|спадн)\w* (?:тренд|рус|рух|структур)', s) or re.search(r'тренд\w* (висхідн|зростаюч|низхідн|спадн)', s)
    rest = re.sub(r'(?:висхідн|зростаюч|низхідн|спадн)\w*', ' ', s)
    up, down = bool(re.search(r'вгору|угору|росте|зроста|підніма', rest)), bool(re.search(r'вниз|униз|пада|впал|спуска|відкотил', rest))
    if re.search(r'корекці', s) and not re.search(r'зародж|виставля\w* в той', s) and re.search(r'проти(?:лежн)?|(?:буде|це) .{0,12}(?:рух|вгору|вниз)|свічок', s) and not re.search(r'клас|імпульс|\d', s) and not (found and re.search(r'виставля', s) and not re.search(r'визнача', s)):
        return reply(8, 'означення', 'так', 'корекці')
    if re.search(r'проти (?:вашого |нашого )?тренд', s) and re.search(r'свічк|свічок', s):
        return reply(8, 'означення', 'так', 'проти тренд')
    if not found and re.search(r'маніпул|фейк|фальшив', s):
        return reply(15, 'подія', 'так', 'фейк')
    if any(n == 15 for _, n, _ in found) and re.search(r'\b(?:був|була|робить|зробил\w*|це просто)\b', s):
        return reply(15, 'подія', 'так', 'фейк')
    # закрепление за точкой без слова BOS
    m = re.search(r"закріп\w*|вийде|виходить|вихід", s)
    if m and re.search(r'нижче .{0,25}(?:мінімум|хавер ?ло|hover low)', s) and re.search(r'закріп', s):
        return reply(0, 'подія', 'ні', m.group()) if negated(s, m.start()) or re.search(r'не закріп', s) else reply(14, 'подія', 'так', m.group())
    if re.search(r'не закріпил', s):
        return reply(15, 'подія', 'так', 'фейк') if re.search('фейк', s) else reply(0, 'подія', 'ні', 'не закріпил')
    if m and re.search(r'злам', s) and re.search(r'вище|нижче', s) and not re.search(r'може бути|тільки', s):
        return reply(14, 'умова', 'так', 'злам')
    if re.search(r'(?:закріп\w*|вихід\w*) .{0,45}(?:продовжен|вище конфірм)|структур\w* підтвердж|продовжен\w* (?:і|й|та)? ?оновлен|продовженням? .{0,40}оновлен', s):
        return reply(16, 'подія', 'так', 'закріп / продовжен')
    if found:
        at, n, frag = found[-1] if calls else found[0]
        if n == 17 and not re.search(r'(?:верхн|нижн)\w* структурн|^це|[–-] це|структурн\w* точк\w* (?:–|-|це)', s):
            return reply(0, 'згадка', 'згадка', frag)
        if re.search(r'маніпул|фейк|фальшив', s) and re.search(r'не (?:підтверд|закріп)', s):
            return reply(15, 'подія', 'так', 'маніпул / не підтверд')
        if re.search(r'зламан|зламало|відбувся', s) and not negated(s, at):
            return reply(n, 'подія', 'так', frag)
        if re.search(r'^(?:при|після|для|до|від) ', s):
            return reply(0, 'згадка', 'згадка', frag)
        kinds = {x[1] for x in found}
        if negated(s, at) and not re.search(r'не конфірм\w*, а', s):
            return reply(0, 'заперечення', 'ні', frag)
        turned = re.search(r'не конфірм\w*, а (бос)', s)
        if turned:
            return reply(14, 'називання', 'так', 'а бос')
        if re.search(r'або', s) and len(kinds) > 1 and not calls:
            return reply(0, 'згадка', 'бракує', frag)
        if condition and not calls:
            return reply(0, 'умова', 'згадка', frag)
        if re.search(r'тобто .{0,12}(?:confirm|конфірм)|як (?:точк\w* )?(?:h|l|х|л)', s) or calls and re.search(r'(?:назива\w*|познача\w*|визнача\w*|відміча\w*|виступа\w*|це|–)[^,]*' + re.escape(frag), s):
            return reply(n, 'означення', 'так', frag)
        if L & PUT and first_person and not plan and not re.search(r'може бути|на який', s):
            return reply(n, 'називання', 'так', frag)
        if re.search(r'(?:формуванн\w*|буде наш|сформува\w*|відбув\w*|був\b.{0,15}) ?' + re.escape(frag), s) or L & {'відбутися', 'перевернути'}:
            return reply(n, 'називання', 'так', frag)
        if n in (17,) and re.search(r'^(?:верхня|нижня|це)', s):
            return reply(18 if 'верхн' in s and 'нижн' not in s else 19 if 'нижн' in s and 'верхн' not in s else 17, 'називання', 'так', frag)
        if re.search(r'^\W*' + re.escape(frag) + r'\s*(?:–|-|це)', s):
            return reply(n, 'означення', 'так', frag)
        return reply(0, 'згадка', 'згадка', frag)
    # сравнение экстремумов словами
    ext = [w for w in lem if w in ('максимум', 'мінімум', 'вершина')]
    if ext:
        if re.search(r'дорівню|однаков|не вищ|не нижч', s):
            return reply(0, 'заперечення', 'ні', ext[0])
        hi, lo = bool({'максимум', 'вершина'} & set(ext)), 'мінімум' in ext
        comp = re.search(r'вищ\w*|нижч\w*', s)
        if comp and re.search(r'попередн', s):
            if hi and lo:
                return reply(0, 'згадка', 'різні ролі', comp.group())
            n = (10 if hi else 11) if comp.group().startswith('вищ') else (12 if hi else 13)
            return reply(n, 'означення', 'так', comp.group())
        if re.search(r'новий максимум', s) and up:
            return reply(10, 'подія', 'так', 'новий максимум')
        if hi and not lo and re.search(r'^(?:тобто |це )?максимум (?:висхідн)', s):
            return reply(10, 'означення', 'так', 'максимум висхідн')
        if re.search(r'структурн\w* рол\w* не|рол\w* не ма', s):
            return reply(0, 'заперечення', 'ні', 'не ма')
        if re.search(r'визнача|виходить', s) and len(words) < 12 and not (hi and lo):
            return reply(0, 'згадка', 'бракує', ext[0])
        return reply(0, 'згадка', 'згадка', ext[0])
    if trend and (up or down) and not (up and down):
        t = 1 if trend.group(1).startswith(('висх', 'зрост')) else -1
        if re.search(r'це (?:буде )?(?:висхідн|низхідн)', s):
            return reply(2 if t > 0 else 3, 'називання', 'так', trend.group())
        return reply(7 if (1 if up else -1) == t else 8, 'означення', 'так', trend.group())
    if re.search(r'це (?:буде )?(?:висхідн|низхідн)\w* тренд', s):
        return reply(2 if 'висхідн' in s else 3, 'називання', 'так', 'це … тренд')
    if (up or down) and 'тренд' in s:
        return reply(0, 'згадка', 'бракує', 'тренд')
    return reply(0, 'згадка', 'згадка', '')


if __name__ == '__main__':
    for line in sys.stdin:
        print(json.dumps(read(line.strip()), ensure_ascii=False), flush=True)

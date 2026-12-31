"""Условия серии Л1 и порог. Проект преподавателей: ученика не запускает, допуск не выдаёт.

python3 -B g70_gate.py                              самопроверка, STOP по незаполненным полям ожидаем
python3 -B g70_gate.py series.json result.json      result.json - вывод check.py из hq17 round63/criteria
"""
import copy, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = [str(n) for n in range(1, 13)]
MODE = 'по правилу трёх тел из лекции'
# слова, которые в вопросе ученику раскрыли бы счёт или ответ
HINT = re.compile(r'засчит|считан|трет[ьи]|трёх|три |втор|перерыв|вернул|возврат|поздн|\d|HH|HL|LH|LL|CONF|BOS', re.I)
COUNTS = ('correct', 'replacement', 'omission', 'extra', 'disputed', 'outside', 'unchecked')


def series_faults(s):
    bad = []
    if not any(MODE in x for x in s['общие_условия']):
        bad.append('режим трёх тел не назван в общих условиях')
    if sorted(s['вопросы'], key=int) != SKILLS:
        bad.append('нужны вопросы ровно по 12 навыкам')
    bad += [f'подсказка в вопросе {k}: {HINT.search(q)[0]}' for k, q in s['вопросы'].items() if HINT.search(q)]
    if type(s['минимум_на_навык']) is not int or s['минимум_на_навык'] < 100 or s['порог'] != [99, 100]:
        bad.append('объём или порог ослаблен')
    for k in ('ученик_sha', 'план_sha'):
        if not re.fullmatch(r'[0-9a-f]{64}', s[k] or ''):
            bad.append('не закреплено: ' + k)
    if sorted(s['подписи']) != ['Людочка', 'Светочка']:
        bad.append('нет двух подписей')
    return bad


def result_faults(s, r):
    bad = []
    if r.get('plan_sha256') != s['план_sha'] or not s['план_sha']:
        bad.append('результат от другого плана')
    if not r.get('source_checked'):
        bad.append('исходник не принят')
    if sorted(r['by_skill'], key=int) != SKILLS:
        return bad + ['нет результата по каждому навыку']
    a, b = s['порог']
    total = dict.fromkeys(COUNTS, 0)
    for k in SKILLS:
        c = r['by_skill'][k]
        for x in COUNTS:
            total[x] += c[x]
        n = c['correct'] + c['replacement'] + c['omission']
        if n < s['минимум_на_навык']:
            bad.append(f'навык {k}: однозначных {n}')
        if b * c['correct'] < a * (n + c['extra']):
            bad.append(f'навык {k}: ниже 99%')
        if c['unchecked']:
            bad.append(f'навык {k}: есть непроверенные')
    if any(total[x] != r['total'][x] for x in COUNTS):
        bad.append('общий итог не равен сумме навыков')
    den = total['correct'] + total['replacement'] + total['omission'] + total['extra']
    if not den or b * total['correct'] < a * den:
        bad.append('в целом ниже 99%')
    return bad


def sample(change=()):
    skills = {k: dict.fromkeys(COUNTS, 0) | {'correct': 100} for k in SKILLS}
    for k, field, v in change:
        skills[k][field] = v
    return {'plan_sha256': 'b' * 64, 'source_checked': True, 'by_skill': skills,
            'total': {x: sum(c[x] for c in skills.values()) for x in COUNTS}}


def selftest(s):
    full = copy.deepcopy(s) | {'ученик_sha': 'a' * 64, 'план_sha': 'b' * 64, 'подписи': ['Людочка', 'Светочка']}
    assert series_faults(full) == [], series_faults(full)
    assert result_faults(full, sample()) == []
    one = [('6', 'correct', 99), ('6', 'replacement', 1)]
    assert result_faults(full, sample(one)) == [], '99 из 100 проходит'
    assert result_faults(full, sample([('7', 'disputed', 30)])) == [], 'спорное не меняет знаменатель'
    refused = 0
    for change, why in (([('6', 'correct', 98), ('6', 'replacement', 2)], 'навык 6: ниже 99%'),   # в целом 1198/1200
                        (one + [('6', 'extra', 1)], 'навык 6: ниже 99%'),                         # 99/101
                        ([('6', 'correct', 98), ('6', 'omission', 1)], 'навык 6: ниже 99%'),       # 98/99
                        ([('9', 'correct', 99)], 'навык 9: однозначных 99'),
                        ([('9', 'correct', 80), ('9', 'disputed', 20)], 'навык 9: однозначных 80'),
                        ([('2', 'unchecked', 1)], 'навык 2: есть непроверенные')):
        assert why in result_faults(full, sample(change)), why
        refused += 1
    r = sample(); r['total']['correct'] -= 1
    assert 'общий итог не равен сумме навыков' in result_faults(full, r); refused += 1
    r = sample(); r['plan_sha256'] = 'c' * 64
    assert 'результат от другого плана' in result_faults(full, r); refused += 1
    r = sample(); del r['by_skill']['12']
    assert 'нет результата по каждому навыку' in result_faults(full, r); refused += 1
    for edit in (lambda x: x['общие_условия'].pop(1),
                 lambda x: x['вопросы'].update({'6': 'Два тела уже засчитаны. Есть ли подтверждение?'}),
                 lambda x: x['вопросы'].pop('9'),
                 lambda x: x.update({'минимум_на_навык': 50}),
                 lambda x: x.update({'порог': [985, 1000]}),
                 lambda x: x.update({'подписи': ['Светочка']})):
        x = copy.deepcopy(full); edit(x)
        assert series_faults(x), 'подмена условий не замечена'
        refused += 1
    return refused


if __name__ == '__main__':
    if len(sys.argv) == 3:
        s, r = (json.loads(Path(p).read_text(encoding='utf-8')) for p in sys.argv[1:])
        bad = series_faults(s) + result_faults(s, r)
        print('STOP' if bad else 'Арифметика и условия сошлись. Это не допуск, решение за преподавательницами.', *bad, sep='\n- ')
        sys.exit(2 if bad else 0)
    s = json.loads((HERE / 'series-g70.json').read_text(encoding='utf-8'))
    n = selftest(s)
    print(f'самопроверка OK, отклонено подмен {n}. Серия сейчас STOP:', *series_faults(s), sep='\n- ')

"""Условия серии Л1 и порог, редакция Г73. Проект преподавателей: ученика не запускает, допуск не выдаёт.

python3 -B g70_gate.py                                  самопроверка, STOP по незаполненным полям ожидаем
python3 -B g70_gate.py series.json plan.json log.json seals.json ПАПКА_criteria
Номера заданий вида 5.1-007. Готовая сводка не принимается: подсчёт заново строит paired71.assess из hq17
по байтам плана, журнала первых ответов и квитанций. Квитанции делает отдельный регистратор, не ученик.
"""
import copy, hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = [str(n) for n in range(1, 13)]
CODES = ['1', '2', '3', '4', '5.1', '5.2', '6', '7', '8', '9', '10', '11', '12']
MODE = 'по правилу трёх тел из лекции'
# слова, которые в вопросе ученику раскрыли бы счёт или ответ
HINT = re.compile(r'засчит|считан|трет[ьи]|трёх|\bтри\b|втор|перерыв|вернул|возврат|поздн|\d|HH|HL|LH|LL|CONF|BOS', re.I)
COUNTS = ('correct', 'replacement', 'omission', 'extra', 'disputed', 'outside', 'unchecked')


def series_faults(s):
    bad = []
    if not any(MODE in x for x in s['общие_условия']):
        bad.append('режим трёх тел не назван в общих условиях')
    if list(s['вопросы']) != CODES:
        bad.append('нужны вопросы ' + ', '.join(CODES))
    texts = list(s['вопросы'].items()) + [('11, вывод', x) for x in s['выводы_для_11']]
    texts += [('5, вид линии', x) for x in s['линии_для_5']] + list(s['формат_ответа'].items())
    bad += [f'подсказка в вопросе {k}: {HINT.search(q)[0]}' for k, q in texts if HINT.search(q)]
    if not s['линии_для_5'] or any('{линия}' not in s['вопросы'].get(k, '') for k in ('5.1', '5.2')):
        bad.append('в вопросе 5 не назван вид линии')
    if not s['выводы_для_11'] or '{вывод}' not in s['вопросы'].get('11', ''):
        bad.append('в вопросе 11 не назван вывод')
    if type(s['минимум_на_вопрос']) is not int or s['минимум_на_вопрос'] < 100 or s['порог'] != [99, 100]:
        bad.append('объём или порог ослаблен')
    for k in ('ученик_sha', 'план_sha', 'ответы_sha', 'квитанции_sha'):
        if not re.fullmatch(r'[0-9a-f]{64}', s[k] or ''):
            bad.append('не закреплено: ' + k)
    if sorted(s['подписи']) != ['Людочка', 'Светочка']:
        bad.append('нет двух подписей')
    return bad


def result_faults(s, plan_raw, r):
    if r.get('mode') != 'first69-audit-only' or r.get('adapter') != 'paired71':
        return ['результат не от подсчёта первых ответов с составными вопросами']
    if type(r['incomplete']) is not bool or any(type(v) is not int or v < 0 for c in
            [r['total'], *r['by_skill'].values()] for v in (c[x] for x in COUNTS)) or any(
            type(v) is not int or v < 0 for _, c in r['issues'] for v in c.values()):
        return ['сводка испорчена: нужны целые неотрицательные числа']
    bad = []
    if not s['план_sha'] or not hashlib.sha256(plan_raw).hexdigest() == r['plan'] == s['план_sha']:
        bad.append('результат от другого плана')
    if not s['ответы_sha'] or r['log'] != s['ответы_sha']:
        bad.append('журнал ответов не тот, что закреплён до ключа')
    if r['incomplete']:
        bad.append('исходник не принят или есть непроверенные')
    if sorted(r['by_skill'], key=int) != SKILLS:
        return bad + ['нет результата по каждому навыку']
    a, b = s['порог']
    part = {k: dict.fromkeys(COUNTS, 0) for k in CODES}
    issues = {i: c for i, c in r['issues']}
    seen = set()
    for c in json.loads(plan_raw)['cases']:
        code = c['id'].rsplit('-', 1)[0]
        if code not in part or int(code.split('.')[0]) != c['skill']:
            return bad + ['номер задания не соответствует вопросу: ' + c['id']]
        seen.add(c['id'])
        for k, v in issues.get(c['id'], {'correct': 1}).items():
            part[code][k] += v
    if set(issues) - seen:
        return bad + ['ошибка по чужому заданию']
    for code, c in part.items():
        n = c['correct'] + c['replacement'] + c['omission']
        if n < s['минимум_на_вопрос']:
            bad.append(f'вопрос {code}: однозначных {n}')
        if not n or b * c['correct'] < a * (n + c['extra']):
            bad.append(f'вопрос {code}: ниже 99%')
    for k in SKILLS:
        own = [c for code, c in part.items() if code.split('.')[0] == k]
        if any(sum(c[x] for c in own) != r['by_skill'][k][x] for x in COUNTS):
            bad.append(f'навык {k}: сумма вопросов не сходится')
    total = {x: sum(r['by_skill'][k][x] for k in SKILLS) for x in COUNTS}
    if any(total[x] != r['total'][x] for x in COUNTS):
        bad.append('общий итог не равен сумме навыков')
    if b * total['correct'] < a * sum(total[x] for x in COUNTS[:4]):
        bad.append('в целом ниже 99%')
    return bad


def line_faults(s, plan_raw):
    """Вид линии закреплён за каждым заданием 5.1 и 5.2, оба вида есть среди однозначных. Доли закрепляют обе стороны."""
    bad, table, clear, all_ids = [], s['виды_линий_по_заданиям'], {'5.1': set(), '5.2': set()}, set()
    for c in json.loads(plan_raw)['cases']:
        code = c['id'].rsplit('-', 1)[0]
        if code in clear:
            all_ids.add(c['id'])
            if all(r['state'] == 'clear' for r in c['reviews']):
                clear[code].add(table.get(c['id']))
    if set(table) != all_ids or not set(table.values()) <= set(s['линии_для_5']):
        bad.append('вид линии не закреплён за каждым заданием вопроса 5')
    bad += [f'вопрос {k}: нужны оба вида линии' for k, v in clear.items() if v != set(s['линии_для_5'])]
    return bad


def judge(s, plan_raw, log_raw, seals_raw, assess):
    """Единственный путь к решению: всё пересчитать из закреплённых байтов."""
    bad = series_faults(s) or line_faults(s, plan_raw)
    if bad:
        return bad
    try:
        r = assess(plan_raw, s['план_sha'], log_raw, s['ответы_sha'], seals_raw, s['квитанции_sha'])
    except (ValueError, KeyError, TypeError) as e:
        return [f'подсчёт остановлен: {e}']
    return result_faults(s, plan_raw, json.loads(json.dumps(r)))


def filled(s, plan='b' * 64, log='c' * 64, seals='d' * 64):
    return copy.deepcopy(s) | {'ученик_sha': 'a' * 64, 'план_sha': plan, 'ответы_sha': log, 'квитанции_sha': seals,
                               'подписи': ['Людочка', 'Светочка']}


def selftest(s):
    full = filled(s)
    assert series_faults(full) == [], series_faults(full)
    k = 0
    for edit in (lambda x: x['общие_условия'].pop(1),
                 lambda x: x['вопросы'].update({'6': 'Два тела уже засчитаны. Есть ли подтверждение?'}),
                 lambda x: x['вопросы'].pop('5.2'),
                 lambda x: x['выводы_для_11'].append('возврат цены'),
                 lambda x: x['вопросы'].update({'11': 'Достаточно ли данных?'}),
                 lambda x: x['вопросы'].update({'5.1': 'Какая линия сейчас рабочая?'}),
                 lambda x: x.update({'квитанции_sha': None}),
                 lambda x: x.update({'минимум_на_вопрос': 50}),
                 lambda x: x.update({'порог': [985, 1000]}),
                 lambda x: x.update({'ответы_sha': None}),
                 lambda x: x.update({'подписи': ['Светочка']})):
        x = copy.deepcopy(full)
        edit(x)
        assert series_faults(x), 'подмена условий не замечена'
        k += 1
    return k


if __name__ == '__main__':
    if len(sys.argv) == 6:
        sys.path.append(str(Path(sys.argv[5]).resolve()))
        from paired71 import assess
        s = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
        bad = judge(s, *(Path(p).read_bytes() for p in sys.argv[2:5]), assess)
        print('STOP' if bad else 'Арифметика и условия сошлись. Это не допуск, решение за преподавательницами.', *bad, sep='\n- ')
        sys.exit(2 if bad else 0)
    s = json.loads((HERE / 'series-g70.json').read_text(encoding='utf-8'))
    print(f'самопроверка OK, отклонено подмен {selftest(s)}. Серия сейчас STOP:', *series_faults(s), sep='\n- ')

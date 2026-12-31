"""Г72. Полный проход второго слушателя и общее решение по 13 вопросам. Только чтение.

python3 -B g72_check.py            проверить
python3 -B g72_check.py --write    пересобрать criteria-g72.md из criteria-g72.tsv
Охват считается по границам. Верность слов программа не решает: сверка по R1-R83 записана в full-g72.tsv.
"""
import hashlib, re, subprocess, sys
from collections import Counter
from pathlib import Path
import g71_check as g71
from listener_g70 import END, HERE, cues, journal, parse
import g70_gate as gate

COMMIT = 'c90a8babad0da69ada39b5a0070a77296738a073'
SUMS = {'complete.tsv': '1c8e6b76ae013fae13079381dabbf9e41e1936de0a89a43dfb13b6f4433166b8',
        'intervals.tsv': 'eb881634f8b4d2232c39f6d3ed877b370ce76fe4dec25023a30b7d4b8562e119'}
FLANKS = [(62510880, 62521120), (107437120, 107441280)]       # правые края S5 и S11, впервые услышаны в повторе
KINDS = ('орг', 'правило', 'цитата', 'тишина', 'без речи', 'уточнить')
Bad, need = g71.Bad, g71.need


def load(name):
    data = subprocess.run(['git', '-C', str(HERE), 'show', f'{COMMIT}:tools/bos17/accept69/{name}'],
                          check=True, capture_output=True).stdout
    need(hashlib.sha256(data).hexdigest() == SUMS[name], 'другая запись ' + name)
    return data.decode('utf-8')


def table(name):
    return [l.split('\t') for l in (HERE / name).read_text(encoding='utf-8').rstrip('\n').split('\n')[1:]]


def coverage(rows, spans, srt):
    named = {r[0]: (int(r[1]), int(r[2]), int(r[3])) for r in spans}
    need(len(named) == len(spans) == 173, 'имена окон')
    plain = Counter((a, b, p) for p, a, b, *_ in rows)
    need(plain == Counter(named.values()) + Counter((a, b, 1) for a, b in FLANKS), 'границы записи и таблицы')
    first = sorted((a, b) for p, a, b, *_ in rows if p == 1)
    at = 0
    for a, b in first:
        need(a <= at, f'разрыв с {at}')
        at = max(at, b)
    need(first[0][0] == 0 and at == END, 'края')
    lone = [x for x in first if x not in FLANKS]
    need(g71.union(first) - g71.union(lone) == 14400, 'длина двух краёв')
    # каждая реплика и каждый стык лежат в прослушанном, стык проверяется отсчётом с обеих сторон
    cut = 0
    for n, a, b, _ in srt:
        hit = sum(x < b and a < y for x, y in first)
        need(hit, f'реплика {n}')
        cut += not any(x <= a and b <= y for x, y in first)
    return named, cut


def ranges(text):
    for part in text.split(', '):
        a, _, b = part.partition('–')
        yield int(a), int(b or a)


def criteria(rows, srt, waits):
    need([r[0] for r in rows] == gate.CODES, 'нужны 13 вопросов по порядку')
    text = {n: t for n, _, _, t in srt}
    out = []
    for code, rule, wrong, free, page, quote, said, probe, left in rows:
        need(all((rule, wrong, free, said, left)), 'пустое поле ' + code)
        if page != '-':
            body = (HERE.parents[2] / f'учебная-база/уроки/{page}.md').read_text(encoding='utf-8')
            need(quote in re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', body)), 'письменная цитата ' + code)
        spans = list(ranges(said))
        need(all(1 <= a <= b <= 2324 for a, b in spans), 'номера ' + code)
        joined = ' '.join(text[n] for a, b in spans for n in range(a, b + 1))
        need(probe in joined, 'речь ' + code)
        got = [f'{a}–{b}' if a != b else str(a) for a, b in waits if any(a <= y and x <= b for x, y in spans)]
        srt_link = lambda a, b: f'[{a}–{b}](../../../курс-транскрипции/1.%20Лекція%20Структура%20ринку.srt#L{4 * a - 3}-L{4 * b - 1})'
        written = f'{page} «{quote}»' if page != '-' else 'прямой письменной формулировки нет'
        out.append(f'<a id="q{code.replace(".", "-")}"></a>\n\n## {code}. {gate_text(code)}\n\n'
                   f'**Решение.** {rule}\n\n**Ошибка.** {wrong}\n\n**Без балла.** {free}\n\n'
                   f'**Опора.** {written}. Речь: {", ".join(srt_link(a, b) for a, b in spans)}.\n\n'
                   f'**Показ, два просмотра.** {left}' + (f'\n\n**Дословно повторено слушателем.** №{", ".join(got)}.' if got else ''))
    head = ('# Г72 · Общее решение по 13 вопросам Л1\n\nСобрано из `criteria-g72.tsv` программой `g72_check.py`, руками не править.\n\n'
            '**Общая версия, подписана обеими для практики 31.12.2026, [решение](g73.md). Это не допуск к экзамену.** Режим «три тела по лекции» назван в условиях серии. Письменный урок — основа, речь уточняет. '
            'Засчитанные тела ученику не сообщаем.\n\n')
    return head + '\n\n'.join(out) + '\n'


def gate_text(code):
    import json
    q = json.loads((HERE / 'series-g70.json').read_text(encoding='utf-8'))['вопросы'][code]
    return q.replace('{линия}', 'продолжения или слома').replace('{вывод}', 'названный вывод')


def main():
    raw = load('complete.tsv')
    rows, srt = parse(raw), cues()
    spans = [l.split('\t') for l in load('intervals.tsv').rstrip('\n').split('\n')[1:]]
    need(rows[:74] == parse(g71.load('addressed.tsv')), 'первая часть изменена')
    named, cut = coverage(rows, spans, srt)
    text = {(a, b, p): t for p, a, b, t, s in rows}
    full = table('full-g72.tsv')
    need([r[0] for r in full] == [f'R{i}' for i in range(1, 84)], 'R1–R83')
    for r, ids, kind, note in full:
        a, b, p = named[r]
        got = [n for n, x, y, _ in srt if x < b and a < y]
        need(kind in KINDS and ids == (f'{got[0]}–{got[-1]}' if len(got) > 1 else str(got[0]) if got else '-'), 'адрес ' + r)
        for q in re.findall('«([^»]+)»', note) if kind == 'цитата' else ():
            need(q.lower() in text[a, b, p].lower(), f'цитаты нет {r}: {q}')
    for p, a, b, t, s in rows:
        need(not (1475 * 16000 <= a and b <= 16459 * 1600 and s != 'нет речи'), 'слова в тишине')
    need('близько +26с сигнал, з +27с повна тиша' in text[named['R17']] and 'від початку до +92 с' in text[named['R18']], 'тишина')
    need(all(any(a <= int(r[3]) * 16 and int(r[4]) * 16 <= b for a, b in [(0, END)]) for r in journal()), 'журнал вне дорожки')
    waits = sorted(set(g71.A + g71.B))
    page = criteria(table('criteria-g72.tsv'), srt, waits)
    out = HERE / 'criteria-g72.md'
    if '--write' in sys.argv:
        out.write_text(page, encoding='utf-8')
    need(out.read_text(encoding='utf-8') == page, 'устарел criteria-g72.md')
    k = 0
    for new, why in ((rows[:100] + rows[101:], 'границы записи и таблицы'),
                     ([(2, *r[1:]) if r[1:3] == FLANKS[0] else r for r in rows], 'границы записи и таблицы')):
        try:
            coverage(new, spans, srt)
        except Bad as e:
            need(str(e) == why, str(e))
            k += 1
    try:
        coverage([r for r in rows if r[1:3] not in FLANKS] + [(1, a, b, '', 'нет речи') for a, b in (FLANKS[1], FLANKS[1])], spans, srt)
    except Bad:
        k += 1
    need(k == 3, 'подмена не замечена')
    print(f'дорожка 0–{END} без разрывов, реплик на границах окон {cut}, R1–R83:', dict(Counter(r[2] for r in full)),
          f'| вопросов {len(gate.CODES)}, подмен отклонено {k}')


if __name__ == '__main__':
    try:
        main()
    except Bad as e:
        sys.exit('НЕ СОШЛОСЬ: ' + str(e))

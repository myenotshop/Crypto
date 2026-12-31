"""Рабочая расшифровка Л1 из неизменного SRT и журнала corrections.tsv. Без звука и сети.

python3 -B build.py          проверить сохранённые файлы и подмены
python3 -B build.py --write  пересобрать

Пометки в тексте: ‹слово› слышно отчётливо первой стороне, итог второго слуха в second-g71.tsv; ‹~слово› вероятно;
слово‹≈чтение› спорно, титр оставлен; слово‹*› чтения нет. Реплика ‹+ …› или ‹+~ …› вставка между титрами.
Знаки ? внутри текста принадлежат речи, а не редактору. Окно в журнале — где искать, а не границы слова.
"""
import hashlib, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRT = HERE.parents[2] / 'курс-транскрипции' / '1. Лекція Структура ринку.srt'
SHA = 'c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c'   # с завершающим LF, как в описи 00
SURE = {'отчётливо': '‹{}›', 'вероятно': '‹~{}›'}
SECOND = HERE / 'second-g71.tsv'      # итог сверки со вторым слушателем, цитаты проверяет g71_check.py
WINDOWS = HERE.parent / 'school103' / 'windows-103ya17.tsv'


class Bad(Exception):
    pass


def need(ok, text):
    if not ok:
        raise Bad(text)


def ms(s):
    h, m, r = s.split(':')
    a, b = r.split(',')
    return ((int(h) * 60 + int(m)) * 60 + int(a)) * 1000 + int(b)


def stamp(t):
    return f'{t // 3600000:02}:{t // 60000 % 60:02}:{t // 1000 % 60:02},{t % 1000:03}'


def build(raw, table):
    second = {q[0]: (q[1], q[2]) for q in (l.split('\t') for l in SECOND.read_text(encoding='utf-8').rstrip('\n').split('\n')[1:])}
    need(hashlib.sha256((raw.rstrip('\n') + '\n\n').encode()).hexdigest() == SHA or
         hashlib.sha256((raw.rstrip('\n') + '\n').encode()).hexdigest() == SHA or
         hashlib.sha256(raw.encode()).hexdigest() == SHA, 'исходный SRT другой')
    cues = []
    for i, b in enumerate(raw.strip().split('\n\n'), 1):
        n, t, text = b.split('\n')
        need(int(n) == i, 'нумерация')
        a, c = t.split(' --> ')
        cues.append((i, ms(a), ms(c), text))
    need(len(cues) == 2324, 'число реплик')
    fix, extra, ids = {}, {}, []
    for row in table.rstrip('\n').split('\n')[1:]:
        r = row.split('\t')
        need(len(r) == 15, 'столбцы ' + r[0])
        i, kind, n, a, c, old, new, sure = r[0], r[1], int(r[2]), int(r[3]), int(r[4]), r[5], r[6], r[7]
        ids.append(i)
        need(r[10] in ('Людочка', 'Слушатель') and sure in ('отчётливо', 'вероятно', 'спорно'), 'первая сторона ' + i)
        need(r[10] == 'Людочка' or (sure, r[11]) == ('спорно', 'нет'), 'одно чтение слушателя выдано за решение ' + i)
        need(second.get(i) == (r[2], r[11] if r[10] == 'Людочка' else 'только слушатель'), 'второй слух не сходится с журналом сверки ' + i)
        if kind == 'вставка':
            need((a, c) == (cues[n - 1][2], cues[n][1]), 'время вставки ' + i)
            need(c > a, 'вставка без промежутка ' + i)
            extra.setdefault(n, []).append((i, a, c, ('‹+ ' if sure == 'отчётливо' else '‹+~ ') + new + '›'))
            continue
        need((a, c) == cues[n - 1][1:3], 'время ' + i)
        need(cues[n - 1][3].count(old) == 1, 'в титре нет точного места ' + i)
        if kind == 'сверено':
            need(new == '—' and sure == 'отчётливо', 'сверенный титр ' + i)
            continue
        if kind == 'помета':
            out = old + '‹*›'
        elif new == '[удалить]':
            out = ''
        elif sure == 'спорно':
            out = f'{old}‹≈{new}›'
        else:
            out = SURE[sure].format(new)
        fix.setdefault(n, []).append((i, old, out))
    need(set(ids) == set(second), 'состав журнала сверки')
    need(ids == [f'R{k:03}' for k in range(1, len(ids) + 1)], 'номера журнала')
    need(not any(x in table for x in '‹›≈'), 'редакторский знак в журнале')
    srt, txt, link, no = [], [], ['рабочий_№\tисходный_№\tс_мс\tдо_мс\tжурнал'], 0
    back = []
    for n, a, c, text in cues:
        used = []
        work = text
        for i, old, out in fix.get(n, []):
            need(work.count(old) == 1, 'наложение правок ' + i)
            work = work.replace(old, out)
            used.append((i, old, out))
        undo = work
        for i, old, out in reversed(used):
            undo = old + undo if out == '' else undo.replace(out, old, 1)
        need(undo == text, f'не возвращается к титру {n}')
        back.append(undo)
        no += 1
        srt.append(f'{no}\n{stamp(a)} --> {stamp(c)}\n{work}')
        txt.append(f'[{stamp(a)[:8]} · №{n}] {work}')
        link.append(f'{no}\t{n}\t{a}\t{c}\t{",".join(u[0] for u in used) or "-"}')
        for i, x, y, t in extra.get(n, []):
            no += 1
            srt.append(f'{no}\n{stamp(x)} --> {stamp(y)}\n{t}')
            txt.append(f'[{stamp(x)[:8]} · после №{n}] {t}')
            link.append(f'{no}\tпосле {n}\t{x}\t{y}\t{i}')
    need(back == [q[3] for q in cues], 'обратная сборка')
    head = ('# Л1 · рабочая расшифровка. Второй слух: дорожка пройдена целиком заметками с цитатами, часть слов ждёт дословной сверки. Не выдавать ученику.\n'
            '# Пометки ‹…› объяснены в README.md, основания в corrections.tsv.\n')
    return {'L1-work.srt': '\n\n'.join(srt) + '\n', 'L1-work.txt': head + '\n'.join(txt) + '\n', 'map.tsv': '\n'.join(link) + '\n'}


def main():
    raw = SRT.read_text(encoding='utf-8')
    table = (HERE / 'corrections.tsv').read_text(encoding='utf-8')
    out = build(raw, table)
    for name, text in out.items():
        if '--write' in sys.argv:
            (HERE / name).write_text(text, encoding='utf-8')
        need((HERE / name).read_text(encoding='utf-8') == text, 'устарел ' + name)
    rejected = 0
    for a, b, why in (('\t1697\t5105280\t', '\t1697\t5105281\t', 'время'), ('\tпри висходному\t', '\tпри нисходному\t', 'в титре нет'),
                      ('\t1134\t3581760\t3582640\t', '\t1134\t3581760\t3582641\t', 'время вставки'),
                      ('R002\t', 'R003\t', 'второй слух'), ('\tЛюдочка\tиначе\t', '\tЛюдочка\tсовпало\t', 'второй слух'),
                      ('\tЛюдочка\tнет цитаты\t', '\tСлушатель\tнет цитаты\t', 'одно чтение'),
                      ('\tвін ні на\t', '\tвін ‹ні› на\t', 'редакторский знак')):
        need(a in table, 'нет места подмены ' + a)
        try:
            build(raw, table.replace(a, b, 1))
        except Bad as e:
            need(str(e).startswith(why), f'другая причина: {e}')
            rejected += 1
    try:
        build(raw.replace('тілом трохи свічок', 'тілом двох свічок'), table)
    except Bad:
        rejected += 1
    need(rejected == 8, 'пропущена подмена')
    # R001-R125 целиком входят в опись адресных отрезков, остальные закрыты полным проходом (g72_check.py)
    spans = [tuple(int(x) for x in l.split('\t')[1:3]) for l in WINDOWS.read_text(encoding='utf-8').rstrip('\n').split('\n')[1:]]
    for l in table.rstrip('\n').split('\n')[1:]:
        r = l.split('\t')
        need(int(r[0][1:]) > 125 or any(x <= int(r[3]) * 16 and int(r[4]) * 16 <= y for x, y in spans), 'нет в описи отрезков ' + r[0])
    rows = table.rstrip('\n').split('\n')[1:]
    print(f'реплик 2324, записей журнала {len(rows)}, строк рабочего SRT {out["map.tsv"].count(chr(10)) - 1}, '
          f'обратно к титрам сходится, подмен отклонено {rejected}')


try:
    main()
except Bad as e:
    sys.exit('НЕ СОШЛОСЬ: ' + str(e))

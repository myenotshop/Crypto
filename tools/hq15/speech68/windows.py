"""Окна для второго слуха и для вопросов первой стороне. Без ожидаемых слов.
python3 -B windows.py [--write]"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
rows = [l.split('\t') for l in (H / 'corrections.tsv').read_text(encoding='utf-8').rstrip('\n').split('\n')[1:]]
srt = (H.parents[2] / 'курс-транскрипции' / '1. Лекція Структура ринку.srt').read_text(encoding='utf-8').strip().split('\n\n')


def ms(s):
    h, m, r = s.split(':'); a, b = r.split(',')
    return ((int(h) * 60 + int(m)) * 60 + int(a)) * 1000 + int(b)


T = {i: tuple(map(ms, b.split('\n')[1].split(' --> '))) for i, b in enumerate(srt, 1)}
# А: от прочтения зависит смысл ответа. Целые вопросы и ответы, чтобы не терять начало.
A = [(702, 712), (1034, 1040), (1123, 1144), (1231, 1236), (1489, 1496), (1643, 1654), (1689, 1700), (1773, 1782),
     (1799, 1816), (1833, 1846), (2117, 2128), (2150, 2169), (2181, 2184)]
# В: слов в журналах первой стороны не нашлось, спросить её же
C = {int(r[2]) for r in rows if r[7] in ('кандидат по тексту', 'по образцу')}
B = {int(r[2]) for r in rows if r[9] == 'Людочка' and r[8] != 'нет' and not any(a <= int(r[2]) <= b for a, b in A)} | {917}


def merge(points, pad):
    out = []
    for a, b in sorted((max(0, T[max(1, n - pad)][0]), T[min(2324, n + pad)][1]) for n in points):
        if out and a <= out[-1][1]:
            out[-1][1] = max(b, out[-1][1])
        else:
            out.append([a, b])
    return out


f = lambda t: f'{t // 3600000:02}:{t // 60000 % 60:02}:{t % 60000 / 1000:06.3f}'
lines, total = ['набор\t№_набора\tначало\tконец\tс_мс\tдо_мс\tдлина_с'], {}
for name, w in (('А', [[T[a][0] - 500, T[b][1] + 500] for a, b in A]), ('Б', merge(B, 1)), ('В', merge(C, 1))):
    for i, (a, b) in enumerate(w, 1):
        lines.append(f'{name}\t{i}\t{f(a)}\t{f(b)}\t{a}\t{b}\t{(b - a) / 1000:.3f}')
    total[name] = (len(w), sum(b - a for a, b in w) / 1000)
text = '\n'.join(lines) + '\n'
if '--write' in sys.argv:
    (H / 'windows.tsv').write_text(text, encoding='utf-8')
assert (H / 'windows.tsv').read_text(encoding='utf-8') == text, 'устарел windows.tsv'
print(total)

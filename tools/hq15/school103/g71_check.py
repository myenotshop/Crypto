"""Г71. Адресная часть второго слушателя: охват, цитаты, список недостающих. Только чтение.

python3 -B g71_check.py          запись берётся из закреплённого коммита hq17 через git
python3 -B g71_check.py --quotes пересобрать quotes-g71.tsv (границы без слов, можно отдать слушателю)
Проверяет, что цитата есть в записи и относится к нужному времени. Верность слова решали люди и слушатели.
"""
import hashlib, re, subprocess, sys
from collections import Counter
from pathlib import Path
from listener_g70 import END, HERE, cues, journal, parse

COMMIT = 'b0b69b9254c1d041c3df9e07752dd74e5e2b71c8'
SUMS = {'addressed.tsv': '41629d5d7868596f962e348a9a9409fbdd6f0c9118b799a4dcfc1c127e22b859',
        'short.md': '2f99cdd99bdf9212b10977947021c7e203d4014d5788f562164ec81ec6e5bd9d',
        'verbatim.tsv': '5754cf1afa09d765d1706eb4efaa388360b232b84e774e294a2d266a44828571',
        'complete.tsv': '1c8e6b76ae013fae13079381dabbf9e41e1936de0a89a43dfb13b6f4433166b8'}
LATER = '6eaf8ad7ac08539abc18c76a06538fd03212421c'      # полный проход и дословные цитаты
# группа А: в адресной части нет дословной цитаты. Группа Б: остальная дорожка, где пересказа мало
A = [(708, 708), (844, 846), (850, 851), (1233, 1234), (1456, 1457), (1491, 1496), (1638, 1640), (1645, 1647), (1697, 1698),
     (1702, 1707), (1807, 1808), (1830, 1830), (1941, 1942), (1947, 1948), (2025, 2026), (2032, 2033), (2152, 2154),
     (2159, 2164), (2182, 2183)]
B = [(733, 736), (753, 755), (766, 771), (780, 785), (796, 822), (1099, 1100), (1384, 1386), (1576, 1589), (1590, 1597),
     (1661, 1667), (1746, 1753), (1805, 1824), (2056, 2068), (2084, 2091), (2133, 2140)]
PAD = 11200                                            # 0,7 с с каждой стороны


class Bad(Exception):
    pass


def need(ok, text):
    if not ok:
        raise Bad(text)


def load(name):
    data = subprocess.run(['git', '-C', str(HERE), 'show', f'{LATER if name in ("verbatim.tsv", "complete.tsv") else COMMIT}:tools/bos17/accept69/{name}'],
                          check=True, capture_output=True).stdout
    need(hashlib.sha256(data).hexdigest() == SUMS[name], 'другая запись ' + name)
    return data.decode('utf-8')


def union(spans):
    total = at = 0
    for a, b in sorted(spans):
        total += max(0, b - max(a, at))
        at = max(at, b)
    return total


def quotes():
    t = {n: (a, b) for n, a, b, _ in cues()}
    rows = [(g, max(0, t[x][0] - PAD), min(END, t[y][1] + PAD)) for g, part in (('А', A), ('Б', B)) for x, y in part]
    return 'номер\tгруппа\tот_отсчёта\tдо_искл\n' + ''.join(f'{i}\t{g}\t{a}\t{b}\n' for i, (g, a, b) in enumerate(rows, 1))


def check(rows, short, table, log, wins, words, full):
    need(all(any(a <= x and y <= b for _, a, b, *_ in rows) or union([(max(a, x), min(b, y)) for _, a, b, *_ in rows if a < y and x < b]) == y - x
             for x, y in wins), 'адресное окно не закрыто')
    spans = {m[1]: (int(m[2]), int(m[3]), m[4]) for m in re.finditer(r'^(S\d+) \[(\d+), ?(\d+)\) (.*)$', short, re.M)}
    need(len(spans) == 16, 'повторов не 16')
    by = {r[0]: r for r in log}
    need([q[0] for q in table] == [r[0] for r in log], 'состав сверки')
    for i, n, verdict, src, quote, note in table:
        r = by[i]
        need(n == r[2], 'номер ' + i)
        need((quote == '-') == (verdict == 'нет цитаты'), 'итог без основания ' + i)
        if quote == '-':
            continue
        x, y = int(r[3]) * 16, int(r[4]) * 16
        pool = ([spans[src.split()[1]]] if src.startswith('short.md ') else [words[src.split()[1]]] if src.startswith('verbatim.tsv ')
                else [q[1:4] for q in (full if src == 'complete.tsv' else rows)])
        need(any(quote in t and a < y and x < b for a, b, t in pool), 'цитаты нет в этом времени ' + i)
        need(verdict != 'по смыслу' or note.startswith(('вне кавычек', 'в его записи вне')), 'пересказ не отмечен ' + i)
    return Counter(q[2] for q in table)


def main():
    raw = load('addressed.tsv')
    words = [l.split('\t') for l in load('verbatim.tsv').rstrip('\n').split('\n')[1:]]
    need([(q[1], q[2]) for q in words] == [tuple(l.split('\t')[2:4]) for l in quotes().rstrip('\n').split('\n')[1:]], 'адреса цитат')
    data = dict(rows=parse(raw), words={q[0]: (int(q[1]), int(q[2]), q[3]) for q in words}, full=parse(load('complete.tsv')), short=load('short.md'), log=journal(),
                table=[l.split('\t') for l in (HERE.parent / 'speech68/second-g71.tsv').read_text(encoding='utf-8').rstrip('\n').split('\n')[1:]],
                wins=[tuple(map(int, l.split('\t')[1:3])) for l in (HERE / 'windows-103ya17.tsv').read_text(encoding='utf-8').rstrip('\n').split('\n')[1:]])
    got = check(**data)
    heard = union([r[1:3] for r in data['rows']])
    need((union(data['wins']), heard, END - heard) == (35489659, 35499280, 74263963), 'охват')
    path = HERE / 'quotes-g71.tsv'
    if '--quotes' in sys.argv:
        path.write_text(quotes(), encoding='utf-8')
    need(path.read_text(encoding='utf-8') == quotes(), 'устарел quotes-g71.tsv')
    k = 0
    edit = lambda i, col, v: [q[:col] + [v] + q[col + 1:] if q[0] == i else q for q in data['table']]
    for name, value, why in (('table', edit('R065', 2, 'совпало')[:-1], 'состав сверки'),
                             ('table', edit('R128', 2, 'совпало'), 'итог без основания R128'),
                             ('table', edit('R090', 4, 'територіальне'), 'цитаты нет в этом времени R090'),
                             ('table', edit('R023', 4, 'так само при низхідному русі'), 'цитаты нет в этом времени R023'),
                             ('table', edit('R004', 5, '-'), 'пересказ не отмечен R004'),
                             ('rows', data['rows'][:20] + data['rows'][21:], 'адресное окно не закрыто')):
        try:
            check(**{**data, name: value})
        except Bad as e:
            need(str(e) == why, f'другая причина: {e}')
            k += 1
    need(k == 6, 'подмена не замечена')
    print('окон 70 из 70, прослушано', heard, 'отсчётов, осталось', END - heard, '|', dict(got),
          f'| дословных цитат получено {len(words)} из {len(A) + len(B)}, подмен отклонено {k}')


if __name__ == '__main__':
    try:
        main()
    except Bad as e:
        sys.exit('НЕ СОШЛОСЬ: ' + str(e))

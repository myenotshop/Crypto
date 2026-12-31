"""Чтение глазами до ключа: 6 графиков целиком и 4 пары М15 и Н1.
python3 -B eye79.py draw ПАПКА_ЦЕН ИМЯ_СЕРИИ ПАПКА_КАРТИНОК   рисует без ответов
python3 -B eye79.py check ПАПКА_ЦЕН ИМЯ_СЕРИИ                 сверяет eye-first.tsv с эталоном
"""
import json, random, sys
from pathlib import Path
from series79 import HERE, prompt, read, rows_of

how, folder, home = sys.argv[1], Path(sys.argv[2]), HERE / sys.argv[3]
rnd, all_ = random.Random(7906), read(home / 'tasks.jsonl')
charts = rnd.sample([t for t in all_ if t['вопрос'] == 'график'], 6)
pairs = rnd.sample([t for t in all_ if t['вопрос'] == '12'], 4)


def draw(ax, rows, a, b, title):
    for i in range(a, b):
        _, o, h, l, c = rows[i]
        color = 'seagreen' if c > o else 'crimson' if c < o else 'black'
        ax.plot([i, i], [l, h], color=color, lw=1)
        ax.plot([i, i], [o, c], color=color, lw=6, solid_capstyle='butt')
    ax.set_title(title)
    ax.set_xticks(range(a - a % 5, b + 1, 5))
    ax.margins(x=0.01)
    ax.grid(alpha=0.3)


if how == 'draw':
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out = Path(sys.argv[4])
    for n, t in enumerate(charts):
        rows = prompt(folder, t)['свечи']
        start = next(i for i, r in enumerate(rows) if r[0] == t['начало'])
        fig, axes = plt.subplots(2, 1, figsize=(24, 19))
        for ax, (a, b) in zip(axes, ((0, 110), (90, 200))):
            draw(ax, rows, a, b, f"{t['id']}, проверка со свечи {start}")
            if a <= start < b:
                ax.axvline(start - 0.5, color='blue', ls=':')
        fig.tight_layout()
        fig.savefig(out / f'c{n}.png', dpi=65)
    for n, t in enumerate(pairs):
        rows = prompt(folder, t)['свечи']
        big = [r for r in rows_of(folder / t['файл'].replace('-15m-', '-1h-')) if rows[0][0] <= r[0] and r[0] + 3600 <= rows[-1][0] + 900]
        fig, axes = plt.subplots(2, 1, figsize=(24, 19))
        draw(axes[0], rows, 570, 720, t['id'] + ', М15, последние 150')
        draw(axes[1], big, max(0, len(big) - 150), len(big), t['id'] + ', Н1')
        fig.tight_layout()
        fig.savefig(out / f'p{n}.png', dpi=65)
else:
    want = {r['id']: r for r in read(home / 'expected.jsonl')}
    said = {r[0]: r[1:] for r in (l.split('\t') for l in (home / 'eye-first.tsv').read_text(encoding='utf-8').splitlines()[1:])}
    word = lambda x: {1: 'рост', -1: 'снижение'}.get(x.get('направление'), 'ждать')
    same = total = extra = 0
    for t in charts + pairs:
        rows, a = prompt(folder, t)['свечи'], want[t['id']]['ответ']
        at = {r[0]: i for i, r in enumerate(rows)}
        if t['вопрос'] == '12':
            key = {'М15 ' + word(a['периоды']['15m']), 'Н1 ' + word(a['периоды']['1h'])}
        else:
            key = {word(a['направление'])} | {f'{r} {at[s]}' for r, _, s, _ in a['точки']} | {f'{k} {at[s]}' for k, _, s in a['события']}
            key |= {f"линия слома {at[a['линия слома']['от']]}"} if 'от' in a['линия слома'] else set()
            key |= {a['движение']['тип']} if a['движение'] and 'тип' in a['движение'] else set()
        mine = {x.strip() for x in said[t['id']][0].split(';')}
        same, total, extra = same + len(key & mine), total + len(key), extra + len(mine - key)
        print(t['id'], len(key & mine), 'из', len(key), '| пропущено', sorted(key - mine), '| лишнее', sorted(mine - key))
    print('всего', same, 'из', total, 'лишних', extra)

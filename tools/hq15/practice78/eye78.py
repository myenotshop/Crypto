"""Шесть графиков серии для чтения глазами до ключа.
python3 -B eye78.py draw ПАПКА_ЦЕН ИМЯ_СЕРИИ ПАПКА_КАРТИНОК   рисует без ответов
python3 -B eye78.py check ПАПКА_ЦЕН ИМЯ_СЕРИИ                 сверяет eye-first.tsv с эталоном
"""
import random, sys
from pathlib import Path
import key78
from series78 import HERE, SIZE, read, rows_of

how, folder, home = sys.argv[1], Path(sys.argv[2]), HERE / sys.argv[3]
tasks = random.Random(7806).sample([t for t in read(home / 'tasks.jsonl') if t['срез'] >= 120 and t['вопрос'] in ('1', '2', '5.1', '8', '9')], 6)


def window(t):
    rows = rows_of(folder / t['файл'])
    a = next(i for i, r in enumerate(rows) if r[0] == t['с'])
    return rows[a:a + SIZE][:t['срез'] + 1]


if how == 'draw':
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for n, t in enumerate(tasks):
        fig, ax = plt.subplots(figsize=(24, 11))
        for i, (_, o, h, l, c) in enumerate(window(t)):
            color = 'seagreen' if c > o else 'crimson' if c < o else 'black'
            ax.plot([i, i], [l, h], color=color, lw=1)
            ax.plot([i, i], [o, c], color=color, lw=7, solid_capstyle='butt')
        ax.set_title(t['id'])
        ax.set_xticks(range(0, t['срез'] + 2, 5))
        ax.margins(x=0.01)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(Path(sys.argv[4]) / f'g{n}.png', dpi=70)
else:
    same = total = 0
    for row, t in zip((l.split('\t') for l in (home / 'eye-first.tsv').read_text(encoding='utf-8').splitlines()[1:]), tasks):
        assert row[0] == t['id']
        r = key78.key.solve(window(t), counter='нить', count='тело')
        last = lambda *kinds: next((e for e in reversed(r['log']) if e['kind'] in kinds), None)
        tip, back, event = last('точка хода'), last('продолжение'), last('продолжение', 'слом')
        spot = lambda e: str(e and e['point'])
        got = [{1: 'рост', -1: 'снижение', 0: '-'}[r['direction']], spot(tip), spot(back), str(r['guard'] and r['guard']['origin']), f"{event['kind']} {event['at']}"]
        hit = [a == b for a, b in zip(row[1:6], got)]
        same, total = same + sum(hit), total + 5
        print(t['id'], 'глаз', row[1:6], 'ключ', got, sum(hit), 'из 5')
    print('всего', same, 'из', total)

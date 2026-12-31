"""Чтение 12 графиков глазами до ключа.
python3 -B eye81.py draw ПАПКА_ЦЕН e ПАПКА_КАРТИНОК   рисует без ответов
python3 -B eye81.py check ПАПКА_ЦЕН e                 сверяет e/79/eye-first.tsv с ключом
"""
import random, sys
from pathlib import Path
from exam81 import HERE, read, series79

how, folder, home = sys.argv[1], Path(sys.argv[2]), HERE / sys.argv[3]
charts = random.Random(8112).sample([t for t in read(home / '79/tasks.jsonl') if t['вопрос'] == 'график'], 12)
at_ = lambda rows, t: next(i for i, r in enumerate(rows) if r[0] == t['начало'])

if how == 'draw':
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for n, t in enumerate(charts):
        rows = series79.prompt(folder, t)['свечи']
        for m, (a, b) in enumerate(((0, 70), (65, 135), (130, 200))):
            fig, ax = plt.subplots(figsize=(24, 13))
            for i in range(a, b):
                _, o, h, l, c = rows[i]
                color = 'seagreen' if c > o else 'crimson' if c < o else 'black'
                ax.plot([i, i], [l, h], color=color, lw=1.2)
                ax.plot([i, i], [o, c], color=color, lw=11, solid_capstyle='butt')
            s = at_(rows, t)
            if a <= s < b:
                ax.axvline(s - 0.5, color='blue', ls=':')
            ax.set_title(f"{t['id']}, проверка со свечи {s}")
            ax.set_xticks(range(a, b))
            ax.tick_params(axis='x', labelsize=11, rotation=90)
            ax.margins(x=0.005)
            ax.grid(alpha=0.35)
            fig.tight_layout()
            fig.savefig(Path(sys.argv[4]) / f'c{n:02}-{m}.png', dpi=65)
            plt.close(fig)
else:
    want = {r['id']: r['ответ'] for r in read(home / '79/expected.jsonl')}
    said = dict(l.split('\t')[:2] for l in (home / '79/eye-first.tsv').read_text(encoding='utf-8').splitlines()[1:])
    word = lambda x: {1: 'рост', -1: 'снижение'}.get(x.get('направление'), 'ждать')
    same = total = extra = 0
    for t in charts:
        rows, a = series79.prompt(folder, t)['свечи'], want[t['id']]
        at = {r[0]: i for i, r in enumerate(rows)}
        key = {word(a['направление'])} | {f'{r} {at[s]}' for r, _, s, _ in a['точки']} | {f'{k} {at[s]}' for k, _, s in a['события']}
        key |= {f"линия слома {at[a['линия слома']['от']]}"} if 'от' in a['линия слома'] else set()
        key |= {a['движение']['тип']} if a['движение'] and 'тип' in a['движение'] else set()
        mine = {x.strip() for x in said[t['id']].split(';') if x.strip()}
        same, total, extra = same + len(key & mine), total + len(key), extra + len(mine - key)
        print(t['id'], len(key & mine), 'из', len(key), '| пропущено', sorted(key - mine), '| лишнее', sorted(mine - key))
    print('всего', same, 'из', total, 'лишних', extra)

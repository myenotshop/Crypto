"""Двенадцать графиков серии без ответов для чтения глазами.  python3 -B eye75.py ПАПКА_ЦЕН ИМЯ_СЕРИИ ПАПКА_КАРТИНОК"""
import random, sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from series75 import HERE, read, window

folder, home, out = Path(sys.argv[1]), HERE / sys.argv[2], Path(sys.argv[3])
kinds = {k['id'] for k in read(home / 'expected.jsonl') if 'тип' in k['ответ']}
tasks = random.Random(7512).sample([t for t in read(home / 'tasks.jsonl') if t['id'] in kinds], 12)
for part in range(3):
    fig, axes = plt.subplots(4, 1, figsize=(15, 20))
    for ax, t in zip(axes, tasks[part * 4:part * 4 + 4]):
        for i, (_, o, h, l, c) in enumerate(window(folder, t)):
            color = 'seagreen' if c > o else 'crimson'
            ax.plot([i, i], [l, h], color=color, lw=0.8)
            ax.plot([i, i], [o, c], color=color, lw=4, solid_capstyle='butt')
        ax.set_title(t['id'])
        ax.set_xlim(-1, 160)
        ax.set_xticks(range(0, 161, 10))
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / f'eye{part}.png', dpi=70)

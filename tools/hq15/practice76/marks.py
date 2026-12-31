"""Какие откаты отмечает лектор в Л1 и какое прочтение встречных свечей их находит.

python3 -B marks.py ПАПКА_ЦЕН [КАРТИНКА.png]
Цены: https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-ГГГГ-ММ.zip, 2020-12 … 2021-05. В репозиторий не кладутся.
Показ лектора: BTCUSDT.P, дневной график. Точки сверены с кадром 01-22-51, моменты с репликами и прежними замерами (README).
"""
import sys, zipfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'practice73'))
import key

READINGS = ('подряд', 'дальше', 'любые', 'три с вершины', 'нить')
# точка, вершина (+1) или дно (-1), день, на котором лектор признал коррекцию
ACCEPTED = [('01-08', 1, '01-11'), ('02-21', 1, '02-25'), ('03-13', 1, '03-18'), ('04-14', 1, '04-17'), ('04-25', -1, '04-30'), ('05-19', -1, '05-26')]
# точка, сколько встречных лектор насчитал и сказал «недостаточно»
REFUSED = [('01-03', 1, 1), ('02-09', 1, 1), ('02-12', 1, 2), ('02-14', 1, 1)]
# вся разметка лектора по порядку
CHART = ['01-08', '01-22', '02-21', '02-28', '03-13', '03-25', '04-14', '04-25', '05-10']


def load(folder):
    rows = []
    for m in ('2020-12', '2021-01', '2021-02', '2021-03', '2021-04', '2021-05'):
        with zipfile.ZipFile(Path(folder) / f'BTCUSDT-1d-{m}.zip') as z:
            for line in z.read(z.namelist()[0]).decode().splitlines():
                p = line.split(',')
                if p[0].isdigit():
                    rows.append([int(p[0]) // 1000] + [round(float(x) * 100) for x in p[1:5]])
    assert all(b[0] - a[0] == 86400 for a, b in zip(rows, rows[1:])) and len(rows) == 182
    return rows


def born(rows, top, s, how):
    """Второй счёт, без key.py: (номер свечи признания или None, сколько насчитано до новой вершины)."""
    got, last, most = 0, None, 0
    for k in range(top + (how not in ('нить', 'три с вершины')), len(rows)):
        _, o, h, l, c = rows[k]
        if k > top and (h > rows[top][2] if s > 0 else l < rows[top][3]):
            return None, most
        if (c - o) * s >= 0:
            if how == 'подряд':
                got, last = 0, None
            continue
        further = last is None or (c - rows[last][4]) * s < 0
        if further or how in ('любые', 'три с вершины'):
            got, last = got + 1, k
        elif how in ('нить', 'подряд'):
            got, last = 1, k
        most = max(most, got)
        if got == 3:
            return k, 3
    return None, most


def picture(rows, days, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 7.5))
    a, b = days.index('12-27'), days.index('05-26')
    for i in range(a, b + 1):
        o, h, l, c = (x / 100 for x in rows[i][1:])
        color = '#9aa0a6' if c >= o else '#4a4f55'
        ax.plot([i, i], [l, h], color=color, lw=0.9)
        ax.plot([i, i], [o, c], color=color, lw=4.2, solid_capstyle='butt')
    names = dict(zip(CHART, ('HH', 'HL', 'HH', 'HL', 'HH', 'HL', 'HH', 'LL', 'LH')))
    strict = {d for d, _ in walk(rows, days, 'подряд', 'тело')}
    xs = [days.index(d) for d in CHART]
    top = [names[d] in ('HH', 'LH') for d in CHART]
    ys = [rows[i][2 if t else 3] / 100 for i, t in zip(xs, top)]
    ax.plot(xs, ys, color='#2a78d6', lw=1.6, alpha=0.7)
    for d, x, y, t in zip(CHART, xs, ys, top):
        ok = d in strict
        ax.scatter([x], [y], s=110, zorder=3, color='#2a78d6' if ok else '#e34948', marker='o' if ok else 'D')
        ax.annotate(f'{names[d]}\n{d[3:]}.{d[:2]}', (x, y), xytext=(0, 14 if t else -14), textcoords='offset points', ha='center', va='bottom' if t else 'top', fontsize=12)
    ax.scatter([], [], s=110, color='#2a78d6', label='находят старое и новое правило')
    ax.scatter([], [], s=110, color='#e34948', marker='D', label='находит только новое правило')
    ax.legend(loc='upper left', fontsize=12, frameon=False)
    ax.set_title('Точки лектора, BTCUSDT.P, день. Слом 26.04 считаем по телу, как лектор в показе', fontsize=14, loc='left')
    ticks = [i for i in range(a, b + 1) if days[i].endswith('-01')]
    ax.set_xticks(ticks, [f'01.{days[i][:2]}' for i in ticks])
    ax.margins(y=0.12)
    ax.grid(alpha=0.2)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def walk(rows, days, how, count, start='12-27', end='05-26'):
    """Вся разметка программой эталона: [(день точки, день признания)]. Начало истории — после последнего декабрьского отката."""
    part, shift = rows[days.index(start):days.index(end) + 1], days.index(start)
    log = key.solve(part, 0, reasons=True, counter=how, count=count)['log']
    return [(days[e['point'] + shift] if e.get('point') is not None else 'слом', days[e['at'] + shift]) for e in log[1:]]


if __name__ == '__main__':
    rows = load(sys.argv[1])
    days = [datetime.fromtimestamp(r[0], timezone.utc).strftime('%m-%d') for r in rows]
    print('Коррекции, которые лектор признал: точка, его день, день по прочтению')
    for how in READINGS:
        out = [(d, his, born(rows, days.index(d), s, how)[0]) for d, s, his in ACCEPTED]
        print(f'  {how}: в тот же день {sum(k is not None and days[k] == his for _, his, k in out)} из {len(out)}, не найдено {sum(k is None for *_, k in out)};',
              ', '.join(f"{d} {his}→{days[k] if k is not None else 'нет'}" for d, his, k in out))
    print('Отказы лектора: точка, его счёт, счёт по прочтению')
    for how in READINGS:
        print(f'  {how}:', ', '.join(f'{d} {n}→{"признал" if (r := born(rows, days.index(d), s, how))[0] is not None else r[1]}' for d, s, n in REFUSED))
    print('Вся разметка с 27.12, программа эталона')
    for count in ('закрытие', 'тело'):
        for how in READINGS:
            got = walk(rows, days, how, count, end='05-18')
            points = [d for d, _ in got if d != 'слом']
            same = points == CHART
            print(f'  {how}, {count}: точек лектора {len(set(points) & set(CHART))} из {len(CHART)}{", совпало полностью" if same else ""};', ' '.join(f'{d}({a})' for d, a in got))
    full = dict(walk(rows, days, 'нить', 'тело'))
    for d, s, _ in ACCEPTED:                                   # два независимых счёта обязаны дать один день
        assert full[d] == days[born(rows, days.index(d), s, 'нить')[0]], d
    if len(sys.argv) > 2:
        picture(rows, days, sys.argv[2])

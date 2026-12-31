"""Широкая сверка 02.3 без отбора по восьми прочтениям: ученик против эталона в основном прочтении на всех срезах.

Не оценка и не зачёт: показывает, расходятся ли две программы в опорах и названии во всех зонах, включая спорные.
python3 -B wide23.py ПАПКА_ЦЕН [шаг среза]
"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import movekey, mover
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'practice73'))
from survey import load

STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 8


def one(path):
    rows, c, bad = load(path)[0], Counter(), []
    for end in range(159, len(rows), STEP):
        w = rows[end - 159:end + 1]
        try:
            st = movekey.state(w, movekey.READINGS[0], 0, True)
        except ValueError:
            c['эталон отказался: слом и край на одной свече'] += 1
            continue
        got = mover.solve(w)
        if st[0] == 'ждать':
            want, tag = {'ждать': st[1]}, 'ждать: ' + st[1]
        elif st[0] == 'боковик':
            want, tag = {'тип': 'боковик', 'межі': list(st[1])}, 'боковик'
        elif st[0] == 'без оценки' and st[1] != 'похоже на боковик':
            c[st[1]] += 1
            continue
        else:
            if st[0] == 'без оценки':                         # похоже на боковик: ученик отвечает по откату, сверяем с откатом эталона
                import key
                g = movekey.walk(key.solve(w, 0, reasons=True)['log'])[-1]
                if g['begin'] is None:
                    c['начало хода не установлено'] += 1
                    continue
                spots = [[None if g[k][0] is None else w[g[k][0]][0], g[k][1]] for k in ('begin', 'end', 'pull')]
                kind = movekey.name(abs(g['end'][1] - g['pull'][1]), abs(g['end'][1] - g['begin'][1]))[0]
            else:
                spots, kind = [list(x) for x in st[1]], st[2]
            want, tag = {'опори': dict(zip(('початок', 'кінець', 'відкат'), spots)), 'тип': kind}, kind + (' вниз' if spots[0][1] > spots[1][1] else ' вгору')
        c[tag, 'всего'] += 1
        c[tag, 'совпало'] += got == want
        if got != want and len(bad) < 3:
            bad.append((path.name, w[0][0], tag, want, got))
    return c, bad


if __name__ == '__main__':
    total, bad = Counter(), []
    with ProcessPoolExecutor() as pool:
        for c, b in pool.map(one, sorted(Path(sys.argv[1]).glob('*-15m-*.zip'))):
            total.update(c)
            bad += b
    for k in sorted({k[0] for k in total if isinstance(k, tuple)}):
        print(f"{k}: {total[k, 'совпало']} из {total[k, 'всего']}")
    for k, v in total.items():
        if not isinstance(k, tuple):
            print(k, v)
    print('срезов', sum(v for k, v in total.items() if isinstance(k, tuple) and k[1] == 'всего'), 'совпало', sum(v for k, v in total.items() if isinstance(k, tuple) and k[1] == 'совпало'))
    for b in bad[:6]:
        print('РАСХОЖДЕНИЕ', *b)

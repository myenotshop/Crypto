"""Правило BRAIN-06 в моих мирах. Синтетика.

  python3 -B attack.py ПАПКА      # tools/hyp01 из 0ddeac59 и рядом path6h.py, см. README.md

Правило написано заново массивами, сначала сверено с её кодом. Одна группа ситуаций, случай за случаем.
raw — обычная память, guard — вариант с проверкой прошлых ошибок. Ответы: 1 продолжится, 0 нет, -1 отказ.
"""
import sys
from random import Random

import numpy as np

RUNS = 4000


def raw(past):
    n, yes = past.shape[1], past.sum(1)
    if n < 4: return np.full(len(past), -1)
    return np.where(5 * np.maximum(yes, n - yes) < 4 * n, -1, (yes > n - yes).astype(int))


def play(y):
    """y: ряды × случаи, все исходы известны до следующего случая."""
    a = np.stack([raw(y[:, max(0, i - 6):i]) for i in range(y.shape[1])], 1)
    g = np.full_like(a, -1)
    for r in range(len(y)):
        said = []
        for i in range(y.shape[1]):
            if a[r, i] < 0: continue
            last = said[-8:]
            if len(last) == 8 and last[-1] and sum(last) >= 7: g[r, i] = a[r, i]
            said.append(int(a[r, i] == y[r, i]))
    return a, g


def cross():
    from brain06 import CONTINUE, PASS, STOP, vote
    from reliability06 import assess
    code, rng, n, spoke = {CONTINUE: 1, STOP: 0, PASS: -1}, np.random.default_rng(1), 0, 0
    y = (rng.random((400, 60)) < rng.uniform(0, 1, (400, 1))).astype(int)
    a, g = play(y)
    for r, row in enumerate(y):
        said = []
        for i, v in enumerate(row):
            shadow = vote([(t, int(row[t])) for t in range(max(0, i - 6), i)])[0]
            out = assess(shadow, said[-8:])[0]
            assert (code[shadow], code[out]) == (a[r, i], g[r, i])
            n += 1; spoke += code[out] >= 0
            if shadow != PASS: said.append((i, int(code[shadow] == v)))
    print(f'Моя запись против её кода: {n} решений, из них с ответом {spoke}, расхождений 0\n')


def line(name, y, truth=None):
    """truth: что на самом деле случилось, если показанное отличается."""
    truth = y if truth is None else truth
    out = []
    for z in play(y):
        said = z >= 0
        out.append(f'{said.mean():6.1%} {said.any(1).mean():6.0%} {(z == truth)[said].mean() if said.any() else float("nan"):6.1%}')
    print(f'{name:<46}' + ' | '.join(out))


def after(name, p, q, at=40, n=120):
    """Сменилось на случае at. Сколько случаев старый ответ ещё звучит и сколько ошибок до замолкания."""
    rng = np.random.default_rng(7)
    y = (rng.random((RUNS, n)) < np.r_[np.full(at, p), np.full(n - at, q)]).astype(int)
    out = []
    for z in play(y):
        old = z[:, at:] == 1
        last = np.where(old.any(1), old.shape[1] - np.argmax(old[:, ::-1], 1), 0) if q < .5 else None
        before = (z[:, at - 20:at] >= 0).mean()
        wrong = ((z >= 0) & (z != y))[:, at:at + 20].sum(1).mean()
        out.append(f'до смены отвечал {before:4.0%}, ошибок за 20 случаев после {wrong:4.1f}' + (f', последний старый ответ через {np.median(last):.0f}' if last is not None else ''))
    print(f'{name:<12} память: {out[0]}\n{"":<12} фильтр: {out[1]}')


def store(folder):
    """Её хранилище целиком: копия эпизода под другим именем, старый опыт, скрытые неудачи."""
    from brain06 import Brain
    from experiment06 import episode, settle
    from hyp01 import load_core
    k = load_core(folder + '/path6h.py')

    def ask(times, results):
        b = Brain(k, ':memory:')
        for i, (t, y) in enumerate(zip(times, results)):
            at, ev = episode(k, 0, False, 1, at=t * k.DAY)
            card = b.decide(f'имя-{i}', at, ev)
            if y is not None: settle(b, card, y)
        at, ev = episode(k, 0, False, 1, at=times[-1] * k.DAY + 2 * k.DAY)
        card = b.decide('вопрос', at, ev)
        b.close()
        return card['answer'], len(card['peers']), sorted(card)
    a, n, keys = ask([2, 4, 6, 8], [1] * 4)
    print(f'\nОдин эпизод, показанный 4 раза под разными именами: ответ {a}, голосов {n}')
    a, n, _ = ask([2, 4, 6, 1500], [1, 1, 1, 1])
    print(f'Три голоса из четырёх старше четырёх лет: ответ {a}, голосов {n}')
    a, n, _ = ask([2 * i + 2 for i in range(10)], [1, None, 1, None, 1, None, 1, None, 1, None])
    print(f'Половина исходов так и не пришла: ответ {a}, голосов {n}')
    print('В карточке есть:', ', '.join(keys))


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    cross()
    rng = np.random.default_rng(3)
    print(f'{"":<46}{"память: отвечает, хоть раз, верно":<22} | фильтр: то же')
    for n in (24, 80, 300):
        line(f'монетка, {n} случаев', (rng.random((RUNS if n < 300 else 1000, n)) < .5).astype(int))
    line('монетка, каждый исход записан дважды', np.repeat((rng.random((RUNS, 40)) < .5).astype(int), 2, 1))
    line('монетка, каждый исход записан 5 раз', np.repeat((rng.random((RUNS, 16)) < .5).astype(int), 5, 1))
    for p in (.6, .7, .8, .9):
        line(f'удача {p} всегда, 80 случаев', (rng.random((RUNS, 80)) < p).astype(int))
    y = (rng.random((RUNS, 400)) < .5).astype(int)
    keep = (y == 1) | (rng.random(y.shape) < .2)          # 80% неудач не записаны
    seen = np.stack([row[k][:80] for row, k in zip(y, keep)])
    a, g = play(seen)
    coin = (rng.random(seen.shape) < .5).astype(int)      # новый случай на деле — монетка
    for nm, z in (('память', a), ('фильтр', g)):
        s = z >= 0
        print(f'монетка, 80% неудач скрыто, {nm}: отвечает {s.mean():.0%}, верно на деле {(z == coin)[s].mean():.0%}')
    print()
    for p, q in ((1, 0), (.9, .1), (.9, .5), (.8, .5)):
        after(f'{p} → {q}', p, q)
    store(sys.argv[1])

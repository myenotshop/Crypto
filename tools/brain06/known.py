"""BRAIN-06 · ответы, известные заранее. Точный счёт, без случайных чисел. python3 -B known.py"""
from math import comb


def tail(n, k, p=.5):
    return sum(comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1))


def ever(p, looks, window=8, need=7):
    """Хоть раз за looks случаев в скользящем окне набралось need удач или need неудач."""
    live, hit = {(): 1.}, 0.
    for _ in range(looks):
        new = {}
        for past, w in live.items():
            for y, q in ((1, p), (0, 1 - p)):
                z = (past + (y,))[-window:]
                if len(z) == window and (sum(z) >= need or sum(z) <= window - need):
                    hit += w * q
                else:
                    new[z] = new.get(z, 0) + w * q
        live = new
    assert abs(hit + sum(live.values()) - 1) < 1e-9
    return hit


one, both = tail(8, 7), 2 * tail(8, 7)
assert abs(one - 9 / 256) < 1e-12 and abs(ever(.5, 8) - both) < 1e-12
print(f'7 из 8 при чистой монетке: в одну сторону {one:.1%}, в любую {both:.1%}')
for m in (5, 14, 50):
    print(f'  {m} видов ситуаций, по одному взгляду: ложная закономерность хоть где-то {1 - (1 - both)**m:.0%}')
for n in (8, 16, 40, 80):
    print(f'  один вид, смотрим после каждого случая, {n} случаев: {ever(.5, n):.0%}')
print(f'8 копий одного исхода: «8 из 8» в 100% случаев вместо {2 * .5**8:.1%}')
print(f'Настоящая удача 0,8: за 8 случаев замечена в {tail(8, 7, .8):.0%}, 0,9: в {tail(8, 7, .9):.0%}')
for old, new in ((.8, .2), (.9, .5), (.8, .5)):
    def first(size, base):                  # средняя оценка после смены, по прямой
        for k in range(1, 2000):
            n = min(size, base + k) if size else base + k
            fresh = min(k, n)
            if ((n - fresh) * old + fresh * new + 1) / (n + 2) <= .6: return k
    print(f'{old} → {new}: оценка опускается до 0,6 через {first(16, 100)} случаев при памяти на 16, через {first(0, 100)} при памяти на все прежние 100')

"""python3 known.py — точные ответы для правила EVAL03 в простом мире: сделки по одной, +2 R или −1 R, независимы.
Итог спорщика зависит только от числа выигрышей, поэтому вероятность считается по биному, без случайности и без кода Енота."""
from math import comb, exp, lgamma, log
SIZES = (.005, .01, .02, .05, .1, .2)

def wealth(n, k, m, side):
    """side −1: ставит на пользу выше m, худшее −3 R. side +1: ставит на пользу ниже m, худшее +3 R. n сделок, k по +2, остальные −1."""
    worst = m + 3 if side < 0 else 3 - m
    step = lambda s, r: 1 + min(s, 1 / worst) * side * (m - r)
    return sum(exp(min(700, k * log(step(s, 2)) + (n - k) * log(step(s, -1)))) for s in SIZES) / 6

def pmf(n, k, p): return exp(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(p) + (n - k) * log(1 - p))

def answers(n, edge, claim, need):
    p, yes, no = (1 + edge) / 3, 0, 0
    for k in range(n + 1):
        q = pmf(n, k, p)
        if wealth(n, k, 0, -1) >= need: yes += q
        if wealth(n, k, claim, 1) >= 20: no += q
    return yes, no

if __name__ == '__main__':
    for n in (500, 2000, 5000):
        for edge in (-.1, 0, .05, .1, .2):
            y, z = answers(n, edge, .1, 40)
            print(f'{n:5} сделок, польза {edge:+.2f}, заявлено +0.10: «есть» {y:7.2%}   «заявленной нет» {z:7.2%}')
    k = next(k for k in range(2001) if wealth(2000, k, 0, -1) >= 40)
    print(f'2000 сделок: «есть» начиная с {k} выигрышей, это {(3 * k - 2000) / 2000:+.3f} R на сделку; ниже нуля невозможно: {wealth(2000, 666, 0, -1):.3f}')
    best = [max(wealth(n, k, 0, -1) for k in range(n // 3 + 1)) for n in (10, 100, 1000)]
    print('наибольший итог при неположительной сумме:', *(f'{x:.4f}' for x in best))
    for i in (1, 2, 3, 10): print(f'экзамен {i}: порог {20 * i * (i + 1)}, все ошибки до него вместе {sum(1 / (20 * j * (j + 1)) for j in range(1, i + 1)):.4f}')

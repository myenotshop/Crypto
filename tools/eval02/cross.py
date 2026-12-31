"""python3 cross.py ПАПКА_eval02_ЛЮДОЧКИ — моё правило против её v71.decision на одних рядах, потом порчи моего правила."""
import inspect, sys
import numpy as np
import attack
sys.path.insert(0, sys.argv[1])
from v71 import decision          # noqa: E402
from v7 import Budget             # noqa: E402

def rows():
    r = np.random.default_rng(404)
    for b in (6, 12, 24, 60):
        for mixed in (False, True):
            for n in {240, 120 * b}:
                for effect in (0, 1, 2, 3, 4):
                    m = 60 if n > 2000 else 300
                    x, g = attack.world(r, m, n, b, mixed, effect=float(effect)); yield x, g, b, 18 if mixed else 2

def agree(f, data): return all((f(x, g, b, z) == w).all() for (x, g, b, z), w in data)

def main():
    data = [(d, decision(d[0], d[1], Budget(d[2], d[3], 'shared')) == 1) for d in rows()]
    n, wins = sum(len(w) for _, w in data), sum(int(w.sum()) for _, w in data)
    assert agree(attack.verdict, data); print(f'{n} решений, «есть» {wins}, расхождений 0')
    src = inspect.getsource(attack.score); missed = 0
    # Условие «без лучшего периода» не порчу: оно следует из capital > 40. По ln(1+x) ≤ x сумма не меньше
    # b·ln 40/ставка + 0,1·n, а лучший период не больше noise + 8 + возврат. Доказательство числами — в README.
    for a, b in ((" - charge * gone", ""), ("charge = 100 / b", "charge = 100."), ("< -4 * at", "< -3 * at"), ("* 20 > at", "* 20 >= at"), (".any(1)", "[:, -1]"), (".96 /", ".5 /"), ("- .1)", ")"),
                 ("growth[:, 0] -= stake * 5 / b", "pass"), ("capital > 40", "capital > 20"), ("~halted & ", ""), ("growth.sort(1)", "pass"), ("+ 5 / b)", ")")):
        assert a in src, a
        env = {'np': np}; exec(src.replace(a, b, 1), env)
        with np.errstate(all='ignore'): ok = agree((lambda *a: env["score"](*a)[0]), data)
        missed += ok; print('ПРОПУЩЕНА' if ok else 'поймана', '·', a, '→', b) if ok else None
    print(12 - missed, 'из 12 порч поймано')

if __name__ == '__main__': main()

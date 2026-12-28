"""Negative controls. Deliberately spoof the law only in the bypass experiment."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4


def simulate(rng, shape, length, p):
    # E[ordinary] = 0, no tail. All prior regimes also have zero effect.
    noise = 2*rng.binomial(8, .5, size=shape)-8
    z = rng.random(shape[:-1]+(shape[-1]//length,)) < p
    return noise + 20*(np.repeat(z, length, -1).astype(float)-p)


def run():
    v4.guards()
    for j, (length, p) in enumerate([(6, .3), (12, .5)]):
        bad = list(v4.LAW)
        bad[1], bad[3] = length, p
        train, test = [np.random.default_rng([719033, j, i]) for i in (0,1)]
        count = blocked = 0
        for _ in range(50):
            x = simulate(train, (100, 20, 60), length, p)
            g = np.zeros_like(x, bool)
            try:
                v4.select(x, g, tuple(bad))
            except ValueError as exc:
                assert 'unverified' in str(exc)
                blocked += len(x)
            else:
                raise AssertionError('unknown law passed')
            # Adversary falsely labels the scenario as the original simulator.
            pick, kind = v4.select(x, g, v4.LAW)
            y = simulate(test, (100, 240), length, p)
            result, _ = v4.decision(y, np.zeros_like(y, bool), kind, law=v4.LAW)
            count += int((result == 'win').sum())
        print(length, p, 'blocked', blocked, 'false wins if forged', count)
    print('unknown ordinary flow rejected by guards')


if __name__ == '__main__':
    run()

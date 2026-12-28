"""Second implementation for v4.json. Shares generator only."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from scipy.stats import binom

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
import eval02

record = json.loads((base/'v4.json').read_text())
assert __debug__ and record['seed'] == 719032 and record['total'] == 5000
assert len(record['rows']) == 60


def upper(n, a):
    idx = np.arange(n)
    lo, hi = np.zeros(n), np.ones(n)
    for _ in range(54):
        p = (lo+hi)/2
        more = binom.cdf(idx, n, p) > a
        lo[more] = p[more]
        hi[~more] = p[~more]
    return np.r_[hi, 1.]


def envelope(n, u, t, extra):
    # Twice as fine a mesh. Different binomial tail implementation.
    p = np.arange(1400)[:, None]/20000
    count = np.arange(n+1)
    weight = np.diff(binom.cdf(count, n, p), prepend=0, axis=1)
    delta = 100*(u-p-.00005)+extra-1.e-10
    if t == 0:
        prob = np.exp(-n*np.maximum(0, delta)**2/144)
    else:
        req = np.ceil(4*n+n*delta/(.5 if t == 1 else 2))
        prob = binom.cdf(8*n-req, 8*n, .5)
    return np.max(np.sum(prob*weight, 1))


def audit():
    borders = {}
    for n in (120, 180, 240, 360):
        u = upper(n, .024)
        v = upper(n, .01245)
        extra = np.array([a for a, b in record['calibration'][str(n)]])
        verify = [float(envelope(n, u, t, a)) for t, a in enumerate(extra)]
        assert max(verify) < .0249
        print(n, verify)
        borders[n] = u, v, extra
    checks = {}
    for world, w in enumerate(eval02.WORLDS):
        for alt in (0, 1):
            train, test = [np.random.default_rng([719032, world, alt, j])
                           for j in range(2)]
            for _ in range(50):
                dev, gap = eval02.generate(train, w, (100, 20, 60))
                dev[:,16:] += 4*alt
                z = dev+100*(dev < -50)
                b = z.reshape(100, 20, 10, 6).sum(-1)
                regime = (np.abs(b[:,:,::2]-b[:,:,1::2]) > 78).sum((1, 2)) >= 25
                quiet = (np.abs(np.diff(z, axis=2)[:,:,::2]) <= 4).all((1, 2))
                kind = np.select([regime, quiet], [2, 1], 0)
                bias = np.where(b > 15, 10, -10).mean(2)*regime[:,None]
                rank = z.mean(2)-bias-100*((dev < -50) | gap).mean(2)
                ix = rank.argmax(1)
                x, m = eval02.generate(test, w, (100, 360))
                x += 4*alt*(ix >= 16)[:,None]
                worst = x-100*m
                real = x < -50
                obs = x+100*real
                bad = (worst.cumsum(1)[:,59::60] < -240*np.arange(1,7))
                bad |= m.cumsum(1)[:,59::60] > 3*np.arange(1,7)
                for label, n in zip(('primary','short','middle','long','separate'),
                                    (240,120,180,360,240)):
                    u, v, extra = borders[n]
                    h = n//60
                    st = np.where(bad[:,:h].any(1), bad[:,:h].argmax(1)+1, 0)
                    reg = obs[:,:n].reshape(100, n//6, 6).sum(2)
                    center = reg.sum(1)/n-regime*np.where(reg > 15, 10, -10).mean(1)
                    half = np.sqrt(np.array([144, 1, 16])[kind]*np.log(2/.0249)/n)
                    count = real[:,:n].sum(1)
                    k = count+m[:,:n].sum(1)
                    cut = (100*v[k]+half if label=='separate' else 100*u[k]+extra[kind])
                    win = (center > cut+.1+5/n) & (
                        np.sort(worst[:,:n], axis=1)[:,:-1].mean(1) > .1)
                    reject = center+half+.1 < 100*(1-v[n-count])
                    code = np.select([st > 0, win, reject], [3, 1, 2], 0)
                    key = (w[0], alt, label)
                    checks.setdefault(key, []).append(np.c_[ix, kind, code, st].astype('u1'))
    for row in record['rows']:
        key = row['world'], row['alt'], row['case']
        a = np.vstack(checks.pop(key))
        assert hashlib.sha256(a.tobytes()).hexdigest() == row['digest'], key
        assert np.bincount(a[:,2], minlength=4).tolist() == row['counts']
        good = (a[:,0] >= 16) & bool(row['alt'])
        assert good.sum() == row['useful']
        event = int(((a[:,2] == 1) & (good if row['alt'] else True)).sum())
        assert event == row['event']
        p = row['bound']
        prob = binom.sf(event-1, 5000, p) if row['alt'] else binom.cdf(event, 5000, p)
        assert abs(prob-.05/60) < 1.e-11
        assert row['passed'] == (p >= .8 if row['alt'] else p <= .05)
    assert not checks
    print('60 rows, 300000 decisions OK')


if __name__ == '__main__':
    audit()

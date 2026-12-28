"""Deterministic limits. No market data, simulations or tuning."""
from math import ceil, exp, log, log1p
from collections import defaultdict
import numpy as np
from scipy.stats import binom


def contamination(b, loss=126, alpha=.05, n=240):
    # Independent mixtures, same development in both worlds.
    rate = -log1p(-4/(loss+4))
    return b*ceil(log(.8/alpha)/rate), min(1., alpha*exp((n//b)*rate))


def oracle(n):
    # Development is identical, even the selected version is always useful
    # under the alternative. Reveal every latent sign and every loss.
    assert n%6 == 0
    a, b = np.meshgrid(np.arange(n//6+1),np.arange(n+1))
    def ll(p, q):
        return (binom.logpmf(a,n//6,p)+binom.logpmf(b,n,q)).ravel()
    null = ll(.35,.02)
    useful = ll(.50,.01)
    order = np.argsort(null-useful)
    x = np.exp(null[order])
    y = np.exp(useful[order])
    assert abs(x.sum()-1) < 1.e-10 and abs(y.sum()-1) < 1.e-10
    k = np.searchsorted(x.cumsum(), .05)
    mix = (.05-x[:k].sum())/x[k]
    return y[:k].sum()+mix*y[k]


def survival(b, n):
    # review: regular <= 4 baseline + 4 useful + 2 noise, iid 4% per group.
    # Exact recursion using this best possible ordinary path. Each state
    # stores only the count of bad H through the last completed group.
    assert n%b == 0 and n%60 == 0
    states = {0:1.}
    for start in range(0,n,b):
        nxt = defaultdict(float)
        for past, mass in states.items():
            for hit, weight in ((0,.96),(1,.04)):
                end = (start//60+1)*60
                if end <= start+b and 100*(past+hit*(end-start)) > 14*end:
                    continue
                nxt[past+b*hit] += mass*weight
        states = nxt
    return sum(states.values())


if __name__ == '__main__':
    for b in (6,12,24,60):
        print('contamination', b, [contamination(b,alpha=a) for a in (.05,.025,.0125)])
        print('best survival at 360 H', b, survival(b,360))
    for loss in (126,60,26,20):
        print('cap',loss,contamination(6,loss))
    for n in (180,240,300,360):
        print('oracle', n, oracle(n))
    assert oracle(240) < .75
    assert survival(24,360) < .8
    assert survival(60,360) < .8

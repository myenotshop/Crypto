"""Omit one actual archived response from a complete batch. Historical checks only."""
import io, contextlib, runpy, collections
from pathlib import Path

if not __debug__:
    raise RuntimeError("assertions required")
with contextlib.redirect_stdout(io.StringIO()):
    x = runpy.run_path(str(Path(__file__).with_name("exceptions.py")))
from bundle import Incomplete

sealed, check = x['sealed'], x['check']
assert len(sealed) == 30
check(sealed, True)
counts = collections.Counter()
covered = set()
seen = set()

def drop(xs, i):
    return xs[:i] + xs[i+1:]

def replace(xs, i, item):
    return xs[:i] + (item,) + xs[i+1:]

for ix, (packet, claim) in enumerate(sealed):
    evidence = packet[-1]
    for j, view in enumerate(evidence[-1]):
        for k, (key, raw) in enumerate(view[-1]):
            assert key[0] == packet[1][0]
            assert raw == dict(x['archive'])[key]
            reduced = view[:-1] + (drop(view[-1], k),)
            changed = evidence[:-1] + (replace(evidence[-1], j, reduced),)
            altered = packet[:-1] + (changed,)
            batch = replace(sealed, ix, (altered, claim))
            assert len(batch) == 30
            try:
                check(batch)
            except Incomplete:
                counts[(key[0], key[1].split('-')[0])] += 1
                covered.add(ix)
                seen.add(key)
            else:
                raise AssertionError((ix + 1, j, k, key))
check(sealed, True)
assert covered == set(range(30))
assert set(counts) == {(s, t) for s in 'AB' for t in ('part','zoom')}
print('clean batch before and after: passed')
print('batch entries covered', len(covered), 'distinct archive records', len(seen))
for (side, level), n in sorted(counts.items()):
    print(side, level, n)
print('single missing nested records rejected as Incomplete', sum(counts.values()))

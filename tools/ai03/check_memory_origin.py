"""AI03 open diagnostic, 27 Dec. AI02 1.1, AI03 c684c6cb, PLAN.md.

Known outcomes. Not an independent test. Freeze original IDs, T, tolerance,
and six source families (all delivery modes and reflections together).
Primary check: per-episode decision changes with the source family excluded.
Same-episode recovery is a positive control, not transfer. No retrieval,
advisors or providers. 108 local decisions, <1 s per answer, no fitting.
"""
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def family(ep):
    mirror, shape, delivery = ep.split('-')
    assert mirror in ('0', '1') and delivery in ('drop', 'late', 'full')
    return shape


def main():
    rows = list(bench.cases())
    assert len({ep for ep, *_ in rows}) == len(rows) == 36
    families = Counter(family(ep) for ep, *_ in rows)
    assert len(families) == 6 and set(families.values()) == {6}
    # Only the already saved observations, never labels or reconstructed bars.
    past = {ep: m for ep, _, _, m, _ in rows if m is not None}
    assert len(past) == 24
    journal = {}
    for stage in ('off', 'other_families', 'own'):
        for ep, _, p, _, _ in rows:
            start = perf_counter()
            inp = p
            if stage != 'off':
                pool = past
                if stage == 'other_families':
                    pool = {k: v for k, v in past.items() if family(k) != family(ep)}
                    assert len(pool) == 20 and ep not in pool
                # Use the same exact-ID lookup as compare.run. No relabelling.
                inp = bench.restore(ep, p, pool.get(ep))
            out = bench.answer(inp)
            assert perf_counter() - start < 1 and out['version'] == '1.1'
            item = bench.encode(dict(packet=inp, answer=out))
            journal[stage, ep] = (item, out['action'])
            print(bench.encode(dict(stage=stage, ep=ep, packet=inp, answer=out)), flush=True)

    # Evaluate only after all first answers are recorded.
    by_input = defaultdict(list)
    changed = Counter()
    counts = Counter()
    swapped_lookup = Counter()
    for i, (ep, mode, p, _, truth) in enumerate(rows):
        by_input[bench.encode(p)].append((ep, mode, truth))
        baseline = journal['off', ep]
        assert journal['other_families', ep] == baseline
        if journal['own', ep] != baseline:
            changed[mode] += 1
        assert journal['own', ep][1] == truth
        assert baseline[1] == (truth if mode == 'full' else 'abstain')
        for stage in ('off', 'other_families', 'own'):
            counts[stage] += journal[stage, ep][1] != 'abstain'
        # Audit the original rotation without substituting it for exclusion.
        next_ep = rows[(i+1) % len(rows)][0]
        donor = past.get(next_ep)
        bucket = ('empty' if donor is None else
                  'related' if family(next_ep) == family(ep) else 'other')
        swapped_lookup[bucket] += 1
        assert bench.restore(ep, p, donor) == p

    collisions = [group for group in by_input.values() if len(group) > 1]
    assert len(by_input) == 24 and len(collisions) == 12
    for group in collisions:
        assert len(group) == 2 and {m for _, m, _ in group} == {'drop', 'late'}
        assert len({ep.rsplit('-', 1)[0] for ep, _, _ in group}) == 1
        assert len({truth for _, _, truth in group}) == 2
    assert changed == {'drop': 12}
    assert counts == {'off': 12, 'own': 24, 'other_families': 12}
    assert swapped_lookup == {'empty': 12, 'related': 12, 'other': 12}
    print(bench.encode(dict(distinct_inputs=len(by_input), collisions=len(collisions),
                            non_abstentions=counts, own_changed=changed,
                            original_swapped=swapped_lookup)))


if __name__ == '__main__':
    main()

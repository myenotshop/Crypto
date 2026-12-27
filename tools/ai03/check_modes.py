"""AI03 open regression. Run before and after as separate processes."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
from time import perf_counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as old
from check_anchors import c


def matrix():
    for side, distance, flat in product('hl', (0, 1), (False, True)):
        level = 561-distance
        values = [512,516,520,525,530,561,520,516,518,521,level,
                  level if flat else 518,514,511]
        rows = old.candles(values, side)
        yield c.packet(rows,14,14), side, distance, flat


def run(after):
    if after:
        import strict_advisors as api
    else:
        api = old
    stats = Counter()
    for p, side, distance, flat in matrix():
        started = perf_counter()
        out = c.answer(p)
        elapsed = perf_counter()-started
        frozen = c.encode(dict(packet=p, answer=out))
        print(frozen, flush=True)
        expected = 'candidate' if flat else 'mark'
        assert out['action'] == expected
        view = old.snapshot(p)
        obj, = old.keys(out['sides'], old.digest(view))
        assert obj[1:6] == (side,6,11,11+flat,12+flat)
        calls = Counter()
        assert api.consult(p,out,'off',calls) == (expected,[]) and not calls
        for mode in ('fixed/A','fixed/B','fixed/AB','bound/A','bound/B','bound/AB'):
            t = perf_counter()
            got = api.consult(p,out,mode,calls)
            assert elapsed + perf_counter()-t < 1
            assert got == old.consult(p,out,mode,Counter())
            if mode.startswith('bound/'):
                labels = mode.split('/')[1]
                veto = ('A' in labels and distance) or ('B' in labels and flat)
                assert got[0] == ('abstain' if veto else expected)
            stats['regular'] += 1
        action, votes = got
        before = calls.copy()
        assert len(before) == 8 and set(before.values()) == {1}
        missing = [[],votes[:1],votes[1:],votes[::-1],[votes[0],votes[0]],
                   votes+votes[:1],[[],votes[1]],[votes[0],[]]]
        if not after:
            for mode in ('bound/', 'fixed/'):
                value, empty = api.consult(p,out,mode,calls)
                assert value == expected and not empty
                stats[mode+'changed'] += value != action
            assert api.combine(view,out,[]) == expected
            stats['empty_preserved'] += 1
            stats['single_preserved'] += sum(api.combine(view,out,v) == expected
                                             for v in missing[1:3])
        else:
            gap = c.packet(p['rows'][:-1],14,14)
            for mode in ('bound/','fixed/','fixed','bound','other/AB','off/A',
                         'bound/BA','bound/AAB','bound/AA','bound/BB','fixed/C',
                         'bound/AB/','bound/a','bound/A ','OFF','',None,False,[]):
                for packet in (p,gap):
                    try:
                        api.consult(packet,out,mode,calls)
                    except api.ConfigError:
                        stats['bad_mode'] += 1
                    else:
                        raise AssertionError(mode)
            assert calls == before
            for mode in ('fixed/AB','bound/AB'):
                assert api.consult(gap,out,mode,calls) == ('abstain',None)
                stats['gap'] += 1
            assert calls == before
            if not distance and not flat:
                assert api.combine(view,out,votes) == 'mark'
                for bad in missing + [None,[None,None]]:
                    assert api.combine(view,out,bad) == 'abstain'
                    stats['bad_set'] += 1
                for field in range(7):
                    corrupt = deepcopy(votes)
                    key, passed = corrupt[1][0]
                    corrupt[1][0] = (key[:field]+('mismatch',)+key[field+1:],passed)
                    assert api.combine(view,out,corrupt) == 'abstain'
                    stats['bad_key'] += 1
                for bad_flag in (1,'yes',None):
                    corrupt = deepcopy(votes)
                    corrupt[1][0] = (corrupt[1][0][0], bad_flag)
                    assert api.combine(view,out,corrupt) == 'abstain'
                    stats['bad_flag'] += 1
        assert api.consult(p,out,'off',calls) == (expected,[]) and calls == before
        assert frozen == c.encode(dict(packet=p,answer=out))
        stats['off_again'] += 1
    assert stats['regular'] == 48 and stats['off_again'] == 8
    if after:
        assert stats['bad_mode'] == 304 and stats['bad_set'] == 20
    else:
        assert stats['bound/changed'] == stats['fixed/changed'] == 6
    print(c.encode(stats))


if __name__ == '__main__':
    sys.addaudithook(old.offline)
    assert sys.argv[1] in ('before','after')
    run(sys.argv[1] == 'after')

"""Open AI03 regression probe. Only the synthetic input generator is replaced."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import json
import sys
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def windows():
    for side in 'hl':
        for gap in range(1, 7):
            rows = bench.bars([518, 544, 513, 524, 544, 520], [478]*6, 602)
            rows[gap-1]['received'] = 7
            if side == 'l':
                for r in rows:
                    r.update(h=1000-r['l'], l=1000-r['h'], o=1000-r['o'], c=1000-r['c'])
            prefix = bench.packet(rows, 6, 6)
            changed = [dict(r) for r in rows]
            changed[gap-1][side] += 10 if side == 'h' else -10
            other = bench.packet(changed, 6, 6)
            assert prefix == other and len(prefix['rows']) == 5
            for label, p in [('early', prefix), ('altered', other),
                             ('arrived', bench.packet(rows, 7, 6))]:
                ep = f'{side}-{gap}-{label}'
                # Never reconstruct a fact that had not arrived at save time.
                m = None if gap == 3 else (ep, 3, bench.encode(rows[2]))
                yield ep, label, p, m, 'mark' if label == 'arrived' else 'abstain'


def reproduce(folder):
    original = bench.cases
    bench.cases = windows
    try:
        bench.run(folder)
    except KeyError as error:
        assert error.args == (1,)
        assert 'exact' in [frame.name for frame in traceback.extract_tb(error.__traceback__)]
    else:
        raise AssertionError('expected original aggregation failure')
    finally:
        bench.cases = original
    records = [json.loads(line) for line in (folder/'first.jsonl').read_text().splitlines()]
    assert len(records) == 144
    return records


def main():
    with TemporaryDirectory() as tmp:
        records = reproduce(Path(tmp))
    index = {(r['stage'], r['ep']): r for r in records}
    assert len(index) == 144
    failures, calls = [], 0
    for ep, label, p, _, truth in windows():
        row = index['on', ep]
        out = row['answer']
        assert row['input'] == p and out['action'] == truth
        for stage in ('off', 'swapped', 'off_again'):
            assert index[stage, ep] == dict(row, stage=stage)
        side, slot, _ = ep.split('-')
        if label == 'arrived':
            assert out['complete_at'] == out['sides'][side]['comparisons'][0]['known'] == 7
        else:
            assert out['issues'] == [['missing', [int(slot)]]]
            assert out == index['on', f'{side}-{slot}-early']['answer']
        print(bench.encode(row), flush=True)
        start = perf_counter()
        # Isolate each vote even if the standard aggregation stopped at the first one.
        try:
            a = bench.exact(p)
        except KeyError as error:
            assert error.args == (1,)
            failures.append(ep)
            a = 'KeyError(1)'
        b = bench.strict(p)
        # Control only: a veto cannot affect an abstention. Skip both calls.
        guarded = None
        if out['action'] in ('mark', 'candidate'):
            guarded = [bench.exact(p), bench.strict(p)]
            calls += 2
            assert guarded == [True, True] == [a, b]
        assert perf_counter() - start < 1
        print(bench.encode(dict(ep=ep, A=a, B=b, guarded=guarded)))
    assert failures == ['h-1-early', 'h-1-altered', 'l-1-early', 'l-1-altered']
    assert calls == 24
    print(bench.encode(dict(first=len(records), failures=failures, guarded_calls=calls)))


if __name__ == '__main__':
    main()

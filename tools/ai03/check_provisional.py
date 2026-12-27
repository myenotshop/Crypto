"""Open AI03 diagnostic. Draft vs final, one side, one pair. No providers."""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def closed(p):
    # Control only for these known-schema fixtures. Preserve all final conflicts.
    return dict(p, rows=[r for r in p['rows'] if r['final'] is not False])


def run():
    first = {}
    for side, flat in product('hl', (False, True)):
        high = [518, 547, 516, 525, 547] + ([547] if flat else []) + [515]
        n = len(high)
        rows = bench.bars(high, [471] * n, 421)
        for row in rows:
            row.update(o=500, c=500)
            if side == 'l':
                row.update(h=1000-row['l'], l=1000-row['h'])
        ep = side + ('-flat' if flat else '-peak')

        def record(name, packet):
            out = bench.answer(packet)
            first[ep, name] = (packet, out)
            print(bench.encode(dict(ep=ep, case=name, packet=packet, answer=out)), flush=True)
            return out

        def cut(data):
            return bench.packet(data, n, n)

        base = record('base', cut(rows))
        assert base['action'] == ('candidate' if flat else 'mark')
        # A provisional and final update can share a coarse arrival tick.
        # The draft has a narrower range. Its close is the only varied field.
        slot = 6 if flat else 5
        for price in (498, 502):
            draft = dict(rows[slot-1], final=False, c=price)
            draft[side] = 522 if side == 'h' else 478
            p = cut(rows + [draft])
            assert cut([draft] + rows) == p
            assert record(str(price), p) == base
            assert closed(p) == cut(rows)

        prior = (ep, 3, bench.encode(rows[2]))
        missing = rows[:2] + rows[3:]
        incomplete = cut(missing + [dict(rows[2], final=False)])
        assert record('off', incomplete)['action'] == 'abstain'
        blocked = bench.restore(ep, incomplete, prior)
        assert record('raw_restore', blocked)['action'] == 'abstain'
        fixed = bench.restore(ep, closed(incomplete), prior)
        assert fixed == cut(rows) and record('closed_restore', fixed) == base
        late = (ep, n+1, prior[2])
        assert record('late', bench.restore(ep, closed(incomplete), late))['action'] == 'abstain'
        assert record('other', bench.restore('other', closed(incomplete), prior))['action'] == 'abstain'
        conflict = closed(cut(rows + [dict(rows[2], c=501)]))
        assert record('conflict', bench.restore(ep, conflict, prior))['action'] == 'abstain'

    # No vote before logging every unassisted answer. Check only complete inputs.
    changes = []
    for ep, name in first:
        if name not in ('498', '502'):
            continue
        p, out = first[ep, name]
        control = closed(p)
        raw = (bench.exact(p), bench.strict(p))
        reference = (bench.exact(control), bench.strict(control))
        assert reference == (True, out['action'] == 'mark')
        if raw != reference:
            changes.append((ep, name, raw, reference))
        if name == '498':
            assert raw == reference
        else:
            assert raw == ((True, True) if ep.endswith('flat') else (False, False))
    assert len(changes) == 4 and len(first) == 36
    print(bench.encode(dict(changes=changes, decisions=len(first))))


if __name__ == '__main__':
    run()

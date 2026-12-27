"""Open AI03 x AI02 diagnostic: delayed recovery after a logged refusal."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as c
import replay as r


def rows(side):
    x = c.bars([519, 557, 515, 529, 555, 522, 517, 563], [471] * 8, 27129)
    if side == 'l':
        for q in x:
            q.update(h=1000-q['l'], l=1000-q['h'], o=1000-q['o'], c=1000-q['c'])
    return x


def trial(folder, side, saved, totals):
    ep = f'{side}-{saved}'
    db_path = folder / (ep + '.db')
    x = rows(side)
    raw = c.encode(x[2])
    memo = (ep, saved, raw)
    prefix = ''
    first = None
    for t in (6, 7, 8):
        db = r.open_db(db_path)
        try:
            assert r.export(db) == prefix
            gap = c.packet(x[:2] + x[3:], t, 8)
            assert c.restore(ep, gap, ('other', saved, raw)) == gap
            assert c.restore(ep, gap, None) == gap
            plain = c.restore(ep, gap, memo)
            assert plain == (gap if t < saved else c.packet(x, t, 8))
            if t == max(6, saved):
                start = perf_counter()
                single = c.answer(plain)
                assert perf_counter() - start < 1
                totals['standalone'] += 1
                assert single['sides'][side]['comparisons'][0]['known'] == 6
                assert single['action'] == ('mark' if t < 8 else 'no_match')
                # A correct historical price reappears after a recorded gap.
                # It must not silently change a delivered answer.
                if saved > 6:
                    try:
                        r.append(db, ep, plain)
                    except ValueError as exc:
                        assert str(exc) == 'changed prefix'
                    else:
                        raise AssertionError('unexpected rewrite')
                    assert r.export(db) == prefix
                    totals['rejected_retroactive'] += 1
                print(c.encode(dict(ep=ep, standalone=single, at=t,
                                    blocked=saved > 6)), flush=True)
            # Local control only. Retain source history; deliver a separate copy
            # at the first time this reader can actually access the observation.
            visible = [dict(q, received=max(q['received'], saved)) if q['end'] == 3
                       else q for q in plain['rows']]
            control = c.packet(visible, t, 8)
            start = perf_counter()
            item = r.append(db, ep, control)
            assert perf_counter() - start < 1
            totals['logged'] += 1
            assert c.encode(x[2]) == memo[2] == raw
            out = item['answer']
            if t < saved:
                assert out['action'] == 'abstain' and out['issues'] == [['missing', [3]]]
                totals['abstain'] += 1
            else:
                pair, = out['sides'][side]['comparisons']
                assert pair['known'] == max(6, saved)
                assert (pair['first'], pair['second']) == (2, 5)
                if t < 8:
                    assert pair['state'] == 'pair' and out['action'] == 'mark'
                    if first is None:
                        first = t
                else:
                    assert out['action'] == 'no_match' and pair['state'] == 'breached_later'
                    assert pair['breach']['known'] == 8
                    assert item['previous_pair_t'] == [[side, 2, 5, first]]
                    assert first == {3: 6, 7: 7, 8: None}[saved]
            prefix += c.encode(item) + '\n'
            assert r.export(db) == prefix
            print(c.encode(dict(ep=ep, source=x[2] if t >= saved else None,
                                saved=saved, record=item)), flush=True)
        finally:
            db.close()
    # Recompute every answer and actual previous decision using only the log.
    replica = r.open_db(':memory:')
    try:
        for line in prefix.splitlines():
            row = json.loads(line)
            assert c.encode(r.append(replica, ep, row['input'])) == line
            totals['replayed'] += 1
        assert r.export(replica) == prefix
    finally:
        replica.close()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    totals = Counter()
    with TemporaryDirectory() as folder:
        for side in 'hl':
            for saved in (3, 7, 8):
                trial(Path(folder), side, saved, totals)
    assert totals == dict(standalone=6, rejected_retroactive=4, logged=18,
                          abstain=6, replayed=18)
    print(c.encode(totals))

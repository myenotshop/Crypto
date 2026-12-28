"""Open SIM/M1 only. Simulate a missing third bar and intermittent delivery."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as a
import replay as journal

c = a.c


def sample(side, delta=0):
    return a.candles([521,575,519,513,521,538,575-delta,538,522,518,581], side)


def gap(rows, t):
    return c.packet(rows[:2]+rows[3:], t, len(rows))


def before():
    # Reproduce the saved-time control in check_restore_time.trial.
    # Supply the tuple only on a real delivery, never during an outage.
    with TemporaryDirectory() as folder:
        for side in 'hl':
            rows = sample(side)
            for saved in (5, 9):
                ep = side + str(saved)
                path = Path(folder)/(ep+'.db')
                prefix = ''
                for t in (8, 9, 10):
                    db = journal.open_db(path)
                    try:
                        assert journal.export(db) == prefix
                        memo = (ep,saved,c.encode(rows[2])) if t == 9 else None
                        restored = c.restore(ep, gap(rows,t), memo)
                        visible = [dict(q, received=max(saved, q['received']))
                                   if q['end'] == 3 else q for q in restored['rows']]
                        try:
                            item = journal.append(db, ep, c.packet(visible,t,len(rows)))
                        except ValueError as exc:
                            assert str(exc) == 'changed prefix'
                            assert t == (9 if saved == 5 else 10)
                            assert journal.export(db) == prefix
                            print(c.encode([ep, t, str(exc)]))
                            break
                        action = item['answer']['action']
                        assert action == ('abstain' if t == 8 else 'mark')
                        print(c.encode([ep, t, action]))
                        prefix += c.encode(item)+'\n'
                    finally:
                        db.close()
                else:
                    raise AssertionError('expected prefix conflict')


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    assert sys.argv[1:] == ['before']
    before()

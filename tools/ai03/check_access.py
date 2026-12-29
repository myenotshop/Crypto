"""Open SIM/M1 only. Simulate a missing third bar and intermittent delivery."""
from collections import Counter
from pathlib import Path
from time import perf_counter
import json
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


CASES = ('off','wrong','saved5','saved9','crossed','off_again','near')
ORDER = tuple(side+'-'+name for side in 'hl' for name in CASES)


def check_schema(db):
    """Only the open replay writer's own table is supported, without migrations."""
    from contextlib import closing
    # replay.append inserts positionally. Matching old rows by name is insufficient.
    query = ("SELECT type,name,sql FROM main.sqlite_master "
             "WHERE tbl_name='log' COLLATE NOCASE ORDER BY type,name")
    with closing(journal.open_db(':memory:')) as reference:
        if db.execute(query).fetchall() != reference.execute(query).fetchall():
            raise ValueError('incompatible journal schema')


def checked_export(db, through, partial=None):
    """Check the SQLite lookup path and the full schedule of this open fixture."""
    from vote_receipt import DECISION, _unique
    check_schema(db)
    if a.enot.VERSION != DECISION:
        raise ValueError('incompatible decision version')
    pending = {(ep, t) for t in range(8, through+1)
               for ep in (ORDER[:partial] if t == through else ORDER)}
    lines = []
    for ep, t, raw in db.execute('SELECT ep,t,record FROM log ORDER BY rowid'):
        row = json.loads(raw, object_pairs_hook=_unique)
        if (type(ep) is not str or type(t) is not int or row['ep'] != ep
                or type(row['input']['t']) is not int or row['input']['t'] != t
                or type(row['answer']['t']) is not int or row['answer']['t'] != t):
            raise ValueError('journal key mismatch')
        if row['answer'].get('version') != DECISION:
            raise ValueError('incompatible decision version')
        if (ep, t) not in pending:
            raise ValueError('unexpected or repeated cut')
        pending.remove((ep, t))
        lines.append(raw+'\n')
    if pending:
        raise ValueError('incomplete journal')
    return ''.join(lines)


def tick(root, t):
    if t not in range(8,12):
        raise ValueError('outside fixture')
    root.mkdir(exist_ok=True)
    if t > 8 and not (root/'reader.db').is_file():
        raise ValueError('missing journal')
    if (root/f'log-{t}').exists() or (root/f'events-{t}').exists():
        raise ValueError('cut output already exists')
    if t == 8 and not (root/'reader.db').exists():
        db = journal.open_db(root/'reader.db')
    else:
        import sqlite3
        db = sqlite3.connect((root/'reader.db').resolve().as_uri()+'?mode=rw', uri=True)
    try:
        final = checked_export(db, t-1)
        if t > 8:
            if final != (root/f'log-{t-1}').read_text():
                raise ValueError('journal differs from prior export')
            verify_history(root, final, t-1)
        write_remaining(root, t, db, 0)
    finally:
        db.close()


def write_remaining(root, t, db, completed):
    import reader_memory
    import strict_advisors as strict
    with (root/f'events-{t}').open('a' if completed else 'x') as trace:
        for ep in ORDER[completed:]:
            side, name = ep.split('-')
            rows = sample(side, 1 if name == 'near' else 0)
            p = gap(rows, t)
            memo = None
            if name in ('saved5','saved9','near','wrong') and t in (9,11):
                memo = ('other' if name == 'wrong' else ep,
                        9 if name == 'saved9' else 5, c.encode(rows[2]))
            if name == 'crossed' and t == 11:
                memo = (ep,5,c.encode(rows[2]))
            if name.startswith('off'):
                visible = p
            else:
                visible = reader_memory.visible(db, ep, p, memo)
            start = perf_counter()
            item = journal.append(db, ep, visible)
            elapsed = perf_counter()-start
            assert not db.in_transaction
            # The first reply has committed. Only now consult the imitations.
            calls, actions = Counter(), {}
            for mode in ('bound/A','bound/B','bound/AB','off'):
                start = perf_counter()
                actions[mode], _ = strict.consult(visible,item['answer'],mode,calls)
                assert elapsed + perf_counter()-start < 1
            assert actions['off'] == item['answer']['action']
            assert not any(k.startswith('off') for k in calls)
            print(c.encode(dict(ep=ep, t=t, delivery=memo, actions=actions,
                                calls=sum(calls.values()), first=a.digest(item))),
                  file=trace, flush=True)
    with (root/f'log-{t}').open('x') as export:
        export.write(checked_export(db, t))


def check_event(event, t, row):
    """Validate the complete public fixture, including evidence outside the first reply."""
    if type(event) is not dict or set(event) != {'ep','t','first','delivery','actions','calls'}:
        raise ValueError('event fields')
    if (type(event['t']) is not int or event['t'] != t or event['first'] != a.digest(row)
            or type(event['calls']) is not int):
        raise ValueError('event binding')
    actions = event['actions']
    if type(actions) is not dict or set(actions) != {'off','bound/A','bound/B','bound/AB'}:
        raise ValueError('incomplete or unexpected modes')

    # This is the delivery schedule of the open experiment, not a general feed.
    side, name = event['ep'].split('-')
    due = {'saved5':(9,11), 'saved9':(9,11), 'near':(9,11),
           'wrong':(9,11), 'crossed':(11,)}
    # Bind all available rows and settings to the open SIM/M1 source. A matching
    # first-record reference alone cannot establish which input was visible.
    # Do not recompute an answer, call an advisor or expose any later bar.
    prefix = sample(side, 1 if name == 'near' else 0)[:t]
    visible = [bar for bar in prefix if bar['end'] != 3]
    first_seen = {'saved5':9, 'saved9':9, 'near':9, 'crossed':11}.get(name)
    if first_seen is not None and t >= first_seen:
        visible.append(dict(prefix[2], received=first_seen))
    expected_input = c.packet(visible, t, 11)
    if c.encode(row['input']) != c.encode(expected_input):
        raise ValueError('input does not match visible source')
    expected_prior = []
    if t == 11 and first_seen is not None:
        expected_prior = [[side, 2, 7, 9 if first_seen == 9 else None]]
    if c.encode(row['previous_pair_t']) != c.encode(expected_prior):
        raise ValueError('inconsistent prior decision time')
    source = event['delivery']
    if t not in due.get(name, ()):
        if source is not None:
            raise ValueError('unexpected delivery')
        return
    origin = 'other' if name == 'wrong' else event['ep']
    saved = 9 if name == 'saved9' else 5
    # Only the original third bar is needed. Never consult the decision program.
    bar = sample(side)[2]
    if (type(source) is not list or len(source) != 3 or type(source[1]) is not int
            or source != [origin, saved, c.encode(bar)]):
        raise ValueError('missing or mismatched delivery')
    delivered = [r for r in row['input']['rows'] if r['end'] == 3]
    if origin == 'other':
        if delivered:
            raise ValueError('foreign bar')
    elif delivered != [dict(bar, received=due[name][0])]:
        raise ValueError('source and reader disagree')


def read(root):
    from check_vote_replay import unavailable
    import sqlite3
    c.answer = journal.answer = a.enot.scan = a.ballot = c.exact = c.strict = unavailable
    db = sqlite3.connect((root/'reader.db').resolve().as_uri()+'?mode=ro', uri=True)
    try:
        final = checked_export(db, 11)
    finally:
        db.close()
    report, totals = verify_history(root, final, 11)
    assert totals == {'retained':6, 'recorded_before_cross':6, 'bound/A':4,
                      'bound/AB':4, 'abstain':36, 'mark':12, 'no_match':8}
    print(*report, c.encode(totals), sep='\n')


def verify_history(root, final, through, partial=None):
    """Use identical checks for read and resume, with no decision or advisor calls."""
    from vote_receipt import _unique
    lines = final.splitlines(keepends=True)
    items = [json.loads(s, object_pairs_hook=_unique) for s in lines]
    by = {(r['ep'], r['input']['t']): r for r in items}
    assert len(items) == len(by) == (through-8)*len(ORDER) + len(ORDER[:partial])
    totals = Counter()
    report = []
    for t in range(8,through+1):
        interrupted = partial is not None and t == through
        order = ORDER[:partial] if interrupted else ORDER
        expected_eps = set(order)
        start = (t-8)*len(ORDER)
        stop = start+len(order)
        if not (root/f'events-{t}').is_file():
            raise ValueError('missing cut evidence')
        if not interrupted:
            if not (root/f'log-{t}').is_file():
                raise ValueError('missing cut evidence')
            if (root/f'log-{t}').read_text() != ''.join(lines[:stop]):
                raise ValueError('invalid cut prefix')
        if any(r['input']['t'] != t for r in items[start:stop]):
            raise ValueError('invalid cut prefix')
        events = [json.loads(s, object_pairs_hook=_unique)
                  for s in (root/f'events-{t}').read_text().splitlines()]
        if (len(events) != len(expected_eps)
                or any(type(e) is not dict or type(e.get('ep')) is not str for e in events)
                or {e['ep'] for e in events} != expected_eps):
            raise ValueError('incomplete or repeated episodes')
        if interrupted and (tuple(e['ep'] for e in events) != order
                            or tuple(r['ep'] for r in items[start:stop]) != order):
            raise ValueError('partial cut out of order')
        for event in events:
            ep = event['ep']
            side, name = ep.split('-')
            row = by[ep,t]
            check_event(event, t, row)
            source = event['delivery']
            recovered = name in ('saved5','saved9','near')
            access = 9 if recovered else 11 if name == 'crossed' else None
            out = row['answer']
            seen = [r for r in row['input']['rows'] if r['end'] == 3]
            if access is None or t < access:
                expected = 'abstain'
                assert not seen and out['issues'] == [['missing',[3]]]
                assert event['calls'] == 0
            else:
                assert len(seen) == 1 and seen[0]['received'] == access
                assert event['calls'] == 4
                pair, = out['sides'][side]['comparisons']
                assert (pair['first'],pair['second'],pair['known']) == (2,7,access)
                expected = 'no_match' if t == 11 else 'mark'
                if t == 10:
                    assert source is None and seen[0] in by[ep,9]['input']['rows']
                    totals['retained'] += 1
                if t == 11:
                    assert pair['breach']['known'] == 11
                    assert row['previous_pair_t'] == [[side,2,7,9 if recovered else None]]
                    totals['recorded_before_cross'] += int(recovered)
            assert out['action'] == expected
            if name in ('wrong','off_again'):
                base = by[side+'-off',t]
                assert row['input'] == base['input'] and out == base['answer']
            for mode, action in event['actions'].items():
                lost = name == 'near' and expected == 'mark' and mode in ('bound/A','bound/AB')
                assert action == ('abstain' if lost else expected)
                if lost:
                    totals[mode] += 1
            totals[expected] += 1
            report.append(c.encode([ep,t,expected,event['actions'],row['previous_pair_t']]))
    return report, totals


def recover(source, target, t):
    """Resume a stopped single writer only at a fully recorded episode boundary."""
    import shutil
    import sqlite3
    if not __debug__:
        raise RuntimeError('assertions required')
    source, target = source.resolve(), target.resolve()
    if target.is_relative_to(source) or target.exists() or t not in range(8,12):
        raise ValueError('expected a new separate directory and valid cut')
    if (source/f'log-{t}').exists() or any((source/f'{stem}-{k}').exists()
            for stem in ('events','log') for k in range(t+1,12)):
        raise ValueError('not the last unfinished cut')
    # Capture a disposable snapshot. Do not modify, truncate or overwrite the source.
    with TemporaryDirectory(dir=target.parent) as tmp:
        work = Path(tmp)/'snapshot'
        work.mkdir()
        for k in range(8,t+1):
            for stem in (('events',) if k == t else ('events','log')):
                name = f'{stem}-{k}'
                shutil.copyfile(source/name, work/name)
        data = (work/f'events-{t}').read_bytes()
        done = len(data.splitlines())
        if not data.endswith(b'\n') or not 1 <= done <= len(ORDER):
            raise ValueError('incomplete event boundary')
        from contextlib import closing
        with closing(sqlite3.connect((source/'reader.db').as_uri()+'?mode=ro', uri=True)) as old, \
                closing(sqlite3.connect(work/'reader.db')) as db:
            old.backup(db)
            final = checked_export(db, t, partial=done)
            verify_history(work, final, t, partial=done)
        # Keep any subsequent new commits even if a second interruption occurs.
        work.rename(target)
    with closing(sqlite3.connect((target/'reader.db').as_uri()+'?mode=rw',uri=True)) as db:
        write_remaining(target, t, db, done)


def faults(root):
    import reader_memory
    from check_vote_replay import unavailable
    c.answer = journal.answer = a.enot.scan = a.ballot = unavailable
    db = journal.open_db(':memory:')
    try:
        for line in (root/'log-10').read_text().splitlines():
            item = json.loads(line)
            db.execute('INSERT INTO log VALUES (?,?,?)', (item['ep'], item['input']['t'], line))
        db.commit()
        original = journal.export(db)
        assert original == (root/'log-10').read_text()
        for side in 'hl':
            rows = sample(side)
            raw = c.encode(rows[2])
            fresh = side+'-new'
            seen = side+'-saved5'
            p = gap(rows, 11)
            for bad in [(fresh,13,raw), (fresh,2,raw), (fresh,True,raw),
                        (fresh,5,raw[:-1]), (fresh,5,'{"end":3,'+raw[1:]),
                        (fresh,5,c.encode(dict(rows[2],final=False))),
                        (fresh,5,c.encode(dict(rows[2],received=6))),
                        (fresh,5,c.encode(dict(rows[2],h=0))),
                        (seen,5,raw), (fresh,5)]:
                assert reader_memory.visible(db,fresh,p,bad) == p
            conflict = (seen,5,c.encode(dict(rows[2],c=501)))
            try:
                reader_memory.visible(db,seen,p,conflict)
            except ValueError as exc:
                assert str(exc) == 'conflicting final'
            else:
                raise AssertionError('overwrote final')
            retained = reader_memory.visible(db,seen,p,None)
            assert c.packet(retained['rows'], 10, 11)['rows'] == by_previous(db,seen)
        assert journal.export(db) == original
    finally:
        db.close()
    print('20 invalid inputs ignored, 2 conflicts rejected, 2 prefixes retained')


def by_previous(db, ep):
    record, = db.execute('SELECT record FROM log WHERE ep=? AND t=10',(ep,)).fetchone()
    return json.loads(record)['input']['rows']


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    if not __debug__:
        raise RuntimeError('assertions required')
    if sys.argv[1:] == ['before']:
        before()
    elif sys.argv[1] == 'tick':
        tick(Path(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1] == 'recover':
        recover(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == 'faults':
        faults(Path(sys.argv[2]))
    elif sys.argv[1] == 'read':
        read(Path(sys.argv[2]))
    else:
        raise ValueError('expected before, tick, recover, faults or read')

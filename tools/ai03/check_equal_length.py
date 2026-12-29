"""Same-size histories on the open SIM/M1 fixture. Run with -I -B and a trace path."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_access as sim
from check_interruption import state

def prepare(base, root, t, n, case):
    root.mkdir()
    for k in range(8,t):
        for stem in ['log','events']:
            shutil.copyfile(base/f'{stem}-{k}',root/f'{stem}-{k}')
    cutoff = (t-8)*14+n
    rows = [json.loads(s) for s in (base/f'log-{t}').read_text().splitlines()[:cutoff]]
    events = [json.loads(s) for s in (base/f'events-{t}').read_text().splitlines()[:n]]
    item, ev = rows[-1], events[-1]
    assert ev['ep']==item['ep'] and ev['t']==t
    if case == 'other_source':
        ev['delivery'][0] = 'unrelated'
    elif case == 'clock':
        ev['delivery'][1] += 1
    elif case == 'action':
        ev['actions']['bound/A'] = 'invalid'
    elif case == 'stream':
        item['input']['rows'][0]['stream'] = 'other/M1'
    elif case == 'late':
        item['input']['rows'][0]['received'] = t+1
    elif case == 'bar':
        item['input']['rows'][0]['c'] += 1
    elif case == 'prior':
        item['previous_pair_t'] = [['h',2,7,99]]
    elif case == 'settings':
        item['input']['tolerance'] += 1
    elif case != 'valid':
        raise ValueError(case)
    # A self-consistent reference to a copied record does not prove its source.
    ev['first'] = sim.a.digest(item)
    with closing(sim.journal.open_db(root/'reader.db')) as db:
        with db:
            db.executemany('INSERT INTO log VALUES(?,?,?)',
                ((r['ep'],r['input']['t'],sim.c.encode(r)) for r in rows))
    (root/f'events-{t}').write_text(''.join(sim.c.encode(e)+'\n' for e in events))

def main(base):
    bad=[]
    total=0
    for t in (9,11):
        for n in (3,7,10,14):
            for case in ('valid','other_source','clock','action','stream','late','bar','prior','settings'):
                with TemporaryDirectory() as tmp:
                    root=Path(tmp)/'input'
                    out=Path(tmp)/'out'
                    prepare(base,root,t,n,case)
                    saved=state(root)
                    with patch.object(sim.journal,'answer',wraps=sim.journal.answer) as ans:
                        try:
                            sim.recover(root,out,t)
                        except (ValueError,AssertionError):
                            assert case!='valid' and not out.exists() and not ans.called, (t,n,case)
                        else:
                            if case!='valid':
                                bad.append((t,n,case))
                            else:
                                assert ans.call_count==14-n
                                for stem in ('log','events'):
                                    assert (out/f'{stem}-{t}').read_bytes()==(base/f'{stem}-{t}').read_bytes()
                    assert state(root)==saved
                    total+=1
    print('cases',total,'accepted incorrectly',len(bad),bad)
    assert total==72 and not bad

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    sys.addaudithook(sim.a.offline)
    main(Path(sys.argv[1]).resolve())

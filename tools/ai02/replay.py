"""Open synthetic replay. The child receives one anonymous prefix and nothing else."""
import json
from pathlib import Path
from random import Random
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def encode(o):
    return json.dumps(o, sort_keys=True, separators=(',',':'), allow_nan=False)


def bars(highs, lows, seed=1):
    rng = Random(seed)
    return [dict(stream='SIM/M1',end=i,received=i,final=True,o=rng.randrange(498,503),
                 c=rng.randrange(498,503),h=h,l=l)
            for i,(h,l) in enumerate(zip(highs,lows,strict=True),1)]


def raw(seed, n):
    rng = Random(seed)
    return bars([rng.randrange(505,517) for _ in range(n)],
                [rng.randrange(482,496) for _ in range(n)], seed)


def packet(rows,t,length,tolerance=2,shelf=True):
    # Physical gate in the parent, before invoking the decision program.
    visible = [r for r in rows if type(r.get('received')) is int and r['received']<=t]
    return dict(rows=sorted(visible,key=encode),t=t,length=length,tolerance=tolerance,shelf=shelf)


def answer(p):
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp)/'enot.py'
        script.write_bytes((ROOT/'enot.py').read_bytes())
        result = subprocess.run([sys.executable,'-I','-B',str(script)], cwd=tmp,
                                input=encode(p),text=True,capture_output=True,check=True)
    return json.loads(result.stdout)


def open_db(path):
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS log (ep TEXT, t INTEGER, record TEXT NOT NULL, PRIMARY KEY(ep,t))')
    return db


def append(db,ep,p):
    old = [json.loads(row[0]) for row in db.execute(
        'SELECT record FROM log WHERE ep=? ORDER BY t',(ep,))]
    if old:
        prev = old[-1]['input']
        if p['t'] <= prev['t'] or any(p[k]!=prev[k] for k in ('length','tolerance','shelf')):
            raise ValueError('new episode required')
        if packet(p['rows'],prev['t'],p['length'],p['tolerance'],p['shelf']) != prev:
            raise ValueError('changed prefix')
    out = answer(p)
    if old and old[-1]['answer']['version']!=out['version']:
        raise ValueError('version changed')
    # Only actual previous outputs count. Never infer an issued pair from geometry.
    history = []
    for field, side in out['sides'].items():
        for c in side['comparisons']:
            if c['state']!='breached_later' or c['kind']!='pivot':
                continue
            prior = next((r['input']['t'] for r in old
                          for v in r['answer']['sides'].get(field,{}).get('comparisons',[])
                          if v['state']=='pair' and (v['first'],v['second'])==
                          (c['first'],c['second'])),None)
            history.append([field,c['first'],c['second'],prior])
    item = dict(ep=ep,input=p,answer=out,previous_pair_t=history)
    with db:
        db.execute('INSERT INTO log VALUES (?,?,?)',(ep,p['t'],encode(item)))
    return item


def export(db):
    return ''.join(row[0]+'\n' for row in db.execute('SELECT record FROM log ORDER BY rowid'))


def batch(db, seeds):
    for seed in seeds:
        data=raw(seed,12)
        append(db,str(seed),packet(data,12,12))


def verify(db, expected):
    if export(db)!=Path(expected).read_text():
        raise ValueError('journal mismatch')
    fresh=open_db(':memory:')
    for line in export(db).splitlines():
        entry=json.loads(line)
        if encode(append(fresh,entry['ep'],entry['input']))!=line:
            raise ValueError('replay mismatch')
    print('replayed',len(export(db).splitlines()))


if __name__ == '__main__':
    db=open_db(sys.argv[2])
    if sys.argv[1]=='verify':
        verify(db,sys.argv[3])
    elif sys.argv[1]=='run':
        batch(db,map(int,sys.argv[3:]))
        sys.stdout.write(export(db))
    else:
        raise ValueError('run or verify')

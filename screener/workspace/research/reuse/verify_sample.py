"""Read bounded ETHUSDT prefixes saved by sample.py. No network, no credentials."""
import csv
from decimal import Decimal
from itertools import groupby, islice
from heapq import nsmallest, nlargest
from pathlib import Path
import hashlib
import json
import sqlite3
import tempfile
import sys

def lines(filename, venue):
    with open(filename, newline='', encoding='utf-8') as f:
        for r in csv.reader(f):
            if r[0]=='exchange': continue
            assert r[:2]==[venue,'ETHUSDT']
            yield r

def compare(venue):
    prefix=venue+'-'
    path=prefix+'incremental_book_L2.csv'
    refpath=prefix+'book_snapshot_5.csv'
    source=lines(path,venue)
    asks,bids={},{}
    last=-1
    current=None
    in_snapshot=False
    n=rows=resets=cross=0
    states={}
    def update(block):
        nonlocal rows,in_snapshot,resets
        for r in block:
            rows+=1
            assert r[4] in ('true','false') and r[5] in ('ask','bid')
            snapshot=r[4]=='true'
            if snapshot and not in_snapshot:
                asks.clear()
                bids.clear()
                resets+=1
            in_snapshot=snapshot
            if not resets: continue
            side=asks if r[5]=='ask' else bids
            p,q=Decimal(r[6]),Decimal(r[7])
            assert p>0 and q>=0
            if q:side[p]=q
            else:side.pop(p,None)
    for t,block in groupby(source,lambda r:int(r[3])):
        assert t>last
        if current is not None:
            update(current)
            if resets:
                n+=1
                assert len(asks)>=5 and len(bids)>=5
                a,b=nsmallest(5,asks),nlargest(5,bids)
                cross+=int(b[0]>=a[0])
                states[last]=tuple(v for u,w in zip(a,b) for v in (u,asks[u],w,bids[w]))
        last=t
        current=list(block)
    # Never use the final, potentially truncated update batch.
    first,end=min(states),max(states)
    ref={}
    for r in lines(refpath,venue):
        t=int(r[3])
        if t>end:break
        if t<first:continue
        assert t not in ref and len(r)==24
        ref[t]=tuple(map(Decimal,r[4:]))
    expected=set()
    prev=None
    for t,book in states.items():
        if prev!=book:expected.add(t)
        prev=book
    same=sum(states.get(t)==v for t,v in ref.items())
    return dict(venue=venue,batches=n,rows=rows,snapshot_starts=resets,crossed=cross,
                expected_changes=len(expected),reference=len(ref),exact_matches=same,
                missing_times=len(ref.keys()-states.keys()),unmatched_changes=len(expected-ref.keys()),
                first_us=first,last_us=end,sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
                                                  for p in [path,refpath]})

def roundtrip(venue):
    import pyarrow as pa
    import pyarrow.parquet as pq
    p=venue+'-incremental_book_L2.csv'
    # Strings preserve decimal values and source formatting, sequence is local only.
    con=sqlite3.connect(':memory:')
    con.execute('create table events(seq integer primary key, venue text, symbol text, event_us integer, received_us integer, snap text, side text, price text, qty text)')
    rows=[(i,*r[:2],int(r[2]),int(r[3]),*r[4:]) for i,r in enumerate(islice(lines(p,venue),10000))]
    con.executemany('insert into events values (?,?,?,?,?,?,?,?,?)',rows)
    cur=con.execute('select * from events order by seq')
    columns=[d[0] for d in cur.description]
    table=pa.Table.from_arrays([pa.array(c) for c in zip(*cur)],names=columns)
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/'export.parquet'
        pq.write_table(table,target)
        back=pq.read_table(target).to_pydict()
        assert list(zip(*(back[k] for k in columns)))==rows
    con.close()
    return len(rows)

if __name__=='__main__':
    for venue in ['binance','binance-futures']:
        x=compare(venue)
        if '--parquet' in sys.argv:
            x['roundtrip']=roundtrip(venue)
        print(json.dumps(x),flush=True)
        assert x['reference']==x['exact_matches']==x['expected_changes']>0
        assert x['crossed']==x['unmatched_changes']==x['missing_times']==0

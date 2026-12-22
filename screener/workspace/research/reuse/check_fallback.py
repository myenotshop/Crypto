"""Artificial failures, no external data and no network."""
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
import sqlite3, json, hashlib

def test(root):
    sample = [dict(seq=i, venue='test', market='spot', price='0.0012300', qty=str(i+1)) for i in range(30)]
    encoded = [json.dumps(x, sort_keys=True).encode()+b'\n' for x in sample]
    good = b''.join(encoded)
    path = root/'events.ndjson'
    path.write_bytes(good+b'{"seq": 30, "price": "0.0012')
    raw = path.read_bytes()
    complete, tail = raw.rsplit(b'\n',1)
    assert tail and hashlib.sha256(complete+b'\n').digest()==hashlib.sha256(good).digest()
    recovered=[json.loads(r) for r in complete.splitlines()]
    assert recovered==sample and len(raw)>len(good)
    with closing(sqlite3.connect(root/'a.db')) as src, closing(sqlite3.connect(root/'b.db')) as dst:
        src.execute('create table log(seq integer primary key, message text not null)')
        src.executemany('insert into log values(?,?)',[(x['seq'],json.dumps(x)) for x in recovered])
        src.commit()
        src.backup(dst)
        assert dst.execute('pragma integrity_check').fetchone()==('ok',)
        assert [json.loads(x[0]) for x in dst.execute('select message from log order by seq')]==sample
        assert src.execute('select count(*) from log').fetchone()==(30,)
    print('OK 30/30, trailing fragment excluded, SQLite backup verified')
if __name__=='__main__':
    with TemporaryDirectory() as tmp: test(Path(tmp))

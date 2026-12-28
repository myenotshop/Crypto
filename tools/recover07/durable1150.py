"""Single local recovery stream, append-only transactional replay. Synthetic use only.
A caller provides the trusted DB path and verified signal from the upstream detector.
This is not a transport, trading gate, or authentication boundary.
"""
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
from recover07 import Journal

VERSION = 'recover07-journal/1'
GENESIS = sha256(VERSION.encode()).hexdigest()

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)

def chain(prev, opcode, data, result):
    return sha256(canon([prev, opcode, data, result]).encode()).hexdigest()

class DurableJournal:
    """Explicit creation is separate from opening an existing file; no silent reset.
    Every mutation is replayed from durable events, under SQLite's writer lock.
    Each decision is keyed by (gate SHA, step). Repeated steps read prior receipts.
    """
    def __init__(self, path):
        self.path = Path(path).resolve()

    @classmethod
    def create(cls, path):
        j = cls(path)
        fd = os.open(j.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        with j._tx(check=False) as db:
            db.execute("CREATE TABLE metadata (version TEXT NOT NULL, seq INTEGER NOT NULL, tip TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?,?,?)", (VERSION,0,GENESIS))
            db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, op TEXT NOT NULL, data TEXT NOT NULL, result TEXT NOT NULL, digest TEXT NOT NULL)")
        return j

    @classmethod
    def open_existing(cls, path):
        j = cls(path)
        with j._tx() as db:
            j._replay(db)
        return j

    @contextmanager
    def _tx(self, check=True):
        # mode=rw: path must exist; restart must NOT silently create a new journal.
        db = sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True, timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE')
            if check and db.execute('SELECT version FROM metadata').fetchall() != [(VERSION,)]:
                raise ValueError('wrong journal version')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _execute(journal, gates, receipts, op, data):
        if op == 'register':
            g = journal.open(*data)
            gates[g.sha] = g
            return g.sha
        if op not in ('observe','advance') or data[0] not in gates:
            raise ValueError('unknown journal operation or gate')
        g = gates[data[0]]
        # A new episode does not permit rewriting an old one.
        if g is not journal._gates[-1] or g.state != 'waiting':
            raise ValueError('gate not active')
        if op == 'observe':
            return g.observe(*data[1:])
        step = data[1]
        if type(step) is not int or step != len(g.cards):
            raise ValueError('wrong decision step')
        card, asks = g.advance()
        # Receipts have stable, idempotent keys for any later transport adapter.
        result = {'card': asdict(card), 'requests': [
            {'id': f'{g.sha}:{position}', 'position': position} for position in asks]}
        receipts[(g.sha,step)] = result
        return result

    def _replay(self, db):
        j, gates, receipts, prev, seq = Journal(), {}, {}, GENESIS, 0
        for n, op, data, result, digest in db.execute('SELECT seq,op,data,result,digest FROM events ORDER BY seq'):
            seq += 1
            if n != seq or chain(prev,op,data,result) != digest:
                raise ValueError('journal chain mismatch')
            got = self._execute(j,gates,receipts,op,json.loads(data))
            if canon(got) != result:
                raise ValueError('journal replay mismatch')
            prev = digest
        if db.execute("SELECT seq,tip FROM metadata").fetchall() != [(seq,prev)]:
            raise ValueError("journal tail mismatch")
        return j,gates,receipts,prev,seq

    @staticmethod
    def _append(db, seq, prev, op, data, result):
        data, result = canon(data), canon(result)
        digest = chain(prev,op,data,result)
        db.execute('INSERT INTO events VALUES (?,?,?,?,?)', (seq+1,op,data,result,digest))
        db.execute('UPDATE metadata SET seq=?,tip=?', (seq+1,digest))

    def register(self, signal, p0, guess, times):
        data = [signal,p0,guess,list(times)]
        with self._tx() as db:
            j,gates,receipts,prev,seq = self._replay(db)
            old = set(gates)
            result = self._execute(j,gates,receipts,'register',data)
            if result not in old:
                self._append(db,seq,prev,'register',data,result)
            return result

    def observe(self, gate, position, received, y, audit=False):
        if type(audit) is not bool:
            raise ValueError('bad receipt channel')
        data = [gate,position,received,y,audit]
        with self._tx() as db:
            j,gates,receipts,prev,seq = self._replay(db)
            result = self._execute(j,gates,receipts,'observe',data)
            # Dropped/duplicate outcomes do not change the Gate state.
            if result:
                self._append(db,seq,prev,'observe',data,result)
            return result

    def advance(self, gate, expected_step):
        if type(expected_step) is not int or expected_step < 0:
            raise ValueError('bad step')
        with self._tx() as db:
            j,gates,receipts,prev,seq = self._replay(db)
            key = (gate,expected_step)
            if key in receipts:
                return dict(receipt=receipts[key], replay=True)
            data = [gate,expected_step]
            result = self._execute(j,gates,receipts,'advance',data)
            self._append(db,seq,prev,'advance',data,result)
            return dict(receipt=result,replay=False)

    def snapshot(self, gate):
        with self._tx() as db:
            j,gates,receipts,prev,seq = self._replay(db)
            g = gates[gate]
            return {'gate':gate,'passport':g.passport,'state':g.state,
                    'cards':[asdict(c) for c in g.cards],
                    'known':dict(g._known),'asked':dict(g._asked),
                    'events':seq,'tip':prev}

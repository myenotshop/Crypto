"""Second trial. One independent durable authority. Do not put the ledger or its handles in workers' storage."""
import json,os,secrets,sqlite3,tempfile
from pathlib import Path
from zipfile import ZipFile
from contextlib import closing,contextmanager
from guard import digest,encode,valid,rotation

def check(flag,reason):
    if not flag: raise ValueError(reason)

class Broker:
    """Coordinator only. Workers can propose a result over a dedicated channel, not call admin methods."""
    def __init__(self,ledger):
        self.file=Path(ledger).resolve()
    @contextmanager
    def transaction(self,create=False):
        uri=self.file.as_uri()+('?mode=rwc' if create else '?mode=rw')
        with closing(sqlite3.connect(uri,uri=True,timeout=8)) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE')
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise
    def init(self,state):
        check(state['epoch']==1 and state['stage']=='active','initial')
        with self.transaction(True) as db:
            db.execute('CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, pin TEXT UNIQUE, raw BLOB NOT NULL, channel TEXT)')
            check(not db.execute('SELECT 1 FROM history LIMIT 1').fetchone(),'already registered')
            return self._append(db,state,True)
    @staticmethod
    def _current(db):
        pin,raw,ch=db.execute('SELECT pin,raw,channel FROM history ORDER BY id DESC LIMIT 1').fetchone()
        check(digest(raw)==pin,'damaged journal')
        return pin,valid(json.loads(raw)),ch
    @staticmethod
    def _append(db,s,issue=False,channel=None):
        raw=encode(valid(s))
        pin=digest(raw)
        handle=secrets.token_urlsafe(32) if issue else None
        if issue:channel=digest(handle.encode())
        db.execute('INSERT INTO history(pin,raw,channel) VALUES (?,?,?)',(pin,raw,channel))
        return pin,handle
    def read(self):
        with self.transaction() as db:return self._current(db)[:2]
    def change(self,expected,action,identity,stopped=False):
        # Decision made by trusted operator from observed status, never by a proposal.
        with self.transaction() as db:
            pin,s,_=self._current(db)
            check(pin==expected,'stale')
            if action=='freeze':
                check(s['stage']=='active' and s['owner']==identity,'owner')
                s['stage']='frozen'
            elif action=='assign':
                check(s['stage']=='frozen' and stopped is True,'stop unconfirmed')
                s.update(owner=identity,stage='pending',epoch=s['epoch']+1)
            elif action=='cancel':
                check(s['stage']=='pending' and s['owner']==identity and stopped is True,'pending still live')
                s.update(stage='frozen',epoch=s['epoch']+1)
            elif action=='ack':
                check(s['stage']=='pending' and s['owner']==identity,'wrong receipt')
                s['stage']='active'
            else:raise ValueError('transition')
            s['parent']=pin
            return self._append(db,s,action=='ack')
    def receive(self,handle,p,before=None,after=None):
        # handle is kept on the coordinator side of the channel. Neither labels nor Git IDs confer access.
        with self.transaction() as db:
            pin,s,channel=self._current(db)
            check(channel and s['stage']=='active' and type(handle)==str and digest(handle.encode())==channel,'unknown channel')
            check(type(p)==dict and set(p)=={'id','base','last','next','commit'},'fields')
            check(all(type(v)==str and v and v==v.strip() for v in p.values()),'invalid')
            check(p['commit']!='0'*40 and len(p['commit'])==40 and not set(p['commit'])-set('0123456789abcdef'),'source')
            key=p['id']
            receipt=digest(encode(p))
            if key in s['accepted']:
                check(receipt==s['accepted'][key],'changed request')
                return pin
            check(key==s['next'] and p['base']==pin,'wrong step')
            check(p['next']!=key and p['next'] not in s['accepted'],'cycle')
            s['accepted'][key]=receipt
            s.update(parent=pin,last=p['last'],next=p['next'])
            s['sources'].append(p['commit'])
            out,_=self._append(db,s,channel=channel)
            if before:before()
        if after:after()
        return out
    def archive(self,target,interrupt=None):
        target=Path(target)
        with self.transaction() as db:
            pin,s,_=self._current(db)
            with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
                temp=Path(f.name)
            try:
                with temp.open('wb') as f:
                    with ZipFile(f,'w') as z:z.writestr('snapshot.json',encode(s))
                    f.flush()
                    os.fsync(f.fileno())
                if interrupt:interrupt()
                os.replace(temp,target)
            finally:temp.unlink(missing_ok=True)
            return pin
    def inspect(self,source,receipt):
        # Restored copies never become new authorities. Missing authority is a hard stop.
        with ZipFile(source) as z:
            check(z.namelist()==['snapshot.json'],'archive members')
            raw=z.read('snapshot.json')
        pin,s=self.read()
        check(receipt==pin==digest(raw),'obsolete or damaged archive')
        return s

"""Единственный приёмщик Штаба. Работники получают снимок и отдельный канал, не доступ к хранилищу."""
from copy import deepcopy
import hashlib, json, os, tempfile
from pathlib import Path
from contextlib import contextmanager
import fcntl
from zipfile import ZipFile

def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def rotation(used, size):
    if type(used) != int or type(size) != int or not 0 <= used <= size or size == 0:
        return 'unknown'
    return 'drain' if used > 300000 or used * 2 > size else 'continue'

def valid(s):
    if set(s) != {'role','owner','epoch','stage','last','next','holds','questions','sources','accepted','parent'}:
        raise ValueError('schema')
    if not all(isinstance(s[k],str) and s[k].strip() for k in ('role','owner','last','next')):
        raise ValueError('empty')
    if s['stage'] not in ('active','frozen','pending') or type(s['epoch'])!=int or s['epoch']<1:
        raise ValueError('phase')
    if not all(isinstance(s[k],list) and s[k] and all(isinstance(x,str) and x.strip() for x in s[k]) for k in ('holds','questions','sources')):
        raise ValueError('incomplete')
    if not isinstance(s['accepted'],dict):
        raise ValueError('receipts')
    return s

class Desk:
    # Private to the coordinator. An external receipt pins the exact checkpoint on cold start.
    def __init__(self, folder, pin):
        self.root=Path(folder)
        self.path=self.root/'approved.json'
        self.pin=pin

    @contextmanager
    def lock(self):
        with (self.root/'desk.lock').open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            yield

    def read(self):
        raw=self.path.read_bytes()
        if digest(raw)!=self.pin:
            raise ValueError('changed head, recover by receipt')
        return valid(json.loads(raw))

    def replace(self, raw, before_publish=None):
        with tempfile.NamedTemporaryFile(dir=self.root,delete=False) as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if before_publish: before_publish()
        os.replace(f.name,self.path)
        fd=os.open(self.root,os.O_RDONLY)
        try: os.fsync(fd)
        finally: os.close(fd)
        self.pin=digest(raw)
        return self.pin

    def initial(self,s):
        with self.lock():
            if self.path.exists() or self.pin is not None: raise ValueError('occupied')
            return self.replace(encode(valid(s)))

    def archive(self,target):
        with self.lock():
            with ZipFile(target,'x') as z: z.writestr('approved.json',encode(self.read()))

    def restore(self,archive):
        with self.lock():
            if self.path.exists(): raise ValueError('restore into empty folder')
            with ZipFile(archive) as z:
                if z.namelist()!=['approved.json']: raise ValueError('archive')
                raw=z.read('approved.json')
            if digest(raw)!=self.pin: raise ValueError('wrong receipt')
            valid(json.loads(raw))
            return self.replace(raw)

    def transition(self,phase,owner,expected,*,old_stopped=False):
        # Operator-only. The closed channel is verified by the parent, not self-reported.
        with self.lock():
            s=self.read()
            if expected!=self.pin: raise ValueError('stale')
            if phase=='frozen' and s['stage']=='active' and s['owner']==owner: pass
            elif phase=='pending' and s['stage']=='frozen' and old_stopped is True and s['owner']!=owner:
                s['epoch']+=1
                s['owner']=owner
            elif phase=='active' and s['stage']=='pending' and s['owner']==owner: pass
            else: raise ValueError('transition')
            s.update(stage=phase,parent=self.pin)
            return self.replace(encode(valid(s)))

    def receive(self,channel,proposal,before_publish=None):
        # channel=(identity, epoch, role) comes from the sending connection, never from its JSON.
        with self.lock():
            s=self.read()
            if channel!=(s['owner'],s['epoch'],s['role']) or s['stage']!='active':
                raise ValueError('not current')
            if set(proposal)!={'base','id','last','next','commit'}: raise ValueError('fields')
            if not all(type(x)==str and x.strip() for x in proposal.values()): raise ValueError('payload')
            if len(proposal['commit'])!=40 or set(proposal['commit'])-set('abcdef0123456789'):
                raise ValueError('commit')
            key=proposal['id']
            just=digest(encode(proposal))
            if key in s['accepted']:
                if s['accepted'][key]!=just: raise ValueError('id reused')
                return self.pin
            if proposal['base']!=self.pin or key!=s['next']: raise ValueError('stale or wrong step')
            s['accepted'][key]=just
            s.update(last=proposal['last'],next=proposal['next'],parent=self.pin)
            s['sources'].append(proposal['commit'])
            return self.replace(encode(valid(s)),before_publish)

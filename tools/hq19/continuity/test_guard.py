"""Self-contained, offline transfer test in an empty workspace. No project or user session changes."""
import json, subprocess as sp, sys, tempfile, os, unittest
from pathlib import Path
from zipfile import ZipFile
from guard import Desk, encode, rotation, digest
A=('A',1,'Л1')
B=('B',2,'Л1')
S=dict(role='Л1',owner='A',epoch=1,stage='active',last='Г80',next='Э82',holds=['пары стоят','Л2 закрыт'],questions=['Б3'],sources=['c8204d5e33117565b734c455fbe3a7f54c1bf4eb'],accepted={},parent=None)
def proposal(pin):
    return dict(base=pin,id='Э82',last='Э82 проверен',next='Б3',commit=S['sources'][0])
class Test(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.d=Desk(self.root,None)
        self.orig=self.d.initial(S)
    def switch(self):
        d=self.d
        frozen=d.transition('frozen','A',d.pin)
        self.assertRaises(ValueError,d.receive,A,proposal(frozen))
        self.assertRaises(ValueError,d.transition,'pending','B',frozen)
        pending=d.transition('pending','B',frozen,old_stopped=True)
        self.assertRaises(ValueError,d.receive,B,proposal(pending))
        return d.transition('active','B',pending)
    def test_threshold(self):
        for x,n,want in [(300000,1000000,'continue'),(300001,1000000,'drain'),(200000,400000,'continue'),(200001,400000,'drain'),(None,400000,'unknown'),(1,0,'unknown')]:
            self.assertEqual(rotation(x,n),want)
    def test_handoff(self):
        d=self.d
        pin=self.switch()
        p=proposal(pin)
        for ch in (A,('A',2,'Л1'),('B',1,'Л1'),('B',2,'Данные')):
            self.assertRaises(ValueError,d.receive,ch,p)
        self.assertRaises(ValueError,d.receive,B,dict(p,owner='B'))
        accepted=d.receive(B,p)
        self.assertEqual(d.receive(B,p),accepted)
        self.assertRaises(ValueError,d.receive,B,dict(p,last='подмена'))
        self.assertRaises(ValueError,d.receive,A,dict(p,id='Б3',base=accepted))
        self.assertEqual(len(d.read()['accepted']),1)
        self.assertEqual(d.read()['holds'],S['holds'])
    def test_interrupted(self):
        code="""import sys,os
from guard import Desk
from test_guard import proposal,A
d=Desk(sys.argv[1],sys.argv[2])
d.receive(A,proposal(d.pin),lambda:os._exit(37))"""
        r=sp.run([sys.executable,'-B','-c',code,str(self.root),self.orig],cwd=Path(__file__).resolve().parent)
        self.assertEqual(r.returncode,37)
        self.assertEqual(self.d.read(),S)
    def test_race(self):
        code="""import sys
from guard import Desk
from test_guard import proposal,A
d=Desk(sys.argv[1],sys.argv[2])
try: d.receive(A,dict(proposal(d.pin),last=sys.argv[3]))
except ValueError: sys.exit(3)"""
        jobs=[sp.Popen([sys.executable,'-B','-c',code,str(self.root),self.orig,str(i)],cwd=Path(__file__).resolve().parent) for i in range(2)]
        self.assertEqual(sorted(p.wait() for p in jobs),[0,3])
        self.assertRaises(ValueError,self.d.read)
    def test_archive_and_direct_write(self):
        d=self.d
        d.archive(self.root/'old.zip')
        self.switch()
        d.receive(B,proposal(d.pin))
        s=d.read()
        d.archive(self.root/'current.zip')
        d.path.write_bytes(encode(dict(s,owner='A',last='obsolete')))
        self.assertRaises(ValueError,d.read)
        self.assertRaises(ValueError,d.receive,A,proposal(d.pin))
        f=self.root/'cold'
        f.mkdir()
        other=Desk(f,d.pin)
        self.assertRaises(ValueError,other.restore,self.root/'old.zip')
        with ZipFile(self.root/'bad.zip','x') as z: z.writestr('approved.json',b'{}')
        self.assertRaises(ValueError,other.restore,self.root/'bad.zip')
        other.restore(self.root/'current.zip')
        self.assertEqual(s,other.read())
    def test_two_process_channels(self):
        # Only stdin/stdout, each channel tied to its process by the supervisor.
        code="""import sys,json
s=json.loads(sys.stdin.readline())
print(json.dumps([s['last'],s['next'],s['holds'],s['questions'],s['sources']]),flush=True)
for line in sys.stdin: print(line.strip(),flush=True)"""
        d=self.d
        def worker():
            p=sp.Popen([sys.executable,'-I','-c',code],stdin=sp.PIPE,stdout=sp.PIPE,text=True,cwd=self.root.parent)
            self.addCleanup(p.stdout.close)
            self.addCleanup(p.stdin.close)
            self.addCleanup(p.wait,3)
            self.addCleanup(p.kill)
            p.stdin.write(encode(d.read()).decode()+'\n');p.stdin.flush()
            self.assertEqual(json.loads(p.stdout.readline()),[S[k] for k in ('last','next','holds','questions','sources')])
            return p
        a=worker()
        d.transition('frozen','A',d.pin)
        a.stdin.close()
        self.assertEqual(a.wait(4),0)
        d.transition('pending','B',d.pin,old_stopped=a.poll()==0)
        b=worker()
        d.transition('active','B',d.pin)
        b.stdin.write(json.dumps(proposal(d.pin))+'\n');b.stdin.flush()
        msg=json.loads(b.stdout.readline())
        self.assertRaises(ValueError,d.receive,A,msg)
        d.receive(B,msg)
        self.assertEqual(d.read()['next'],'Б3')
        b.stdin.close()
        self.assertEqual(b.wait(4),0)
if __name__=='__main__': unittest.main(verbosity=2)

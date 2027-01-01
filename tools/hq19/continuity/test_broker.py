from broker import Broker,rotation
from test_guard import S,proposal
from pathlib import Path
import sqlite3,tempfile,unittest,sys,subprocess as sp
ROOT=Path(__file__).resolve().parent
class TestBroker(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.f=Path(t.name)
        self.path=self.f/'external.sqlite'
        self.b=Broker(self.path)
        self.pin,self.a=self.b.init(S)
    def swap(self):
        freeze,_=self.b.change(self.pin,'freeze','A')
        pending,_=self.b.change(freeze,'assign','B',True)
        return self.b.change(pending,'ack','B')
    def test_fake_B(self):
        pin,token=self.swap()
        for h in ('B',('B',2,'Л1'),None,self.a,pin):
            self.assertRaises(ValueError,self.b.receive,h,proposal(pin))
        self.assertRaises(ValueError,self.b.receive,token,dict(proposal(pin),channel='B'))
        self.b.receive(token,proposal(pin))
        self.assertEqual(self.b.read()[1]['epoch'],2)
    def test_lost_response(self):
        for when in ('before','after'):
            code="""import sys,os
from broker import Broker
from test_guard import proposal
b=Broker(sys.argv[1])
b.receive(sys.stdin.readline().strip(),proposal(sys.argv[2]),**{sys.argv[3]:lambda:os._exit(44)})"""
            r=sp.run([sys.executable,'-B','-c',code,str(self.path),self.pin,when],cwd=ROOT,input=self.a+'\n',text=True)
            self.assertEqual(r.returncode,44)
            b=Broker(self.path)
            self.assertEqual(len(b.read()[1]['accepted']),int(when=='after'))
        receipt=b.read()[0]
        self.assertEqual(b.receive(self.a,proposal(self.pin)),receipt)
        self.assertEqual(len(b.read()[1]['accepted']),1)
    def test_rollback(self):
        self.b.archive(self.f/'a.zip')
        pin,_=self.swap()
        self.assertRaises(ValueError,self.b.inspect,self.f/'a.zip',self.pin)
        self.assertRaises(ValueError,self.b.inspect,self.f/'a.zip',pin)
        self.b.archive(self.f/'b.zip')
        self.assertEqual(Broker(self.path).inspect(self.f/'b.zip',pin)['owner'],'B')
        self.assertRaises(sqlite3.OperationalError,Broker(self.f/'missing').inspect,self.f/'b.zip',pin)
        self.assertFalse((self.f/'missing').exists())
    def test_duplicate_recovery(self):
        pin,h=self.swap()
        for i in range(2):self.b.archive(self.f/f'{i}.zip')
        readers=[Broker(self.path),Broker(self.path)]
        for i,b in enumerate(readers):b.inspect(self.f/f'{i}.zip',pin)
        readers[0].receive(h,proposal(pin))
        self.assertRaises(ValueError,readers[1].receive,h,dict(proposal(pin),last='conflict'))
        self.assertRaises(ValueError,readers[1].init,S)
        self.assertEqual(readers[0].read(),readers[1].read())
    def test_no_ack(self):
        f,_=self.b.change(self.pin,'freeze','A')
        self.assertRaises(ValueError,self.b.change,f,'assign','B')
        b,_=self.b.change(f,'assign','B',True)
        self.assertRaises(ValueError,self.b.change,b,'cancel','B')
        f,_=self.b.change(b,'cancel','B',True)
        c,_=self.b.change(f,'assign','C',True)
        self.assertRaises(ValueError,self.b.change,b,'ack','B')
        p,h=self.b.change(c,'ack','C')
        self.assertEqual(self.b.read()[1]['epoch'],4)
        self.b.receive(h,proposal(p))
    def test_restart_same_actor(self):
        f,_=self.b.change(self.pin,'freeze','A')
        p,_=self.b.change(f,'assign','A',True)
        live,h=self.b.change(p,'ack','A')
        self.assertRaises(ValueError,self.b.receive,self.a,proposal(live))
        self.b.receive(h,proposal(live))
    def test_invalid_step_and_archive_retry(self):
        self.assertRaises(ValueError,self.b.receive,self.a,dict(proposal(self.pin),next='Э82'))
        self.assertRaises(ZeroDivisionError,self.b.archive,self.f/'x',lambda:1/0)
        self.assertFalse((self.f/'x').exists())
        self.b.archive(self.f/'x')
        self.assertEqual(self.b.inspect(self.f/'x',self.pin),S)
    def test_concurrent(self):
        code="""from broker import Broker
from test_guard import proposal
import sys
try: Broker(sys.argv[1]).receive(sys.stdin.readline().strip(),dict(proposal(sys.argv[2]),last=sys.argv[3]))
except ValueError: sys.exit(9)"""
        jobs=[sp.Popen([sys.executable,'-B','-c',code,str(self.path),self.pin,str(i)],stdin=sp.PIPE,text=True,cwd=ROOT) for i in range(2)]
        for j in jobs:j.stdin.write(self.a+'\n');j.stdin.close()
        self.assertEqual(sorted(j.wait() for j in jobs),[0,9])
    def test_unknown(self):
        for n in (0,None,-1,1000001):
            self.assertEqual(rotation(n,1000000),'unknown')
if __name__=='__main__':unittest.main(verbosity=2)

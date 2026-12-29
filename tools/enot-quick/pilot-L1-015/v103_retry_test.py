"""Offline test for our retry module. No editor imports or processes."""
import ast, base64, hashlib, io, json, sys, tempfile, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'work'))
import l1_retry as retry


def directory(base, name):
    p=base/name
    p.mkdir(exist_ok=True)
    return p


class Local:
    @staticmethod
    def identity(video, captions, mode):
        assert mode=='study' and captions==retry.CAPTIONS
        return video
    validate=staticmethod(lambda x:x['key'])
    encoded=staticmethod(lambda x:json.dumps(x,sort_keys=True).encode())
    retry=staticmethod(lambda fn:fn())
    def existing(self, api, key):
        return 'a'*40,self.obj
    def publish(self, api, obj):
        self.calls+=1
        if self.obj is not None and self.obj!=obj:raise ValueError('conflict')
        self.obj=obj
        if self.drop:raise TimeoutError
        return 'a'*40


class Check(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.key='c'*64
        self.p=directory(self.base,'to-hq-v2')/(self.key+'.json')
        self.obj=dict(key=self.key,pictures=17,frames=99,cues=53)
        self.p.write_bytes(Local.encoded(self.obj))
        self.h=Local()
        self.h.drop=False
        self.h.obj=None
        self.h.calls=0
        self.problem=''
    def save(self,p,x):
        if self.problem=='receipt':raise OSError
        p.write_bytes(Local.encoded(x))
    def close(self,key):
        self.assertEqual(key,self.key)
        if self.problem=='journal':raise PermissionError
        if self.problem=='race':self.p.write_bytes(b'changed')
        if self.problem=='stop':raise SystemExit
    def run_retry(self):
        return retry.resend(self.base,self.key,None,self.h,directory,Path.is_symlink,self.save,self.close)
    def test_journal(self):
        self.problem='journal'
        a=self.run_retry()
        self.assertIn('очистка',a[3])
        self.assertEqual(a[2],self.obj)
        self.assertTrue(self.p.exists())
        self.problem=''
        self.run_retry()
        self.assertFalse(self.p.exists())
        self.assertTrue(self.run_retry()[4])
        self.assertEqual(self.h.calls,2)
    def test_receipt(self):
        self.problem='receipt'
        self.assertIn('очистка',self.run_retry()[3])
        self.assertTrue(self.p.exists())
    def test_ack_loss(self):
        self.h.drop=True
        with self.assertRaises(TimeoutError):self.run_retry()
        self.assertTrue(self.p.exists())
        self.h.drop=False
        self.assertEqual(self.run_retry()[2]['pictures'],17)
        self.assertFalse(self.p.exists())
    def test_stop(self):
        self.problem='stop'
        with self.assertRaises(SystemExit):self.run_retry()
        self.assertTrue(self.p.exists())
        self.problem=''
        self.run_retry()
        self.assertTrue(self.run_retry()[4])
    def test_changed(self):
        self.problem='race'
        self.run_retry()
        self.assertEqual(self.p.read_bytes(),b'changed')
    def test_conflict(self):
        self.h.obj=dict(self.obj,cues=57)
        with self.assertRaises(ValueError):self.run_retry()
        self.assertTrue(self.p.exists())
        self.assertEqual(self.h.obj['cues'],57)
    def test_remote_changed(self):
        self.run_retry()
        self.h.obj['pictures']=23
        with self.assertRaises(retry.PacketError):self.run_retry()
        self.assertEqual(self.h.calls,1)
    def test_empty(self):
        self.p.unlink()
        with self.assertRaises(retry.PacketError):self.run_retry()
        self.h.obj=self.obj
        self.assertIn('неизвестно',self.run_retry()[3])
        self.assertEqual(self.h.calls,0)
    def test_corrupt(self):
        for blob in [b'{',b'{}',Local.encoded(dict(self.obj,key='a'*64)),Local.encoded(self.obj)+b' ']:
            self.p.write_bytes(blob)
            with self.assertRaises(retry.PacketError):self.run_retry()
            self.assertEqual(self.p.read_bytes(),blob)
        self.assertEqual(self.h.calls,0)
    def test_build(self):
        head,data,_=(ROOT/'Enot-L1.cmd').read_text(encoding='utf8').split('"""')
        raw=base64.b64decode(''.join(data.split()),validate=True)
        digest=hashlib.sha256(raw).hexdigest()
        self.assertIn(digest,head)
        self.assertIn('app-'+digest[:16],head)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len(set(z.namelist())),20)
            for n in z.namelist():ast.parse(z.read(n))
            for n in ('quick.py','l1_retry.py'):self.assertEqual(z.read(n),(ROOT/'work'/n).read_bytes())
            s=z.read('quick.py').decode()
            self.assertLess(s.index('return retry_lesson('),s.index('for exe in '))
            self.assertIn('if send_metrics and args[3] and not retry_only:',s)
            self.assertIn('if args[1] and not retry_only:',s)
            self.assertIn(retry.CAPTIONS,z.read('engine.py').decode())
            block=s.split('def retry_lesson(')[1].split('def execute(')[0]
            for bad in ('prepare(', 'prepare_next(', 'review(', 'download(', 'book.begin(', 'publish_stats('):
                self.assertNotIn(bad,block)
            self.assertEqual(block.count("watch.emit('row'"),1)


if __name__=='__main__':unittest.main()

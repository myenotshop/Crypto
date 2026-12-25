import tempfile, time, json, unittest, subprocess, os
from pathlib import Path
import EnotHealth3 as e

class Health(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=self.root/"health.json"
        self.dest=str(self.root/"mirror.git")
        self.now=int(time.time())
        subprocess.run(["git","init","-q","--bare",self.dest],check=True)
        self.data=dict(trade_age_s=[4]*12,oi_age_s=[3]*6,oi_errors=0,gaps=[0,0],
                       free_bytes=12*1024**3,db_bytes=900*1024**2,backup_age_s=600,
                       extra="never-forward")
    def git(self,*args):
        return subprocess.check_output(["git","--git-dir",self.dest,*args]).decode().strip()
    def send(self,age=80):
        self.src.write_text(json.dumps(self.data))
        os.utime(self.src,(self.now-age,self.now-age))
        return e.publish(self.src,self.dest)
    def test_windows_git(self):
        from unittest.mock import patch, Mock
        run = subprocess.run
        calls = []
        def runner(*args, **kwargs):
            if args[0][0] == "git" and "-c" in args[0]:
                calls.append(kwargs.pop("creationflags", None))
            return run(*args, **kwargs)
        win = Mock(wraps=os)
        win.name = "nt"
        win.environ = os.environ
        with patch.object(e, "os", win), patch.object(subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True), patch.object(subprocess, "run", runner):
            self.send()
            self.assertTrue(calls and all(c==0x08000000 for c in calls))
            calls.clear()
            self.send(30)
            self.assertEqual(calls,[0x08000000]*11)
    def test_minimal(self):
        self.assertIn("OK",self.send())
        self.assertEqual(self.git("ls-tree","--name-only",e.REF),"summary.json")
        raw=self.git("show",e.REF+":summary.json")
        self.assertNotIn("never-forward",raw)
        self.assertEqual(set(json.loads(raw)),set(e.SUMMARY))
        self.assertEqual(self.git("for-each-ref","--format=%(refname)"),e.REF)
    def test_no_replay(self):
        self.send()
        self.assertIn("No newer",self.send())
        self.assertIn("No newer",self.send(240))
        self.assertIn("OK",self.send(10))
        self.assertEqual(self.git("rev-list","--count",e.REF),"2")
    def test_stale(self):
        self.assertIn("REVIEW",self.send(3600))
    def test_secret(self):
        self.data['trade_age_s'][0]="never-forward"
        self.assertIn("REVIEW",self.send())
        self.assertNotIn("never-forward",self.git("show",e.REF+":summary.json"))
    def test_gap_ids(self):
        self.data["gaps"]=[0,5]
        self.assertIn("REVIEW",self.send())
    def test_bad_source(self):
        self.data={}
        with self.assertRaises(e.Refused):
            self.send()
        self.assertFalse(self.git("for-each-ref"))
    def test_invalid_json(self):
        self.src.write_text("broken content")
        with self.assertRaises(e.Refused):
            e.publish(self.src,self.dest)
    def test_future(self):
        with self.assertRaises(e.Refused):
            self.send(-240)
    def test_wrong_branch(self):
        self.send()
        tree=self.git("mktree")
        commit=self.git("-c","user.name=QA","-c","user.email=qa@example.invalid","commit-tree",tree,"-m","unrelated")
        self.git("update-ref",e.REF,commit)
        with self.assertRaises(e.Refused):
            self.send(30)
        self.assertEqual(self.git("rev-parse",e.REF),commit)

if __name__=="__main__":
    unittest.main()

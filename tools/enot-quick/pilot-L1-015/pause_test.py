"""Offline regression tests for the editor's manual pause. No remote clients."""
import sys,threading,unittest,time,tempfile,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent/'work'))
import budget,watch,readers

class Pause(unittest.TestCase):
    def setUp(self):
        self.g=budget.Allowance(None,live=True)
        self.pool=ThreadPoolExecutor(4)
        self.addCleanup(self.pool.shutdown)
        self.addCleanup(self.g.stop)
    def parked(self,n):
        deadline=time.monotonic()+3
        while self.g.pause_state()[4]!=n and time.monotonic()<deadline:time.sleep(.005)
        self.assertEqual(self.g.pause_state()[4],n)
    def test_resume(self):
        g=self.g
        self.assertTrue(g.toggle_pause())
        jobs=[self.pool.submit(g.take,'A'),self.pool.submit(g.take,'B',True)]
        self.parked(2)
        self.assertEqual(g.used,0)
        self.assertFalse(g.toggle_pause())
        self.assertEqual(sorted(f.result(2)[0] for f in jobs),[1,2])
        self.assertEqual(g.retries,1)
        self.assertEqual(g.pause_state()[3],1)
    def test_stop(self):
        self.g.toggle_pause()
        f=self.pool.submit(self.g.take,'A')
        self.parked(1)
        self.g.stop()
        with self.assertRaises(budget.IntakeError):f.result(2)
        self.assertEqual(self.g.used,0)
    def test_spawn(self):
        pair=readers.Pair(self.g)
        self.g.toggle_pause()
        def start():
            token=readers.active_pair.set(pair)
            try:return readers.run_client('B',[sys.executable,'-I','-c','print(42)'],b'',None)
            finally:readers.active_pair.reset(token)
        f=self.pool.submit(start)
        self.parked(1)
        self.assertEqual(pair.launched['B'],0)
        self.g.toggle_pause()
        self.assertEqual(f.result(3).stdout.strip(),b'42')
        self.assertEqual(pair.launched['B'],1)
    def test_failure(self):
        pair=readers.Pair(self.g)
        self.g.toggle_pause()
        f=self.pool.submit(self.g.take,'B',False,pair.stop)
        self.parked(1)
        pair.abort('A',TimeoutError())
        with self.assertRaises(budget.IntakeError):f.result(2)
        self.assertIsNone(self.g.toggle_pause())
    def test_send(self):
        token=budget.current.set(self.g)
        self.addCleanup(budget.current.reset,token)
        self.g.toggle_pause()
        f=watch.same_job(self.pool,watch.checkpoint,True)
        self.parked(1)
        self.g.toggle_pause()
        f.result(2)
        self.assertIsNone(self.g.toggle_pause())
    def test_metrics(self):
        token=budget.current.set(self.g)
        self.addCleanup(budget.current.reset,token)
        with tempfile.TemporaryDirectory() as d:
            journal=watch.Run(Path(d)/'run.json')
            self.g.toggle_pause()
            f=watch.same_job(self.pool,watch.stage,'Разбор урока')
            self.parked(1)
            time.sleep(.03)
            self.g.toggle_pause()
            f.result(2)
            journal.flush()
            data=json.loads(journal.path.read_bytes())
            self.assertEqual(data['manual_pauses'],1)
            self.assertGreaterEqual(data['manual_pause_s'],.029)
            self.assertFalse(data['manual_pause_active'])
    def test_control(self):
        import tkinter as tk
        from tkinter import ttk
        widgets=[]
        class Item(dict):
            def __init__(self,*a,**kw):super().__init__(kw);widgets.append(self)
            def pack(self,**kw):pass
            def bind(self,*a):pass
            def configure(self,**kw):self.update(kw)
        with patch.object(ttk,'Button',Item),patch.object(ttk,'Label',Item),patch.object(ttk,'Frame',Item),patch.object(ttk,'Entry',Item):
            inter=tk.Tcl()
            with patch.object(tk,'_default_root',inter):
                refresh=budget.controls(None,None,self.g,watch.SimpleQueue())
                state=watch.State([Path('1.mp4')],True,None)
                b=next(x for x in widgets if x.get('text')=='Пауза')
                b['command']()
                refresh(state)
                self.assertEqual(b['text'],'Продолжить')
                self.assertTrue(self.g.pause_state()[0])
                b['command']()
                self.assertFalse(self.g.pause_state()[0])
                self.g.stop()
                refresh(state)
                self.assertEqual(b['state'],'disabled')
if __name__=='__main__':unittest.main()

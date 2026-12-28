from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from threading import Barrier
import unittest

from pairs import GUIDES, read_batch, summarize
from prepare import git_blob


class PairBatch(unittest.TestCase):
    def setUp(self):
        self.inputs={'AGENTS.md':b'one','ПРОЧТИ-МЕНЯ-ИИ.md':b'two','карта-проекта.md':b'three'}
        self.pin='b'*40

    def get(self,lane,d,reader,parallel=True):
        pins={name:git_blob(v) for name,v in d.items()}
        return read_batch(lane,self.pin,pins,reader,parallel)

    def test_all_three_serial_and_parallel_same_order(self):
        for lane,folder in GUIDES.items():
            data={**self.inputs,'обсуждения/'+folder+'/README.md':lane.encode()}
            gate=Barrier(4,timeout=5)
            def fetch(commit,path):
                self.assertEqual(commit,self.pin)
                gate.wait()
                return data[path]
            a=self.get(lane,data,fetch)
            b=self.get(lane,data,lambda rev,path:data[path],False)
            self.assertEqual(list(a.items()),list(b.items()))

    def test_never_fetch_forbidden_or_foreign(self):
        for lane,folder in GUIDES.items():
            for path in ['задачи.md','receipt.py','../AGENTS.md','answer.diff',
                         'обсуждения/'+folder+'/V100-ответ.md',
                         *['обсуждения/'+x+'/README.md' for x in GUIDES.values() if x!=folder]]:
                with self.assertRaises(ValueError):
                    self.get(lane,{**self.inputs,path:b'bad'},lambda *_:self.fail('read before checking'))

    def test_timeout_retry_only_affected(self):
        events=Counter()
        def fail_once(commit,path):
            events[path]+=1
            if path=='AGENTS.md' and events[path]==1:
                raise TimeoutError()
            return self.inputs[path]
        self.assertEqual(self.get('SKR5',self.inputs,fail_once),self.inputs)
        self.assertEqual(sorted(events.values()),[1,1,2])

    def test_mismatch_or_repeated_error_stops(self):
        def timeout(*args):
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            self.get('VIDEO',self.inputs,timeout)
        with self.assertRaises(ValueError):
            self.get('HM',self.inputs,lambda rev,path:b'wrong')
        with self.assertRaises(ValueError):
            read_batch('SKR5','main',{'AGENTS.md':'c'*40},lambda *_:self.fail('mutable ref'))

    def test_not_reused_on_other_run(self):
        for body in [b'old',b'new']:
            files={'AGENTS.md':body}
            self.assertEqual(self.get('SKR5',files,lambda rev,path:body),files)


class Time(unittest.TestCase):
    def setUp(self):
        self.rows=json.loads(Path(__file__).with_name('pairs.json').read_text())

    def test_observed(self):
        controls={'SKR5':(8,6064,5452,648),'HM':(10,1490,2809,277.5),'VIDEO':(10,2706,10035,401.5)}
        for lane,r in summarize(self.rows[::-1]).items():
            self.assertEqual(tuple(r[x] for x in ('cycles','reply_s','after_s','median_after_s')),controls[lane])
        self.assertEqual(set(summarize(self.rows)),set(controls))

    def test_no_partial_or_mixed_chain(self):
        for r in [self.rows[1:],self.rows[:-1],self.rows+self.rows[:1]]:
            with self.assertRaises(ValueError):
                summarize(r)
        for index,x in [(0,'HM'),(1,False),(2,'ENOT-VIDEO-ASK V068'),(3,'2026-12-01'),(4,'missing'),(5,'other')]:
            r=deepcopy(self.rows)
            r[0][index]=x
            with self.assertRaises(ValueError):
                summarize(r)

    def test_video_99_and_gap(self):
        v=[r for r in self.rows if r[0]=='VIDEO'][:3]
        for r,i in zip(v,[99,99,100]):
            r[2]=r[2].split()[0]+' V'+str(i)
            if '-ASK ' in r[2]:
                r[5]='enot-video-ask-V'+str(i)
        self.assertEqual(summarize(v)['VIDEO']['cycles'],1)
        v[-1][2]='ENOT-VIDEO-ASK V101'
        v[-1][5]='enot-video-ask-V101'
        with self.assertRaises(ValueError):
            summarize(v)

"""Offline tests. No imports from the editor. Compare our functions as source."""
from pathlib import Path
from types import SimpleNamespace
from threading import Condition, Event, Thread
from itertools import combinations, product
from collections import Counter
import ast
import unittest

def same_images(value, expected):
    # Equality alone aliases JSON true and 1, or 2.0 and 2.
    return (type(value) is list and all(type(i) is int for i in value)
            and value == expected)


def remember_failure(first, name):
    # Cancellation while waiting for a probe says nothing about that client.
    return (first['side'] == name and
            (first['code'] in ('provider_limit', 'client_version', 'client_exit', 'probe')
             or (first['stage'] == 'probe' and first['code'] == 'input_or_client')))


def start_guarded(pair, side, spawn, cancelled, count=True):
    with pair.gate.cv:
        if pair.stop.is_set():
            raise cancelled('Остановка до запуска клиента.')
        proc = spawn()
        if count:
            pair.launched[side] += 1
        return proc


def pair():
    return SimpleNamespace(gate=SimpleNamespace(cv=Condition()), stop=Event(),
                           launched=dict(A=0, B=0))


class Boundary(unittest.TestCase):
    def test_binding(self):
        root = Path(__file__).resolve().parent
        def functions(path):
            tree = ast.parse(path.read_text(encoding='utf8'))
            return {n.name: ast.dump(n) for n in tree.body if isinstance(n, ast.FunctionDef)}
        own, actual = functions(Path(__file__)), functions(root/'work'/'readers.py')
        for key in ('same_images', 'remember_failure', 'start_guarded'):
            self.assertEqual(own[key], actual[key])
        for name in ('check','review_one','run_client','review','validate'):
            self.assertIn(name,actual)

    def test_interleavings(self):
        # Worker 1 begins and fails. Worker 2 has three sequential opportunities.
        for side, middle in product('AB', ('zoom','retry')):
            before, after = Counter(), Counter()
            for positions in combinations(range(8),2):
                order = iter(('board','ok',middle,'ok','summary','ok'))
                seq = ['begin' if i==positions[0] else 'fatal' if i==positions[1]
                       else next(order) for i in range(8)]
                p, starts, saved = pair(), [], []
                before[sum(v in ('board',middle,'summary') for v in seq[positions[1]+1:])] += 1
                for i,step in enumerate(seq):
                    if step=='fatal':
                        with p.gate.cv:
                            p.stop.set()
                    elif step in ('board', middle, 'summary'):
                        try:
                            start_guarded(p,side,lambda:starts.append(i),RuntimeError)
                        except RuntimeError:
                            self.assertGreater(i,positions[1])
                    elif step=='ok' and len(saved)<len(starts):
                        saved.append(starts[len(saved)])
                after[sum(i>positions[1] for i in starts)] += 1
                self.assertEqual(saved, starts)
                self.assertEqual(len(starts),p.launched[side])
            self.assertEqual(before,{0:13,1:9,2:5,3:1})
            self.assertEqual(after,{0:28})

    def test_waiting(self):
        for side,count in product('AB',(False,True)):
            p,ready,log = pair(),Event(),[]
            def wait():
                ready.set()
                try:
                    start_guarded(p,side,lambda:log.append('start'),RuntimeError,count)
                except RuntimeError:
                    log.append('stopped')
            with p.gate.cv:
                t=Thread(target=wait)
                t.start()
                self.assertTrue(ready.wait(2))
                p.stop.set()
            t.join(2)
            self.assertEqual(log,['stopped'])
            self.assertEqual(p.launched[side],0)
            fresh=pair()
            self.assertEqual(start_guarded(fresh,side,lambda:42,RuntimeError,count),42)
            self.assertEqual(fresh.launched[side],int(count))

    def test_next_lesson(self):
        for side in 'AB':
            for code in ('provider_limit','probe','client_exit','client_version',
                         'local_io','internal','peer_cancelled','budget','input_or_client'):
                first=dict(side=side,code=code,stage='probe')
                self.assertFalse(remember_failure(first,'BA'['AB'.index(side)]))
                self.assertEqual(remember_failure(first,side),
                                 code not in ('local_io','internal','peer_cancelled','budget'))

    def test_images(self):
        for seq in ([True,2], [1,2.0], [2,1], [1], None, ['1',2]):
            self.assertFalse(same_images(seq,[1,2]))
        self.assertTrue(same_images([1,2],[1,2]))

    def test_resume_model(self):
        # Oracle for partial hits, independently of the file format.
        for side in 'AB':
            base=(side,'src','overview',(1,2))
            zoom=(side,'src','zoom',(2,))
            cache={base:'good',zoom:'damaged'}
            for key in (zoom, (side,'src','overview',(2,1)),
                        (side,'changed','overview',(1,2)),('BA'['AB'.index(side)],*base[1:])):
                self.assertNotEqual(cache.get(key),'good')
            missing=[k for k in (base,zoom) if cache.get(k)!='good']
            self.assertEqual(missing,[zoom])
            cache[zoom]='good'
            self.assertTrue(all(cache[k]=='good' for k in (base,zoom)))

    def test_delivery_model(self):
        for a,b,consent in product((None,False,True),(None,False,True),(False,True)):
            answers={s:v for s,v in zip('AB',(a,b)) if v is not None}
            send=set(answers)==set('AB') and all(answers.values())
            self.assertEqual(send,a is True and b is True)
            metric=dict(status='complete' if send else 'incomplete') if consent else {}
            self.assertEqual(bool(metric),consent)
            self.assertFalse(set(metric)-{'status'})


if __name__=='__main__':
    unittest.main()

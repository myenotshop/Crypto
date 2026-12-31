from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch as spy
import unittest
import random
import hashlib
import json
if __package__:
    from .exercise import readers,sample
    from .fast_memory import patch
else:
    from exercise import readers,sample
    from fast_memory import patch


class TestMemory(unittest.TestCase):
    def setUp(self):
        self.a,self.b,self.c,self.d=readers()

    def test_patch_pin(self):
        with self.assertRaises(ValueError):
            patch('video_memory_v2.py',' ')
        self.assertEqual(patch('else.py','other'),'other')

    def test_return_mutation_and_fresh_reads(self):
        for m in (self.c,self.d):
            key,obj=sample(m,3)
            data=m.pack(obj)
            names=[]
            def fetch(p):
                names.append(p)
                return bytearray(data[p])
            old=m.read_lesson(key,fetch)
            old['reviews']['Codex']['parts'][0]['shown'][0][0]=777
            names.clear()
            with spy.object(m,'encoded',wraps=m.encoded) as enc:
                self.assertEqual(m.read_lesson(key,fetch),obj)
                self.assertEqual(enc.call_count,0)
            self.assertCountEqual(names,list(data))

    def test_cold_and_warm_refusals(self):
        for before,after in ((self.a,self.c),(self.b,self.d)):
            key,obj=sample(before,3)
            data=before.pack(obj)
            for p in data:
                changed={**data,p:data[p]+b' '}
                for m in (before,after):
                    with self.assertRaises(ValueError):
                        m.read_lesson(key,changed.__getitem__)
                    self.assertFalse(after._pages)
            after.read_lesson(key,data.__getitem__)
            snapshot=after._pages.copy()
            for p in data:
                changed={**data,p:data[p][:-1]+b' '}
                with self.assertRaises(ValueError):
                    after.read_lesson(key,changed.__getitem__)
            self.assertEqual(snapshot,after._pages)

    def test_valid_same_id_update(self):
        for m in (self.c,self.d):
            key,obj=sample(m,4)
            data=m.pack(obj)
            m.read_lesson(key,data.__getitem__)
            obj['reviews']['Codex']['parts'][0]['rules']='Обновлённое описание'
            other=m.pack(obj)
            self.assertEqual(m.read_lesson(key,other.__getitem__),obj)
            self.assertNotEqual(m.read_lesson(key,data.__getitem__),obj)

    def test_private_even_rehashed(self):
        for before,after in ((self.a,self.c),(self.b,self.d)):
            key,obj=sample(before,3)
            data=before.pack(obj)
            after.read_lesson(key,data.__getitem__)
            kb,hq=after.paths(key)
            secret='user@example.invalid'
            if before==self.a:
                obj['reviews']['Codex']['parts'][0]['rules']=secret
                data[kb]=before.encoded(obj)
            else:
                manifest=json.loads(data[kb])
                block=json.loads(data[before.piece_path(key,manifest['chunks'][0])])
                block[0]['Codex']['rules']=secret
                raw=before.encoded(block)
                check=hashlib.sha256(raw).hexdigest()
                manifest['chunks'][0]=check
                data[kb]=before.encoded(manifest)
                data[before.piece_path(key,check)]=raw
            for m in (before,after):
                with self.assertRaises(ValueError):
                    m.read_lesson(key,data.__getitem__)
            self.assertTrue(all(secret.encode() not in raw for raw in after._pages.values()))

    def test_text_equivalence(self):
        rng=random.Random(37)
        cases=['Пример','Имя@example.invalid','Пример\u202e','/users/example','https://example.invalid',
               'password=','@','token :','\x00','',None,12,'a'*12001]
        for _ in range(1500):
            cases.append(''.join(rng.choices('ЮјЗ@ab=:.+012_ \n\x02/',k=40)))
        def ok(fn,x):
            try:
                fn(x)
                return True
            except ValueError:
                return False
        for x in cases:
            self.assertEqual(ok(self.a.clean,x),ok(self.c.clean,x))

    def test_cross_version(self):
        oldkey,obj=sample(self.c,2)
        newkey,obj2=sample(self.d,2)
        x=self.c.pack(obj)
        y=self.d.pack(obj2)
        for m,k,foreign in ((self.c,oldkey,y[self.d.paths(newkey)[0]]),
                            (self.d,newkey,x[self.c.paths(oldkey)[0]])):
            with self.assertRaises((ValueError,KeyError)):
                m.read_lesson(k,lambda path:foreign)
            self.assertFalse(m._pages)

    def test_validate_on_hits(self):
        for m in (self.c,self.d):
            key,obj=sample(m,4)
            data=m.pack(obj)
            m.read_lesson(key,data.__getitem__)
            with spy.object(m,'clean',side_effect=ValueError('reject')):
                with self.assertRaises(ValueError):
                    m.read_lesson(key,data.__getitem__)

    def test_threads_and_bound(self):
        for m in (self.c,self.d):
            fixtures=[sample(m,4,seed=i) for i in range(14)]
            inputs=[(key,obj,m.pack(obj)) for key,obj in fixtures]
            def run(i):
                k,expected,files=inputs[i%14]
                got=m.read_lesson(k,files.__getitem__)
                self.assertEqual(got,expected)
                got['reviews'].clear()
            with ThreadPoolExecutor(max_workers=8) as workers:
                list(workers.map(run,range(140)))
            self.assertLessEqual(len(m._pages),m._MAX_PAGES)
            self.assertTrue(all(type(b) is bytes for b in m._pages.values()))


if __name__=='__main__':
    unittest.main()

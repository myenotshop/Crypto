import copy
import unittest
import video_memory_v2 as vm


def fixture(n=1):
    obj=dict(schema=vm.SCHEMA,video='1'*64,captions='2'*64,frames=n*6,cues=n*2,pictures=n*2,
             status='candidate',mode='study',reviews={})
    for name in vm.AUTHORS:
        summary=dict(observations=name+' приклад 1,5%',rules='Проверить',gaps='Не видно')
        parts=[dict(first=i*6,last=i*6+5,shown=[[i*6,i*1000],[i*6+5,i*1000+210]],lines=[2*i+1,2*i+2],
                    anchors=[i*6+5],zoom=[],**summary) for i in range(n)]
        obj['reviews'][name]=dict(parts=parts,summary=summary)
    return obj


class MemoryV2(unittest.TestCase):
    def test_multiple_files(self):
        obj=fixture(120)
        for part in obj['reviews']['Claude Code']['parts']:part['observations']='абв'*900
        files=vm.pack(obj)
        self.assertGreater(len(files),3)
        self.assertEqual(obj,vm.read_lesson(vm.validate(obj),files.__getitem__))
        files[next(iter(files))]+=b'!'
        with self.assertRaises(ValueError):vm.read_lesson(vm.validate(obj),files.__getitem__)

    def test_checks(self):
        for attr,value in [('anchors',[3]),('first',1),('last',4),('lines',[2]),('rules',r'C:\folder\file'),
                           ('shown',[[0,0],[4,90]]),('zoom',[1]),('gaps','')]:
            obj=fixture(3)
            obj['reviews']['Codex']['parts'][0][attr]=value
            with self.assertRaises(ValueError):vm.pack(obj)
        for attr,value in [('status','active'),('mode','all'),('cues',0),('pictures',1)]:
            obj=fixture()
            obj[attr]=value
            with self.assertRaises(ValueError):vm.pack(obj)
        obj=fixture()
        del obj['reviews']['Claude Code']
        with self.assertRaises(ValueError):vm.pack(obj)

    def test_registry(self):
        obj=fixture()
        alt=copy.deepcopy(obj)
        alt['mode']='native'
        self.assertNotEqual(vm.validate(obj),vm.validate(alt))

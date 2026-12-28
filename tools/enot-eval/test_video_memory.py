import unittest
import video_memory as vm


def fixture():
    part=dict(first=0,last=5,shown=[[0,0],[5,210]],anchors=[5],observations='Приклад 1,5%',rules='Гипотеза',gaps='Сверить')
    return dict(schema=vm.SCHEMA,video='1'*64,captions='2'*64,frames=6,cues=2,status='candidate',
                reviews={name:dict(parts=[dict(part)],summary={field:part[field] for field in vm.FIELDS}) for name in vm.AUTHORS})


class VideoMemory(unittest.TestCase):
    def test_roundtrip(self):
        obj=fixture()
        files=vm.pack(obj)
        self.assertEqual(vm.read_lesson(vm.validate(obj),files.__getitem__),obj)
        self.assertEqual(len(files),2)
        self.assertIn('1,5%',next(iter(files.values())).decode())

    def test_broken_pair(self):
        obj=fixture()
        key=vm.validate(obj)
        files=vm.pack(obj)
        files[vm.paths(key)[1]]+=b'!'
        with self.assertRaises(ValueError):
            vm.read_lesson(key,files.__getitem__)

    def test_controls(self):
        for attr,value in [('anchors',[3]),('first',1),('last',4),('rules',r'D:\folder\file'),('gaps','')]:
            obj=fixture()
            obj['reviews']['Codex']['parts'][0][attr]=value
            with self.assertRaises(ValueError):
                vm.pack(obj)
        obj=fixture()
        del obj['reviews']['Claude Code']
        with self.assertRaises(ValueError):
            vm.pack(obj)
        obj=fixture()
        obj['status']='active'
        with self.assertRaises(ValueError):
            vm.pack(obj)

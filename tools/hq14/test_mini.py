"""Tests the generated Python payload without opening a Windows desktop or an AI client."""
from pathlib import Path
import os,unittest,tempfile,threading,zipfile,json
from unittest.mock import patch
from mini_build import build
@unittest.skipUnless(os.environ.get('L1_PACK'),'requires local L1-00.zip')
class Mini(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.base=Path(cls.tmp.name)
        cls.pack=Path(os.environ['L1_PACK']).resolve()
        build(cls.base,cls.pack)
        cls.g={'__name__':'pilot_test','__file__':str(cls.base/'Enot-L1-Pilot.cmd')}
        with zipfile.ZipFile(next(cls.base.glob('*.zip'))) as z:
            header,payload=z.read('Enot-L1-Pilot.cmd').split(b'\r\n',1)
        assert b'-x "%~f0"' in header
        exec(compile(payload,'pilot','exec'),cls.g)
        cls.img=cls.g['load'](cls.pack,threading.Event())
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_edited(self):
        out=self.base/'copy.zip'
        self.g['export_slice'](self.img,35,38,out)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(len(z.namelist()),5)
            data=json.loads(z.read('selection.json'))
            self.assertEqual([x[0] for x in data['frames_ms']],list(self.img)[35:39])
        with self.assertRaises(FileExistsError):self.g['export_slice'](self.img,0,0,out)
        with self.assertRaises(ValueError):self.g['export_slice'](self.img,2,1,out)
    def test_stopped(self):
        stop=threading.Event()
        stop.set()
        with self.assertRaises(InterruptedError):self.g['load'](self.pack,stop)
    def test_no_wrong_input(self):
        with self.assertRaises(ValueError):self.g['load'](next(self.base.glob('Enot*.zip')),threading.Event())
    def test_wrong_output_rejected(self):
        with patch.dict(self.g,{'sample':lambda ff,mode,*a:mode,'load':lambda *a:{}}):
            with self.assertRaisesRegex(ValueError,'не совпали'):
                self.g['bench'](self.pack,self.g['lookup'](self.base),threading.Event(),lambda *a:None)
    def test_detect(self):
        d=self.base/'Копия Л1'
        d.mkdir()
        self.assertIsNone(self.g['origin'](d))
        (self.base/'L1-00.zip').touch()
        self.assertEqual(self.g['origin'](d),self.base/'L1-00.zip')
    def test_calculation(self):
        result=self.g['stats']([(k,2 if k=='A' else 1) for k in self.g['ORDER']])
        self.assertEqual(result['wins'],4)
        self.assertEqual(result['change_percent'],-50)
        self.assertEqual(result['factor'],2)
        self.assertEqual(json.loads(self.g['save'](self.base,result).read_bytes()),result)
        with self.assertRaises(ValueError):self.g['stats']([('A',2),('B',1)])

"""Index checks use only synthetic paths, times and subtitles."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('course_frame_index',Path(__file__).with_name('frames.py'))
index=importlib.util.module_from_spec(spec)
spec.loader.exec_module(index)

class TestFrameIndex(unittest.TestCase):
    def test_subsecond_candidates(self):
        rows=[dict(number=i,start_ms=a,end_ms=b) for i,(a,b) in enumerate(
              [(0,1000),(1000,1270),(1250,1840),(2000,3000)],1)]
        self.assertEqual(index.link(rows,1000),[2,3])
        self.assertEqual(index.link(rows,3000),[])
        self.assertEqual(index.window('01-12-03_2.jpg'),4323000)
        with self.assertRaises(ValueError):index.window('00-60-01.jpg')

    def test_links_cover_both_candidates_and_do_not_reassign_gap(self):
        raw=('1\r\n00:00:00,800 --> 00:00:01,900\r\nОдин\r\nрядок\r\n\r\n'
             '2\r\n00:00:01,900 --> 00:00:02,300\r\nДва\r\n').encode('utf-8-sig')
        path=index.CAP+'3.2 Тест.srt'
        oid=hashlib.sha1(b'blob '+str(len(raw)).encode()+bytes(1)+raw).hexdigest()
        files={path:oid,index.PIC+'3.2 Тест/00-00-01.jpg':'a'*40,
               index.PIC+'3.2 Тест/00-00-04.jpg':'b'*40,index.CAP+'7. Тест.srt':'c'*40}
        md=index.build('d'*40,files,lambda p:raw)
        self.assertIn('#L2-L3',md)
        self.assertIn('#L7-L8',md)
        self.assertIn('Пауза в SRT',md)
        self.assertIn('- 7. Тест',md)
        with self.assertRaises(ValueError):index.build('d'*40,files,lambda p:raw+b' ')

if __name__=='__main__':unittest.main()

"""Готовые кадры и SRT: чтение времени, сохранность пикселей, отказы."""
import csv,subprocess,tempfile,unittest
from pathlib import Path
from unittest import mock
from kit import cue,png,srt
import engine,folder_plan,frames_import,resume_queue

def raw(path):return subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout

class Frames(unittest.TestCase):
    def setUp(self):
        q=mock.patch('builtins.print');q.start();self.addCleanup(q.stop)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.root=Path(d.name).resolve()
        self.d=self.root/'10.2 Лекція';self.d.mkdir()
        self.base=self.root/'base';self.base.mkdir()
        self.srt=srt([cue(1,1000,2500,'раз'),cue(2,9000,9500,'два')])
    def text(self,where=None):(where or self.d/'a.srt').write_text(self.srt,encoding='utf8')
    def test_project_names(self):
        for i,n in enumerate(('00-00-01','00-00-01_2','00-00-08')):png(self.d/(n+'.png'),i)
        self.text()
        folder,meta=frames_import.prepare(self.d,self.base)
        self.assertEqual([x['t'] for x in meta['picks']],[1.,1.,8.])
        self.assertEqual((meta['count'],meta['sampled'],meta['precision_ms']),(3,True,1000))
        self.assertEqual([c['screen'] for c in meta['cues']],[[1,1],[2,2]])
        for i,n in enumerate(('00-00-01','00-00-01_2','00-00-08')):
            self.assertEqual((folder/engine.pic(i)).read_bytes(),(self.d/(n+'.png')).read_bytes())
        self.assertIn('с точностью до секунды',meta['note'])
        # Повторный запуск берёт проверенный результат.
        with mock.patch.object(frames_import,'convert',side_effect=AssertionError):
            self.assertEqual(frames_import.prepare(self.d,self.base)[0],folder)
    def test_jpg_pixels_and_size_are_kept(self):
        for k in range(3):subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'testsrc2=s=640x360:d=1,hue=h={k*40}','-frames:v','1',str(self.d/f'00-00-0{k}-000.jpg')],check=True)
        self.text()
        folder,meta=frames_import.prepare(self.d,self.base)
        self.assertEqual(meta['precision_ms'],0)
        for k in range(3):self.assertEqual(raw(folder/engine.pic(k)),raw(self.d/f'00-00-0{k}-000.jpg'))
    def test_table_and_course_subtitles(self):
        png(self.d/'a.png',1);png(self.d/'b.png',2)
        (self.d/'frames.csv').write_text('file,time_s\nb.png,0.5\na.png,3.25\n',encoding='utf8')
        side=self.root/'курс-транскрипции';side.mkdir()
        self.text(side/'10.2 Лекція.srt')               # точка в имени папки не обрезается
        _,meta=frames_import.prepare(self.d,self.base)
        self.assertEqual([x['t'] for x in meta['picks']],[.5,3.25])
    def test_unpacked_lesson_keeps_numbers_and_source(self):
        for i in (0,7,12):png(self.d/engine.pic(i),i)
        engine.dump(self.d/'lesson.json',dict(count=13,source_sha256='c'*64,picks=[dict(i=i,t=i/2) for i in (0,7,12)]))
        self.text()
        _,meta=frames_import.prepare(self.d,self.base)
        self.assertEqual(([x['i'] for x in meta['picks']],meta['count'],meta['source_sha256']),([0,7,12],13,'c'*64))
        self.assertEqual(meta['cues'][0]['screen'],[0,0])
    def refuse(self,part):
        with self.assertRaises(engine.IntakeError) as e:frames_import.prepare(self.d,self.base)
        self.assertIn(part,str(e.exception))
        self.assertFalse(list(self.base.glob('*/*/lesson.json')))
    def test_refusals(self):
        png(self.d/'00-00-01.png',1)
        self.refuse('нужен SRT')
        self.text()
        png(self.d/'кадр.png',2);self.refuse('Нет времени в имени')
        (self.d/'кадр.png').unlink()
        png(self.d/'00-00-05.png',2,w=80);self.refuse('разного размера')
        (self.d/'00-00-05.png').write_bytes(b'x'*50);self.refuse('Не изображение')
        (self.d/'00-00-05.png').unlink()
        (self.d/'frames.csv').write_text('нет.png,1\n',encoding='utf8');self.refuse('frames.csv')
    def test_queue_item(self):
        item=frames_import.FrameSet(self.d)
        self.assertEqual(resume_queue.source(str(item)),item)
        self.assertEqual(item.path,self.d)
        for bad in ('frames:rel','frames://host/x'):
            with self.assertRaises(ValueError):resume_queue.source(bad)
        for i in range(30):png(self.d/f'00-00-{i:02}.png',i)
        self.text()
        self.assertGreater(folder_plan.quote(item,'study',lambda p:p),0)

if __name__=='__main__':unittest.main()

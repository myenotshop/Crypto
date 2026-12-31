"""Offline checks of the patched copy. No GUI, original video or installation."""
import importlib.util
import json
from pathlib import Path
from subprocess import check_output, run
import sys
import tempfile
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('collector', ROOT/'Collect.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
sha = m.cr.sha
bundle = Path(sys.argv.pop(1)) if len(sys.argv) == 2 else None
WINDOWS = {
    (274026,274155):(4566850,4569500), (294380,294509):(4906083,4908733),
    (294693,294800):(4911300,4913583), (286006,286073):(4766517,4768133),
    (384886,384941):(6414517,6415933), (385126,385228):(6418517,6420717),
    (298064,298292):(4964083,4971770), (328255,328660):(5469070,5480090)}
SINGLE = {245723:4095382,264071:4401182,298064:4967732,298292:4971532}


def frames(data):
    raw=check_output([m.tool('ffmpeg'),'-nostdin','-v','error','-i','pipe:0','-map','0:v',
                      '-vsync','0','-pix_fmt','yuv420p','-f','rawvideo','pipe:1'],input=data)
    n=80*64*3//2
    if len(raw)%n: raise ValueError('incomplete frame')
    return [sha(raw[i:i+n]) for i in range(0,len(raw),n)]


class Collector(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=tempfile.TemporaryDirectory(dir=ROOT)
        cls.addClassCleanup(cls.work.cleanup)
        cls.folder=Path(cls.work.name)
        cls.ff,cls.fp=m.tool('ffmpeg'),m.tool('ffprobe')
        if not (cls.ff and cls.fp): raise RuntimeError('Both FFmpeg and ffprobe required for independent tests')
        cls.src=cls.folder/'synthetic.mkv'
        run([cls.ff,'-v','error','-f','lavfi','-i','testsrc2=s=80x64:r=60:d=13',
             '-f','lavfi','-i','sine=f=440:r=16000:d=13','-map','0:v','-map','1:a',
             '-c:v','ffv1','-c:a','flac',cls.src],check=True)
        cls.original_frames=frames(cls.src.read_bytes())
        cls.samples={}
        for key,(x,y) in WINDOWS.items():
            offset=x-x%1000
            if key==(328255,328660): offset=5468400
            cls.samples[x,y]=(x-offset,m.extract(cls.ff,cls.src,x-offset,y-offset))
        cls.png=m.extract(cls.ff,cls.src,100)
        cls.short=m.extract(cls.ff,cls.src,12200,14500)

    def test_exact_patch_and_inventory(self):
        self.assertEqual(sha((ROOT/'Collect.py').read_bytes()),'42fb71536bc7b045f1b553f4a87fe0b4d9e433cdbe6e0afcefb2d5e5482d4d85')
        self.assertEqual(sha((ROOT/'cache_review.py').read_bytes()),'1af5f836d36e93a9556a5e72b81b90caa2e9d34b8907ba47c47d9d4b1cb8dcb4')
        self.assertIsNotNone(bundle,'Pass L1-00.zip')
        with ZipFile(bundle) as z:
            idx=json.loads(z.read('index.json'))
            self.assertEqual((idx['video'],idx['captions']),(m.cr.VIDEO,m.cr.SRT))
            hashes=idx['frame_hashes']
            self.assertEqual({n:hashes[str(n)] for n in m.HASHES},m.HASHES)
            self.assertEqual(set(m.HASHES),set(SINGLE)|{286006,286073,384886})
            for n in m.HASHES: self.assertNotIn('frames/'+m.cr.name(n),z.namelist())
            for a,b in WINDOWS:
                self.assertTrue(str(a) in hashes and str(b) in hashes)
                self.assertEqual(sum(a<int(n)<b for n in hashes),{298064:19,328255:27}.get(a,0))
                self.assertFalse(any(a<int(n)<b for n in idx['selected']))
        self.assertEqual(list(m.cr.GAPS)+list(m.SHOW),list(WINDOWS))
        self.assertEqual({k:m.window(*k) for k in WINDOWS},WINDOWS)
        self.assertEqual({k:m.window(k,None)[0] for k in m.cr.TARGETS},SINGLE)
        self.assertEqual(sum(y-x for x,y in WINDOWS.values()),31522)
        with patch.dict(m.SHOW,{(298064,298292):(4964680,4971000)}), self.assertRaises(m.cr.Invalid):
            m.window(298064,298292)

    def test_all_eight_sequences(self):
        self.assertEqual(len(self.original_frames),780)
        for (x,y),(start,raw) in self.samples.items():
            with self.subTest(start=x):
                self.assertEqual(m.coverage(self.fp,raw,y-x),'TIMES_ONLY')
                self.assertEqual(m.coverage(None,raw,y-x),'NO_PROBE')
                seq=frames(raw)
                at=[i for i in range(781-len(seq)) if seq==self.original_frames[i:i+len(seq)]]
                self.assertEqual(len(at),1)
                self.assertLessEqual(abs(at[0]*1000/60-start),17)
                self.assertLessEqual(abs((at[0]+len(seq))*1000/60-(start+y-x)),20)
                print(x,y,at[0],len(seq))

    def schedule(self,name,probe,short=False):
        def sample(_,source,start,stop):
            if stop is None: return self.png
            return self.short if short else self.samples[start,stop][1]
        def which(tool):
            return self.ff if tool=='ffmpeg' else probe
        report={}
        out=self.folder/name
        with patch.object(m,'extract',side_effect=sample),patch.object(m,'tool',side_effect=which),ZipFile(out,'x') as z:
            m.clips(self.src,m.stamp(self.src),z,report)
        items=report['media']
        self.assertEqual([tuple(r['addresses']) for r in items],list(WINDOWS)+[(k,) for k in SINGLE])
        with ZipFile(out) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len(set(z.namelist())),12)
            for row in items:
                self.assertEqual(sha(z.read(row['file'])),row['sha256'])
                if len(row['addresses'])==1: self.assertEqual(row['status'],'TIME_CANDIDATE_ONLY')
        return [(i['status'],i['timing']) for i in items[:8]]

    def test_schedule(self):
        self.assertEqual(self.schedule('full.zip',self.fp),[('DERIVED_WINDOW','TIMES_ONLY')]*8)

    def test_missing_probe(self):
        self.assertEqual(self.schedule('no_probe.zip',None),[('WINDOW_UNVERIFIED','NO_PROBE')]*8)

    def test_short_header_is_not_enough(self):
        self.assertTrue(self.short.startswith(b'\x1aE\xdf\xa3'))
        self.assertEqual(m.coverage(self.fp,self.short,2300),'CHECK_TIMES')
        self.assertEqual(self.schedule('short.zip',self.fp,True),[('WINDOW_UNVERIFIED','CHECK_TIMES')]*8)

    def test_wrong_video(self):
        with patch.object(m,'clips',side_effect=AssertionError('wrong source')):
            path,r=m.collect(src=self.src,destination=self.folder)
        with ZipFile(path) as z: self.assertEqual(z.namelist(),['report.json'])
        self.assertEqual(r['source']['status'],'NOT_VERIFIED')

    def test_changed_before_saving(self):
        temp=self.folder/'changed.mkv'
        temp.write_bytes(self.src.read_bytes())
        def change(*args):
            temp.write_bytes(b'changed')
            return self.short
        with patch.object(m,'extract',side_effect=change),ZipFile(self.folder/'changed.zip','x') as z:
            with self.assertRaises(m.cr.Invalid): m.clips(temp,m.stamp(temp),z,{})
            self.assertEqual(z.namelist(),[])

    def test_no_ffmpeg(self):
        report={}
        with patch.object(m,'tool',return_value=None),ZipFile(self.folder/'none.zip','x') as z:
            m.clips(self.src,m.stamp(self.src),z,report)
            self.assertEqual(z.namelist(),[])
        self.assertEqual(report['media'],'SKIPPED_NO_FFMPEG')


if __name__=='__main__':
    main(verbosity=2)

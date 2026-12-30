import json,os,unittest,tempfile
from evidence_gate import audit,answers,join,HERE,PARTS,Path,ZipFile,sha256
from prompt_check import digest,packets,run

class Verification(unittest.TestCase):
    def test_primary(self):
        self.assertEqual(answers(),dict(primary_agreement=18,different=['В02','В12'],exam=False))
        self.assertEqual(len(PARTS),126)

    def test_no_mixing(self):
        lo,hi,payload=next(packets(HERE.parents[1]))
        code,_=digest('A',lo,hi,payload)
        r={'detail':[payload['shots'][0][0]]}
        parent=('A',lo,hi,code,r)
        for args in [('B',lo,hi,payload),('A',lo,hi+1,payload),('A',lo,hi,dict(payload,context=[[1,'tamper']]))]:
            with self.assertRaises(ValueError):digest(*args,parent)
        with self.assertRaises(ValueError):digest('A',lo,hi,dict(payload,answer='hint'))

    def test_join(self):
        with tempfile.TemporaryDirectory() as root:
            paths=[Path(root)/f'L1-{i:02}-of-02.zip' for i in (1,2)]
            for k,s in zip(paths,[b'abc',b'de']):
                with ZipFile(k,'x') as z:z.writestr('video.bin',s)
            dst=Path(root)/'video'
            expected=sha256(b'abcde').hexdigest()
            for invalid in (paths[:1],paths[:1]*2,[]):
                with self.assertRaises(ValueError):join(invalid,dst,expected,3)
            with self.assertRaises(ValueError):join(paths,dst,'different',3)
            self.assertFalse(dst.exists())
            self.assertEqual(join(paths[::-1],dst,expected,3),expected)
            with self.assertRaises(FileExistsError):join(paths,dst,expected,3)
            self.assertEqual(dst.read_bytes(),b'abcde')

    @unittest.skipUnless(os.getenv('L1_ARCHIVE'),'Private archive required')
    def test_all(self):
        path=os.environ['L1_ARCHIVE']
        self.assertEqual(run(path),json.loads((HERE/'prompt_result.json').read_bytes()))
        self.assertEqual(dict(audit(path),practice=answers()),json.loads((HERE/'coverage.json').read_bytes()))

class Followup(unittest.TestCase):
    def test_overlap(self):
        from overlap import estimates
        sim=estimates()
        self.assertEqual(sim,json.loads((HERE/'overlap.json').read_bytes()))
        self.assertGreater(sim['cases'][-4]['margin_s'],0)
        self.assertLess(sim['cases'][-3]['margin_s'],0)
        self.assertFalse(sim['release'])

    def test_receipts(self):
        # Minimal mock signatures only. This does not prove a decoded image or audio track.
        from evidence_gate import check_pack,source,map_parts
        m,p,c,*_=source(HERE.parents[1])
        _,shown,_=map_parts(p,m,c)
        samples=6860*16000
        audio=b'fLaC'+bytes(14)+((16000<<44)+samples).to_bytes(8,'big')
        img=b'\x89PNG\r\n\x1a\n'
        hashes={i:sha256(img).hexdigest() for t,i,_ in shown}
        info=dict(video=m['video'],captions=m['captions'],selected=PARTS,frame_hashes=hashes,rate=16000,channels=1,audio_samples=samples)
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'test.zip'
            def make(data):
                with ZipFile(f,'w') as z:
                    z.writestr('index.json',json.dumps(data))
                    z.writestr('audio.flac',audio)
                    for i in PARTS:z.writestr('frames/f%08d.png'%i,img)
            make(info)
            self.assertFalse(check_pack(f)['approved'])
            for case in (dict(info,selected={}),dict(info,video='other'),dict(info,rate=8000),dict(info,frame_hashes={**hashes,min(PARTS):'0'*64})):
                make(case)
                with self.assertRaises(ValueError):check_pack(f)

class Ties(unittest.TestCase):
    def test_adjacent_equal(self):
        from equal import ties
        facts=ties()
        self.assertEqual((facts['points'],facts['adjacent_equal'],facts['affected']),(22,15,7))
        self.assertEqual(facts,json.loads((HERE/'ties.json').read_bytes()))

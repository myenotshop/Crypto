"""Synthetic loss regression. No real lessons, audio devices or ASR."""
from pathlib import Path
import json
import math
import subprocess
import tempfile
import unittest
import wave
import struct
import review
import verify


def amplitude(path, frequency):
    with wave.open(str(path),'rb') as f:
        sr=f.getframerate()
        f.setpos(sr//2)
        x=struct.unpack('<%dh'%sr,f.readframes(sr))
    return abs(sum(a*math.sin(2*math.pi*frequency*i/sr) for i,a in enumerate(x)))*2/sr


class Stereo(unittest.TestCase):
    def probe(self, mode):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src=root/'tones.mp4'
            music='0.18*sin(2*PI*300*t)'
            tone='0.08*sin(2*PI*900*t)*between(t,0.4,1.6)'
            right={'mask':music+'-'+tone, 'identical':music+'+'+tone,
                   'left_only':music}[mode]
            subprocess.run(['ffmpeg','-v','error','-n','-f','lavfi','-i',
                'color=blue:s=160x90:r=10:d=2','-f','lavfi','-i',
                f"aevalsrc='{music}+{tone}|{right}':s=16000:d=2",
                '-c:v','libx264','-pix_fmt','yuv420p','-c:a','alac',str(src)],check=True)
            ready=review.build(src,root)
            verify.verify(ready,src)
            sound=ready/'A'/'speech'
            data=json.loads((sound/'result.json').read_text(encoding='utf8'))
            amps=[round(amplitude(sound/(n+'.wav'),900)) for n in ('left','right','sound')]
            print(mode,amps, data['sound']['separate_review'])
            self.assertGreater(amplitude(sound/'sound.wav',300),4000)
            self.assertGreater(amps[0],2400)
            if mode=='mask':
                self.assertLess(amps[2],4)
                self.assertTrue(any(a<=.5 and b>=1.5 for a,b in data['sound']['separate_review']))
                self.assertEqual(data['asr'],'model_missing')
            elif mode=='identical':
                self.assertGreater(amps[2],2400)
                self.assertEqual(data['sound']['separate_review'],[])
            else:
                self.assertTrue(any(a<=.5 and b>=1.5 for a,b in data['sound']['separate_review']))

    def test_mask(self):
        self.probe('mask')

    def test_identical(self):
        self.probe('identical')

    def test_one_side(self):
        self.probe('left_only')


if __name__=='__main__':
    unittest.main()

"""Verify the teacher's cuts locally. Outputs hashes to stdout, optional WAV to a new local folder."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import wave
import zipfile
from pathlib import Path

cuts = (
    ('1009', 3184000, 3207000),
    ('1777-1779', 5346000, 5366000),
    ('1777-repeat', 5351000, 5366500),
    ('example', 5469000, 5480000),
    ('example-repeat', 5470000, 5489000),
    ('1830', 5518000, 5535000),
    ('1830-repeat', 5522500, 5526500),
    ('1833-1838', 5530000, 5545000),
    ('1839-1844', 5543000, 5559000),
    ('1843-only', 5552370, 5555210),
    ('1843-tail', 5555210, 5557700),
    ('1844-context', 5554000, 5569000),
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check(ok, label):
    if not ok:
        raise ValueError(label)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('captions',type=Path)
    p.add_argument('--local-wav',type=Path)
    opt=p.parse_args()
    with zipfile.ZipFile(opt.archive) as z:
        meta=json.loads(z.read('index.json'))
        audio=z.read('audio.flac')
        check(sha(audio)=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
        check(meta['captions']=='c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c','expected captions')
        data=opt.captions.read_bytes()
        variants=(data,data.rstrip(b'\n')+b'\n\n')
        check(any(sha(v)==meta['captions'] for v in variants),'caption hash')
        check((meta['audio_samples'],meta['rate'],meta['channels'])==(109763243,16000,1),'audio format')
        idx={int(k) for k in meta['frame_hashes'] if 328255<=int(k)<=328660}
        pics={int(m.group(1)) for n in z.namelist() if (m:=re.fullmatch(r'frames/f(\d+)\.png',n))}
        check(len(idx)==29 and not any(328255<=i<=328660 for i in pics),'picture inventory')
        check(pics==set(map(int,meta['selected'])) and len(pics)==398,'selected')
    if opt.local_wav:
        opt.local_wav.mkdir(parents=True,exist_ok=False)
    print('label\tstart_ms\tend_ms_exclusive\tpcm_sha256')
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'audio.flac'
        src.write_bytes(audio)
        for label,start,end in cuts:
            raw=subprocess.check_output(['ffmpeg','-v','error','-ss',f'{start/1000:.3f}','-i',str(src),
                '-t',f'{(end-start)/1000:.3f}','-ac','1','-ar','16000','-f','s16le','-'])
            check(len(raw)==32*(end-start),label)
            print(f'{label}\t{start}\t{end}\t{sha(raw)}')
            if opt.local_wav:
                with wave.open(str(opt.local_wav/(label+'.wav')),'wb') as w:
                    w.setparams((1,2,16000,0,'NONE',''))
                    w.writeframes(raw)

if __name__=='__main__':
    main()

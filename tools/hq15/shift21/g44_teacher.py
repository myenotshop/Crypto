"""Teacher-only checks on saved L1 copies. Python 3, Pillow and FFmpeg.
Usage: python -B g44_teacher.py L1-00.zip L1-evidence.zip source.srt
Nothing is extracted or written. No speech recognition or market simulations.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from zipfile import ZipFile
from PIL import Image

IDS = (154281,157364,260796,270735,270811,285831,285989,286604,286805,288011,
       290072,290073,293369,293892,294361,294509,294693,294800,295210,295615,
       295854,295880,303211,328255,355447,378500,378521,378590,384566,384885)


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def ms(stamp):
    h,m,s,t = map(int, re.split('[:,]', stamp))
    return ((h*60+m)*60+s)*1000+t


def frames(z, e, src):
    d = json.loads(z.read('index.json'))
    other = json.loads(e.read('index.json'))
    # The Git copy has one terminal LF. The copy recorded in 00 has two.
    check(sha256((src.rstrip('\n')+'\n\n').encode()).hexdigest() == d['captions'], 'SRT')
    limits = {}
    for i,chunk in enumerate(src.strip().split('\n\n'), 1):
        n, span, _ = chunk.split('\n', 2)
        check(i == int(n), n)
        limits[i] = tuple(map(ms, span.split(' --> ')))
    check(len(limits)==2324, 'count')

    def row(n,t):
        ix = [i for i,(a,b) in limits.items() if a<=t<b]
        print(n,t,','.join(map(str,ix)) or '-')

    for n in sorted((*IDS,355824)):
        name = f'frames/f{n:08}.png'
        times = set()
        for arc,lookup in ((z,d['selected']),(e,other['selected_ms'])):
            if str(n) not in lookup:
                check(name not in arc.namelist(), name)
                continue
            raw = arc.read(name)
            check(sha256(raw).hexdigest()==d['frame_hashes'][str(n)],n)
            im = Image.open(BytesIO(raw)).convert('RGB')
            check(im.size==(2560,1376), n)
            times.add(lookup[str(n)])
        if n==355824:
            check(not times and str(n) in d['frame_hashes'], n)
            t = (n*1000+30)//60
            check(t==limits[1987][1]==limits[1988][0]-100,t)
            row('355824*',t)
            continue
        check(len(times)==1,n)
        t = times.pop()
        check(t==(n*1000+30)//60,n)
        row(n,t)
        # Fixed samples inside known chart regions. No extrapolation to other frames.
        if n in (290072,290073):
            check([(im.getpixel(p)[0]//10) for p in
                   ((1301,832),(1316,759),(1331,664),(1347,644),(1363,670))]
                  ==[15,22,22,15,15],n)
            reds=[im.getpixel((1378,y))[0] for y in range(544,688)]
            check(all(x==(237 if n==290072 else 225) for x in reds),n)
        if n in (294693,294800):
            for x,y in ((1357,650),(1368,683)):
                check(145<=im.getpixel((x,y))[0]<=159,n)
            reds=[im.getpixel((1379,y))[0] for y in range(698,817)]
            check(all(x==(237 if n==294693 else 152) for x in reds),n)
    return d['audio_samples']


def sound(z,count):
    flac=z.read('audio.flac')
    check(sha256(flac).hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','FLAC')
    pcm=subprocess.run(['ffmpeg','-loglevel','error','-i','pipe:0','-ac','1','-ar','16000',
                        '-f','s16le','pipe:1'],input=flac,capture_output=True,check=True).stdout
    check(len(pcm)==count*2,'PCM')
    for a,b in ((4831140,4834533),(4834533,4834550),(4834550,4835150),(4835150,4836010)):
        window = pcm[a*32:b*32]
        peak = max(abs(v[0]) for v in struct.iter_unpack('<h',window))
        print(a,b,peak,sha256(window).hexdigest()[:16])
        if a in (4834533,4834550):
            check(peak<100,'quiet')
        else:
            check(peak>10000,'speech')


if __name__=='__main__':
    with ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as e:
        samples=frames(z,e,Path(sys.argv[3]).read_text(encoding='utf-8-sig'))
        sound(z,samples)

"""Rebuild two instructor boards locally, in memory. No output images or model calls."""
import sys, io, subprocess
from zipfile import ZipFile
from PIL import Image
import numpy as np
from cut_check import records, require, sha
from one_view import reviewer_view
from sequence import track

# Boards in readers.py (ee24a1d7). Reproduce the filter but pipe its sole PNG back.
VF='scale=768:432:force_original_aspect_ratio=decrease,pad=768:432:(ow-iw)/2:(oh-ih)/2,setsar=1,tile=2x2'
def render(payload):
    result=subprocess.run(['ffmpeg','-nostdin','-v','error','-f','image2pipe','-c:v','png','-i','pipe:0',
        '-vf',VF,'-fps_mode','passthrough','-threads','2','-compression_level','2',
        '-f','image2pipe','-c:v','png','pipe:1'],input=payload,timeout=60,capture_output=True,check=True)
    with Image.open(io.BytesIO(result.stdout)) as im:
        require(im.size==(1536,864),'sheet dimensions')
        return np.asarray(im.convert('RGB')),result.stdout

def split(a):
    return [a[y:y+432,x:x+768] for y in (0,432) for x in (0,768)]

def state(n,pixels):
    if n>=270000:
        return track(np.asarray(pixels.convert('L')))[1]
    rgb=np.asarray(pixels,dtype=int)
    ink=(rgb[774:784,:,0]-rgb[774:784,:,1])>48
    require(ink[:,1516:1527].any(),'first crossing')
    return 'два пересечения' if ink[:,1582:1597].any() else 'одно пересечение'

def main(pack,extra):
    with ZipFile(pack) as z,ZipFile(extra) as e:
        _,groups,shown,address,times,_,saved,hashes=records(z,e)
        all4=[p[j:j+4] for p in shown for j in range(0,len(p)-3,4) if all(n in saved for n in p[j:j+4])]
        print('complete groups of four available',len(all4),file=sys.stderr)
        require(len(all4)==39,'coverage')
        def fetch(n):
            name='frames/f%08d.png'%n
            data=(z if '0' in saved[n][1] else e).read(name)
            require(sha(data)==hashes[str(n)],'source')
            return data
        print('часть','лист','ячейка','№','кадр','мс','состояние','после_границы',sep='\t')
        for part,page,cue,limit,end,before,after in [
            (197,5,1246,232457,232559,'два пересечения','одно пересечение'),
            (253,3,1509,274026,274155,'ТТСС..','ТТССТС')]:
            ids=shown[part-1][4*(page-1):4*page]
            require(ids in all4 and ids[2:]==[limit,end],'positions')
            inputs=list(map(fetch,ids))
            board,png=render(b''.join(inputs))
            tiles=split(board)
            # Substitute only the last cell. No claim of reconstructing the archived board bytes.
            ctrl,_=render(b''.join(inputs[:3]+[inputs[2]]))
            require([not np.array_equal(a,b) for a,b in zip(tiles,split(ctrl))]==[False]*3+[True],'last cell')
            require(np.array_equal(tiles[2],split(ctrl)[3]),'order of cells')
            for j,(n,data) in enumerate(zip(ids,inputs)):
                c=next(i for i,ns in groups.items() if n in ns)
                with Image.open(io.BytesIO(data)) as im:
                    meaning=state(n,im)
                require(meaning==(before if j<3 else after) and (c<=cue)==(j<3),'change')
                print(*address[n],c,n,times[n],meaning,int(n>limit),sep='\t')
            calls=[]
            def read(i):
                calls.append(i)
                return fetch(i)
            view=reviewer_view(cue,limit,read)
            raw=view(limit)
            require(calls==[limit] and state(limit,Image.frombytes('RGB',(2560,1376),raw))==before,'output')
            for fn in [lambda:view(end),lambda:reviewer_view(cue,limit,lambda _:png)(limit),
                       lambda:reviewer_view(cue,limit,lambda _:inputs[3])(limit)]:
                try:fn()
                except ValueError:continue
                raise ValueError('negative')
            require(calls==[limit],'extra reads')
        print('two sheets reproduced, two accepted boundaries, six rejected inputs',file=sys.stderr)
if __name__=='__main__': main(*sys.argv[1:])

"""Offline A/B test. Never imports editor or model clients. Uses only known pilot PNGs."""
import hashlib,json,statistics,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
pilot=json.loads(Path(__file__).with_name('pilot_input.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def trial(file,paired=False):
    groups=[]
    with zipfile.ZipFile(file) as z:
        index=json.loads(z.read('index.json'))
        for p in pilot:
            data=[]
            for i,t in p['frames']:
                b=z.read('frames/f%08d.png'%i)
                if sha(b)!=index['frame_hashes'][str(i)]:raise ValueError(i)
                data.append(b)
            groups.append(data)
    if list(map(len,groups))!=[37,48,41]:raise ValueError('pilot')
    ff='ffmpeg -nostdin -v error -xerror -f image2pipe -c:v png -i pipe:0 -vf scale=768:432:force_original_aspect_ratio=decrease,pad=768:432:(ow-iw)/2:(oh-ih)/2,setsar=1,tile=2x2 -fps_mode passthrough -threads 2 -compression_level 2 sheet%03d.png'.split()
    def render(pair):
        variant,group=pair
        with tempfile.TemporaryDirectory() as d:
            if variant in ('serial','stock2'):
                with tempfile.TemporaryFile(dir=d) as stream:
                    for b in group:stream.write(b)
                    stream.seek(0)
                    subprocess.run(ff,cwd=d,stdin=stream,check=True,timeout=90)
            else:
                cmd=ff[:4]+['-threads','2','-filter_threads','1']+ff[4:]
                subprocess.run(cmd,cwd=d,input=b''.join(group),check=True,timeout=90)
            files=sorted(Path(d).glob('sheet*.png'))
            if len(files)!=(len(group)+3)//4:raise ValueError('count')
            return [sha(f.read_bytes()) for f in files]
    times={'stock2':[],'pipe3':[]} if paired else {'serial':[],'pipe':[],'pipe3':[]}
    ref=None
    orders=(('serial','pipe','pipe3'),('pipe3','serial','pipe'),('pipe','pipe3','serial'))
    if paired:orders=(('stock2','pipe3'),('pipe3','stock2'))*2
    for order in orders:
        for variant in order:
            start=time.perf_counter()
            tasks=[(variant,g) for g in groups]
            if variant in ('pipe3','stock2'):
                with ThreadPoolExecutor(3 if variant=='pipe3' else 2) as pool:out=list(pool.map(render,tasks))
            else:out=list(map(render,tasks))
            times[variant].append(round(time.perf_counter()-start,4))
            if ref is None:ref=out
            if ref!=out:raise ValueError('byte mismatch: '+variant)
    return dict(editor=False,model_calls=0,frames=sum(map(len,groups)),sheets=sum(map(len,ref)),
                version=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0],
                identical=True,ordered_digest=sha(json.dumps(ref).encode()),runs_s=times,
                median_s={k:statistics.median(v) for k,v in times.items()})
if __name__=='__main__':print(json.dumps(trial(sys.argv[1], '--paired' in sys.argv[2:]),indent=2))

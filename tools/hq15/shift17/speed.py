"""Compare independent ffmpeg seeks to one decode per group. No media output on disk."""
import subprocess,csv,sys,hashlib,statistics,time
from pathlib import Path
base=Path(__file__).resolve().parent.parent
rate=16000
end=109763243
def decode(path,start,stop):
    assert 0<=start<stop<=end
    data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',f'{start/rate:.7f}','-i',str(path),'-t',f'{(stop-start)/rate:.7f}','-f','s16le','-'])
    if len(data)!=2*(stop-start):raise ValueError('sample count')
    return data
def fetch(path,requests,group=True):
    batches=[]
    for key,a,b in sorted(requests,key=lambda v:v[1]):
        if group and batches and a-batches[-1][1]<=rate*5 and b-batches[-1][0]<=rate*90:
            batches[-1][1]=max(b,batches[-1][1])
            batches[-1][2].append((key,a,b))
        else:batches.append([a,b,[(key,a,b)]])
    for lo,hi,items in batches:
        data=decode(path,lo,hi)
        for k,a,b in items:
            yield k,data[2*(a-lo):2*(b-lo)],lo,hi
def bench(path):
    if not __debug__:raise RuntimeError('assertions required')
    with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'
    rows=list(csv.DictReader((base/'in00/gaps.tsv').read_text().splitlines(),delimiter='\t'))
    ids=list(range(100))+[1134,1483,1518,1589,1808,1873,1949,2039,2055,2140,2274,2288,2324]
    requests=[(k,max(0,int(rows[k]['start_sample'])-32000),min(end,int(rows[k]['end_exclusive'])+32000)) for k in ids]
    stats={True:[],False:[]}
    print(subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0])
    print('113 windows, first 100 boundaries including 0, previous 12, final edge; prechecked FLAC; PCM16 16kHz')
    reference=None
    for group in (False,True,True,False,False,True):
        start=time.perf_counter()
        calls=set();actual={}
        for k,pcm,a,b in fetch(path,requests,group):
            calls.add((a,b))
            assert k not in actual
            actual[k]=pcm
        elapsed=time.perf_counter()-start
        assert list(actual)==ids
        if reference is None:reference=actual
        assert reference==actual
        stats[group].append(elapsed)
        print('grouped' if group else 'separate',len(calls),'decodes',round(elapsed,4),'sec',len(actual),'exact')
    a,b=[statistics.median(stats[k]) for k in (False,True)]
    print('median',round(a,4),round(b,4),'ratio',round(a/b,2),'saved_s',round(a-b,3))
    print('extraction only, not model runtime, comprehension or end-to-end speed')
if __name__=='__main__':bench(Path(sys.argv[1]))

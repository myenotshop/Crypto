"""Replay only local validation over real archived responses with/without memoized parsing."""
from pathlib import Path
import hashlib,json,sys,time,zipfile,statistics,copy
if not __debug__:raise RuntimeError()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def wire(row):return json.dumps(row,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def seal(blob):
    row=json.loads(blob)
    if sha(wire(row['reply']))!=row['output']:raise ValueError()
    return (row['side'],row['label'],row['input'],tuple(row['images']),row['output'])
with open(sys.argv[1],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
with zipfile.ZipFile(sys.argv[1]) as z:
    blobs=[wire(row) for side in 'AB' for row in json.loads(z.read('notes/'+side+'.json'))]
assert len(blobs)==1507
# Trusted initial manifest, held separately. Bytes and tuples only. No answer delivery.
manifest=tuple(map(sha,blobs))
expected=tuple(map(seal,blobs))
def check(seq,memo):
    if len(seq)!=len(manifest):raise ValueError()
    out=[]
    for i,blob in enumerate(seq):
        if type(blob)!=bytes or sha(blob)!=manifest[i]:raise ValueError()
        item=seal(blob) if memo is None else memo[i]
        if item!=expected[i]:raise ValueError()
        out.append(item)
    return tuple(out)
cache=check(blobs,None)
times=[[],[]]
for mode in [0,1,1,0]*3:
    start=time.perf_counter_ns()
    got=check(blobs,cache if mode else None)
    times[mode].append((time.perf_counter_ns()-start)/1e6)
    assert got==expected
for i in range(len(blobs)):
    edited=blobs[i]+b' '
    if sha(edited)==manifest[i]:raise AssertionError()
def reject(case,memo):
    try:check(case,memo)
    except ValueError:return
    raise AssertionError()
for memo in [None,cache]:
    reject(blobs[:-1],memo)
    reject(blobs+blobs[-1:],memo)
    for i in [0,1,377,754,755,1506]:
        row=json.loads(blobs[i])
        row['reply']['rules']='different'
        row['output']=sha(wire(row['reply']))
        sample=blobs.copy()
        sample[i]=wire(row)
        reject(sample,memo)
        sample[i]=blobs[i-1]
        reject(sample,memo)
reject(blobs,cache[1:]+cache[:1])
print('1507 frozen entries, normalized bytes',sum(map(len,blobs)),'6 pairs AB BA AB BA AB BA')
for label,t in zip(('parse and verify','digest and reuse verified tuple'),times):
    print(label,'ms median',round(statistics.median(t),3),'range',round(min(t),3),round(max(t),3))
print('same ordered identities, 28 full checks with corruption plus 1 rotated memo rejected')
print('warm memory only, preverified manifest, excludes I/O, model and grading; no cache used for inference')

"""Same materialized result on both paths. Offline immutable bytes, caller receives independent mutable records."""
import gc,sys,json,hashlib,statistics,time,zipfile,copy
if not __debug__:raise RuntimeError()
def sha(x):return hashlib.sha256(x).hexdigest()
def wire(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
with open(sys.argv[1],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
with zipfile.ZipFile(sys.argv[1]) as z:
    parts=tuple(wire(row) for s in 'AB' for row in json.loads(z.read('notes/'+s+'.json')))
assert len(parts)==1507
def check(data):
    r=json.loads(data)
    if sha(wire(r['reply']))!=r['output']:raise ValueError()
    return r
def build(parts):
    full=tuple(check(b) for b in parts)
    return tuple(sha(b) for b in parts),full
start=time.perf_counter_ns()
manifest,canonical=build(parts)
build_ms=(time.perf_counter_ns()-start)/1e6
def read(inputs,mode):
    if len(inputs)!=len(manifest):raise ValueError()
    out=[]
    for j,b in enumerate(inputs):
        if type(b)!=bytes or sha(b)!=manifest[j]:raise ValueError()
        if mode=='verify':r=check(b)
        elif mode=='parse':r=json.loads(b)
        elif mode=='clone':r=copy.deepcopy(canonical[j])
        else:raise ValueError()
        out.append(r)
    return tuple(out)
def measure(mode):
    gc.collect()
    start=time.perf_counter_ns()
    result=read(parts,mode)
    elapsed=(time.perf_counter_ns()-start)/1e6
    assert result==canonical
    result[0]['reply']['gaps']='edited'
    result[0]['images'].append(-1)
    assert wire(canonical[0])==parts[0]
    return elapsed
times={m:[] for m in ['verify','parse','clone']}
import itertools
for order in itertools.permutations(times):
    for m in order:times[m].append(measure(m))
for m,samples in times.items():
    n=0
    for i in (0,377,753,754,1506):
        row=json.loads(parts[i]);row['reply']['gaps']='edited';row['output']=sha(wire(row['reply']))
        for bad in [parts[i-1],wire(row),bytearray(parts[i])]:
            try:read(parts[:i]+(bad,)+parts[i+1:],m)
            except ValueError:n+=1
            else:raise AssertionError()
    print(m,'median ms',round(statistics.median(samples),2),'range',round(min(samples),2),round(max(samples),2),'rejected',n)
print('setup once ms',round(build_ms,2),'1507 full rows; order and nested fields equal. Copies independent from trusted in-process reference.')
print('6 permutations. Warm bytes only, no IO included. No permission to skip initial verification or use prior model output.')

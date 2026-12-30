"""Two-pass local file experiment over *archival copies*. No reader, delivery or external call."""
from pathlib import Path
import io,os,contextlib,copy,tempfile,json,random,itertools,runpy,time,statistics,gc
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    module=runpy.run_path(str(Path(__file__).with_name('exact_window.py')))
from bundle import digest,encode,Incomplete
ref=module['e']['ref']
keys=[k for s in 'AB' for i in range(1,379) for k in module['e']['address'](ref,s,i)]
assert len(keys)==len(set(keys))==len(ref)==1507
def full(raw):
    obj=json.loads(raw)
    if digest(encode(obj['reply']))!=obj['output']:raise Incomplete()
    return obj
def timed(fn,*args):
    start=time.perf_counter_ns()
    value=fn(*args)
    return (time.perf_counter_ns()-start)/1e6,value
def run(root):
    paths={k:root/(k[0]+'-'+k[1]+'.json') for k in keys}
    for k,p in paths.items():p.write_bytes(ref[k])
    def readback():
        batch={}
        for k,p in paths.items():
            actual=p.read_bytes()
            if actual!=ref[k]:raise Incomplete()
            batch[k]=actual
        return batch
    def verify():
        return {k:full(v) for k,v in readback().items()}
    setup,cache=timed(verify)
    def parse():return {k:json.loads(v) for k,v in readback().items()}
    def clone():
        fresh=readback()
        return {k:copy.deepcopy(cache[k]) for k in fresh}
    def snapshot():
        # No disk comparison here, consume only the already verified in-memory generation.
        return {k:copy.deepcopy(cache[k]) for k in keys}
    fns=[verify,parse,clone,snapshot]
    def measure(fn):
        gc.collect()
        ms,record=timed(fn)
        assert record==cache and list(record)==keys
        for key in keys[::187]:
            record[key]['images'].append(-1)
            record[key]['reply']['gaps']='modified'
            assert encode(cache[key])==ref[key]
        return ms
    print('canonical temporary files and bytes',len(keys),sum(map(len,ref.values())))
    print('first checked pass ms (excludes preparation of the archive)',round(setup,3))
    rnd=random.Random(20261231)
    orders=list(itertools.permutations(fns))
    rnd.shuffle(orders)
    metrics={fn:[] for fn in fns}
    for order in orders[:8]:
        for fn in order:metrics[fn].append(measure(fn))
    for fn,values in metrics.items():
        print(fn.__name__,'ms min median max',*[round(x,3) for x in (min(values),statistics.median(values),max(values))])
    # Simulate a replacement with valid internal output checksum and same size/mtime.
    rejected=0
    for key in [keys[0],keys[1],keys[375],keys[753],keys[754],keys[-1]]:
        path=paths[key]
        stat=path.stat()
        previous=ref[key]
        row=json.loads(previous)
        words=row['reply']['gaps']
        index=next(i for i,ch in enumerate(words) if 'а'<=ch<='я')
        row['reply']['gaps']=words[:index]+('я' if words[index]!='я' else 'а')+words[index+1:]
        row['output']=digest(encode(row['reply']))
        alternative=encode(row)
        assert len(alternative)==len(previous) and alternative!=previous and full(alternative)==row
        tmp=root/'replacement'
        tmp.write_bytes(alternative)
        os.utime(tmp,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        os.replace(tmp,path)
        assert (path.stat().st_size,path.stat().st_mtime_ns)==(stat.st_size,stat.st_mtime_ns)
        for fn in [verify,parse,clone]:
            try:fn()
            except Incomplete:rejected+=1
            else:raise AssertionError()
        assert encode(snapshot()[key])==previous and previous!=path.read_bytes()
        path.write_bytes(previous)
    assert rejected==18 and verify()==cache
    print('same size, same mtime, updated internal checksum; fresh reads rejected',rejected)
    print('frozen pass deliberately returns old data in 6/6 replacements; cannot claim current disk state')
    print('Warm local files only. No request construction, upper summaries, model time or Windows measurements.')
with tempfile.TemporaryDirectory() as tmp:run(Path(tmp))

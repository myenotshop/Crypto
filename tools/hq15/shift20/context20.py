"""L1 sidecar for known hazards. Preserve every original target; attach context before reading.
Never transmit the local review key. Do not substitute this check for independent judgement.
"""
import csv,hashlib,io,json,re,sys,zipfile
from pathlib import Path
if not __debug__:raise RuntimeError("requires checks")
here=Path(__file__).resolve().parent
raw=(here.parent/'school79/timeline.tsv').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65'
rows=list(csv.DictReader(io.StringIO(raw.decode()),delimiter='\t'))
# Fixed windows, chosen manually. Other passages are not declared safe.
zones=[(615,618),(619,634),(733,757),(758,773),(774,808)]
def expand(a,b):
    if type(a)!=int or type(b)!=int or not 1<=a<=b<=len(rows):raise ValueError('bad target')
    spans=[(x,y) for x,y in zones if a<=y and b>=x]+[(a,b)]
    return min(x for x,y in spans),max(y for x,y in spans)
def packet(a,b):
    x,y=expand(a,b)
    return (a,b),tuple((int(r['cue']),int(r['start_ms']),int(r['end_ms'])) for r in rows[x-1:y])
def check(a,b,p):
    if p!=packet(a,b):raise ValueError('changed context or target')
def invalid(a,b,p):
    try:check(a,b,p)
    except ValueError:return
    raise AssertionError('lost address not detected')
def test():
    cases=0
    for x,y in zones:
        for n in range(x,y+1):
            t,v=packet(n,n)
            assert t==(n,n) and [r[0] for r in v]==list(range(x,y+1))
            check(n,n,(t,v))
            for i in range(len(v)):
                invalid(n,n,(t,v[:i]+v[i+1:]))
                cases+=1
            invalid(n,n,(t,v[::-1]))
            invalid(n,n,((n+1,n+1),v))
    assert expand(617,624)==(615,634) and expand(733,746)==(733,757)
    assert expand(782,782)==expand(796,796)==(774,808)
    assert expand(766,780)==(758,808)
    print('5 manually marked contexts,',sum(y-x+1 for x,y in zones),'single-cue targets, rejected missing addresses',cases)
    print('617 maps to 615..618; 624 to 619..634; 782 and 796 to 774..808')
    print('No model execution. Other addresses not assessed. Readings still open.')
def archive(path):
    with open(path,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
    with zipfile.ZipFile(path) as z:
        for lane in 'AB':
            data={v['label']:v for v in json.loads(z.read('notes/'+lane+'.json'))}
            for stage in ('part','zoom'):
                for cue,n in ((617,79),(782,115),(796,119)):
                    item=data[f'{stage}-{n}']
                    assert item['side']==lane
                    r=item['reply']
                    assert r['first']*1000<=int(rows[cue-1]['start_ms'])*60<(r['last']+1)*1000
                    print(lane,stage,n,'cue',cue,'number 97 in observations',bool(re.search(r'\b97\b',r['observations'])),'review manually')
if __name__=='__main__':
    test()
    if len(sys.argv)>1:archive(sys.argv[1])

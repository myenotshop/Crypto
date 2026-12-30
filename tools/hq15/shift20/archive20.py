"""Read-only experiment on the two original review caches. Do not request new model output."""
import collections,hashlib,itertools,json,sys,zipfile,copy,difflib,re
if not __debug__:raise RuntimeError('requires checks')
def encoded(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def sha(o):return hashlib.sha256(encoded(o)).hexdigest()
def identity(v):
    return v['side'],v['label'],v['input'],tuple(v['images'])
def validate(v,report):
    if identity(report)!=identity(v) or sha(report['reply'])!=v['output']:raise ValueError('mismatched archive')
def group(records,size):
    current=[]
    for x in records:
        if current and (len(current)>=size or len(x['images'])+sum(len(y['images']) for y in current)>8
            or int(current[-1]['label'][5:])+1!=int(x['label'][5:])):
            yield current
            current=[]
        current.append(x)
    if current:yield current
def match(batch,reply):
    if len(batch)!=len(reply):raise ValueError('wrong length')
    for x,y in zip(batch,reply):validate(x,y)
def reject(batch,reply):
    try:match(batch,reply)
    except ValueError:return 1
    else:raise AssertionError('bad response accepted')
def edits(left,right):
    a,b=[re.findall(r'\s+|\w+|[^\s\w]',s) for s in (left,right)]
    script=[]
    for code,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if code=='equal' and len(''.join(a[i:j]).encode())>14:script.append([i,j])
        else:
            piece=''.join(b[k:l])
            if piece and script and isinstance(script[-1],str):script[-1]+=piece
            elif piece:script.append(piece)
    assert ''.join(x if isinstance(x,str) else ''.join(a[x[0]:x[1]]) for x in script)==right
    return script
def audit(src):
    with open(src,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
    results=[]
    with zipfile.ZipFile(src) as z:
        for lane in 'AB':
            rows=json.loads(z.read('notes/'+lane+'.json'))
            keyed={x['label']:x for x in rows}
            assert len(rows)==len(keyed) and all(v['side']==lane for v in rows)
            for v in rows:validate(v,v)
            parts=[keyed[f'part-{i}'] for i in range(378)]
            zoom=[keyed[f'zoom-{i}'] for i,p in enumerate(parts) if p['reply']['detail']]
            assert len(rows)==378+len(zoom)
            total=after=fields=same=0
            for x in zoom:
                p=keyed['part-'+x['label'][5:]]['reply']
                r=x['reply']
                assert all(r[k]==p[k] for k in ['first','last'])
                assert sorted(p['detail'])==sorted(x['images'])
                for k in ('observations','rules','gaps'):
                    old,new=p[k],r[k]
                    same+=int(old==new)
                    n=len(encoded(new));m=len(encoded(edits(old,new)))
                    total+=n;after+=min(n,m);fields+=int(m<n)
            chunks=list(group(zoom,2))
            assert list(itertools.chain.from_iterable(chunks))==zoom
            failures=0
            for batch in chunks:
                match(batch,json.loads(encoded(batch)))
                failures+=reject(batch,batch[:-1])
                for key in ('images','side','input','reply'):
                    damaged=copy.deepcopy(batch)
                    if key=='images':damaged[0][key].pop()
                    elif key=='reply':damaged[0][key]['gaps']+='?'
                    else:damaged[0][key]='x'
                    failures+=reject(batch,damaged)
                if len(batch)==2:
                    failures+=reject(batch,batch[::-1])
                    failures+=reject(batch,batch[:1]*2)
            print(lane,'boards',len(parts),'zoom',len(zoom),'unique archive input hashes',len({x['input'] for x in rows}),'of',len(rows))
            print('text fields unchanged',same,'of',len(zoom)*3,'text bytes raw',total,'oracle shortest patch or raw',after,'fields smaller',fields,'oracle saving %',round(100*(1-after/total),2))
            print('zoom groups of 1 or 2, by count only',len(chunks),'control failures caught',failures)
            results.append((len(rows),len(chunks)+378,total,after))
    a,b,c,d=map(sum,zip(*results))
    print('archived parts+zoom',a,'count-only grouping',b,'upper reduction %',round(100*(1-b/a),2))
    print('combined oracle text-byte saving %',round(100*(1-d/c),2))
    print('No real requests. Archive checksum comparison is an offline oracle only. Image sizes, token budgets, quality and latency not inferred.')
if __name__=='__main__':audit(sys.argv[1])

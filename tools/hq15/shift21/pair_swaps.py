"""SPEED28. Read pinned data only, no model, no editing. Arguments: SRT, v2 manifest, chunks folder, evidence zip, template."""
import hashlib, itertools, json, re, sys, zipfile
from pathlib import Path
from collections import Counter, defaultdict
if not __debug__: raise RuntimeError('assertions required')
srt,manifest,chunks,archive,template=map(Path,sys.argv[1:])
def sha(raw): return hashlib.sha256(raw).hexdigest()
def checked(path,expected):
    raw=path.read_bytes()
    if sha(raw)!=expected:raise ValueError(path)
    return raw
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def clock(ms):
    h,rem=divmod(ms,3600000)
    return f'{h:02d}:{rem//60000:02d}:{rem//1000%60:02d},{rem%1000:03d}'
def millis(stamp):
    h,m,s,f=map(int,re.split('[:,]',stamp))
    return ((h*60+m)*60+s)*1000+f
lesson='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
m=json.loads(checked(manifest,'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa'))
parts=[p for h in m['chunks'] for p in json.loads(checked(chunks/(h+'.json'),h))]
t=json.loads(checked(template,'cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49'))
raw=checked(srt,'1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c')
cues={};time={}
for i,block in enumerate(raw.decode().strip().split('\n\n'),1):
    num,span,word=block.split('\n',2)
    assert i==int(num)
    cues[i]=[i,span,word]
    time[i]=list(map(millis,span.split(' --> ')))
assert len(cues)==2324 and len(parts)==378
with archive.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
with zipfile.ZipFile(archive) as z:
    summary_times=[stamp for side_rows in json.loads(z.read('index.json'))['summary_times_ns'].values() for stamp in side_rows.values()]
    entries=[row for s in 'AB' for row in json.loads(z.read('notes/'+s+'.json'))]
records={(row['side'],row['label']):row for row in entries}
assert len(entries)==len(records)==1507
def rebuild(side,p,start,previous=None):
    core=p['lines']; a,b=start,start+len(core)-1
    assert core==list(range(a,b+1))
    lo,hi=p['shown'][0][1]-30000,p['shown'][-1][1]+30000
    before=[j for j in range(1,a) if j==a-1 or time[j][1]>=lo]
    after=[j for j in range(b+1,len(cues)+1) if j==b+1 or time[j][0]<=hi]
    shots=[[k,clock(ts)] for k,ts in p['shown'] if previous is None or k in previous['detail']]
    data=dict(lines=[cues[j] for j in core],context=[cues[j] for j in before+after],shots=shots)
    fmt=dict(t['fmt'],first=p['first'],last=p['last'],anchors=[shots[0][0]],links=[])
    if previous is None:fmt['detail']=[]
    else:data['previous']=previous
    cmd=t['bounds'].format(lo=p['first'],hi=p['last'])+t['guide']+t['board' if previous is None else 'zoom']+t['links']
    return sha((side+lesson+cmd).encode()+b'\n'+enc(fmt)+b'\n'+enc(data)),[k for k,_ in shots]
def alternatives(links):
    pool=set(links)
    assert len(links)==len(pool)
    for (u,x),(v,y) in itertools.combinations(links,2):
        if u!=v and x!=y and (u,y) not in pool and (v,x) not in pool:
            yield (pool-{(u,x),(v,y)})|{(u,y),(v,x)},x,y
def count_by_frames(pairs,zoom):
    # Pick frames first. Each choice from the two set differences gives a legal switch.
    by_frame=defaultdict(set)
    for cue,frame in pairs:by_frame[frame].add(cue)
    total=hidden=0
    for x,y in itertools.combinations(by_frame,2):
        u,v=by_frame[x],by_frame[y]
        changes=len(u-v)*len(v-u)
        total+=changes
        if x in zoom and y in zoom:hidden+=changes
    return total-hidden,hidden
def flat(links):return tuple(sorted(col) for col in zip(*links))
def parsed(p):
    tail=p['observations'].partition('\nСвязи SRT → кадр (гипотезы): ')[2]
    return [tuple(map(int,item.split('→'))) for item in tail.split(', ')] if tail else []
visited=set()
for side,person in [('A','Codex'),('B','Claude Code')]:
    C=Counter(); which=[]; intervals=[]; mismatches=[]; example=None
    for i,record in enumerate(parts):
        start=1+sum(len(r[person]['lines']) for r in parts[:i])
        p=record[person]; board=records[side,'part-'+str(i)]; reply=board['reply']
        zoom=set(reply['detail']); pairs=list(map(tuple,reply['links']))
        actual=parsed(p)
        for stage,previous in [('part',None)]+([('zoom',reply)] if zoom else []):
            label=stage+'-'+str(i);entry=records[side,label]
            assert rebuild(side,p,start,previous)==(entry['input'],entry['images'])
            assert sha(enc(entry['reply']))==entry['output']
            visited.add((side,label))
        if not zoom:
            assert sorted(pairs)==actual
            continue
        z=records[side,'zoom-'+str(i)]
        zlinks=set(map(tuple,z['reply']['links']))
        assert set(p['zoom'])==zoom and all(k in zoom for n,k in zlinks)
        def combine(edges):return {(n,k) for n,k in edges if k not in zoom}|zlinks
        assert sorted(combine(pairs))==actual
        # A sorted working copy can be used for search only. Restore original order before hashing.
        ordered=sorted(pairs)
        order=[ordered.index(pair) for pair in pairs] if ordered!=pairs else None
        restored=[ordered[k] for k in order] if order else ordered
        assert enc(dict(reply,links=restored))==enc(reply)
        if rebuild(side,p,start,dict(reply,links=ordered))[0]!=z['input']:
            assert order is not None
            which.append(i+1)
            if side=='B' and i>=220:
                assert z['mtime_ns']>board['mtime_ns']
                assert not any(board['mtime_ns']<r['mtime_ns']<z['mtime_ns'] for r in entries)
                assert not any(board['mtime_ns']<stamp<z['mtime_ns'] for stamp in summary_times)
                intervals.append(z['mtime_ns']-board['mtime_ns'])
        else:assert order is None
        C['zooms']+=1
        hidden=changed=0
        for k,(alt,x,y) in enumerate(alternatives(pairs)):
            assert flat(alt)==flat(pairs) and alt!=set(pairs)
            changes=combine(alt)!=set(actual)
            assert changes==(x not in zoom or y not in zoom)
            if not k:C['first_change']+=changes
            if changes:changed+=1
            else:hidden+=1
        assert (changed,hidden)==count_by_frames(pairs,zoom)
        if changed and hidden and example is None:example=i+1,changed,hidden
        C['changed_swaps']+=changed; C['masked_swaps']+=hidden
        has=bool(changed or hidden)
        if has:C['board_swappable']+=1
        if changed and hidden:C['mixed']+=1
        elif changed:C['all_changed']+=1
        elif hidden:C['all_masked']+=1
        v2=any(alternatives(actual))
        assert v2==bool(count_by_frames(actual,set())[0])
        C['v2_swappable']+=v2
        if has!=v2:mismatches.append((i+1,'board' if has else 'v2'))
    assert C['board_swappable']==C['mixed']+C['all_changed']+C['all_masked']
    print(side,dict(C))
    print('mixed example: 1-based part, changed, masked',example)
    print('board/v2 difference (1-based part, possible only in)',mismatches)
    print('sort changed',len(which),which)
    if side=='B':print('B221-378 intervals',len(intervals),'ns',sum(intervals),'seconds',sum(intervals)/1e9)
assert visited==set(records)
print('Exhaustive swaps verified independently by frame differences. Restored order recovers every original board used for zoom.')
print('matched',len(visited),'archived input and output fingerprints. Final assembly holds zoom response fixed.')

"""Offline L1 archive audit. Arguments: L1-00.zip, evidence.zip, SRT, manifest.json, chunks dir, pack_result.json.
Final two arguments: school82/anchors.tsv and directory with both proposed TSVs to verify. Reads images only, never exports them.
"""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256,file_digest
from zipfile import ZipFile
import io,json,re,sys,bisect
from PIL import Image
if not __debug__:raise RuntimeError('checks required')
def digest(raw):return sha256(raw).hexdigest()
def checked(f,h):
    raw=f.read_bytes()
    if digest(raw)!=h:raise ValueError(f)
    return raw
def check(test,why):
    if not test:raise ValueError(why)
def timecode(s):
    h,m,t,f=map(int,re.split('[:,]',s))
    return 3600000*h+60000*m+1000*t+f
def expect_failure(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('accepted mismatch')
zero,old,srt,mf,chunks,pack=map(Path,sys.argv[1:7])
meta=json.loads(checked(mf,'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa'))
pieces=[p for h in meta['chunks'] for p in json.loads(checked(chunks/(h+'.json'),h))]
groups=json.loads(checked(pack,'38dfba59068f0ab53bbe75e593d8956ba1a7cf551d5451e2393f5fdecae4e401'))['intervals']
text=checked(srt,'1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c').decode()
cues={}
for j,block in enumerate(text.strip().split('\n\n'),1):
    no,t,_=block.split('\n',2)
    assert int(no)==j
    cues[j]=tuple(map(timecode,t.split(' --> ')))
assert len(cues)==2324 and len(groups)==137 and len(pieces)==378
times={}; links=defaultdict(set); close=defaultdict(set)
for p in pieces:
    assert p['Codex']['shown']==p['Claude Code']['shown']
    for n,t in p['Codex']['shown']:
        assert n not in times
        times[n]=t
    for side,who in [('A','Codex'),('B','Claude Code')]:
        row=p[who];tail=row['observations'].partition('\nСвязи SRT → кадр (гипотезы): ')[2]
        for item in tail.split(', ') if tail else []:
            cue,n=map(int,item.split('→'))
            links[cue,n].add(side)
            if n in row['zoom']:close[cue,n].add(side)
assert sum(map(len,links.values()))==13638
assert len(times)==len(set(times.values()))==16673
diff=[(n,t-(1000*n+30)//60) for n,t in times.items() if t!=(1000*n+30)//60]
starts=[a for a,b in cues.values()]
assert all(cues[j][1]<=cues[j+1][0] for j in range(1,len(cues)))
def owner(n):
    t=times[n]
    i=bisect.bisect_right(starts,t)
    return i if i and t<cues[i][1] else 0
def bind(n,t,raw):
    check(n in times and times[n]==t,'clock')
    check(digest(raw)==hashes[n],'PNG')
sizes={};pixels=defaultdict(list);found=Counter();refs=set();rgb_sizes=Counter()
for path,field,exp in [(zero,'selected','cf1f48b1a9fbec6b03601d3e4e7c42e9afc2133eddf656fc45a2e3e4ffe89e82'),
                        (old,'selected_ms','6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5')]:
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==exp
        f.seek(0)
        with ZipFile(f) as z:
            d=json.loads(z.read('index.json'))
            if field=='selected':
                hashes={int(n):h for n,h in d['frame_hashes'].items()}
                assert set(hashes)==set(times) and len(set(hashes.values()))==16673
            index={int(n):t for n,t in d[field].items()}
            assert len(z.namelist())==len(set(z.namelist()))
            assert {p for p in z.namelist() if p.endswith('.png')}=={f'frames/f{n:08d}.png' for n in index}
            for n,t in index.items():
                raw=z.read(f'frames/f{n:08d}.png')
                bind(n,t,raw);found[n]+=1
                if n in sizes:continue
                if not sizes:first=n;first_raw=raw
                sizes[n]=len(raw);refs.add(digest(raw))
                with Image.open(io.BytesIO(raw)) as im:
                    assert im.format=='PNG' and im.mode=='RGB'
                    rgb_sizes[im.size]+=1
                    pixels[im.size,digest(im.tobytes())].append(n)
assert len(sizes)==579 and sum(found.values())==590
available=set(sizes);missing=set(times)-available
extra=[n for n in missing if hashes[n] in refs]
other=next(n for n in available if n!=first)
expect_failure(lambda:bind(other,times[other],first_raw))
expect_failure(lambda:bind(first,times[first]+1,first_raw))
print('Indexed numbers / different hashes / available / missing / recoverable by byte identity:',len(times),len(set(hashes.values())),len(sizes),len(missing),len(extra))
print('Decoded RGB dimensions:',dict(rgb_sizes),'distinct RGB arrays:',len(pixels),'PNG bytes total, min, max:',sum(sizes.values()),min(sizes.values()),max(sizes.values()))
print('Journal minus 60 fps in ms, nonzero:',diff)
print('Number of distinct in-cue PNG / cues:',sum(bool(owner(n)) for n in available),len({owner(n) for n in available}-{0}))
windows={};pool=set()
for i,g in enumerate(groups,1):
    assert g['id']==i
    a,b=cues[g['first']][0],cues[g['last']][1]
    ids={n for n,t in times.items() if a<=t<b}
    assert len(ids)==g['indexed'] and len(ids&available)==g['union'] and not ids&pool
    pool.update(ids)
    if not ids&available:windows[i]=ids
print('Uncovered windows, missing IDs inside / covered windows / outside:',len(windows),sum(map(len,windows.values())),len(pool&missing)-sum(map(len,windows.values())),len(missing-pool))
def rank(n,g):
    i=owner(n);ab=(i,n)
    a,b=cues[g['first']][0],cues[g['last']][1]
    return (len(links.get(ab,())),len(close.get(ab,())),int(i>0),-abs(2*times[n]-a-b),-n)
def row(i,n):
    g=groups[i-1];cue=owner(n)
    code=lambda src:''.join(sorted(src.get((cue,n),[]))) or '-'
    return (i,g['first'],g['last'],cue,n,times[n],code(links),code(close))
chosen=[row(i,max(ids,key=lambda n:rank(n,groups[i-1]))) for i,ids in windows.items()]
def validate(rows):
    check(len(rows)==len(windows) and {r[0] for r in rows}==set(windows),'range')
    for item in rows:
        i,n=item[0],item[4]
        check(n in windows[i] and n in missing and item==row(i,n),'binding')
        check(all(rank(n,groups[i-1])>=rank(m,groups[i-1]) for m in windows[i]),'priority')
validate(chosen)
expect_failure(lambda:validate(chosen[:-1]))
expect_failure(lambda:validate([chosen[1],*chosen[1:]]))
expect_failure(lambda:validate([(*chosen[0][:4],other,*chosen[0][5:]),*chosen[1:]]))
expect_failure(lambda:validate([(*chosen[0][:5],chosen[0][5]+1,*chosen[0][6:]),*chosen[1:]]))
print('Chosen:',len(chosen),'in cue:',sum(bool(r[3]) for r in chosen),'links / zoom:',dict(Counter((r[6],r[7]) for r in chosen)))
print('Rejected: swapped PNG, wrong clock, missing row, duplicate row, already present PNG, wrong TSV time.')
out='interval\tfirst_cue\tlast_cue\tcue\tframe\tms\tlink\tzoom\n'+''.join('\t'.join(map(str,r))+'\n' for r in chosen)
anchors=checked(Path(sys.argv[7]),'3b35a0bc95780ce0fa1e006ada4dcad0dfa9e85287f849376646304212ca6d84').decode().splitlines()
priority={}
for line in anchors[1:]:
    n,t,i,source,_,_=line.split('\t'); n=int(n)
    assert int(t)==times[n] and owner(n)==(0 if i=='-' else int(i))
    assert (n in available)==(source=='PNG')
    if source=='журнал':priority[n]='HL' if n<320000 else 'HL-lower' if n<350000 else 'direction'
assert len(priority)==22
# Time in the SRT only. A label here is a reason for checking, not an image interpretation.
for topic,data in [
    ('count',[(789,155177),(792,155658),(795,156345),(796,156558),(796,156570)]),
    ('range',[(1250,232987),(1250,233041),(1250,233102)]),
    ('pause',[(2088,372992),(2088,373000),(2089,373088),(2090,373180),(2091,373292)])]:
    for cue,n in data:
        assert owner(n)==cue and n in missing and n not in priority
        priority[n]=topic
assert {n for n in times if owner(n) in (796,2089,2090,2091)}<=set(priority)
assert {n for n in times if owner(n)==1250 and links.get((1250,n))=={'A','B'}}<=(set(priority))
core={r[4] for r in chosen}
focus='check\tcue_or_0\tframe\tms\tlink\tzoom\talso_in_74\n'
for n in sorted(priority):
    i=owner(n)
    tag=lambda table:''.join(sorted(table.get((i,n),[]))) or '-'
    focus+=f'{priority[n]}\t{i}\t{n}\t{times[n]}\t{tag(links)}\t{tag(close)}\t{int(n in core)}\n'
print('Priority / already in 74 / unique total / between cues / coincident links AB / both zoom:',len(priority),len(core&priority.keys()),len(core|priority.keys()),sum(not owner(n) for n in priority),sum(len(links.get((owner(n),n),()))==2 for n in priority),sum(len(close.get((owner(n),n),()))==2 for n in priority))
print('Priority frames inside missing windows:',sorted({i for i,ns in windows.items() if ns&priority.keys()}))
print('Also in 74:',sorted(core&priority.keys()))
for name,body in [('recover_png.tsv',out),('recover_focus.tsv',focus)]:
    check((Path(sys.argv[8])/name).read_bytes()==body.encode(),name)

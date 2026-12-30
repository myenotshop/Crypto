"""Local teacher evidence only. Writes derived text, never extracts media."""
from bisect import bisect_left
import hashlib,io,json,re,sys,zipfile
from pathlib import Path
from collections import defaultdict,Counter
from PIL import Image
here=Path(__file__).resolve().parent
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def fixed(name,digest):
    raw=(here/name).read_bytes()
    require(sha(raw)==digest,name)
    return raw.decode('utf8').splitlines()
def compare(final,side,idx0):
    # The archived candidate is used solely to check merge semantics.
    root=Path(sys.argv[3])/'учебная-база/видео-разборы/v2'
    key='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
    meta=(root/(key+'.json')).read_bytes()
    require(sha(meta)=='48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa','manifest')
    require(all(json.loads(meta)[k]==idx0[k] for k in ('video','captions')),'source ID')
    clock={}
    source=[]
    for h in json.loads(meta)['chunks']:
        blob=(root/'parts'/key/(h+'.json')).read_bytes()
        require(sha(blob)==h,'saved part')
        source.extend(json.loads(blob))
    require(len(source)==len(final)==378,'missing part')
    marker='\nСвязи SRT → кадр (гипотезы): '
    for i,r in enumerate(source):
        record=r[{'A':'Codex','B':'Claude Code'}[side]]
        for n,t in record['shown']:
            require(clock.setdefault(n,t)==t,'journal stamp conflict')
        msg=record['observations']
        pairs=set()
        if marker in msg:
            for pair in msg.rsplit(marker,1)[1].split(', '):
                require(re.fullmatch(r'[0-9]+→[0-9]+',pair),'link syntax')
                pairs.add(tuple(map(int,pair.split('→'))))
        require(pairs==final[i],f'pair mismatch {side} {i}')
    print(side,'378 parts matched')
    return clock
def packs(p,q):
    require(sha(q.read_bytes())=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5','receipt')
    stamps={};origin=defaultdict(str);calls=[]
    for code,path,key,expected,digest in [
        ('0',p,'selected',398,'bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'),
        ('E',q,'selected_ms',192,'671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910')]:
        with zipfile.ZipFile(path) as z:
            raw=z.read('index.json')
            require(sha(raw)==digest and len(set(z.namelist()))==len(z.namelist()),'index or duplicate')
            idx=json.loads(raw)
            if code=='0': idx0=idx;hashes=idx['frame_hashes']
            require(len(idx[key])==expected,'frame count')
            for k,t in idx[key].items():
                n=int(k)
                require(type(t)==int and t>=0 and stamps.setdefault(n,t)==t,'clock conflict')
                require(sha(z.read(f'frames/f{n:08}.png'))==hashes[k],k)
                origin[n]+=code
            if code=='E':
                for s in 'AB':
                    parts=[r for r in json.loads(z.read(f'notes/{s}.json')) if re.fullmatch(r'part-\d+',r['label'])]
                    require(len(parts)==378 and {str(n) for r in parts for n in r['images']}==set(hashes),'parts')
                    events=json.loads(z.read(f'notes/{s}.json'))
                    log={r['label']:r for r in events}
                    require(len(log)==len(events),'duplicate log')
                    links=defaultdict(set)
                    final=[]
                    for i in range(378):
                        first=log[f'part-{i}']
                        close=log.get(f'zoom-{i}',dict(images=[],reply=dict(links=[])))
                        zoom=set(close['images'])
                        require(zoom<=set(first['images']),'foreign zoom')
                        for r in (first,close):
                            for k,n in r['reply']['links']:
                                require(1<=k<=2324 and n in r['images'],'foreign reference')
                        pairs={(k,n) for k,n in first['reply']['links'] if n not in zoom}
                        pairs.update(map(tuple,close['reply']['links']))
                        final.append(pairs)
                        for k,n in pairs:links[k].add(n)
                    calls.append(links)
                    times=compare(final,s,idx0)
                    if s=='A':clock=times
                    require(clock==times and set(map(str,clock))==set(hashes) and all(clock[n]==t for n,t in stamps.items()),'journal time')

    require(len(hashes)==16673 and len(stamps)==579 and sum(t=='0E' for t in origin.values())==11,'union')
    return stamps,origin,calls,clock
def sections():
    cards=[(i,t[3:]) for i,t in enumerate(fixed('../school74/cards.md','253e6ddb4bbf03279b624d3f87e961ddc277beb72cbf7c57be86899cbdbf2e99'),1) if t.startswith('## ')]
    written=fixed('../school74/written.tsv','80ae091bdf37e9842095f72d40bb9146e573575b9b8c841d09e163167ef308e8')
    require(len(cards)==len(written)==89,'cards')
    for (_,title),line in zip(cards,written):
        unit,span,label,_=line.split('\t')
        require(title.startswith(f"02.{unit}.{int(span.split('-')[0]):02} · "),title)
    spec=[l.split(' ',3) for l in (here/'scenes.txt').read_text().splitlines()]
    starts=[int(l[0]) for l in spec]+[2325]
    require(len(spec)==112 and starts[0]==1 and starts==sorted(set(starts)),'scene split')
    rev=defaultdict(list);scenes=[]
    for a,b,(_,kind,refs,desc) in zip(starts,starts[1:],spec):
        require(kind in {'Э','Р','О'} and desc.strip(),'kind')
        for ref in ([] if refs=='-' else refs.split(',')):
            x,y=int(ref.split('-')[0]),int(ref.split('-')[-1])
            require(1<=x<=y<=89,'reference')
            for m in range(x,y+1):rev[m].append(f'{a}–{b-1}')
        scenes.append((a,b-1,kind,refs,desc))
    return cards,rev,scenes
def serial(lines):return ''.join('\t'.join(map(str,row))+'\n' for row in lines)
def build(p,q):
    cards,rev,scenes=sections()
    ts,orig,(a,b),clock=packs(p,q)
    rows=[s.split('\t') for s in fixed('../school79/timeline.tsv','c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')[1:]]
    stats=Counter();frames={};hit={};masks={}
    cue=[['№','начало_сцены','тип','заметка','PNG','ссылка_AB','та_же_ссылка_на_PNG_внутри']]
    summary=[['от','до','тип','карточки_№','реплик','с_PNG','без_PNG','без_ссылок_AB','проверить']]
    samples=sorted(ts,key=ts.get)
    for x,y,kind,refs,desc in scenes:
        cnt=miss=0
        for k in range(x,y+1):
            ix,s,t,note,_,old=rows[k-1]
            require(int(ix)==k and int(s)<int(t),'cue')
            ns=[n for n in samples if int(s)<=ts[n]<int(t)]
            require((','.join(str(n) for n in ns if '0' in orig[n]) or '-')==old,'old ledger')
            require(not frames.keys()&set(ns),'overlap')
            frames.update(dict.fromkeys(ns,k))
            hit[k]=ns
            masks[k]=('A' if a[k] else '')+('B' if b[k] else '')
            same=sorted(a[k]&b[k]&set(ns))
            cue.append([k,x,kind,note,','.join(map(str,ns)) or '-',masks[k] or '-',','.join(map(str,same)) or '-'])
            cnt+=bool(ns);miss+=not masks[k]
            stats[kind]+=1
            stats[kind+' PNG']+=bool(ns)
            stats['00']+=old!='-'
            stats['PNG']+=bool(ns)
            stats['same']+=bool(same)
            stats['no link']+=not masks[k]
            stats['neither link nor PNG' if not (masks[k] or ns) else 'link or PNG']+=1
        summary.append([x,y,kind,refs,y-x+1,cnt,y-x+1-cnt,miss,desc])
    require((stats['00'],stats['PNG'],stats['no link'])==(139,244,591),'unexpected overlap')
    for n,k in [(285831,1586),(285989,1587),(286604,1590),(327601,1803),(327962,None),(328255,1806),(328660,1808),(384284,2161),(384392,2162),(384566,2164),(384885,2166)]:
        require(frames.get(n)==k,'wrong timing')
    require(not any(hit[i] for i in range(1813,1830)),'revisit HL verdict')
    missing=[['с','по','№','кадр','мс','ссылка','зачем']]
    targets=[['№','тип','начало_сцены','кадр','мс','ссылка']]
    pool=sorted((t,n) for n,t in clock.items())
    jointly=0
    for x,y,kind,refs,count,avail,absent,unlinked,desc in summary[1:]:
        if kind!='Э':continue
        options=[]
        for k in range(x,y+1):
            if hit[k]:continue
            lo,hi=map(int,rows[k-1][1:3])
            def grade(n):return 0 if n in a[k]&b[k] else 1 if n in a[k]|b[k] else 2
            choices=[(grade(n),abs(2*t-lo-hi),n,t) for t,n in pool[bisect_left(pool,(lo,)):bisect_left(pool,(hi,))]]
            require(choices,'missing in index')
            rank,_,n,t=min(choices)
            require(n not in ts and lo<=t<hi,'replacement')
            label=('A' if n in a[k] else '')+('B' if n in b[k] else '') or '-'
            jointly+=rank==0
            options.append((rank,abs(2*k-x-y),k,n,t,label))
            targets.append([k,kind,x,n,t,label])
        if not avail:
            _,_,k,n,t,label=min(options)
            missing.append([x,y,k,n,t,label,desc])
    require(len(missing)==23 and len(targets)==1116,'missing scene count')
    print('missing by cue',len(targets)-1,'with joint same-time locator',jointly,Counter(r[-1] for r in targets[1:]))
    table=[['кадр','мс','набор','№_или_вне']]+[[n,ts[n],orig[n],frames.get(n,'-')] for n in samples]
    index=['# От письменной карточки к обсуждению в видео','','Номер слева соответствует строке written.tsv. Диапазоны задают тему проверки. Прочерк оставляет связь открытой.','','| № | Карточка | Реплики |','|---|---|---|']
    for i,(line,title) in enumerate(cards,1):index.append(f"| {i} | [{title}](../school74/cards.md?plain=1#L{line}) | {', '.join(rev.get(i,[])) or '—'} |")
    print('cards',len(cards),'with theme',len(rev),'scenes',len(scenes),'screen scenes without PNG',sum(v[2]=='Э' and not v[5] for v in summary[1:]))
    print('cues',len(hit),'images in cue',len(frames),'in gaps',len(ts)-len(frames))
    print(dict(stats))
    for k,n in [(1587,285989),(2161,384284),(2162,384392),(2164,384566)]:
        require(n in a[k]&b[k]&set(hit[k]),'missing joint reference')
    require(len(frames)==540 and stats['same']==104,'image coverage')
    print('both cite a common image (regardless of time or availability)',sum(bool(a[k]&b[k]) for k in hit))
    return {'targets.tsv':serial(targets),'locate.tsv':serial(missing),'cues.tsv':serial(cue),'frames.tsv':serial(table),'map.tsv':serial(summary),'cards.md':'\n'.join(index)+'\n'}
def geometry(q):
    with zipfile.ZipFile(q) as z:
        def pic(n):return Image.open(io.BytesIO(z.read(f'frames/f{n:08}.png'))).convert('L')
        for n,level,x0,boxes in [
            (285831,770,1270,[(1375,711,739),(1397,739,787)]),
            (285989,693,1210,[(1288,634,662),(1312,662,710),(1334,710,758),(1358,528,758)]),
            (286805,785,1140,[(1293,739,760),(1309,760,798),(1324,798,836),(1341,655,836)]),
            (384566,712,1410,[(1538,652,681),(1552,681,729),(1566,729,778),(1580,545,778)])]:
            im=pic(n)
            require(max(im.getpixel((x,level)) for x in range(x0,x0+50))<135,'horizontal')
            for x,y1,y2 in boxes:
                require(max(im.getpixel((x,y)) for y in [y1,y2])<130,'border')
                require(im.getpixel((x,(y1+y2)//2))>135,'interior')
            require(boxes[0][2]<level and boxes[1][1]<level<boxes[1][2],'crossing')
            if len(boxes)==4:
                require(boxes[2][1]>level and boxes[3][1]<level<boxes[3][2],'return')
                require(im.getpixel((boxes[2][0],level+30))<180<im.getpixel((boxes[3][0],level+30)),'shading')
            print(n,'level',level,'verified landmarks',boxes)
        for n,expected in [(384079,1555),(384284,1555),(384392,1569),(384566,1583),(384691,1583),(384885,1597),(385126,1583),(385346,1555)]:
            im=pic(n)
            peaks=[x for x in range(1540,1605) if sum(im.getpixel((x,y))<90 for y in range(310,570))>70]
            require(peaks==[expected],str(n))
            print(n,'guide',peaks[0])
if __name__=='__main__':
    p,q=map(Path,sys.argv[1:3])
    data=build(p,q)
    geometry(q)
    for name,s in data.items():
        if sys.argv[4:]==['--generate']:(here/name).write_bytes(s.encode())
        require((here/name).read_bytes()==s.encode(),name)
    print('Evidence ledger only. No student, pass or new video job.')

"""Offline checks for L1. Does not execute any reader or editor code."""
from checkpoint import HERE, require, source, map_parts
from hashlib import sha256
from zipfile import ZipFile
from collections import Counter
from pathlib import Path
import sys, csv, json, re
PILOT=json.loads((HERE/'pilot_input.json').read_bytes())
PARTS={i:t for p in PILOT for i,t in p['frames']}

def audit(archive,root=HERE.parents[1]):
    meta,parts,cues,iv,_=source(root)
    _,shown,_=map_parts(parts,meta,cues)
    for k,p in enumerate(PILOT,280):
        x=parts[k]['Codex']
        require(p==dict(part=k+1,first=x['first'],last=x['last'],frames=x['shown'],cues=x['lines']),'pilot mismatch')
    require(len(PILOT)==3 and len(PARTS)==126,'pilot length')
    with (HERE/'accept.tsv').open(encoding='utf8') as f:
        reviews=list(csv.DictReader(f,delimiter='\t'))
    for j,(row,(lo,hi,time)) in enumerate(zip(reviews,iv,strict=True),1):
        require((str(j),f'{lo}–{hi}',time[:8])==(row['ID'],row['Реплики'],row['Начало']),'different review')
    with ZipFile(archive) as z:
        data=json.loads(z.read('index.json'))
        windows=[(round(a*1000),round(b*1000)) for a,b in data['audio_s'].values()]
        full=[n for n,(a,b) in cues.items() if any(x<=a and b<=y for x,y in windows)]
        images={int(i):t for i,t in data['selected_ms'].items()}
        times={i:t for t,i,_ in shown}
        require(all(times[i]==t for i,t in images.items()),'frame index')
        require(all('frames/f%08d.png'%i in z.namelist() for i in images),'picture')
        require(all('audio/srt-'+key+'.flac' in z.namelist() for key in data['audio_s']),'sound')
        # These numbers reflect time coverage only, not correctness of the transcript.
        rows=[]
        for j,(lo,hi,_) in enumerate(iv,1):
            a,b=cues[lo][0],cues[hi][1]
            rows.append(dict(id=j,lines=hi-lo+1,full_audio_windows=sum(n in full for n in range(lo,hi+1)),
                             png=sum(a<=t<b for t in images.values())))
    return dict(before_followup=Counter(x['Итог'] for x in reviews),intervals=len(rows),original_video=meta['video'],
        cues_with_full_window=len(full),cues_total=len(cues),no_full_audio_1233=1233 not in full,
        intervals_with_png=sum(r['png']>0 for r in rows),intervals_with_full_audio=sum(r['lines']==r['full_audio_windows'] for r in rows),
        pilot_png_available=len(set(images)&set(PARTS)),pilot_png_needed=len(PARTS),interval_detail=rows,approved=False)

def check_pack(file):
    # The collector reads only this lesson. The old evidence did not have the individual receipts.
    m,parts,cues,iv,_=source(HERE.parents[1])
    _,shown,_=map_parts(parts,m,cues)
    times={str(i):t for t,i,_ in shown}
    with ZipFile(file) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and sum(x.file_size for x in z.infolist())<=450*1024**2,'members')
        require(z.getinfo('index.json').file_size<3000000,'index')
        d=json.loads(z.read('index.json'))
        require(d['video']==m['video'] and d['captions']==m['captions'],'lesson')
        rec=d['frame_hashes']
        require(set(rec)==set(times) and all(re.fullmatch('[a-f0-9]{64}',h) for h in rec.values()),'receipts')
        selected=d['selected']
        require(all(times[i]==v for i,v in selected.items()) and all(selected.get(str(i))==t for i,t in PARTS.items()),'timestamps')
        require(set(names)=={'index.json','audio.flac'}|{'frames/f%08d.png'%int(i) for i in selected},'unexpected members')
        for i in selected:
            content=z.read('frames/f%08d.png'%int(i))
            require(sha256(content).hexdigest()==rec[i] and content.startswith(b'\x89PNG\r\n\x1a\n'),'receipt')
        audio=z.read('audio.flac')
        word=int.from_bytes(audio[18:26],'big')
        require(audio[:4]==b'fLaC' and word>>44==d['rate']==16000 and ((word>>41)&7)+1==d['channels']==1,'FLAC')
        require(6855*16000<(word&((1<<36)-1))==d['audio_samples']<6866*16000,'duration')
        return dict(frames=len(selected),pilot=len(PARTS),audio_sha256=sha256(audio).hexdigest(),approved=False)

def join(files,dst,expected,limit=450*1024**2):
    # Concatenate bytes in numeric order. Do not extract archive paths or replace files.
    numbered={}
    for path in files:
        match=re.fullmatch(r'L1-(\d+)-of-(\d+)\.zip',Path(path).name)
        require(bool(match),'name')
        num,total=map(int,match.groups())
        require(total==len(files) and 1<=num<=total and num not in numbered,'part count')
        numbered[num]=path
    require(bool(numbered),'empty')
    h=sha256()
    with Path(dst).open('xb') as out:
        try:
            for n in sorted(numbered):
                with ZipFile(numbered[n]) as z:
                    require(z.namelist()==['video.bin'],'unexpected zip')
                    size=z.getinfo('video.bin').file_size
                    require(0<size<=limit and (n==len(numbered) or size==limit),'length')
                    with z.open('video.bin') as stream:
                        for block in iter(lambda:stream.read(1024*1024),b''):
                            h.update(block)
                            out.write(block)
            require(h.hexdigest()==expected,'wrong video')
        except BaseException:
            out.close()
            Path(dst).unlink()
            raise
    return h.hexdigest()

def answers():
    with (HERE/'first.csv').open(encoding='utf8') as f:own=list(csv.DictReader(f))
    with (HERE/'peer.tsv').open(encoding='utf8') as f:peer=list(csv.DictReader(f,delimiter='\t'))
    require(len(own)==len(peer)==20,'answer count')
    different=[]
    for i,(a,b) in enumerate(zip(own,peer),1):
        require(a['id']==f'{i:02}' and 'В'+a['id']==b['ID'],'question identity')
        value=b['Событие'].replace('из урока не следует','?')
        if a['событие']!=value:different.append(b['ID'])
        elif value=='да':
            require(a['свеча']==b['Свеча'] and a['действует']==b['Действует'].replace('из урока не следует','?'),'time or persistence')
    return dict(primary_agreement=20-len(different),different=different,exam=False)

if __name__=='__main__':
    args=sys.argv[1:]
    if args[0]=='join':r=join(args[2:],args[1],source(HERE.parents[1])[0]['video'])
    elif args[0]=='pack':r=check_pack(args[1])
    elif args[0]=='audit':r=dict(audit(args[1]),practice=answers())
    else:raise ValueError('audit ARCHIVE | pack L1-00.zip | join NEW_PATH PARTS...')
    print(json.dumps(r,ensure_ascii=False,indent=2))

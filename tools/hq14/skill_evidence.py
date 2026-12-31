"""Offline audit of L1 teaching references. No activation or inference from timing."""
import csv, hashlib, json, sys, re
from zipfile import ZipFile
from checkpoint import HERE,source,require,map_parts,read,CAPTIONS
from compare import KEY

def refs(s,cues):
    numbers=[]
    for span in s.split(','):
        a,b=map(int,span.split('-'))
        require(0<a<=b<=len(cues),'cue outside transcript')
        numbers.extend(range(a,b+1))
    require(len(numbers)==len(set(numbers)),'same cue twice')
    return numbers

def assemble(root,archive):
    m,parts,cues,iv,_=source(root)
    _,shown,_=map_parts(parts,m,cues)
    index={i:t for t,i,_ in shown}
    owner={n:i for i,(a,b,_) in enumerate(iv,1) for n in range(a,b+1)}
    words=read(root,CAPTIONS).strip().split('\n\n')
    with (HERE/'skills_l1.tsv').open(encoding='utf8') as f:
        skills=list(csv.DictReader(f,delimiter='\t'))
    require([x['id'] for x in skills]==list(map(str,range(1,13))),'skills')
    cards=[]
    used=set()
    with ZipFile(archive) as z:
        meta=json.loads(z.read('index.json'))
        for skill in skills:
            require(all(v.strip() for v in skill.values()) and len(skill)==7,'empty skill')
            ids=refs(skill['реплики'],cues)
            used.update(ids)
            frames=[] if skill['кадры']=='-' else list(map(int,skill['кадры'].split(',')))
            matches=[]
            for i in frames:
                t=index[i]
                require(meta['selected_ms'][str(i)]==t,'frame time')
                png=z.read('frames/f%08d.png'%i)
                require(png.startswith(b'\x89PNG\r\n\x1a\n'),'PNG signature')
                matches.append(dict(frame=i,ms=t,sha256=hashlib.sha256(png).hexdigest(),
                    inside_cues=[n for n in ids if cues[n][0]<=t<cues[n][1]]))
            cards.append(dict(skill=int(skill['id']),intervals=sorted({owner[n] for n in ids}),
                reference_count=len(ids),srt_digest=hashlib.sha256('\n\n'.join(words[n-1] for n in ids).encode()).hexdigest(),
                frames=matches,accepted=False))
    return dict(source=KEY,source_video=m['video'],training=False,exam=False,ready=False,
                total_reference_cues=len(used),total_frames=len({x['frame'] for c in cards for x in c['frames']}),
                linked_intervals=len({i for c in cards for i in c['intervals']}),cards=cards)

if __name__=='__main__':
    print(json.dumps(assemble(HERE.parents[1],sys.argv[1]),indent=2))

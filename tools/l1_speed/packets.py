"""Build independent recheck packets from the existing L1 candidate. No inference, no publishing."""
import hashlib, json, sys
from pathlib import Path
from review import CASES, source, map_parts, require, PEOPLE, links
from compare import read, CAPTIONS, KEY

def bundle(root, out):
    meta,parts,cues,intervals,stats=source(root)
    map_parts(parts,meta,cues)
    words=read(root,CAPTIONS).strip().split('\n\n')
    owners={n:i for i,x in enumerate(parts,1) for n in x['Codex']['lines']}
    images=sorted((t,f,i) for i,x in enumerate(parts,1) for f,t in x['Codex']['shown'])
    from bisect import bisect_left, bisect_right
    timestamps=[t for t,_,_ in images]
    index={'source':KEY,'accepted':False,'training_enabled':False,'calls':0,'cases':[]}
    out.mkdir(parents=True,exist_ok=False)
    for side in PEOPLE:
        channel=out/side.replace(' ','_')
        channel.mkdir()
        original=links(parts,side,cues)
        for label,first,last in CASES:
            picked=sorted({j for n in range(first,last+1) for j in
                (owners[n]-1,owners[n],owners[n]+1) if 1<=j<=len(parts)})
            packet={'lesson':KEY,'line':side,'intervals':[i for i,(a,b,_) in enumerate(intervals,1)
                    if a<=last and b>=first],'section':label,'parts':{},'cues':[],
                    'requires_original_media':True,'accepted':False}
            for n in range(first,last+1):
                a,b=cues[n]
                matches=images[bisect_left(timestamps,a):bisect_left(timestamps,b)]
                packet['cues'].append({'cue':n,'srt':words[n-1],'part':owners[n],
                    'existing_links':sorted(original[n]),'time_candidates_only':matches})
            packet['parts']={str(i):parts[i-1][side] for i in picked}
            data=(json.dumps(packet,ensure_ascii=False,sort_keys=True)+'\n').encode('utf8')
            name=channel/(label+'.json')
            with name.open('xb') as f:f.write(data)
            require(name.read_bytes()==data,'incomplete packet')
            index['cases'].append(dict(side=side,section=label,first=first,last=last,
                       parts=picked,sha256=hashlib.sha256(data).hexdigest()))
    (out/'index.json').write_text(json.dumps(index,indent=2,sort_keys=True)+'\n',encoding='utf8')
    return index

if __name__=='__main__':
    print('Packets:',len(bundle(*map(Path,sys.argv[1:]))['cases']))

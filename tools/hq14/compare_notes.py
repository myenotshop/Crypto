"""Offline comparison of L1-Evidence.zip text. Never extract paths or approve."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import sys,json,re
from checkpoint import HERE,PEOPLE,source,map_parts,require
from replay import pin,FIELDS
from review import MARKER,links

def phrases(s):
    return Counter(' '.join(f.split()) for f in re.split(r'(?<=[.!?])\s+|\n+',s) if f.strip())

def verify(row,side,stage,n,part):
    require(row['side']==side and row['label']==f'{stage}-{n}','mix')
    ids=part['zoom'] if stage=='zoom' else [i for i,t in part['shown']]
    require(row['images']==ids and all(type(i) is int for i in row['images']),'pictures')
    obj=row['reply']
    require(pin(obj)==row['output'] and re.fullmatch('[a-f0-9]{64}',row['input']),'receipt')
    require(all(obj[k]==part[k] and type(obj[k]) is int for k in ('first','last')),'bounds')
    if stage=='part':require(obj.get('detail',[])==part['zoom'],'different zoom')
    require(all(type(obj[k]) is str and obj[k].strip() and len(obj[k])<=4200 for k in FIELDS),'fields')
    require(all(type(i) is int and i in ids for i in obj['anchors']) and obj['anchors'],'anchors')
    require(all(type(i) is int and type(j) is int and 1<=i<=2324 and j in ids for i,j in obj['links']),'link')
    return obj

def compare(rows,side,parts,cues):
    who=PEOPLE['AB'.index(side)]
    idx={x['label']:x for x in rows}
    require(len(idx)==len(rows)<=756,'duplicate or oversized')
    saved=links(parts,who,cues)
    wanted={(n,i) for n,ids in saved.items() for i in ids}
    found=set()
    edited=[]
    bad=[]
    missing=[]
    totals={k:Counter() for k in FIELDS}
    for n,p in enumerate(parts):
        x=p[who]
        keys=['part']+(['zoom'] if x['zoom'] else [])
        if not all(f'{key}-{n}' in idx for key in keys):
            missing.append(n)
            continue
        try:
            replies=[verify(idx[f'{key}-{n}'],side,key,n,x) for key in keys]
            a,b=replies[0],replies[-1]
            pairs={(i,j) for i,j in a['links'] if j not in x['zoom']}|{tuple(item) for item in b['links']}
            text={k:b[k] for k in FIELDS}
            if pairs:text['observations']+='\n'+MARKER+', '.join(f'{i}→{j}' for i,j in sorted(pairs))
            else:text['gaps']+='\nНет проверяемой связи SRT с кадром в этой части.'
            require(all(text[k]==x[k] for k in FIELDS),'not same saved answer')
            require(sorted(set(a['anchors'])|set(b['anchors']))==x['anchors'],'different anchors')
        except (KeyError,TypeError,ValueError,IndexError):
            bad.append(n)
            continue
        found.update(pairs)
        if not x['zoom']:continue
        change=[]
        for key in FIELDS:
            bef,aft=phrases(a[key]),phrases(b[key])
            totals[key].update(before=bef.total(),after=aft.total(),not_repeated=(bef-aft).total(),
                               added=(aft-bef).total(),changed=int(a[key]!=b[key]))
            if a[key]!=b[key]:change.append(key)
        edited.append([n,change])
    return dict(verified_zoom_pairs=len(edited),missing=missing,invalid=bad,
                links_match=found==wanted,counts=totals,changes=edited,
                all_cache_rows_match=not bad and not missing and found==wanted and
                len(rows)==len(parts)+len(edited),model_verified=False,semantics_verified=False)

def audit(path):
    meta,parts,cues,*_=source(HERE.parents[1])
    map_parts(parts,meta,cues)
    result=dict(training=False,approved=False,quota_wait_seconds=None)
    with ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and len(names)<=150,'archive')
        for side in 'AB':
            key=f'notes/{side}.json'
            if key not in names:
                result[side]=None
                continue
            require(z.getinfo(key).file_size<48*1024*1024,'oversize')
            result[side]=compare(json.loads(z.read(key)),side,parts,cues)
    return result
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1])),indent=2))

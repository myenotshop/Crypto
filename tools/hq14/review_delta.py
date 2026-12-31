"""Prepare a versioned, read-only second view. Never writes the archive or calls a model.
Candidate annotations are NOT corrections to be applied to the editor or a student's memory.
"""
from pack_review import HERE,ROOT,KEY,sha,layer,touched,packets,source,require,read,CAPTIONS
from prompt_check import digest
from zipfile import ZipFile
from copy import deepcopy
import json,csv,sys

def pin(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())

def change(j,payload,proposals,original):
    new=deepcopy(payload)
    if j==152:
        require([r[0] for r in new['context'][:3]]==[961,962,963],'context moved')
        new['context']=[list(original[k]) for k in range(957,961)]+new['context']
    for field in ('lines','context'):
        for row in new[field]:
            i=row[0]
            require(tuple(row)==original[i],'wrong cue')
            if i in proposals:
                span,content=proposals[i]
                require(row[1]==span,'timestamp')
                row[2]=content
    require(new['shots']==payload['shots'] and [x[:2] for x in new['lines']]==[x[:2] for x in payload['lines']],'boundaries')
    ids=[r[0] for col in ('context','lines') for r in new[col]]
    require(len(ids)==len(set(ids)),'duplicate')
    return new

def audit(old):
    srt=read(ROOT,CAPTIONS).strip().split('\n\n')
    original={j:(j,*v.split('\n',2)[1:]) for j,v in enumerate(srt,1)}
    with (HERE/'l1_corrections.tsv').open(encoding='utf8') as f:
        proposals=layer(list(csv.DictReader(f,delimiter='\t')),srt)
    require(set(proposals)=={1233,1645,1647},'proposals')
    inputs=list(packets(ROOT))
    primary=[];changed=[];secondary=[]
    with ZipFile(old) as z:
        by_side={s:{r['label']:r for r in json.loads(z.read('notes/'+s+'.json'))} for s in 'AB'}
    statuses={'unchanged':0,'review':0,'new_zoom_unknown':0}
    for j,(lo,hi,data) in enumerate(inputs):
        new=change(j,data,proposals,original)
        primary.extend(i for i,_,_ in new['lines'])
        if new!=data:changed.append(j)
        for side,cache in by_side.items():
            parent=cache.pop(f'part-{j}')
            prior=digest(side,lo,hi,data)[0]
            require(parent['input']==prior and pin(parent['reply'])==parent['output'],'parent')
            preview=digest(side,lo,hi,new)[0]
            require((preview!=prior)==(data!=new),'digest')
            category='review' if new!=data else 'unchanged'
            statuses[category]+=1
            if parent['reply'].get('detail'):
                zoom=cache.pop(f'zoom-{j}')
                require(zoom['input']==digest(side,lo,hi,data,(side,lo,hi,prior,parent['reply']))[0]
                        and pin(zoom['reply'])==zoom['output'],'zoom')
                if category=='review':statuses['new_zoom_unknown']+=1
                statuses[category]+=1
            if new!=data:
                # Separate key only. Never place candidate files at existing cache paths.
                secondary.append(pin(['draft-30',KEY,j,side,prior,preview]))
    require(len(inputs)==378 and not any(by_side.values()),'parts')
    require(primary==list(range(1,2325)) and len(set(secondary))==2*len(changed),'coverage')
    return dict(source=KEY,proposals=sorted(proposals),context_added={'152':[957,958,959,960]},
                parts_with_changes=changed,unchanged_parts=378-len(changed),core_cues=len(primary),
                original_reader_records=statuses,identities_sha256=pin(secondary),
                summary_records_pending=88,auto_reuse=False,model_calls=0,training=False,editor_run=False)
if __name__=='__main__':print(json.dumps(audit(sys.argv[1]),indent=2))

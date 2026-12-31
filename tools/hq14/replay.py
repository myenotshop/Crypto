"""Structural test, never calls the editor, models or a network.

Construct synthetic BEFORE records by withholding a sentence from saved AFTER
records. A receipt binds an insertion to its own exact starting material.
There is no claim that real zoom outputs look like these synthetic patches.
"""
import hashlib,json,re
from checkpoint import HERE,source,require,PEOPLE,map_parts
from compare import KEY
from review import MARKER

FIELDS=('observations','rules','gaps')
def wire(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def pin(obj):return hashlib.sha256(wire(obj)).hexdigest()

def bind(info,board):
    require(set(info)=={'lesson','side','model','effort','part','first','last','images','prompt','zoom'},'binding')
    require(info['side'] in PEOPLE and info['lesson']==KEY,'identity')
    require(type(info['part']) is int and 0<=info['part']<378,'part')
    require(all(type(info[k]) is str and info[k].strip() for k in ['model','effort']),'model')
    require(set(board)==set(FIELDS) and all(type(v) is str and v.strip() for v in board.values()),'board')
    require(all(type(info[k]) is int for k in ('first','last')) and 0<=info['first']<=info['last'],'bounds')
    require(all(re.fullmatch('[0-9a-f]{64}',s) for s in (info['images'],info['prompt'])),'hash')
    zoom=info['zoom']
    require(type(zoom) is list and 1<=len(zoom)<=4 and all(type(v) is int and info['first']<=v<=info['last'] for v in zoom) and len(zoom)==len(set(zoom)),'zoom')
    return pin([info,board])

def preserve(info,board,reply,expected):
    # Trusted caller supplies the expected receipt. Never manufacture replacements
    # for existing rules from a missing field or a silent omission.
    receipt=bind(info,board)
    require(receipt==expected and reply.get('base')==expected,'wrong board')
    require(set(reply)=={'base','changes','frames'} and reply['frames']==info['zoom'] and all(type(i) is int for i in reply['frames']),'frame')
    changes=reply['changes']
    require(type(changes) is list and len(changes)<=32,'edits')
    edited=dict(board)
    seen=set()
    for item in changes:
        require(type(item) is list and len(item)==4,'shape')
        field,pos,extra,frame=item
        require(field in FIELDS and field not in seen,'duplicate')
        require(type(pos) is int and 0<=pos<=len(board[field]),'offset')
        require(type(extra) is str and extra.strip() and len(extra)<=4200 and MARKER not in extra,'text')
        require(type(frame) is int and frame in info['zoom'],'foreign frame')
        seen.add(field)
        edited[field]=board[field][:pos]+extra+board[field][pos:]
    return dict(input=wire(board),changes=wire(reply),proposed=edited,approved=False,training=False)

def coverage():
    text=(HERE/'completeness.txt').read_text(encoding='utf8')
    rows=re.findall(r'^(\d+)\t([0-9–, ]+)\t(\d+)$',text,re.M)
    selected=[]
    for i,(n,ranges,count) in enumerate(rows,1):
        row=[]
        for val in ranges.split(', '):
            ends=list(map(int,val.split('–')))
            row.extend(range(ends[0],ends[-1]+1))
        require(int(n)==i and len(row)==int(count),'block')
        selected.extend(row)
    require(len(rows)==14 and len(selected)==len(set(selected))==264 and set(selected)<=set(range(378)),'coverage')
    return selected

def run(root):
    meta,parts,cues,intervals,_=source(root)
    map_parts(parts,meta,cues)
    owner={i:j for j,(lo,hi,_) in enumerate(intervals,1) for i in range(lo,hi+1)}
    refs=[(24,300,306),(39,376,377),(126,817,819),(152,957,963),(218,1330,1342),
          (265,1582,1589),(277,1604,1609),(309,1801,1803),(354,2117,2129)]
    read=set(coverage())
    checks=[]
    for idx,lo,hi in refs:
        require(idx in read,'part not in second review')
        src=sorted(set(owner[n] for n in range(lo,hi+1)))
        target=sorted(set(owner[n] for n in parts[idx][PEOPLE[0]]['lines']))
        checks.append(dict(index0=idx,source_cues=[lo,hi],source_intervals=src,part_intervals=target,
                           different_intervals=not bool(set(src)&set(target)),
                           from_neighbour=not bool(set(range(lo,hi+1))&set(parts[idx][PEOPLE[0]]["lines"]))))
    common=[len(set(p[PEOPLE[0]]['zoom'])&set(p[PEOPLE[1]]['zoom'])) for p in parts]
    res=dict(training=False,editor_run=False,synthetic_before=True,second_review_indices=len(read),
             common_zoom=sum(common),parts_without_shared_zoom=common.count(0),checks=checks,sides={})
    for who in PEOPLE:
        totals=dict(pairs=0,frames=0,full_text_json_bytes=0,synthetic_edit_json_bytes=0,
                    exact_text_rebuilt=0,wrong_board_rejected=0)
        for idx,p in enumerate(parts):
            x=p[who]
            if not x['zoom']:continue
            totals['pairs']+=1
            totals['frames']+=len(x['zoom'])
            # Links are a separate evidence stream, not text to be overwritten.
            after={f:x[f] for f in FIELDS}
            after['observations']=after['observations'].split('\n'+MARKER)[0]
            field=max(FIELDS,key=lambda k:len(after[k]))
            body=after[field]
            pos=body.rfind('. ',0,len(body)-2)+2
            if pos<2:pos=len(body)//2
            before={**after,field:body[:pos]}
            info=dict(lesson=KEY,side=who,model='synthetic',effort='synthetic',part=idx,
                      first=x['first'],last=x['last'],images=pin(['fixture-only',x['shown']]),
                      prompt=pin(['fixture',idx]),zoom=x['zoom'])
            key=bind(info,before)
            delta=dict(base=key,frames=x['zoom'],changes=[[field,pos,body[pos:],x['zoom'][0]]])
            out=preserve(info,before,delta,key)
            require(out['proposed']==after and out['input']==wire(before) and not out['approved'],'round trip')
            totals['exact_text_rebuilt']+=1
            totals['full_text_json_bytes']+=len(wire(after))
            totals['synthetic_edit_json_bytes']+=len(wire(delta))
            try:preserve(dict(info,side=next(w for w in PEOPLE if w!=who)),before,delta,key)
            except ValueError:totals['wrong_board_rejected']+=1
            else:raise ValueError('accepted wrong side')
        res['sides'][who]=totals
    return res

if __name__=='__main__':print(json.dumps(run(HERE.parents[1]),indent=2))

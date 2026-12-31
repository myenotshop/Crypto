"""Reconstruct request hashes offline from L1 sources. No client imports or prompt output."""
from checkpoint import HERE,require,source,map_parts,read,CAPTIONS
from compare import KEY
from zipfile import ZipFile
from hashlib import sha256
from collections import Counter
import json,sys
T=json.loads((HERE/'template.json').read_bytes())

def stamp(t):
    return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'

def packets(root):
    meta,parts,cues,_,_=source(root)
    map_parts(parts,meta,cues)
    rows=[None]
    for block in read(root,CAPTIONS).strip().split('\n\n'):
        i,s,text=block.split('\n',2)
        rows.append([int(i),s,text])
    pos=1
    for part in parts:
        x=part['Codex']
        shots=x['shown']
        end=pos+len(x['lines'])
        u,v=pos,end
        while u>1 and cues[u-1][1]>=shots[0][1]-30000:u-=1
        while v<len(rows) and cues[v][0]<=shots[-1][1]+30000:v+=1
        left=max(1,min(u,pos-1))
        right=max(v,end+1)
        yield x['first'],x['last'],dict(lines=rows[pos:end],context=rows[left:pos]+rows[end:right],
            shots=[[i,stamp(t)] for i,t in shots])
        pos=end
    require(pos==len(rows),'end')

def digest(side,lo,hi,data,previous=None):
    require(side in ('A','B') and set(data)=={'lines','context','shots'},'source')
    zoom=previous is not None
    if zoom:
        prior_side,prior_lo,prior_hi,prior_hash,reply=previous
        require((prior_side,prior_lo,prior_hi,prior_hash)==(side,lo,hi,digest(side,lo,hi,data)[0]),'wrong parent')
        shots=[row for row in data['shots'] if row[0] in reply['detail']]
        require(0<len(shots)==len(reply['detail'])<=4,'unexpected enlargement')
        data=dict(data,previous=reply,shots=shots)
    fmt=dict(T['fmt'],first=lo,last=hi,anchors=[data['shots'][0][0]],links=[])
    if not zoom:fmt['detail']=[]
    def pack(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True)
    prompt=T['bounds'].format(lo=lo,hi=hi)+T['guide']+T['zoom' if zoom else 'board']+T['links']+'\n'+pack(fmt)+'\n'+pack(data)
    require(len(prompt)<=64000,'too long')
    return sha256((side+KEY+prompt).encode()).hexdigest(),len(prompt)

def run(archive):
    out=Counter()
    expected=json.loads((HERE/'expected.json').read_bytes())
    inputs=list(packets(HERE.parents[1]))
    with ZipFile(archive) as z:
        for side in 'AB':
            records=json.loads(z.read('notes/'+side+'.json'))
            cache={r['label']:r for r in records}
            require(len(cache)==len(records),'duplicate')
            for j,(lo,hi,payload) in enumerate(inputs):
                label=f'part-{j}'
                part=cache.pop(label)
                code,size=digest(side,lo,hi,payload)
                require(code==part['input'] and part['side']==side and part['images']==[i for i,t in payload['shots']],side+label)
                out['overview']+=1
                if 280<=j<=282:
                    e=expected[side+'/'+label]
                    require((e['digest'],e['chars'],e['frames'])==(code,size,len(payload['shots'])),'different baseline')
                    out['peer']+=1
                reply=part['reply']
                require(sha256(json.dumps(reply,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()==part['output'],'parent changed')
                if reply.get('detail'):
                    zcode,_=digest(side,lo,hi,payload,(side,lo,hi,code,reply))
                    zoom=cache.pop(f'zoom-{j}')
                    require(zcode==zoom['input'] and zoom['side']==side and zoom['images']==sorted(reply['detail']),side+' zoom '+str(j))
                    out['enlargement']+=1
                    if 280<=j<=282:out['pilot_zoom']+=1
            require(not cache,'unmatched')
    return dict(out,model_calls=0,rolls_tested=False,accepted=False)

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=2))

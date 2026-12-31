"""Local evidence reconciliation. Produces only a coverage ledger and review proposals.
Source captions and both sets of reader responses are immutable. Never starts the editor.
"""
import csv,json,sys,hashlib
from pathlib import Path
from zipfile import ZipFile
from checkpoint import source,map_parts,require,HERE,CAPTIONS,read
from prompt_check import packets
from evidence_gate import check_pack,PARTS
from compare import KEY
ROOT=HERE.parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()

def layer(rows,blocks):
    amended={}
    for r in rows:
        i=int(r['cue'])
        require(0<i<=len(blocks) and i not in amended,'missing or duplicate')
        n,span,text=blocks[i-1].split('\n',2)
        old,new=r['old'],r['proposed']
        require(n==str(i) and old and new.strip() and old!=new and text.count(old)==1,'wrong source')
        require(all(ch not in new for ch in ('\r','\n','\x00','\t')),'control')
        amended[i]=(span,text.replace(old,new))
    return amended

def touched(changed,inputs,parts):
    primary=[]; neighbours=[]; details=0
    for j,((lo,hi,x),part) in enumerate(zip(inputs,parts,strict=True)):
        if changed.intersection(r[0] for r in x['lines']):primary.append(j)
        elif changed.intersection(r[0] for r in x['context']):neighbours.append(j)
        else:continue
        details+=sum(bool(side['zoom']) for side in part.values() if isinstance(side,dict) and 'zoom' in side)
    return dict(primary_zero_based=primary,context_only_zero_based=neighbours,
                boards=2*(len(primary)+len(neighbours)),previous_zooms=details)

def reconcile(old,new):
    pack=check_pack(new)
    require(pack['audio_sha256']=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','recording')
    m,parts,cues,iv,_=source(ROOT)
    _,shown,_=map_parts(parts,m,cues)
    times={i:t for t,i,_ in shown}
    blocks=read(ROOT,CAPTIONS).strip().split('\n\n')
    with ZipFile(new) as n,ZipFile(old) as o:
        first=json.loads(o.read('index.json'))
        second=json.loads(n.read('index.json'))
        earlier={int(i) for i in first['selected_ms']}
        extra={int(i) for i in second['selected']}
        for i in earlier:
            f='frames/f%08d.png'%i
            require(times[i]==first['selected_ms'][str(i)] and sha(o.read(f))==second['frame_hashes'][str(i)],'old frame')
        require(set(PARTS)<=extra,'incomplete practice')
        total=earlier|extra
        duration=second['audio_samples']/16
        require(all(0<=a<b<=duration for a,b in cues.values()),'audio timeline')
        with (HERE/'l1_corrections.tsv').open(encoding='utf8') as f:items=list(csv.DictReader(f,delimiter='\t'))
        edits=layer(items,blocks)
        require(set(edits)=={1233,1645,1647},'scope')
        for x in items:
            ids=set(map(int,x['frames'].split(',')))
            a,b=cues[int(x['cue'])]
            require(ids<=extra and any(a<=times[i]<b for i in ids),'support')
    stats=[]
    for j,(lo,hi,t) in enumerate(iv,1):
        a,b=cues[lo][0],cues[hi][1]
        ids={i for i in times if a<=times[i]<b}
        stats.append(dict(id=j,first=lo,last=hi,old=len(earlier&ids),pack=len(extra&ids),
                         union=len(total&ids),indexed=len(ids),accepted=False))
    counts={k:sum(r[k]>0 for r in stats) for k in ['old','pack','union','indexed']}
    inputs=list(packets(ROOT))
    return dict(source=KEY,media=m['video'],srt=m['captions'],audio_ms=duration,windows_in_duration=len(cues),
        pack=pack,prior_png=len(earlier),common_png=len(earlier&extra),unique_png=len(total),
        receipts_only=len(times)-len(total),with_png=counts,
        complete_parts=[j for j,x in enumerate(parts) if all(i in total for i,t in x['Codex']['shown'])],
        proposal_sha256=sha((HERE/'l1_corrections.tsv').read_bytes()),
        affected=touched(set(edits),inputs,parts),intervals=stats,model_calls=0,accepted=False,training=False)
if __name__=='__main__':print(json.dumps(reconcile(*sys.argv[1:]),indent=2))

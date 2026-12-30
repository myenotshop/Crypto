"""Offline assessment for L1. No editor, client, scheduler or student."""
from collections import Counter
from pathlib import Path
from statistics import median
from zipfile import ZipFile
import json
import math
import sys

BASE = Path(__file__).resolve().parent.parent / "hq14"
def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def check_preview(d):
    fixed = dict(build="0.5.16-pilot", stage="preview_only", media="L1-00",
                 models=0, editor_install_changed=False, full_lesson=False,
                 training=False, frames=126, sheets=33, same_bytes=True)
    for k,v in fixed.items():
        require(type(d.get(k)) is type(v) and d[k]==v, k)
    rows = d["runs"]
    require(len(rows)==8, "runs")
    for (arm,t),want in zip(rows,"ABBAABBA",strict=True):
        require(arm==want and type(t) in (float,int) and math.isfinite(t) and t>=0.00001, "ABBAABBA")
    a,b=([t for m,t in rows if m==k] for k in "AB")
    x,y=median(a),median(b)
    wins=sum(i>j for i,j in zip(a,b))
    linux=json.loads((BASE/"mini_linux.json").read_bytes())
    require(d["ordered_digest"]==linux["ordered_digest"], "check FFmpeg and pixels before comparing platforms")
    result=dict(baseline_s=x,candidate_s=y,factor=x/y,change_percent=100*(y/x-1),wins=wins)
    for k,v in result.items():
        # The application computes its summary before rounding individual times to 5 decimals.
        tolerance={"wins":0,"factor":.000051+.000005*(x+y)/(y*(y-.000005)),
                   "change_percent":.00501+.0005*(x+y)/(x*(x-.000005))}.get(k,.000056)
        require(type(d["result"][k]) in (int,float) and abs(d["result"][k]-v)<=tolerance,k)
    return dict(result, ranges=[[min(g),max(g)] for g in (a,b)],system=d['system'],
                ffmpeg=d['ffmpeg'],whole_lesson=False)

def projection():
    d=json.loads((BASE/"bounds.json").read_bytes())
    rows=[]
    for config in d['policies']:
        read=max(v['fifo_s'] for v in config['readers'].values())
        for saved in (0,345,380):
            slack=d['target_s']-d['prep_s']-d['tail_s']+saved-read
            rows.append(dict(width_each=config['width'],prep_saving_s=saved,
                         reading_s=read,margin_s=round(slack,3),
                         required_reading_factor=round(read/(read+slack),4),
                         slack_with_10pct_slowdown_s=round(slack-.1*read,3),
                         slack_after_10min_wait_s=round(slack-600,3)))
    return rows

def evaluate(archive,pack):
    sys.path.insert(0,str(BASE))
    from prompt_check import packets,run
    from compare_notes import audit
    from pack_review import reconcile
    from review_delta import change,layer,CAPTIONS,read,ROOT
    import csv
    source=reconcile(archive,pack)
    summary=audit(archive)
    require(all(summary[s]['all_cache_rows_match'] for s in "AB"),"saved text")
    inputs=list(packets(ROOT))
    raw=read(ROOT,CAPTIONS).strip().split('\n\n')
    originals={i:(i,*line.split('\n',2)[1:]) for i,line in enumerate(raw,1)}
    with (BASE/'l1_corrections.tsv').open(encoding='utf8') as f:
        edits=layer(list(csv.DictReader(f,delimiter='\t')),raw)
    require(originals[1134][2].endswith('тренду?') and originals[1135][2].startswith('Якщо ціна'),'reply boundary')
    changed=set()
    audio=set()
    core=set()
    for j,(_,_,data) in enumerate(inputs):
        if change(j,data,edits,originals)!=data:
            changed.add(j)
        for k in ('lines','context'):
            if any(r[0] in (1134,1135) for r in data[k]):
                audio.add(j)
                if k=='lines':
                    core.add(j)
    require(audio=={178,179,180} and core=={179},"audio review")
    review=audio|changed
    stats=Counter()
    pilot={}
    with ZipFile(archive) as z:
        for s in "AB":
            records=json.loads(z.read('notes/'+s+'.json'))
            cache={r['label']:r for r in records}
            for j in range(len(inputs)):
                a=cache[f'part-{j}']
                b=cache.get(f'zoom-{j}')
                stats["review" if j in review else "outside_edit_scope"]+=1+int(b is not None)
                if not b:
                    continue
                kept={(n,i) for n,i in a['reply']['links'] if i not in b['images']}
                final=kept|set(map(tuple,b['reply']['links']))
                old_cues={n for n,i in kept}-{n for n,i in b['reply']['links']}
                stats[s+"_links_without_reinspection"]+=len(kept)
                stats[s+"_merged_links"]+=len(final)
                stats[s+"_with_cues_only_in_overview"]+=bool(old_cues)
                if j in (280,281,282):
                    pilot[s+str(j)]=dict(overview=a['output'],zoom=b['output'],
                        overview_input=a['input'],zoom_input=b['input'],detail=b['images'],
                        old_links=len(kept),total=len(final),overview_only_cues=sorted(old_cues))
    require(len(pilot)==6 and stats["review"]+stats["outside_edit_scope"]==1507,"counts")
    return dict(training=False,approved=False,model_calls=0,inputs=run(archive),
                audio_review=sorted(audio),previous_review=sorted(changed),review=sorted(review),
                counts=stats,pilot=pilot,frames=source['unique_png'],missing=source['receipts_only'],
                intervals_with_frames=source['with_png']['union'],projection_only=projection())

if __name__=="__main__":
    if len(sys.argv)==2:
        out=check_preview(json.loads(Path(sys.argv[1]).read_bytes()))
    else:
        out=evaluate(*sys.argv[1:])
    print(json.dumps(out,ensure_ascii=False,indent=2))

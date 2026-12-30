"""Expand each cue, chart and term into a pending record. Links are not verdicts."""
import io,contextlib,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    from audit import cues,rows,root,extra,expand
base=Path(__file__).resolve().parent
units=json.loads((base/'course.json').read_bytes())
flags=json.loads((root/'tools/hq15/coverage37/flags.json').read_bytes())
def compact(items):
    out=[]
    for n in sorted(items):
        if out and out[-1][1]+1==n:out[-1][1]=n
        else:out.append([n,n])
    return ','.join(str(a) if a==b else f'{a}-{b}' for a,b in out)
old={int(r['id']):expand(r['реплики']) for r in rows}
new={i:expand(v) if v else set() for i,v in extra.items()}
def links(ix,k):
    return [i for i,a in ix.items() if k in a]
def all_records():
    for u in units:
        yield u['id'],'section',u['source'],[],[],[]
        for i,t in enumerate(u.get('terms',[]),1):
            yield f"{u['id']}.T{i:02d}",'term',t['term'],[],[],[]
        for i,name in enumerate(u['charts'],1):
            yield f"{u['id']}.P{i:02d}",'chart',name,[],[],[]
    for k,t in cues.items():
        yield f'S{k:04d}','subtitle',t,links(old,k),links(new,k),[f for f,v in flags.items() if k in v]
def ledger():
    for key,kind,ref,skills,supplement,warnings in all_records():
        yield dict(id=key,kind=kind,ref=ref,skill_links=skills,proposed_links=supplement,
                   review_flags=warnings,teaching='unassessed',exam_credit=False)
if __name__=='__main__':
    records=list(ledger())
    if len(set(r['id'] for r in records))!=len(records):raise ValueError('duplicate source')
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
    missing=set(cues)-set.union(*old.values())
    print(json.dumps(dict(source_records=len(records),subtitles=len(cues),outside_original_map=len(missing),
        additional_unique=len(missing&set.union(*new.values())),still_to_classify_outside_map=compact(missing-set.union(*new.values())),
        needs_visual_link_review=len(set(flags['no_link'])|set(flags['adjacent_only'])),
        credit=False),indent=2))

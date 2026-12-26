"""Open synthetic AI03 memory and veto experiment, no external providers."""
from pathlib import Path
from time import perf_counter_ns
from collections import Counter
from tempfile import TemporaryDirectory
import sys,json,sqlite3
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ai02'))
from replay import answer, bars, packet, encode

def cases():
    for flip in (False,True):
        for i,(tail,truth) in enumerate((
          ([527,515],'mark'),([525,515],'mark'),([528,515],'no_match'),
          ([524,515],'no_match'),([527,527,515],'candidate'),([525,525,515],'candidate'))):
            highs=[512,527,514,520]+tail
            x=bars(highs,[478]*len(highs),82020+i)
            if flip:
                for q in x:
                    q.update(h=1000-q['l'],l=1000-q['h'],o=1000-q['o'],c=1000-q['c'])
            for mode in ('full','drop','late'):
                ep=f'{int(flip)}-{i}-{mode}'
                n=len(x)
                visible=[dict(q) for q in x]
                memory=(ep,3,encode(x[2]))
                if mode=='drop': del visible[2]
                if mode=='late':
                    visible[2]['received']=n+1
                    memory=None
                yield ep,mode,packet(visible,n,n),memory,truth if mode!='late' else 'abstain'

def restore(ep,p,m):
    if not m or m[0]!=ep or not 3<=m[1]<=p['t']: return p
    try: row=json.loads(m[2])
    except (ValueError,TypeError): return p
    if (type(row)!=dict or row.get('stream')!='SIM/M1' or row.get('end')!=3
            or type(row.get('received'))!=int or not 3<=row['received']<=m[1]
            or row.get('final') is not True or any(q['end']==3 for q in p['rows'])): return p
    return packet(p['rows']+[row],p['t'],p['length'],p['tolerance'],p['shelf'])

def exact(p):
    by={q['end']:q for q in p['rows']}
    return 2 in by and 5 in by and any(by[2][f]==by[5][f] for f in 'hl'
        if by[2][f]!=by[1][f])

def strict(p):
    by={q['end']:q for q in p['rows']}
    return all(k in by for k in (4,5,6)) and (by[5]['h']>max(by[4]['h'],by[6]['h'])
        or by[5]['l']<min(by[4]['l'],by[6]['l']))

def run(folder):
    rows=list(cases())
    path=folder/'prior.db'
    with sqlite3.connect(path) as db:
        db.execute('create table past(ep text primary key, saved integer, raw text)')
        db.executemany('insert into past values(?,?,?)',[x[3] for x in rows if x[3]])
    db.close()
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    rec={}
    timings={}
    calls=Counter()
    def save(stage,ep,input_,ans):
        with (folder/'first.jsonl').open('a') as f:
            print(encode(dict(stage=stage,ep=ep,input=input_,answer=ans)),file=f)
    for stage in ('off','on','swapped','off_again'):
        for i,(ep,_,p,_,_) in enumerate(rows):
            t=perf_counter_ns()
            if stage in ('on','swapped'):
                calls[stage]+=1
                key=ep if stage=='on' else rows[(i+1)%len(rows)][0]
                m=db.execute('select * from past where ep=?',(key,)).fetchone()
                inp=restore(ep,p,m)
            else: inp=p
            out=answer(inp)
            timings[stage,ep]=perf_counter_ns()-t
            save(stage,ep,inp,out)
            rec[stage,ep]=(inp,out)
    db.close()
    assert len(rec)==144
    summary={}
    for stage in ('off','swapped','on','on+A','on+B','on+AB','off_again'):
        counts=Counter()
        for ep,mode,p,m,truth in rows:
            start=stage.split('+')[0]
            inp,out=rec[start,ep]
            if stage in ('swapped','off_again'):assert rec['off',ep]==(inp,out)
            if mode=='drop':
                assert restore(ep,p,(ep,p['t']+1,m[2]))==p
                assert restore(ep,p,(ep,3,'?'))==p
                assert rec['off',ep][1]['action']=='abstain'
            votes=[]
            t=perf_counter_ns()
            for label,fn in [('A',exact),('B',strict)]:
                if label in stage:
                    calls[stage+':'+label]+=1
                    votes.append(fn(inp))
            ms=(timings[start,ep]+perf_counter_ns()-t)/1e6
            assert ms<1000
            action=out['action']
            if action in ('mark','candidate') and not all(votes): action='abstain'
            counts['max_ms']=max(counts['max_ms'],round(ms,2))
            if action=='abstain':
                counts['refusal' if truth=='abstain' else 'miss']+=1
            else: counts['ok' if action==truth else 'wrong']+=1
            if action!=truth and rec['on',ep][1]['action']==truth: counts['lost_vs_on']+=1
            if truth=='abstain': assert action=='abstain'
        summary[stage]=dict(counts)
    return summary,dict(calls),(folder/'first.jsonl').read_bytes()

if __name__=='__main__':
    with TemporaryDirectory() as d:
        result,calls,records=run(Path(d))
    with TemporaryDirectory() as d:
        again,calls2,other=run(Path(d))
    assert records==other and calls==calls2
    print(encode(dict(results=result,calls=calls,repeat=True)))

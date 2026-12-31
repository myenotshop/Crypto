"""Offline upper-interest check: exact reuse of earlier wording. A new answer is already known here."""
import runpy,io,contextlib,json,collections,re,sys,statistics,difflib
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    m=runpy.run_path(str(Path(__file__).with_name('exact_window.py')))
from bundle import digest,encode,Incomplete
e=m['e']
fields=('observations','rules','gaps')
def tokenize(s):return re.findall(r'\s+|\w+|[^\w\s]',s)
def delta(a,b,minimum):
    left,right=tokenize(a),tokenize(b)
    assert ''.join(left)==a and ''.join(right)==b
    pieces=[]
    i=0
    for l,r,n in difflib.SequenceMatcher(None,left,right,autojunk=False).get_matching_blocks():
        if n==0:break
        fragment=''.join(left[l:l+n])
        if len(fragment)<minimum:continue
        if r>i:pieces.append(''.join(right[i:r]))
        pieces.append((l,n))
        i=r+n
    if i<len(right):pieces.append(''.join(right[i:]))
    return pieces
def restore(parent,recipe):
    tokens=tokenize(parent)
    out=[]
    for step in recipe:
        if isinstance(step,str):out.append(step)
        else:
            a,b=step
            assert type(a)==type(b)==int and a>=0 and b>0 and a+b<=len(tokens)
            out.extend(tokens[a:a+b])
    return ''.join(out)
def chars(obj):return len(encode(obj).decode())
def audit(s):
    totals=collections.Counter()
    samples=[]
    by_field=collections.Counter()
    rules_equal=[]
    detail=[]
    for i in range(378):
        key=s,'zoom-'+str(i)
        if key not in e['ref']:continue
        parent=json.loads(e['ref'][s,'part-'+str(i)])['reply']
        raw=json.loads(e['ref'][key])
        child=raw['reply']
        assert raw['output']==digest(encode(child))
        totals['zooms']+=1
        same=0
        patch={k:v for k,v in child.items() if k not in fields}
        for f in fields:
            if child[f]==parent[f]:
                same+=1
                by_field[f]+=1
                if f=='rules':rules_equal.append(i+1)
            if child[f].strip().casefold()==parent[f].strip().casefold():by_field['case '+f]+=1
            patch[f]=delta(parent[f],child[f],32)
        rebuilt={**patch,**{f:restore(parent[f],patch[f]) for f in fields}}
        assert encode(rebuilt)==encode(child)
        if same==3:totals['all three same']+=1
        if same==0:totals['all three differ']+=1
        request=chars(patch)
        full=chars(child)
        # Optimistic choice after seeing actual output. Parent, task and metadata cost excluded.
        best=min(request,full)
        samples.append(full-best)
        detail.append((full-best,i+1,full,request))
        totals['full']+=full
        totals['delta']+=request
        totals['oracle']+=best
        totals['longer or equal']+=request>=full
        if s=='B' and i>=220:
            totals['tail full']+=full
            totals['tail oracle']+=best
    print(s,dict(totals))
    print('identical',dict(by_field))
    print('oracle fraction saved',round(1-totals['oracle']/totals['full'],6),'median reduction',statistics.median(samples))
    print('largest reduction, part, full, delta',sorted(detail,reverse=True)[:4])
    print('identical rules at parts',rules_equal)
    if s=='B':print('tail oracle fraction',round(1-totals['tail oracle']/totals['tail full'],6))
if __name__=='__main__':
    for side in 'AB':audit(side)
    print('Retrospective word matching only. Not an optimal encoding, tokenizer, model experiment or permission to omit any zoom.')

"""Test which ready summaries survive after one missing reply. Controlled upper texts only."""
import ast,runpy,io,contextlib,sys,collections,json
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    g=runpy.run_path(str(Path(__file__).with_name('one_gap.py')))
reader=g['reader']
r=g['r']
notes=[{k:p['Claude Code'][k] for k in ('first','last','observations','rules','gaps')} for p in r['parts']]
code=Path(sys.argv[5]).read_bytes()
# Source already checked by timing20.load. Reuse the merge function body exactly.
target,=[f for f in ast.walk(ast.parse(code)) if isinstance(f,ast.FunctionDef) and f.name=='merge']
scope={}
exec(compile(ast.Module(body=[target],type_ignores=[]),'<merge>','exec'),scope)
def fake(lo,hi,amount,changed):
    x=dict(first=lo,last=hi,observations='',rules='в',gaps='г')
    delta=amount-len(reader['flatten'](x))
    x['observations']=('б' if changed else 'а')*min(4200,delta)
    x['rules']+='а'*min(4199,max(0,delta-4200))
    x['gaps']+='а'*max(0,delta-8399)
    assert reader['validate'](x,lo,hi)==x and len(reader['flatten'](x))==amount
    assert all(0<len(x[f])<=4200 for f in ('rules','gaps','observations'))
    return x
def replay(archive,edits,amount=6200,data=notes):
    invoked=[];entries={};sizes=[]
    def ask(label,lo,hi,task,batch,images,stage):
        assert stage=='merge' and not images and label not in entries
        # Compare full arguments in one fixed environment. No real cache path or delivery.
        key=reader['flatten']([label,lo,hi,task,batch,images,stage])
        if label in archive and key==archive[label][0]:
            reply=archive[label][1]
        else:
            invoked.append(label)
            reply=fake(lo,hi,amount if depth==0 else 5100,label in edits)
        entries[label]=(key,reply)
        return reply
    scope.update(ask=ask)
    depth=0
    while len(data)>1:
        scope.update(depth=depth)
        groups=list(reader['group_notes'](data))
        sizes.append(tuple(map(len,groups)))
        assert len(groups)<len(data)
        data=list(map(scope['merge'],enumerate(groups)))
        depth+=1
    return entries,invoked,sizes,data[0]
for amount in (6200,6600,5100):
    saved,calls,tree,root=replay({},set(),amount)
    assert len(calls)==len(saved)
    print('lower synthetic length',amount,'calls',len(calls),'upper grouping',tree[1:])
    assert not replay(saved,{},amount)[1]
    for j in range(38):
        missing=f'roll-0-{j}'
        cache={k:v for k,v in saved.items() if k!=missing}
        same=replay(cache,set(),amount)
        assert same[1]==[missing] and same[0]==saved and same[-1]==root
        next_group=replay(cache,{missing},amount)
        assert len(next_group[1])==2 and next_group[1][0]==missing
        second=next_group[1][1]
        if second.startswith('roll-1'):assert root==next_group[-1] and saved['roll-2-0']==next_group[0]['roll-2-0']
        chain=replay(cache,{missing,second},amount)
        assert len(chain[1])==(3 if second.startswith('roll-1') else 2)
        if j in (5,37):print(j,same[1],next_group[1],chain[1])
    # Change only one part. Resolve all affected lower calls with identical bounds-dependent replies.
    for n in [1,1861,1862]:
        edit=notes.copy()
        edit[150]=dict(notes[150],gaps=notes[150]['gaps']+'я'*n)
        entries,calls,sizes,summary=replay(saved,set(),amount,edit)
        assert sum(k.startswith('roll-0-') for k in calls)==(1 if n<1862 else 23)
        print('B151',n,collections.Counter(k.split('-')[1] for k in calls),'same root',summary==root)
print('114 single removals x 3 feedback choices. Synthetic merges only, no inference on historic texts.')

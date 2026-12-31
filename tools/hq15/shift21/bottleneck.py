"""Last attempt only. Counterfactuals over write gaps, never model or quota measurements."""
import sys,hashlib,zipfile,json,datetime,heapq
if not __debug__:raise RuntimeError()
with open(sys.argv[1],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
with zipfile.ZipFile(sys.argv[1]) as z:
    m=json.loads(z.read('index.json'))
    events=sorted([(r['mtime_ns'],r['label'],s) for s in 'AB' for r in json.loads(z.read('notes/'+s+'.json'))]+
                  [(t,k,s) for s in 'AB' for k,t in m['summary_times_ns'][s].items()])
# Report 5f033ae35d70a6f59cf45705b1694d612aac92ee (Git blob).
start=datetime.datetime.fromisoformat('2026-12-30T00:57:03Z').timestamp()
stage=12486.661286600003
total=12634.107
outside=total-stage
def extract(slack):
    return [(t,k,s) for t,k,s in events if 82.062-slack<=t/1e9-start<=12568.705+slack]
run=extract(1)
assert run==extract(-0.5) and len(run)==357 and len(events)-len(run)==1238
assert all(s=='B' for t,k,s in run)
dur={k:(t-p)/1e9 for (p,_,_),(t,k,_) in zip(run,run[1:])}
assert len(dur)==356 and min(dur.values())>0
stages=['part','zoom','roll-0','roll-1','roll-2']
names=[k for t,k,s in run]
assert [sum(k.startswith(category+'-') for k in names) for category in stages]==[158,155,38,5,1]
expected=[kind+'-'+str(i) for i in range(220,378) for kind in ('part','zoom') if kind=='part' or kind+'-'+str(i) in dur]
expected.extend(f'roll-{d}-{i}' for d,num in enumerate((38,5,1)) for i in range(num))
assert names==expected
extra=stage-sum(dur.values())
assert 0<extra<71
print('B only; 357 writes vs 361 calls; 356 gaps, unassigned stage remainder s',round(extra,3))
saved={}
for level in stages:
    jobs=[v for k,v in dur.items() if k.startswith(level+'-')]
    saved[level]=sum(jobs)
    print(level,len(jobs),'gaps s',round(sum(jobs),3))
for removed in [['roll-0','roll-1','roll-2'],['zoom'],['zoom','roll-0','roll-1','roll-2']]:
    residual=total-sum(saved[k] for k in removed)
    print('unrealistic elimination',','.join(removed),'residual s',round(residual,3),'factor',round(total/residual,3))
def simulate(width,cap,overhead):
    def pool(jobs):
        lanes=[0.]*min(width,cap)
        for x in jobs:heapq.heapreplace(lanes,lanes[0]+x)
        return max(lanes)
    tail=sum(pool([dur[k] for k in names if k.startswith(f'roll-{d}-')]) for d in range(3))
    reads=pool([dur.get(f'part-{i}',0)+dur.get(f'zoom-{i}',0) for i in range(220,378)])
    return outside+extra+(reads+tail)*(1+overhead)
assert abs(simulate(1,1,0)-total)<1e-6
for w in [1,2,4,8,10,12,16,20,24,32,48,64,128,158]:
    projected=simulate(w,w,0)
    assert abs(simulate(w,1,0)-total)<1e-6
    print('slots',w,'s',round(projected,2),'factor',round(total/projected,3),'s if +20%',round(simulate(w,w,.2),2))
for goal in [1800,total/20]:
    for overhead in [0,.2]:
        first=next((w for w in range(1,159) if simulate(w,w,overhead)<=goal),None)
        print('target s',round(goal,3),'cost surcharge',overhead,'first passing width in this simulation',first)
print('With one service slot all widths return the original duration; no provider capacity inferred.')

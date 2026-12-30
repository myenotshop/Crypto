"""All image changes with equal counts, plus guards for reading an archival projection."""
import io,contextlib,runpy,json,collections,copy
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):z=runpy.run_path(str(Path(__file__).with_name('revisions_zoom.py')))
e=z['e']
ref,parts,sides,index=(e[k] for k in ('ref','parts','sides','index'))
from bundle import encode,address,read,Incomplete
from timing20 import digest
def guard(s,i,packet,projection):
    keys=address(ref,s,i)
    read(ref,keys,packet)
    stages=[json.loads(data) for data in packet]
    board=stages[0]['reply']
    last=stages[-1]['reply']
    old=set(map(tuple,board['links']))
    detail=set(board['detail'])
    final={(n,k) for n,k in old if k not in detail}|set(map(tuple,last['links']))
    expected=sorted(final)
    if encode(projection)!=encode(expected):raise Incomplete()
    return old,final
trials=collections.Counter()
def reject(s,i,raw,projection,reason):
    try:guard(s,i,raw,projection)
    except Incomplete:trials[reason]+=1
    else:raise AssertionError(reason)
for s,who in sides.items():
    rawids=set()
    finalids=set()
    changes=[]
    images=[]
    for i,p in enumerate(parts,1):
        packet=tuple(ref[k] for k in address(ref,s,i))
        projection=sorted((n,k) for n in e['c'] for j,k in index[s,n] if j==i)
        old,final=guard(s,i,packet,projection)
        rawids.update(n for n,k in old)
        finalids.update(n for n,k in final)
        if len(old)==len(final) and old!=final:
            changes.append(i)
            reject(s,i,packet,sorted(old),'stale same total')
        reject(s,i,packet[:-1],projection,'missing last')
        if len(packet)==2:reject(s,i,packet[::-1],projection,'wrong order')
        if projection:
            reject(s,i,packet,projection+projection[:1],'duplicate link')
            reject(s,i,packet,projection[1:],'lost link')
            n,k=projection[0]
            reject(s,i,packet,[(True,k),*projection[1:]],'bool cue')
        for j,body in enumerate(packet):
            payload=json.loads(body)
            for attr in ('links','anchors'):
                if not payload['reply'][attr]:continue
                changed=copy.deepcopy(payload)
                values=changed['reply'][attr]
                if attr=='links':values.append(values[0])
                else:values.pop()
                changed['output']=digest(encode(changed['reply']))
                reject(s,i,packet[:j]+(encode(changed),)+packet[j+1:],projection,'altered '+attr+' with updated checksum')
        for k in sorted(p[who]['zoom']):
            a={n for n,f in old if k==f}
            b={n for n,f in final if k==f}
            if a!=b and len(a)==len(b):
                images.append((i,k,sorted(a-b),sorted(b-a)))
                swap=sorted((final-{(n,k) for n in b})|{(n,k) for n in a})
                reject(s,i,packet,swap,'stale one image at same total')
    print('side',s,'parts same total',len(changes),changes)
    print('newly linked',len(finalids-rawids),sorted(finalids-rawids))
    print('no longer linked',len(rawids-finalids),sorted(rawids-finalids))
    print('same total per image',len(images),'part | image | removed | added')
    for i,k,removed,added in images:print(i,k,removed,added,sep=' | ')
    assert (len(images),len(changes))=={'A':(30,6),'B':(40,15)}[s]
print('negative controls',sum(trials.values()),dict(trials))

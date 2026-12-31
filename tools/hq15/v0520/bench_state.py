"""Check compact plan, full vs changed-only UI state reads, recovery from a stale revision."""
import sys,os,runpy,time,statistics,tempfile,json,zipfile,sqlite3,threading
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    os.environ['LOCALAPPDATA']=tmp
    versions=[]
    for index,name in enumerate(sys.argv[1:3]):
        d=root/str(index);d.mkdir()
        with zipfile.ZipFile(name) as z:z.extractall(d)
        s=runpy.run_path(str(d/'Енот.pyw'))['service']
        versions.append(s)
    old,new=versions
    assert [x for x in old.unpack_plan()['tasks'] if x['id'] in [36,38,41,86,129]]==new.unpack_plan()['tasks']
    def bench(fn,n=10):
        med=[]
        for _ in range(5):
            t=time.perf_counter()
            for j in range(n):fn()
            med.append((time.perf_counter()-t)*1000/n)
        return round(statistics.median(med),4)
    metrics={'plan_ms':[bench(v.unpack_plan,3) for v in versions]}
    for num in (2,100):
        hubs=[]
        for i,v in enumerate(versions):
            folder=root/str(num*10+i);folder.mkdir()
            with patch.object(v.Hub,'startqueue',lambda h:None):h=v.Hub(folder)
            with h.connect() as c:
                for n in range(num):
                    item=dict(text='Идея '+str(n),links=[],files=[],at='0')
                    c.execute("INSERT INTO ideas (fingerprint,data,status,result) VALUES(?,?,'done',?)",(str(n),json.dumps(item),'1'*1200))
            hubs.append(h)
        a,b=hubs
        state=b.state();rev=state['revision']
        assert a.state()['rows']==state['rows']
        def full():return old.encoded(a.action(dict(cmd='state')))
        def delta():return new.encoded(b.action(dict(cmd='state',revision=rev)))
        assert json.loads(delta())['rows'] is None
        metrics[num]=dict(milliseconds=[bench(full,50),bench(delta,50)],bytes=[len(full()),len(delta())])
        with b.connect() as c:c.execute("UPDATE ideas SET result='changed' WHERE id=1")
        latest=json.loads(delta());assert latest['rows'][0]['result']=='changed'
        assert latest['revision']!=rev and b.state('unknown')['rows']==latest['rows']
        b.reader.close()
    print(json.dumps(metrics,indent=2))

from pathlib import Path
import sys,tempfile,os,zipfile,time,runpy,json,sqlite3
from unittest.mock import patch
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    os.environ['LOCALAPPDATA']=td
    with zipfile.ZipFile(sys.argv[1]) as z:z.extractall(root)
    s=runpy.run_path(str(root/'Енот.pyw'))['service']
    logs=[]
    def fake(job,home,mark):
        mark();logs.append(job['text']);return job['text']+' OK'
    def idle(h):
        for n in range(1000):
            if not h.worker:return
            time.sleep(.01)
        raise AssertionError()
    with patch.object(s,'analyze',fake):
        prior=root/'v4.4';prior.mkdir()
        h=s.Hub(prior)
        item=dict(text='Первая',links='https://example.org',tokens=[])
        assert h.add(item)['number']==1 and h.add(item)['duplicate']
        h.add(dict(item,text='Вторая'));idle(h)
        assert logs==['Первая','Вторая']
        h.reader.close()
        new=root/'v4.5';new.mkdir()
        hub=s.Hub(new);idle(hub)
        stamp=hub.state()['revision']
        assert hub.state(stamp)['rows'] is None and logs==['Первая','Вторая']
        assert [r['result'] for r in hub.state()['rows']]==['Первая OK','Вторая OK']
        hub.add(dict(item,text='Третья'));idle(hub)
        assert hub.state(stamp)['rows'][2]['result']=='Третья OK'
        hub.reader.close()
        print('FIFO, no repeat, 4.4 to 4.5 ideas, stale state OK')

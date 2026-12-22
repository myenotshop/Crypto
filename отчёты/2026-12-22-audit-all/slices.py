"""Run python slices.py path/to/tools/scr-slices-summary.py (e9e50927)."""
import json, runpy, sys
from pathlib import Path
from tempfile import TemporaryDirectory
read_records = runpy.run_path(sys.argv[1])['read_records']
with TemporaryDirectory() as temp:
    def item(name, payload):
        p=Path(temp)/name
        p.write_text(json.dumps(payload)+'\n',encoding='utf8')
        return str(p)
    a=dict(key=11,v='SLICE/0.1',status='active')
    b=dict(a,status='gap')
    f=item('a.ndjson',a)
    g=item('b.ndjson',b)
    for files in [[f,g],[g,f],[item('schema.ndjson',dict(a,v='SLICE/9'))],[item('type.ndjson',[])]]:
        try:
            rows,_,bad=read_records(files)
            print([Path(x).name for x in files],rows,'bad',bad)
        except Exception as exc:
            print(type(exc).__name__,str(exc))

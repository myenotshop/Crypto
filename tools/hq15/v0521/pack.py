"""Build a single offline-installable update of the existing navigator, without tokens."""
from build import *
import tempfile,edits
sys.path.insert(0,str(HERE.parent))
from patch37.fast_reports import patch as speed
from memory37.fast_memory import local_readers
def package(zero,launcher,nav,dest):
    with tempfile.TemporaryDirectory() as tmp:
        target=build(zero,launcher,Path(tmp))
        with zipfile.ZipFile(target) as z:
            study=z.read(z.namelist()[0]).split(b'\n',1)[1].decode().replace('\r\n','\n')
    original=io.BytesIO(base64.b64decode(launcher.read_bytes().split(b'PACK="""')[1].split(b'"""')[0]))
    embedded=io.BytesIO()
    with zipfile.ZipFile(original) as old,zipfile.ZipFile(embedded,'w') as z:
        local=local_readers({n:old.read(n).decode().replace('\r\n','\n') for n in ('video_memory.py','video_memory_v2.py')})
        local['evidence45.py']=(HERE/'evidence45.py').read_text('utf8')
        for name,text in local.items():
            compile(text,name,'exec')
            z.writestr(zipfile.ZipInfo(name,(2026,12,30,15,0,0)),text.encode(),compress_type=zipfile.ZIP_DEFLATED)
        for member in old.namelist():
            payload=old.read(member)
            if member in ('legacy_delivery.py','delivery.py','quick.py','engine.py'):
                code=speed(member,payload.decode().replace('\r\n','\n'))
                if member in ('legacy_delivery.py','delivery.py'):
                    code=code.replace('from video_memory','from fast_video_memory')
                if member=='engine.py':code=edits.patch(code)
                compile(code,member,'exec')
                payload=code.encode()
            if member=='engine.py':
                code=payload.decode().replace('import auto_subs','import auto_subs,zip_stream')
                before="z.write(f,f.name,compress_type=zipfile.ZIP_STORED if f.suffix=='.png' else zipfile.ZIP_DEFLATED)"
                check="any(Path(n).name!=n or linked(root/n) or fingerprint(root/n)!=h for n,h in wanted.items())"
                assert code.count(before)==code.count(check)==1
                code=code.replace(before,'zip_stream.write_member(z,f)').replace(check,'not zip_stream.verify_set(root,wanted,fingerprint,linked)')
                compile(code,member,'exec');payload=code.encode()
            z.writestr(zipfile.ZipInfo(member,(2026,12,30,14,0,0)),payload,compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('zip_stream.py',(2026,12,30,14,0,0)),(HERE/'zip_stream.py').read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('video_worker.py',(2026,12,30,13,0,0)),(HERE/'video_worker.py').read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    module=embedded.getvalue()
    study+='\nimport io\nEDITOR_SHA='+repr(sha(module))+'\nEDITOR='+repr(base64.b64encode(module))+'\n'
    study+=(HERE/'owned.py').read_text('utf8')+'\n'+(HERE/'video.py').read_text('utf8')+'\n'+(HERE/'inbox.py').read_text('utf8')
    compile(study,'study.py','exec')
    with zipfile.ZipFile(nav) as z:
        raw=z.read('Енот.pyw')
        assert sha(raw)=='0f36e5cbee954060081a638c262f0da27365941eec82578fb4f077d18e5ec770'
        cmd=z.read('Запуск.cmd').decode().replace(' -3 "Енот.pyw"',' -3 -I -B "Енот.pyw"').replace('exe "Енот.pyw"','exe -I -B "Енот.pyw"')
    cmd=cmd.replace('(3, 9)','(3, 12)').replace('Python 3.9','Python 3.12').replace('Как открыть.txt','Начни здесь.txt').replace('python "Енот.pyw"','python -I -B "Енот.pyw"')
    page=raw.decode().replace('\r\n','\n')
    def replace(a,b):
        nonlocal page
        assert page.count(a)==1,a
        page=page.replace(a,b)
    replace('if not re.fullmatch(CODE,c) or c in seen',r'if not re.fullmatch(r"(?:[A-Z]{1,16}[0-9]{2,4}|[A-Z][A-Z0-9]{0,15}(?:-[A-Z0-9]{1,16}){1,4})",c) or c in seen')
    replace('link_in(cols[1],sha) or link_in(cols[3],sha)','link_in(cols[1],sha) or link_in(cols[3],sha) or link_in(cols[0],sha)')
    replace('id="jump" hidden','id="jump"')
    replace('<a href="#tasks">Выбрать задачу','<a id="ideaJump" class="newAction" href="#desk">Идеи</a><a id="studyJump" href="#desk">Спорные места Л1</a><a href="#tasks">Выбрать задачу')
    replace('<div id="warning" hidden role="alert"></div>','<div id="warning" hidden role="alert"></div>\n'+(HERE/'panel.html').read_text('utf8'))
    replace('</style></head>',(HERE/'panel.css').read_text('utf8')+'</style></head>')
    replace('</script></body>',(HERE/'panel.js').read_text('utf8')+'</script></body>')
    replace('Енот · Только чтение.','Енот · Координатор 4.5. Очередь идей хранится на этом компьютере.')
    replace('APP_VERSION = "v4.1"','APP_VERSION = "v4.5"')
    replace('class ViewHandler(BaseHTTPRequestHandler):','''import hashlib,types
def load_study():
    raw=MODULE_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest()!="'''+sha(study.encode())+'''":raise RuntimeError("Изменён модуль")
    m=types.ModuleType("study")
    m.__file__=str(MODULE_PATH)
    exec(compile(raw,"study.py","exec"),m.__dict__)
    return m
MODULE_PATH=Path(__file__).resolve().with_name("study.py")
service=load_study()
class ViewHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        service.post_handler(self)
''')
    replace('self.monitor=Monitor(folder)','self.monitor=Monitor(folder)\n        self.hub=service.Hub(folder)')
    replace('    with LocalPage(folder) as s:', '    with service.exclusive(folder), LocalPage(folder) as s:')
    replace('s.monitor.data=Monitor(root/"v4").data','s.monitor.data=Monitor(root/"v4.4").data or Monitor(root/"v4.3").data or Monitor(root/"v4.2").data or Monitor(root/"v4.1").data or Monitor(root/"v4").data')
    replace('or s.monitor.lock.locked():','or s.monitor.lock.locked() or s.hub.worker or s.hub.video.busy or s.hub.audit.busy:')
    compile(page,'Енот.pyw','exec')
    output=dest/'Enot-Coordinator-4.5.zip'
    with zipfile.ZipFile(output,'w') as z:
        for name,data in [('Енот.pyw',page),('study.py',study),('Запуск.cmd',cmd),('Начни здесь.txt',(HERE/'guide.txt').read_text('utf8'))]:
            z.writestr(zipfile.ZipInfo(name,(2026,12,30,13,0,0)),data.encode(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as z:assert z.testzip() is None
    print(output,sha(output.read_bytes()))
    return output
if __name__=='__main__':package(*map(Path,sys.argv[1:]))

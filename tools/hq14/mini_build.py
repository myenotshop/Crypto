"""Build a self-contained Windows pilot from the L1 manifest. No media bundled."""
import json, sys, zipfile,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
def build(dest,source):
    parts=json.loads((here/'pilot_input.json').read_bytes())
    with zipfile.ZipFile(source) as z:
        idx=z.read("index.json")
        if hashlib.sha256(idx).hexdigest()!="bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca":
            raise ValueError("L1-00 index")
        data=json.loads(idx)
        for p in parts:
            for i,t in p['frames']:
                if data['selected'][str(i)]!=t: raise ValueError(i)
    header='@echo off & setlocal DisableDelayedExpansion & chcp 65001 >nul & echo ENOT L1 - 0.5.16 - Opening test window. Keep this console open. & python.exe -I -B -X utf8 -x "%~f0" & if errorlevel 1 (pause & exit /b 1) else (exit /b 0)'
    template=(here/'mini_app.py').read_text('utf8')+(here/'mini_ui.py').read_text('utf8')
    code=template.replace('PILOT = None','PILOT = '+repr(parts),1)
    assert code!=template
    compile(code,'Pilot','exec')
    dest.mkdir(exist_ok=True,parents=True)
    app=dest/'Enot-L1-Pilot.cmd'
    app.write_bytes((header+'\n'+code).replace('\n','\r\n').encode())
    target=dest/'Enot-L1-Pilot-0.5.16.zip'
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.write(app,app.name)
    with zipfile.ZipFile(target) as z:
        assert z.namelist()==[app.name] and z.testzip() is None and z.read(app.name)==app.read_bytes()
    print(target,hashlib.sha256(target.read_bytes()).hexdigest())
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))

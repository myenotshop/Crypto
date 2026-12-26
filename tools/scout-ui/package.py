"""Package a working checkout. Only ship dependencies of the verified local case."""
from pathlib import Path
import sys, tempfile, zipfile, subprocess, json
from hashlib import sha256
here=Path(__file__).resolve().parent
modules={
'brain02':'fixture focus_session journal link_m1 review',
'enot-eval':'''audit_schedule capital case_desktop case_export case_pairs case_screen costs
efficiency entry_eligibility equity_grid exit_eligibility filter_evidence linked listing_radar
m1_horizon m1_turnover memory minute_chart paired_order panel partial_results radar_rehearsal
test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar tick_horizon trial volume_scan'''}
def collect():
    return {f'tools/{folder}/{name}.py':(here.parent/folder/(name+'.py')).read_bytes()
            for folder,names in modules.items() for name in names.split()}
def pack(path,html,rev):
    files=collect()
    files['Разведчик.pyw']=(here/'Разведчик.pyw').read_bytes()
    files['Как открыть.txt']=(here/'Как открыть.txt').read_text(encoding='utf8').replace('REVISION',rev).replace('\r\n','\n').replace('\n','\r\n').encode('utf-8-sig')
    files['Запуск.cmd']=('@echo off\ncd /d "%~dp0"\nwhere py >nul 2>nul\nif not errorlevel 1 (\n  py -3 -I -B "start.py"\n) else (\n  python -I -B "start.py"\n)\nif errorlevel 1 pause\n').replace('\n','\r\n').encode('ascii')
    files['start.py']=files['Разведчик.pyw']
    files[html.name]=html.read_bytes()
    files['manifest.json']=json.dumps({k:sha256(v).hexdigest() for k,v in files.items()},ensure_ascii=False,indent=2).encode()
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,b in files.items():
            z.writestr(name,b)
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        target=Path(tmp)/'Енот учебный экран'
        z.extractall(target)
        for k,v in files.items():
            assert (target/k).read_bytes()==v
        for action in ('new','reopen','result','failure','loss','restart'):
            subprocess.run([sys.executable,'-I','-B',str(here/'verify.py'),action],cwd=target,check=True)
    print('OK',len(files),path.stat().st_size)
if __name__=='__main__':
    pack(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

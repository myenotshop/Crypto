"""Offline entry point for the checked, embedded 0.5.15 editor."""
from pathlib import Path
import sys,os,json,contextlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
if __name__=='__main__' and sys.stdin.buffer.readline()!=b'RUN\n':raise SystemExit(2)
import quick,watch,auto_subs
def emit(**kw):print(json.dumps(kw),file=sys.__stdout__,flush=True)
def stage(kind,*args):
    if kind=='stage':
        label,n,total,detail=args
        emit(note=label+(' · '+str(int(100*n/total))+'%' if total else '')+(' · '+str(detail) if detail else ''))
    elif kind=='log' and 'Повторно использован' in str(args[0]):emit(note=str(args[0]),hit=True)
def local_model(cache):
    path=cache/auto_subs.MODEL
    if auto_subs.valid(path):return path
    raise quick.IntakeError('Нужны локальная модель Whisper Small или готовый SRT рядом с видео.')
def sidecar(movie,raw,cache):
    path=cache/('voice-'+auto_subs.hashlib.sha256(raw).hexdigest()+'.srt')
    if not path.exists():
        with path.open('xb') as f:f.write(raw)
    if quick.linked(path) or path.read_bytes()!=raw:raise quick.IntakeError('Проверьте папку субтитров.')
    return path
if __name__=='__main__':
    os.environ.pop('ENOT_FIRST_TEST',None)
    watch.emit=stage
    auto_subs.get_model=local_model
    auto_subs.publish=sidecar
    try:
        home,base,source=map(Path,sys.argv[1:4])
        os.environ['ENOT_COMPARE_VOICE']='1' if sys.argv[4:]==['1'] else '0'
        # Resolve tools only in the local installation, never in the media folder.
        import shutil
        search=os.pathsep.join(p for p in os.get_exec_path() if Path(p).is_absolute() and not p.startswith(chr(92)*2) and Path(p).resolve()!=Path.cwd())
        os.environ['PATH']=search
        os.environ['NoDefaultCurrentDirectoryInExePath']='1'
        engine=shutil.which('whisper-cli.exe' if os.name=='nt' else 'whisper-cli',path=search)
        if engine:auto_subs.ENGINE=Path(engine)
        else:
            def missing():raise quick.IntakeError('Нет whisper-cli в PATH. Нужен установленный Whisper или готовый SRT.')
            auto_subs.engine_ready=missing
        for loc in (home,home.parent):
            if (loc/'EnotWhisper'/auto_subs.MODEL).is_file():
                home=loc;break
        with contextlib.redirect_stdout(sys.stderr):
            folder,m,seconds=quick.prepare_next(source,home,base,None)
        details=m['coverage']
        extra=(f" · расхождений текста {len(m['comparison']['differences'])}" if m['comparison'] else ' · '+m['voice_status'])
        emit(result=str(folder/'index.html'),note=f"{m['count']} кадров · {len(m['cues'])} реплик · {len(m['picks'])} иллюстраций · секунды с кадром {details['covered']} из {details['total']} · {seconds} с"+extra)
    except Exception as e:
        emit(error=str(e) if isinstance(e,(OSError,quick.IntakeError)) else 'Сбой подготовки · '+type(e).__name__)
        sys.exit(1)

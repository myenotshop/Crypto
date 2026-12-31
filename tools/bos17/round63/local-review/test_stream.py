"""Exercise the full G60+103ya5+103ya7 schedule after removing the intact synthetic video."""
from pathlib import Path
import importlib.util,json,subprocess,tempfile,zipfile
from unittest.mock import patch

root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('collector',root/'Collect.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def check(condition,label):
    if not condition:
        raise ValueError(label)


def exercise(work):
    check(m.cr.sha((root/'Collect.py').read_bytes())=='6d8041ee9478e4adb33882cbda6e5ee55e3a076e76b23427fed494f563e15daf','wrong revision')
    ff,fp=m.tool('ffmpeg'),m.tool('ffprobe')
    check(ff and fp,'missing test dependencies')
    src=work/'source.mp4'
    subprocess.run([ff,'-v','error','-f','lavfi','-i','testsrc2=s=96x64:r=60:d=13',
                    '-f','lavfi','-i','sine=f=430:r=48000:d=13','-map','0:v','-map','1:a',
                    '-c:v','libx264','-g','30','-c:a','aac',src],check=True)
    # Keep the MP4 index at the end. Exercise seeks including across the last seam.
    raw=src.read_bytes()
    digest=m.cr.sha(raw)
    limit=(len(raw)+7)//8
    home=work/'место выбора'
    parts=home/'L1-Unpacked'
    files=[]
    for i in range(8):
        p=parts/f'L1-{i+1:02d}-of-08'/'video.bin'
        p.parent.mkdir(parents=True)
        p.write_bytes(raw[i*limit:(i+1)*limit])
        files.append(p)
    params=dict(parts=parts,destination=work)
    with (patch.object(m.cr,'VIDEO',digest),patch.object(m.cr,'LIMIT',limit),
          patch.object(m.cr.compare,'__defaults__',(limit,digest))):
        # A bad selected original must not silently fall back to valid parts.
        src.write_bytes(bytes([raw[0]^1])+raw[1:])
        with patch.object(m,'clips',side_effect=AssertionError('unexpected extraction')):
            archive,r=m.collect(src=src,**params)
        with zipfile.ZipFile(archive) as z:
            check(z.namelist()==['report.json'] and r['source']['status']=='NOT_VERIFIED','wrong original')
        # A genuine original with mismatched parts can still be verified by its own SHA.
        src.write_bytes(raw)
        last=files[-1]
        chunk=last.read_bytes()
        last.write_bytes(chunk[:-1]+bytes([chunk[-1]^1]))
        with patch.object(m,'tool',return_value=None):
            archive,r=m.collect(src=src,**params)
        check(r['source']['status']=='MATCH' and r['source']['parts']=='NOT_VERIFIED','mismatch fallback')
        last.write_bytes(chunk)
        src.unlink()
        windows=list(m.cr.GAPS)+list(m.SHOW)
        points=list(m.cr.TARGETS)
        check(len(windows)==8 and len(points)==4 and len(m.HASHES)==7,'wrong request count')
        check(sum(m.window(a,b)[1]-m.window(a,b)[0] for a,b in windows)==31522,'duration')
        original_extract=m.extract
        def synthetic_time(exe,stream,x,y):
            check(isinstance(stream,m.Parts) and not src.exists(),'parts only')
            # Keep original duration and subsecond position.
            return original_extract(exe,stream,x%1000,None if y is None else x%1000+y-x)
        for probe in [fp,None]:
            with (patch.object(m,'extract',side_effect=synthetic_time),
                  patch.object(m,'tool',side_effect=lambda n: ff if n=='ffmpeg' else probe)):
                archive,r=m.collect(**params)
            s=r['source']
            check(s['parts']=='MATCH_STREAM' and s['status']=='SKIPPED' and s['stream_sha256']==digest,'false status')
            check(r['revision']=='G60-1+103ya5+103ya7-diagnostic' and s['stream_bytes']==len(raw),'wrong receipt')
            check([tuple(i['addresses']) for i in r['media']]==windows+[(n,) for n in points],'wrong address')
            with zipfile.ZipFile(archive) as z:
                check(z.testzip() is None and len(z.namelist())==13,'archive')
                check(str(work) not in z.read('report.json').decode(),'path in report')
                for item in r['media']:
                    check(m.cr.sha(z.read(item['file']))==item['sha256'],'wrong hash')
                    if len(item['addresses'])==2:
                        status=('DERIVED_WINDOW','TIMES_ONLY') if probe else ('WINDOW_UNVERIFIED','NO_PROBE')
                        check((item['status'],item['timing'])==status,'timing')
                    else:
                        check(item['status']=='TIME_CANDIDATE_ONLY','false PNG match')
            check(not src.exists() and all(f.is_file() for f in files),'input changed')
            print('8 full durations + 4 PNG without intact file, probe',bool(probe),'OK')
        check(m.cr.sha(b''.join(p.read_bytes() for p in files))==digest,'source bytes changed')
        check(set(work.iterdir())=={home,*work.glob('L1-Review-*.zip')},'extra output')


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=root) as folder:
        exercise(Path(folder))

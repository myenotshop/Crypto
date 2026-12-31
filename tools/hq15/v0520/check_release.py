"""No videos, client requests, networking or model invocations. Run against a built ZIP and stored PNG archives."""
import os,time,sys,zipfile,runpy,json,tempfile,threading,base64,hashlib,io,subprocess
from pathlib import Path
from unittest.mock import patch
def until(fn):
    end=time.monotonic()+20
    while not fn():
        if time.monotonic()>end:raise RuntimeError('timeout')
        time.sleep(.01)
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    os.environ['LOCALAPPDATA']=td
    with zipfile.ZipFile(sys.argv[1]) as z:
        assert z.testzip() is None
        z.extractall(td)
    s=runpy.run_path(str(root/'Енот.pyw'))['service']
    work=root/'EnotStudy/0518';work.mkdir(parents=True)
    q=root/'v4.4';q.mkdir()
    plan=s.unpack_plan()
    assert not hasattr(s,'study') and not hasattr(s,'runlesson')
    assert [t['id'] for t in plan['tasks']]==[36,38,41,86,129]
    # Malformed reference; preserve it and never turn it into a training item.
    data=dict(facts='факт',rules='нет',gaps='нет',exceptions='нет',links=[[738,99887766]])
    s.save(work/'B036.reply',dict(answer=json.dumps(data)))
    before=(work/'B036.reply').read_bytes()
    h=s.Hub(q)
    assert '99887766' in h.state()['lesson']['issues'][0]
    for cmd in ('start','resume','allow-retry','stop'):
        try:h.action(dict(cmd=cmd));raise AssertionError()
        except s.IntakeError:pass
    frames=work/'images';frames.mkdir()
    import re
    for path in sys.argv[2:]:
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                m=re.search(r'(\d+).png$',name)
                if m and any(int(m[1]) in {k for k,tm,hh in t['chosen']} for t in plan['tasks']):
                    (frames/s.pic(int(m[1]))).write_bytes(z.read(name))
    with patch.object(s,'invoke',side_effect=AssertionError()):
        for i in range(2):
            h.action({'cmd':'audit'})
            until(lambda:not h.audit.busy)
            print(h.audit.note)
            assert h.audit.done==5 and h.audit.dest.exists()
            output=h.audit.dest.read_bytes()
            assert all(('№'+str(i)).encode() in output for i in (738,758,799,1494,2166))
            if i:assert output==cold
            cold=output
            if len(sys.argv)>2:assert b'data:image/png' in cold
        assert before==(work/'B036.reply').read_bytes()
        with patch.object(s,'cache',side_effect=lambda *args:(args[3].wait(4),s.guard(args[3]))):
            h.action({'cmd':'audit'})
            h.action(dict(cmd='audit-stop',token=h.audit.token))
            until(lambda:not h.audit.busy)
            assert h.audit.note.startswith('Остановлено') and cold==h.audit.dest.read_bytes()
    print('Targeted audit only, cache, stop, preservation, no cloud OK')
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(s.EDITOR))) as z:
        e=root/'engine';z.extractall(e)
    subprocess.run([sys.executable,'-I','-B','-c','import runpy;runpy.run_path("video_worker.py")'],cwd=e,check=True)
    # A stub replaces the editor completely. It never opens an input or calls FFmpeg.
    stub=b"""import sys,time,pathlib,subprocess,json
if sys.stdin.buffer.readline()!=b'RUN\\n':raise SystemExit(2)
f=pathlib.Path(sys.argv[3])
if 'slow' in f.name:
    subprocess.Popen([sys.executable,'-I','-c','import time,sys,pathlib;time.sleep(.75);pathlib.Path(sys.argv[1]).touch()',str(f.with_suffix('.leak'))])
    print(json.dumps({'note':'stub'}),flush=True)
    time.sleep(10)
else:time.sleep(.20)
out=pathlib.Path(sys.argv[2])/'index.html'
out.write_text('done')
print(json.dumps(dict(note='done',result=str(out))))
"""
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,'w') as z:z.writestr('video_worker.py',stub)
    s.EDITOR=base64.b64encode(raw.getvalue());s.EDITOR_SHA=s.sha(raw.getvalue())
    inputs=[root/(name+'.mp4') for name in ('one','two','slow','skip')]
    for p in inputs:p.touch()
    video=h.video
    video.start(inputs[:2])
    until(lambda:video.active is not None)
    token=video.generation;h.action(dict(cmd='video-pause',token=token))
    until(lambda:not video.busy)
    assert [x['state'] for x in video.rows]==['ok','wait']
    h.action(dict(cmd='video-resume'))
    try:h.action(dict(cmd='video-stop',token=token));raise AssertionError()
    except s.IntakeError:pass
    until(lambda:not video.busy)
    video.start(inputs[2:]);until(lambda:video.rows[2]['note']=='stub')
    now=time.monotonic()
    h.action(dict(cmd='video-stop',token=video.generation))
    until(lambda:not video.busy)
    print('stop in seconds (Linux stub)',time.monotonic()-now)
    assert [x['state'] for x in video.rows]==['ok','ok','halted','halted']
    h2=s.Hub(q)
    assert not h2.video.busy and not any(x['state']=='wait' for x in h2.video.rows)
    time.sleep(.85)
    assert not inputs[2].with_suffix('.leak').exists()
    h.reader.close();h2.reader.close()
    print('Video pause/resume/stop kills owned child tree, stale stop, restart OK')

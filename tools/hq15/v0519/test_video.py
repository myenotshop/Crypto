import os,runpy,sys,tempfile,time,json,zipfile,shutil,subprocess
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    os.environ['LOCALAPPDATA']=td
    with zipfile.ZipFile(sys.argv[1]) as z:z.extractall(td)
    s=runpy.run_path(str(root/'Енот.pyw'))['service']
    print('plan',s.PLAN_SHA)
    folder=root/'Мои видео';folder.mkdir()
    for i in (11,2):
        dst=folder/f'Видео номер {i}.mp4'
        if i==11 and len(sys.argv)>2:shutil.copyfile(sys.argv[2],dst)
        else:subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=rate=25:size=320x180:duration=6','-c:v','libx264',str(dst)],check=True)
        dst.with_suffix('.srt').write_text('1\n00:00:00,020 --> 00:00:01,750\nТест раз\n\n2\n00:00:02,000 --> 00:00:04,000\nТест два\n',encoding='utf8')
    def wait(q):
        for _ in range(4000):
            if not q.busy:break
            time.sleep(.1)
        print(q.state())
        assert not q.busy and len(q.rows)==2 and all(r['state']=='ok' and Path(r['output']).is_file() for r in q.rows)
    h=s.Hub(root)
    with patch.object(s,'picker',lambda _:str(folder)):h.action(dict(cmd='video-folder'))
    wait(h.video)
    assert 'номер 2.' in h.video.rows[0]['src']
    h=s.Hub(root)
    assert len(h.video.rows)==2
    with patch.object(s,'picker',lambda _:[str(dst),str(dst)]):h.action(dict(cmd='video-files'))
    wait(h.video)
    assert 'Из кэша' in h.video.rows[0]['note']

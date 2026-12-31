"""Local regression for instructor collector only. No real L1 media."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,MagicMock
from zipfile import ZipFile
from subprocess import check_output,run
from hashlib import sha256
import importlib.util,json,sys

ROOT=Path(__file__).resolve().parent
AFTER='da48e3c526191359c9cdd721cf4310768e30554447ab737f985b5a1c69628ffe'

def check(x,why):
    if not x:
        raise AssertionError(why)

def module(p):
    spec=importlib.util.spec_from_file_location('testmod',p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def prepare(tmp,pkg):
    base=module(ROOT/'coverage-103ya5.py')
    with ZipFile(pkg) as z:
        base.fixture(tmp,z)
    with (ROOT/'parts-103ya7.patch').open('rb') as patchfile:
        run(['patch','--batch','--fuzz=0','Collect.py'],cwd=tmp,stdin=patchfile,check=True)
    check(sha256((tmp/'Collect.py').read_bytes()).hexdigest()==AFTER,'wrong collector')
    return module(tmp/'Collect.py'),base

def clip_digest(ff,fp,raw):
    # Include timestamps, duration, decoded pixels and samples, excluding random container IDs.
    pts=json.loads(check_output([fp,'-v','error','-show_entries',
        'packet=stream_index,pts,duration','-of','json','pipe:0'],input=raw))['packets']
    check({x['stream_index'] for x in pts}=={0,1},'missing track')
    frames=check_output([ff,'-v','error','-xerror','-i','pipe:0','-map','0:v:0','-map','0:a:0',
                         '-vsync','0','-f','framemd5','-hash','sha256','pipe:1'],input=raw)
    check(all(any(l.startswith(prefix) for l in frames.splitlines()) for prefix in (b'0,',b'1,')),
          'empty track')
    return pts,frames

def synthetic(m,tmp,kind):
    ff,fp=m.tool('ffmpeg'),m.tool('ffprobe')
    src=tmp/('lesson.'+kind)
    codecs=(['-c:v','ffv1','-c:a','flac'] if kind=='mkv' else
            ['-c:v','libx264','-g','30','-c:a','aac','-movflags','+faststart'])
    run([ff,'-v','error','-f','lavfi','-i','testsrc2=s=112x80:r=60:d=5',
         '-f','lavfi','-i','sine=f=417:r=48000:d=5','-map','0:v','-map','1:a',*codecs,src],check=True)
    raw=src.read_bytes()
    root=tmp/('Папка с пробелами '+kind)
    limit=(len(raw)+7)//8
    paths=[]
    for i in range(8):
        path=root/f'L1-{i+1:02}-of-08'/'video.bin'
        path.parent.mkdir(parents=True)
        path.write_bytes(raw[i*limit:(i+1)*limit])
        paths.append(path)
    with (patch.object(m.cr,'VIDEO',m.cr.sha(raw)),patch.object(m.cr,'LIMIT',limit),
          patch.object(m.cr.compare,'__defaults__',(limit,m.cr.sha(raw)))):
        stream=m.Parts(root)
        check(m.probe(fp,src)==m.probe(fp,stream),'track mismatch')
        packets=json.loads(check_output([fp,'-v','error','-show_entries',
            'packet=pts_time,pos,size','-of','json',src]))['packets']
        windows=[(0,350),(4650,5000)]
        for i in range(1,8):
            pos=i*limit
            packet=min(packets,key=lambda p:abs(int(p['pos'])-pos))
            t=round(1000*float(packet['pts_time']))
            start,end=max(0,t-200),min(5000,t+200)
            spans=[(int(p['pos']),int(p['pos'])+int(p['size'])) for p in packets
                   if start/1000<=float(p['pts_time'])<end/1000]
            check(min(a for a,b in spans)<pos<max(b for a,b in spans),'missed seam')
            windows.append((start,end))
        for x,y in windows:
            ref=m.extract(ff,src,x,y)
            cut=m.extract(ff,stream,x,y)
            check(clip_digest(ff,fp,cut)==clip_digest(ff,fp,ref),'clip mismatch')
            check(m.coverage(fp,cut,y-x)=='TIMES_ONLY','timeline')
            check(m.extract(ff,src,x)==m.extract(ff,stream,x),'single PNG')
        check(m.extract(ff,src,4983)==m.extract(ff,stream,4983),'last PNG')
        print(kind,'7 seams, start/end, decoded audio, video and PTS, 10 PNG matched')
        if kind=='mkv':
            regress(m,tmp,src,root,paths)

def preference(m,tmp):
    home=tmp/'home'
    pref=home/'EnotStudy'/'0518'/'folder.json'
    pref.parent.mkdir(parents=True)
    parent=tmp/'saved choice'
    root=parent/'L1-Unpacked'
    def layout(base):
        for i in range(1,9):
            f=base/f'L1-{i:02}-of-08'/'video.bin'
            f.parent.mkdir(parents=True)
            f.touch()
    def choose(value,want):
        pref.write_text(json.dumps(value),encoding='utf-8')
        check(m.remembered()==want,'wrong recovery choice')
    with patch.dict(m.os.environ,{'LOCALAPPDATA':str(home)}):
        check(m.remembered() is None,'missing')
        layout(root)
        choose(str(root),root)
        choose(str(parent),root)
        tk=MagicMock()
        with (patch.dict(sys.modules,{'tkinter':tk}),
              patch.object(m.cr,'locate',return_value=tmp),
              patch.object(m,'collect',return_value=(tmp/'dummy',dict(
                  source={'status':'SKIPPED','parts':'MATCH_STREAM'},cache={},media=[]))) as collect):
            tk.messagebox.askyesnocancel.return_value=None
            m.main()
            collect.assert_not_called()
            tk.messagebox.askyesnocancel.return_value=True
            m.main()
            collect.assert_called_once_with(tmp,None,root)
            tk.filedialog.askopenfilename.assert_not_called()
            tk.filedialog.askdirectory.assert_not_called()
            tk.messagebox.askyesnocancel.return_value=False
            tk.filedialog.askopenfilename.return_value=str(tmp/'video.mkv')
            tk.filedialog.askdirectory.return_value=str(root)
            m.main()
            collect.assert_called_with(tmp,tmp/'video.mkv',root)
        link=tmp/'link'
        link.symlink_to(root,target_is_directory=True)
        choose(str(link),None)
        choose(str(parent/'..'/'saved choice'),None)
        choose('relative',None)
        choose({},None)
        choose(str(tmp/'not there'),None)
        layout(parent)
        choose(str(parent),None)
        pref.write_bytes(b'{'*66000)
        check(m.remembered() is None,'long preference')
        print('saved path and parent, 8 safe fallbacks, fake UI yes/no/cancel passed')

def regress(m,tmp,src,root,paths):
    params=dict(parts=root,destination=tmp)
    with patch.object(m,'tool',return_value=None):
        for args,status,part in [({},'SKIPPED','MATCH_STREAM'),({'src':src},'MATCH','MATCH'),
                                ({'src':src,'parts':None},'MATCH','SKIPPED')]:
            p,r=m.collect(**(params|args))
            check(r['source']['status']==status and r['source']['parts']==part and
                  r['media']=='SKIPPED_NO_FFMPEG','false status')
    with patch.object(m,'window',side_effect=lambda a,b:(1200,1750 if b else None)):
        archive,r=m.collect(**params)
        with ZipFile(archive) as z:
            check(len(z.namelist())==13 and r['source']['status']=='SKIPPED' and
                  str(root) not in z.read('report.json').decode(),'report')
            for n,item in enumerate(r['media']):
                check(item['status']==('DERIVED_WINDOW' if n<8 else 'TIME_CANDIDATE_ONLY'),'schedule')
    a,b=paths[0:2]
    first,second=a.read_bytes(),b.read_bytes()
    def reject():
        with patch.object(m,'clips',side_effect=AssertionError('unverified input')):
            path,r=m.collect(**params)
            with ZipFile(path) as z:
                check(z.namelist()==['report.json'] and r['source'].get('parts')=='NOT_VERIFIED','bad input')
    a.write_bytes(first[:-1])
    reject()
    a.write_bytes(first+b'x')
    reject()
    a.write_bytes(bytes([first[0]^1])+first[1:])
    reject()
    a.write_bytes(second)
    b.write_bytes(first)
    reject()
    b.write_bytes(second)
    a.unlink()
    reject()
    a.symlink_to(b)
    reject()
    a.unlink()
    a.hardlink_to(b)
    reject()
    a.unlink()
    a.write_bytes(first)
    extra=a.with_name('extra')
    extra.touch()
    reject()
    extra.unlink()
    archives=set(tmp.glob('L1-Review-*.zip'))
    def change(exe,stream,start,end):
        a.write_bytes(second)
        return b'changed'
    try:
        with patch.object(m,'extract',side_effect=change):
            m.collect(**params)
    except m.cr.Invalid:
        check(set(tmp.glob('L1-Review-*.zip'))==archives,'stale archive')
    else:
        raise AssertionError('change not detected')
    print('3 source modes, missing tools, 8 windows + 4 candidates, 8 invalid sets and mutation passed')

if __name__=='__main__':
    with TemporaryDirectory() as d:
        tmp=Path(d)
        m,base=prepare(tmp,sys.argv[1])
        preference(m,tmp)
        for kind in ('mkv','mp4'):
            synthetic(m,tmp,kind)
        base.control(m,tmp)
        if len(sys.argv)==4:
            with ZipFile(sys.argv[2]) as z, ZipFile(sys.argv[3]) as e:
                base.inventory(m,z,e)

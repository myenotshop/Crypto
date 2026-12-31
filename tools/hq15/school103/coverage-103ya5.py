"""Instructor only. Test a temporary copy of Collect.py with no primary video."""
import importlib.util
import json
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from unittest.mock import patch
from subprocess import check_output, run
import sys
from cut_check import records, ROOT, require, sha

BEFORE='edb418ad5282d2b6208aec85a51ba888047e5c37fefeb69e6d9e0e8b9c993209'
AFTER='42fb71536bc7b045f1b553f4a87fe0b4d9e433cdbe6e0afcefb2d5e5482d4d85'
CHECK='1af5f836d36e93a9556a5e72b81b90caa2e9d34b8907ba47c47d9d4b1cb8dcb4'

def fixture(where,bundle):
    for f,d in [('Collect.py',BEFORE),('cache_review.py',CHECK)]:
        require(bundle.namelist().count(f)==1 and sha(bundle.read(f))==d,'wrong package')
        (where/f).write_bytes(bundle.read(f))
    with (ROOT/'coverage-103ya5.patch').open('rb') as diff:
        run(['patch','--batch','--fuzz=0','Collect.py'],cwd=where,stdin=diff,check=True)
    require(sha((where/'Collect.py').read_bytes())==AFTER,'different patch')
    spec=importlib.util.spec_from_file_location('collector',where/'Collect.py')
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def inventory(m,z,e):
    cues,_,_,_,ts,_,saved,hashes=records(z,e)
    require(all(ts[n]==ms for n,ms in m.AT.items()) and
            all(hashes[str(n)]==digest for n,digest in m.HASHES.items()),'wrong index')
    require(set(m.HASHES)==set(m.cr.TARGETS)|{286006,286073,384886},'lost PNG')
    require(not set(m.HASHES).intersection(saved),'status changed')
    for a,b in m.cr.GAPS:
        require(not any(a<n<b for n in ts) and m.window(a,b)==(ts[a]-250,ts[b]+250),'prior gap')
    for n in m.cr.TARGETS:
        require(m.window(n,None)==(ts[n]-1,None),'single frame')
    print('retained',len(m.cr.GAPS),'gaps',len(m.cr.TARGETS),'points',len(m.HASHES),'cache PNG')
    require(len(m.SHOW)==2,'unexpected windows')
    for a,b,i,j in [(298064,298292,1661,1662),(328255,328660,1806,1808)]:
        x,y=m.window(a,b)
        start=cues[i-1][1]
        if a==298064:
            require(ts[297860]==start-347 and x<=ts[297860]-250,'prior state')
            start=ts[297860]
        require((x,y)==(start-250,cues[j-1][2]+250),'window vs SRT and prior state')
        require(all(y<=ts[u]-250 or x>=ts[v]+250 for u,v in m.cr.GAPS),'previously covered')
        print(a,b,x,y,'ms',y-x,'index',sum(a<=n<=b for n in ts),'available',
              sum(a<=n<=b for n in saved),'between',b-a-1)
    with patch.dict(m.SHOW,{(298064,298292):(4964680,4971000)}):
        try:
            m.window(298064,298292)
        except m.cr.Invalid:
            print('refused clipped boundary')
        else:
            raise AssertionError('cut endpoint accepted')

def control(m,where):
    ff,probe=m.tool('ffmpeg'),m.tool('ffprobe')
    require(ff and probe,'ffmpeg and ffprobe required')
    p=where/'synthetic.mkv'
    run([ff,'-v','error','-f','lavfi','-i','testsrc2=s=80x64:r=60:d=13',
         '-f','lavfi','-i','sine=f=440:r=16000:d=13','-map','0:v','-map','1:a',
         '-c:v','ffv1','-c:a','flac',p],check=True)
    def identities(data):
        raw=check_output([ff,'-nostdin','-v','error','-i','pipe:0','-map','0:v','-vsync','0',
                          '-pix_fmt','yuv420p','-f','rawvideo','pipe:1'],input=data)
        size=80*64*3//2
        require(len(raw)%size==0,'partial frame')
        return [sha(raw[j:j+size]) for j in range(0,len(raw),size)]
    all_frames=identities(p.read_bytes())
    require(len(all_frames)==780,'sample')
    for (a,b),offset in zip(m.SHOW,(4964000,5468400)):
        x,y=m.window(a,b)
        raw=m.extract(ff,p,x-offset,y-offset)
        require(m.coverage(probe,raw,y-x)=='TIMES_ONLY' and
                m.coverage(None,raw,y-x)=='NO_PROBE','diagnostic')
        seq=identities(raw)
        at=[i for i in range(len(all_frames)-len(seq)+1) if seq==all_frames[i:i+len(seq)]]
        require(len(at)==1 and abs(at[0]*1000/60-(x-offset))<=17 and
                abs((at[0]+len(seq))*1000/60-(y-offset))<=20,'position')
        print(a,b,'synthetic, first and count',at[0],len(seq))
    short=m.extract(ff,p,12200,14500)
    require(m.coverage(probe,short,2300)=='CHECK_TIMES','truncation')
    with patch.object(m,'clips',side_effect=AssertionError('wrong source accepted')):
        path,r=m.collect(src=p,destination=where)
        with ZipFile(path) as archive:
            require(archive.namelist()==['report.json'] and r['source']['status']=='NOT_VERIFIED',
                    'not L1')
    # Exercise clip scheduling and report fields with a synthetic local time base.
    original=m.extract
    def fixture_extract(exe,p,a,b):
        if b is None:
            return original(exe,p,100,None)
        return original(exe,p,100,100+b-a)
    with patch.object(m,'extract',side_effect=fixture_extract), ZipFile(where/'windows.zip','x') as out:
        report={}
        m.clips(p,m.stamp(p),out,report)
        expected=list(m.cr.GAPS)+list(m.SHOW)+[(n,) for n in m.cr.TARGETS]
        require([tuple(item['addresses']) for item in report['media']]==expected,'schedule')
        require(len(set(out.namelist()))==12,'window count')
        for index,item in enumerate(report['media']):
            require(item.get('status')==('DERIVED_WINDOW' if index<8 else 'TIME_CANDIDATE_ONLY'),
                    'wrong status')
        print('schedule 8 windows and 4 unconfirmed candidates')
    def changed(*args):
        p.write_bytes(b'changed')
        return b'dummy'
    with patch.object(m,'extract',side_effect=changed), ZipFile(where/'changed.zip','x') as out:
        try:
            m.clips(p,m.stamp(p),out,{})
        except m.cr.Invalid:
            require(not out.namelist(),'changed bytes kept')
        else:
            raise AssertionError('source change missed')
    print('refused short window, missing probe, unrelated and changed source')

if __name__=='__main__':
    require(len(sys.argv)==4,'package.zip 00.zip E.zip')
    with TemporaryDirectory() as tmp, ZipFile(sys.argv[1]) as package:
        where=Path(tmp)
        m=fixture(where,package)
        with ZipFile(sys.argv[2]) as z, ZipFile(sys.argv[3]) as e:
            inventory(m,z,e)
        control(m,where)

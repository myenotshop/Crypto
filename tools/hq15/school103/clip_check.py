"""Local only. Compare audio samples, not transcript quality or teacher understanding."""
import numpy as np
from scipy.signal import correlate
import base64, json, re, subprocess, sys
from pathlib import Path
from zipfile import ZipFile
from decimal import Decimal
from cut_check import records
from source_clock import ROOT, require, sha

def decode(b,hi=False):
    # STREAMINFO fields, after mandatory 4-byte header and 4-byte block prefix.
    require(b[:4]==b'fLaC' and b[4]&127==0 and int.from_bytes(b[5:8],'big')==34,'flac')
    field=int.from_bytes(b[18:26],'big')
    require((field>>44,field>>41&7,field>>36&31)==((48000,1,23) if hi else (16000,0,15)),'format')
    out=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-f','flac',
        '-i','pipe:0','-ar','16000','-ac','1','-f','s16le','pipe:1'],input=b)
    require(len(out)>0 and len(out)%2==0 and field%(2**36) in (0,len(out)//2*(3 if hi else 1)),'sample count')
    return out

def align(pcm,a,b,frag):
    require(0<=a-500<b+500<=len(pcm)//32 and len(frag)==(b-a)*32,'duration')
    x=np.frombuffer(frag,dtype='<i2').astype(float)
    y=np.frombuffer(pcm,dtype='<i2')
    result=[]
    for u,v in ((0,len(x)//2),(len(x)//2,len(x))):
        h=x[u:v]
        i=a*16+u
        r=y[i-8000:i+len(h)+8000].astype(float)
        corr=correlate(r,h,mode='valid',method='fft')
        j=int(np.argmax(corr))
        q=r[j:j+len(h)]
        require(j==8000 and np.sum(corr==corr[j])==1 and (h@h)>0 and (q@q)>0,'timing')
        result.extend((j-8000,format(float(corr[j]/np.sqrt((q@q)*(h@h))),'.9f'),int((q!=h).sum())))
    return result

def ms(x):
    require(x*1000==int(x*1000),'precision')
    return int(x*1000)

def seconds(s):
    h,m,t=map(int,s.split(':'))
    return 3600*h+60*m+t

def master(z):
    require(z.namelist().count("audio.flac")==1,"ambiguous audio")
    raw=z.read('audio.flac')
    require(sha(raw)=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','FLAC')
    pcm=decode(raw)
    require(len(pcm)==2*109763243,'length')
    return pcm

def read(z,e,html):
    cues,_,_,_,times,_,saved,hashes=records(z,e)
    pcm=master(z)
    clips=json.loads(e.read('index.json'),parse_float=Decimal)['audio_s']
    require(len(clips)==35 and {'audio/srt-'+k+'.flac' for k in clips}==
        {n for n in e.namelist() if n.startswith('audio/')},'list')
    audio={}
    for key,pair in clips.items():
        a,b=map(ms,pair)
        raw=e.read('audio/srt-'+key+'.flac')
        frag=decode(raw,True)
        audio[int(key)]=(a,b,sha(raw),sha(frag),*align(pcm,a,b,frag))
    require(len(audio)==35,"unique clips")
    require(sha(html)=='1cf3b248f0c3f681c6303d8795f5f4c08332b2592e39a1c69dca7ca7fb83aff3','HTML')
    pages=re.findall(r'<article id="a(\d+)">(.*?)</article>',html.decode('utf8'),re.S)
    links={}; images=[]
    for page,s in pages:
        keys=[]
        for label,data in re.findall(r'Оригинал · ([\d:–]+)</small><audio [^>]*src="data:audio/flac;base64,([^"]+)"',s):
            blob=base64.b64decode(data,validate=True)
            key,=[k for k,v in audio.items() if v[2]==sha(blob)]
            a,b=audio[key][:2]
            require([a//1000,b//1000]==list(map(seconds,label.split('–'))) and key not in links,'audio label')
            keys.append(key)
            links[key]=page
        for data,label,n in re.findall(r'data:image/png;base64,([^"]+)"></div><figcaption>([\d:]+) · №(\d+)',s):
            n=int(n)
            require(n in saved and sha(base64.b64decode(data,validate=True))==hashes[str(n)],'png')
            t=times[n]
            require(t//1000==seconds(label) and blob_identity(z,e,n,saved[n][1],hashes[str(n)]),'image label')
            images.append((page,n,t,keys))
    require(links=={2163:'1',1638:'2',796:'3',2084:'3',1443:'4',1801:'5',1451:'6'},'sections')
    require([x[1] for x in images]==list(ROUTES) and len(pages)==6,'image list')
    return audio,links,images,cues,pcm


def blob_identity(z,e,n,flags,digest):
    return flags in ('0','E','0E') and all(sha(archive.read('frames/f%08d.png'%n))==digest
        for k,archive in [('0',z),('E',e)] if k in flags)

# Teacher context only. The end of the discussion can reveal the answer.
# page, expected cue at frame, first and last SRT cues to play from 00.
ROUTES={
 384566:('1',2164,2159,2173),384885:('1',2166,2159,2173),
 294633:('2',1638,1637,1643),294831:('2',1640,1637,1643),
 154281:('3',784,780,785),157364:('3',803,786,810),
 260796:('4',1425,1422,1428),264094:('4',1443,1441,1446),
 327601:('5',1803,1799,1804),328255:('5',1806,1805,1829),
 64275:('6',376,373,380),265783:('6',1456,1450,1462)}
EXTRA=('3',2084,2091)
FOLLOW=('3',811,827)

def interval(cues,lo,hi):
    require(1<=lo<=hi<=len(cues),'span')
    return cues[lo-1][1],cues[hi-1][2]

def window(n,page,t,cues,pcm):
    require(type(n)==type(t)==int and n in ROUTES,'image id')
    p,c,lo,hi=ROUTES[n]
    x,y=interval(cues,c,c)
    require(p==page and x<=t<y and lo<=c<=hi,'wrong example')
    a,b=interval(cues,lo,hi)
    require(0<=a<=t<b<=len(pcm)//32,'incomplete')
    return a,b,pcm[a*32:b*32]

def contain(a,b,x,y):
    return a<=x<y<=b

def material(audio,links,images,cues,pcm):
    tracks=[['E','start_ms','end_ms','html','first_full','last_full','cut_cues',
             'FLAC_sha256','mono_sha256','lag1','cos1','diff1','lag2','cos2','diff2']]
    for k,(a,b,*values) in sorted(audio.items()):
        ok=[i for i,x,y,_ in cues if contain(a,b,x,y)]
        partial=[str(i) for i,x,y,_ in cues if x<b and a<y and i not in ok]
        require(k in ok,'anchor')
        tracks.append([k,a,b,links.get(k,'-'),ok[0],ok[-1],','.join(partial) or '-',*values])
    views=[['html','png','frame_ms','cue','html_at_frame','any_E_at_frame',
        'html_full_context','first','last','00_from_ms','00_until_ms','00_pcm_sha256']]
    for p,n,t,keys in images:
        a,b,data=window(n,p,t,cues,pcm)
        _,c,lo,hi=ROUTES[n]
        local=[k for k,(x,y,*_) in audio.items() if x<=t<y]
        use=[k for k in local if k in keys]
        require(all(links[k]==p for k in keys),'page link')
        full=[k for k in use if contain(*audio[k][:2],a,b)]
        def fmt(seq):return ','.join(map(str,seq)) or '-'
        views.append([p,n,t,c,fmt(use),fmt(local),fmt(full),lo,hi,a,b,sha(data)])
    p,lo,hi=EXTRA
    a,b=interval(cues,lo,hi)
    require(links[lo]==p and contain(*audio[lo][:2],a,b),'separate Q&A')
    views.append([p,'-','-','-','-','-',lo,lo,hi,a,b,sha(pcm[a*32:b*32])])
    p,lo,hi=FOLLOW
    a,b=interval(cues,lo,hi)
    views.append([p,'-','-','-','-','-','-',lo,hi,a,b,sha(pcm[a*32:b*32])])
    return tracks,views

def play_context(pcm,rows,selector):
    # Review API. Never use the output for blind tasks.
    require(type(selector)==int and selector in set(ROUTES)|{2084,811},'selector')
    row,=[r for r in rows if (r[1]!='-' and int(r[1])==selector) or
           (r[1]=='-' and int(r[7])==selector)]
    a,b=map(int,row[9:11])
    require(0<=a<b<=len(pcm)//32,'bounds')
    data=pcm[32*a:32*b]
    require(sha(data)==row[11],'wrong content')
    return a,b,data

def teacher_reader(z):
    # Load verified mono once. Only reads the local archive and committed map.
    from source_clock import tsv
    pcm=master(z)
    require(sha((ROOT/'clip-view.tsv').read_bytes())=='63492bea5c439efda22b0dcbd3ac9b9bead0b79a4e3441b76d90b4a79b5c9b3b','review map')
    rows=tsv('clip-view.tsv')
    return lambda selector:play_context(pcm,rows,selector)

def tests(cues,pcm,rows):
    rejects=0
    def reject(func,*args):
        nonlocal rejects
        try:func(*args)
        except ValueError:rejects+=1
        else:raise AssertionError('accepted')
    for n,(p,c,lo,hi) in ROUTES.items():
        x,y=interval(cues,c,c)
        for t in (x-1,y):reject(window,n,p,t,cues,pcm)
        reject(window,n,'0',x,cues,pcm)
        window(n,p,x,cues,pcm)
        window(n,p,y-1,cues,pcm)
    a,b=1060180,1079940
    for delta in (-1,1):
        reject(align,pcm,a,b,pcm[32*a+2*delta:32*b+2*delta])
    reject(align,pcm,a,b,pcm[32*a:32*b-2])
    reject(align,pcm,a,b,bytes(32*(b-a)))
    reject(window,0,'1',1,cues,pcm)
    require(not contain(10,20,9,15) and not contain(10,20,12,21) and contain(10,20,10,20),'edge')
    for k in [*ROUTES,2084,811]:play_context(pcm,rows,k)
    for v in (True,0,2085,'811',157364.0):reject(play_context,pcm,rows,v)
    reject(play_context,pcm,rows+rows[:1],384566)
    reject(play_context,pcm,[],384566)
    bad=rows[0].copy()
    bad[9]=int(bad[9])+1
    reject(play_context,pcm,[bad],384566)
    print('rejected',rejects)

if __name__=='__main__':
    with ZipFile(sys.argv[1]) as z,ZipFile(sys.argv[2]) as e:
        src=read(z,e,Path(sys.argv[3]).read_bytes())
    tracks,views=material(*src)
    tests(*src[-2:],views[1:])
    print('clips',len(tracks)-1,'lags',sorted({row[i] for row in tracks[1:] for i in (9,12)}))
    print('minimum cosine',min(float(row[i]) for row in tracks[1:] for i in (10,13)))
    print('HTML frame in clip',sum(v[4]!='-' for v in views[1:-2]),'of',len(views)-3)
    print('HTML context complete',sum(v[6]!='-' for v in views[1:-2]),'of',len(views)-3)
    print('review only, no learner, no credit')
    for path,rows in [('clip-audio.tsv',tracks),('clip-view.tsv',views)]:
        out='\n'.join('\t'.join(map(str,row)) for row in rows)+'\n'
        if sys.argv[4:]==['--tables']:(ROOT/path).write_bytes(out.encode())
        else:require((ROOT/path).read_bytes()==out.encode(),path)

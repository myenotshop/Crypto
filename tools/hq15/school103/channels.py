"""L1 teacher audit. No exports of media and no access to exercises."""
from pathlib import Path
from zipfile import ZipFile
import subprocess, sys, csv, io
import numpy as np
from source_clock import ROOT, require, srt, sha
from clip_check import master

def native(blob):
    field=int.from_bytes(blob[18:26],'big')
    require(blob[:4]==b'fLaC' and blob[4]&127==0 and
            (field>>44,field>>41&7,field>>36&31)==(48000,1,23),'format')
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1',
          '-f','flac','-i','pipe:0','-f','s32le','pipe:1'],input=blob)
    channels=np.frombuffer(raw,dtype='<i4').reshape(-1,2)
    require(not (channels&255).any(),'padding')
    return channels>>8

def stats(x):
    require(x.shape[1]==2 and x.dtype==np.int32,'channels')
    l,r=x.astype(np.float64).T
    left,right=l@l,r@r
    require(min(left,right)>0,'empty channel')
    return [len(x),int(np.count_nonzero(l!=r)),format((l@r)/(left*right)**.5,'.9f'),
        format(10*np.log10(left/right),'.6f'),int(np.max(np.abs(l-r)))]

def table_files(e,pcm):
    tab=(ROOT/'clip-audio.tsv').read_bytes()
    require(sha(tab)=='27887628d7b213da782b536ded5053632eb088fe1dcc089422a99396e1084e6c','E map')
    tracks=list(csv.DictReader(io.StringIO(tab.decode()),delimiter='\t'))
    require(len(e.namelist())==len(set(e.namelist())) and len(tracks)==35,'names')
    header=['samples_per_channel','unequal','cos','left_over_right_db','max_delta_24bit']
    result=[['E','from_ms','until_ms',*header]]
    for row in tracks:
        n,a,b=map(int,[row[k] for k in ('E','start_ms','end_ms')])
        blob=e.read('audio/srt-%d.flac'%n)
        require(sha(blob)==row['FLAC_sha256'],'clip')
        raw=native(blob)
        require(len(raw)==48*(b-a),'duration')
        result.append([n,a,b,*stats(raw)])
        if n==2116:
            anchor=a
            ref=raw
    sub=(ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(sub)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    cues=srt(sub)
    spans=[['first','last','from_ms','until_ms','00_pcm_sha256',*header]]
    for i,j in [(2017,2022),(2024,2030),(2036,2044),(2045,2055),(2056,2058),(2059,2068),(2084,2091),(2117,2127),
                (2117,2119),(2120,2120),(2121,2125),(2126,2126),(2127,2127),
                (2135,2139),(2146,2149),(2150,2150),(2151,2151),(2150,2152)]:
        a,b=cues[i-1][1],cues[j-1][2]
        data=pcm[32*a:32*b]
        require(len(data)==32*(b-a),'range')
        match=['-']*len(header)
        if 2117<=i<=j<=2127:
            clip=ref[(a-anchor)*48:(b-anchor)*48]
            require(len(clip)==48*(b-a),'anchor')
            match=stats(clip)
        spans.append([i,j,a,b,sha(data),*match])
    return result,spans

def tests():
    x=np.array([[8000000,8000000],[-8000000,-8000000]],dtype=np.int32)
    require(stats(x)[1:3]==[0,'1.000000000'],'duplicate')
    x[0,1]+=1
    require(stats(x)[1]==1 and stats(x)[-1]==1,'low bit')
    x[:,1]=-x[:,0]
    require(stats(x)[2]=='-1.000000000' and stats(x)[-1]==16000000,'opposite')
    x[:,0]=0
    for sample in (x,x[:,:1],x.astype(np.int16)):
        try:stats(sample)
        except ValueError:continue
        raise AssertionError('bad input')
    print('three controls, three bad inputs rejected')

# These are cue addresses for teachers, never blind examples.
# Include both ends of the argument. Restore from 00 even when E exists.
GROUPS=((2017,2068),(2084,2091),(2116,2151))
def review_window(pcm,cues,n):
    require(type(n)==int,'integer cue')
    lo,hi=next(((i,j) for i,j in GROUPS if i<=n<=j),(0,0))
    require(lo and len(cues)==2324,'outside discussion')
    a,b=cues[lo-1][1],cues[hi-1][2]
    require(len(pcm)==219526486 and 0<=a<b<=len(pcm)//32,'audio size')
    return lo,hi,a,b,pcm[32*a:32*b]

def reader(z):
    pcm=master(z)
    data=(ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(data)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    cues=srt(data)
    return lambda cue:review_window(pcm,cues,cue)

def routes(pcm):
    subs=(ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    cues=srt(subs)
    out=[['first','last','from_ms','until_ms','pcm_sha256']]
    checked=0
    for lo,hi in GROUPS:
        a,b=cues[lo-1][1],cues[hi-1][2]
        digest=sha(pcm[32*a:32*b])
        for n in range(lo,hi+1):
            i,j,x,y,raw=review_window(pcm,cues,n)
            require((i,j,x,y,sha(raw))==(lo,hi,a,b,digest),'scope')
            checked+=1
        out.append([lo,hi,a,b,digest])
    for n in (2016,2069,2083,2092,2115,2152,True,'2150',2019.0):
        try:review_window(pcm,cues,n)
        except ValueError:continue
        raise AssertionError('scope leak')
    print('routed',checked,'to',len(GROUPS),'contexts, nine rejected')
    return out

if __name__=='__main__':
    tests()
    with ZipFile(sys.argv[1]) as z,ZipFile(sys.argv[2]) as e:
        pcm=master(z)
        tables=(*table_files(e,pcm),routes(pcm))
    for name,rows in zip(['channels.tsv','questions.tsv','question-context.tsv'],tables):
        data=('\n'.join('\t'.join(map(str,r)) for r in rows)+'\n').encode()
        if sys.argv[3:]==['--tables']:(ROOT/name).write_bytes(data)
        else:require((ROOT/name).read_bytes()==data,name)
    parts=tables[0][1:]
    print('clips',len(parts),'nonidentical',sum(x[4]>0 for x in parts),
          'min cosine',min(float(x[5]) for x in parts),'max dB imbalance',max(abs(float(x[6])) for x in parts))

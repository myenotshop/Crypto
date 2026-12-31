"""Local source checks only. No learner data, replay or media export."""
import csv, hashlib, io, json, re, sys
from zipfile import ZipFile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).parent

def require(x,why):
    if not x: raise ValueError(why)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def tsv(path):
    with (ROOT/path).open(encoding='utf8') as f:
        return list(csv.reader(f,delimiter='\t'))[1:]

def srt(data):
    def ms(s):
        h,m,t,d=map(int,re.split('[:,]',s))
        require(m<60 and t<60 and d<1000,'range')
        return ((h*60+m)*60+t)*1000+d
    rows=[]
    for i,block in enumerate(data.decode('utf8').rstrip('\n').split('\n\n'),1):
        n,stamp,*lines=block.split('\n')
        a,b=map(ms,stamp.split(' --> '))
        require(str(i)==n and a<b and lines,'srt')
        rows.append((i,a,b,tuple(lines)))
    return rows

def source(raw,idx):
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','git')
    require(len(raw)==225501 and raw.endswith(b'.\n'),'suffix')
    require(sha(raw+b'\n')==idx['captions'],'cache')
    rows=srt(raw)
    require(rows==srt(raw+b'\n') and len(rows)==2324,'contents')
    require([tuple(map(int,r[:3])) for r in tsv('lesson.tsv')]==[r[:3] for r in rows],'map')
    variants=[raw,raw+b'\n\n',raw[:-1],raw.replace(b'\n',b'\r\n'),b'\xef\xbb\xbf'+raw+b'\n']
    for j in [0,1123,2125,2323]:
        a=raw.split(b'\n\n')
        for k in range(3):
            b=a.copy()
            fields=b[j].split(b'\n')
            fields[k]=b'X'+fields[k][1:]
            b[j]=b'\n'.join(fields)
            variants.append(b'\n\n'.join(b)+b'\n')
    require(len(set(variants))==17 and all(sha(x)!=idx['captions'] for x in variants),'controls')
    print('srt',len(raw),len(rows),sha(raw+b'\n'),len(variants),file=sys.stderr)
    return rows

def read_one(crop,refs):
    # No time or frame identifier available to this function.
    if np.mean(np.abs(crop[:,80:]-refs[-1]))>15: return None
    if np.mean(np.abs(crop[:,:26]-refs[-2]))>15: return None
    digits=[]
    for j,(u,v) in enumerate([(26,37),(37,48),(53,63),(63,74)]):
        tile=crop[:,u:v]
        dist=sorted((float(np.abs(tile-ref).mean()),d) for d,ref in refs[j].items())
        if dist[0][0]>16 or dist[1][0]-dist[0][0]<8: return None
        digits.append(dist[0][1])
    return ''.join(digits)

def clocks(crops):
    raw=(ROOT/'clock-read.txt').read_bytes()
    require(sha(raw)=='1deaa3cb7797d5fa776b8e1c82df14b0df7c5724f9e358ded3c5dcf1d4e66087','labels')
    labels={int(k):s for k,s in (x.split() for x in raw.decode().splitlines())}
    labels[311658]='3036'
    refs=[]
    for j,(u,v) in enumerate([(26,37),(37,48),(53,63),(63,74)]):
        refs.append({x:np.median([crops[n][:,u:v] for n,s in labels.items() if s[j]==x],axis=0)
                     for x in sorted(set(s[j] for s in labels.values()))})
    refs.append(np.median([crops[n][:,:26] for n in labels],axis=0))
    refs.append(np.median([crops[n][:,80:] for n in labels],axis=0))
    obs={n:read_one(a,refs) for n,a in crops.items()}
    print('clock',len(labels),len(obs),'miss',sum(s is None for s in obs.values()),'manual conflicts',
          [(n,v,obs[n]) for n,v in labels.items() if obs[n]!=v][:10],file=sys.stderr)
    require(all(obs[n]==s for n,s in labels.items()),'manual check')
    return obs,labels,refs

def scene(a,b):
    changes=np.max(np.abs(a.astype(np.int16)-b),axis=2)
    total=changes.max()
    changes[1245:1259,2384:2421]=0
    return [total,changes.max(),*((changes>cut).sum() for cut in (0,32,64,96,128))]

def main(p0,pe,output):
    with ZipFile(p0) as z, ZipFile(pe) as e:
        data=z.read('index.json')
        require(sha(data)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','00')
        require(sha(e.read('index.json'))=='671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910','E')
        idx=json.loads(data)
        captions=source((ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes(),idx)
        def get(n,which):
            require(which in ('0','E','0E'),'pack')
            b=(z if '0' in which else e).read('frames/f%08d.png'%n)
            if which=='0E': require(b==e.read('frames/f%08d.png'%n),'shared PNG')
            require(sha(b)==idx['frame_hashes'][str(n)],'digest')
            return Image.open(io.BytesIO(b))
        stamps={int(n):(int(t),who,s) for n,t,who,s in tsv('../school81/frames.tsv') if int(n)>=241669}
        require(len(stamps)==387,'scope')
        crops,lower={},{}
        comparisons=[]
        for n in (365722,366318,378449):
            with get(n,stamps[n][1]) as im:
                if n==365722: cursor=np.array(im.convert('RGB'))
                if n==366318: shape=np.array(im.convert('RGB'))
                if n==378449: ref=np.array(im.convert('RGB'))
        lo_rgb=ref.copy()
        hi_rgb=ref.copy()
        for n,(t,who,s) in stamps.items():
            require(round(n*1000/60)==t and [str(i) for i,a,b,_ in captions if a<=t<b]==([] if s=='-' else [s]),'cue '+str(n))
            with get(n,who) as im:
                require(im.size==(2560,1376),'size')
                crops[n]=np.array(im.crop((2348,1245,2481,1259)).convert('L'),dtype=np.int16)
                lower[n]=np.array(im.crop((2348,1286,2481,1300)).convert('L'),dtype=np.int16)
                if 377429<=n<=379015 or n in (365803,366367):
                    k,base={365803:(365722,cursor),366367:(366318,shape)}.get(n,(378449,ref))
                    rgb=np.array(im.convert('RGB'))
                    comparisons.append([n,s,k,*scene(base,rgb)])
                    if k==378449:
                        np.minimum(lo_rgb,rgb,out=lo_rgb)
                        np.maximum(hi_rgb,rgb,out=hi_rgb)
        print('all 19, per-channel range',*scene(lo_rgb,hi_rgb),file=sys.stderr)
        require(len(comparisons)==21 and all(x[-1]>0 for x in comparisons[:2]),'positive controls')
        obs,labels,refs=clocks(crops)
        y={}
        for n in obs:
            other=read_one(lower[n],refs)
            require(not (obs[n] and other),'two readings')
            if obs[n]: y[n]=1245
            elif other: obs[n],y[n]=other,1286
        require([n for n in obs if y.get(n)!=1245]==[355447] and obs[355447]=='4245','relocated')
        for n in (285483,294122,311658):
            for u,v in [(0,26),(26,37),(37,48),(53,63),(63,74),(80,133)]:
                altered=crops[n].copy()
                altered[:,u:v]=0
                require(read_one(altered,refs) is None,'mask')
        require(all(obs[n]==s for n,s in [(285483,'2319'),(294122,'2544'),(295802,'2612'),(308822,'2949'),(327962,'3508')]),'limits')
        for i in [2126,2127]:
            _,a,b,_=captions[i-1]
            lo,hi=(a*60+999)//1000,(b*60+999)//1000-1
            print(i,lo,hi,[n for n in range(lo,hi+1) if str(n) in idx['frame_hashes']],file=sys.stderr)
        with open(output,'x',encoding='utf8',newline='') as f:
            print('кадр','реплика','эталон','max','max_вне_часов','gt0','gt32','gt64','gt96','gt128',sep='\t',file=f)
            for row in comparisons: print(*row,sep='\t',file=f)
        rows=[]
        for n,s in obs.items():
            t,_,cue=stamps[n]
            delta=(int(s[:2])*60+int(s[2:])+3360)*60-n if s else None
            rows.append([n,t,cue,('20:'+s[:2]+':'+s[2:]) if s else '-',delta if s else '-',int(n in labels),y.get(n,'-')])
        require(len(rows)==387 and len(labels)==108 and all(row[3]!='-' for row in rows),'readings')
        for group in [rows,[row for row in rows if row[-1]==1245],[row for row in rows if row[5]]]:
            left=max(row[4] for row in group)
            right=min(row[4] for row in group)+60
            print('intersection',len(group),left,right,'spread',left-right+60,file=sys.stderr)
        require(all(x[7]==0 for x in comparisons[2:]),'high contrast')
        require([row[0] for row in rows if row[2] in ('2126','2127')]==[378500,378521,378590],'screen')
        print('кадр','мс','реплика','часы','сдвиг_от_19_04_00_шаги','образец','y',sep='\t')
        for row in rows: print(*row,sep='\t')
if __name__=='__main__': main(*sys.argv[1:])

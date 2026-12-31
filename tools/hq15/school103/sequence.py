"""Only existing pinned PNGs. No playback, writes, lesson keys or remote calls."""
import sys, io, json, csv, hashlib, ast
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
import numpy as np

def need(v, name):
    if not v: raise ValueError(name)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def load(z, name, expected):
    b=z.read(name)
    need(digest(b)==expected,name)
    return b

def inventory(z, files):
    idx=json.loads(load(z,'index.json','bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'))
    if files:
        need(len(files)==3 and len({Path(p).resolve() for p in files})==3,'three archives')
        for path in files:
            need(digest(Path(path).read_bytes())=='ae78287665ac55bfaa97ca3b2f97b8cfdfd458a787a9d8f793ac0194705be717','source')
            with ZipFile(path) as a:
                need(a.namelist()==['L1-Source.cmd'],'members')
                b=load(a,'L1-Source.cmd','722c347eac3e5724b393c023acba50af75a4cf9323cb9b9b7bb22bec38a09be3')
                lines=b.decode('utf8').splitlines()
                for i,key in [(1,'video'),(2,'captions'),(4,'selected')]:
                    name,value=lines[i].split(' = ')
                    need(name=={'video':'VIDEO','captions':'CAPTIONS','selected':'FRAMES'}[key],name)
                    v=ast.literal_eval(value)
                    if key=='selected':
                        need(len(v)==398 and [(str(k),t) for k,t in v.items()]==list(idx[key].items()),key)
                    else: need(v==idx[key],key)
        print('3 identical wrappers, one command each, fixed video and captions, same 398 ordered pairs',file=sys.stderr)
    return idx['frame_hashes']

def measure(a,x):
    ys=(np.flatnonzero((a[194:820,x-3:x+4]<130).all(axis=1))+194).tolist()
    if 465 in ys: ys.remove(465)
    need(len(ys)==2,'body')
    u,d=ys
    h,l=u,d
    while h>194 and a[h-1,x]<130: h-=1
    while l<819 and a[l+1,x]<130: l+=1
    need(194<h<=u<d<=l<819 and a[h-1,x]>208 and a[l+1,x]>208,'ends')
    mid=np.median(a[u+1:d,x-3:x+4])
    need(147<=mid<=160 or 219<=mid<=229,'fill')
    return (h,u,d,l,int(mid>190))

def track(a):
    sample=[(1161,415),(1172,483),(1184,521),(1196,490),(1208,475),(1220,479)]
    vals=[int(np.median(a[y-3:y+4,x-3:x+4])) for x,y in sample]
    labels=''.join('Т' if 147<=v<=160 else 'С' if 219<=v<=229 else '.' if 234<=v<=240 else '?' for v in vals)
    return vals,labels

def main(p0,pe,*files):
    root=Path(__file__).parent
    def table(path):
        with (root/path).open(encoding='utf8') as f: return list(csv.reader(f,delimiter='\t'))[1:]
    frames={int(r[0]):r[1:] for r in table('../school81/frames.tsv')}
    cues={int(r[0]):list(map(int,r[1:3])) for r in table('lesson.tsv')}
    with ZipFile(p0) as z, ZipFile(pe) as e:
        hashes=inventory(z,files)
        load(e,'index.json','671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910')
        def pic(n):
            name='frames/f%08d.png'%n
            t,src,cue=frames[n]
            need(src in ('0','E') and round(n*1000/60)==int(t),'clock')
            b=load(z if src=='0' else e,name,hashes[str(n)])
            return np.asarray(Image.open(io.BytesIO(b)).convert('L'))
        for n in (273462,273533,273560):
            b=pic(n)
            t,src,cue=frames[n]
            need(cue=='1506' and cues[1506][0]<=int(t)<cues[1506][1],'prior time')
            early=n==273462
            xs=[1216,1228,1240] if early else [1149,1161,1172]
            shift=127 if early else 0
            for x,(u,v),tone in zip(xs,[(397,494),(397,451),(451,534)],[225,154,154],strict=True):
                lines=(np.flatnonzero((b[210:650,x-3:x+4]<130).all(axis=1))+210+shift).tolist()
                need(465 in lines,'CONF')
                lines.remove(465)
                need(len(lines)==2 and lines[0]==u and abs(lines[1]-v)<=1,'two before')
                y=(u+v)//2-shift
                need(abs(np.median(b[y-3:y+4,x-3:x+4])-tone)<5,'tone')
        points=[273746,273768,273821,273929,273961,274010,274026,274155,274169,274288,274376,274526]
        expected=[1507]*3+[1508]*2+[1509]*2+[1510]*2+[1511,1512,1513]
        print('снимок','мс','фраза','x1161','x1172','x1184','x1196','x1208','x1220','вид',sep='\t')
        changes=0
        for j,(n,k) in enumerate(zip(points,expected,strict=True)):
            t,src,cue=frames[n]
            need(int(cue)==k and cues[k][0]<=int(t)<cues[k][1],'cue')
            a=pic(n)
            values,labels=track(a)
            need(labels==('ТТС...' if j<3 else 'ТТСС..' if j<7 else 'ТТССТС'),'state')
            if n in (274010,274026,274155):
                lines=(np.flatnonzero((a[380:565,1205:1212]<135).all(axis=1))+380).tolist()
                need(lines==([465] if n<274155 else [453,465,484]),'outline')
            for x,y in [(1208,475),(1220,479)]:
                m=a.copy()
                m[y-3:y+4,x-3:x+4]=237 if j>=7 else 154
                need(track(m)[1]!=labels,'negative test')
                changes+=1
            print(n,t,k,*values,labels,sep='\t')
        need(not any(274026<n<274155 for n in frames),'intermediate')
        need(not any(274026<int(n)<274155 for n in hashes),'intermediate cache')
        bodies=table('bodies.tsv')
        gaps=[min(abs(int(a[i])-int(b[j])) for i in (2,3) for j in (2,3)) for a,b in zip(bodies,bodies[1:])]
        need(len(gaps)==33 and gaps.count(0)==29 and [(i+1,k) for i,k in enumerate(gaps) if k]==[(16,1),(17,1),(18,1),(20,1)],'contacts')
        print('sample substitutions detected',changes,file=sys.stderr)
        observations={245754:[1065],259555:[1214,1225,1248],259627:[1214,1225,1248],
                      260623:[1182],274026:[1149],274288:[1149,1220],274526:[1149,1220]}
        print('кадр','x','максимум','верх','низ','минимум','светлая',sep='\t',file=sys.stderr)
        for n,xs in observations.items():
            a=pic(n)
            for x in xs: print(n,x,*measure(a,x),sep='\t',file=sys.stderr)
if __name__=='__main__': main(*sys.argv[1:])

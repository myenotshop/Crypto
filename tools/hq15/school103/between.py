"""Reconcile every selected frame outside subtitles, with no media export."""
import io,json,sys
from bisect import bisect_right
from collections import Counter,defaultdict
from zipfile import ZipFile
import numpy as np
from PIL import Image
from cut_check import records,SOURCE
from source_clock import ROOT,require,sha,tsv

def links(address):
    base=ROOT/'../../../учебная-база/видео-разборы/v2'
    idx=json.loads((base/(SOURCE+'.json')).read_bytes())
    seen=defaultdict(lambda: [set(),set()])
    marker='Связи SRT → кадр (гипотезы): '
    j=0
    for h in idx['chunks']:
        data=(base/'parts'/SOURCE/(h+'.json')).read_bytes()
        require(sha(data)==h,'chunk')
        for item in json.loads(data):
            j+=1
            for k,key in enumerate(('Codex','Claude Code')):
                view=item[key]
                fields=view['observations'].split(marker)
                require(len(fields)<=2,'link section')
                if len(fields)==1:continue
                for pair in fields[1].split(', '):
                    c,n=map(int,pair.split('→'))
                    require(n in view['anchors'] and address[n][0]==j and
                            1<=c<=2324 and c not in seen[n][k],'link address')
                    seen[n][k].add(c)
    require(j==378 and len(seen)==5636 and sum(len(a)+len(b) for a,b in seen.values())==13638,'coverage')
    return seen

def fmt(ids):
    return ','.join(map(str,sorted(ids))) or '-'

def classify(ends,starts,t):
    require(type(t)==int and t>=0,'timestamp')
    i=bisect_right(ends,t)
    if i<len(starts) and t>=starts[i]:return None
    return i

def interval_rows(rec):
    cues,bycue,shown,address,times,zoom,saved,_=rec
    refs=links(address)
    ends=[c[2] for c in cues]
    starts=[c[1] for c in cues]
    gaps=defaultdict(list)
    for n,t in times.items():
        ix=classify(ends,starts,t)
        if ix is not None:gaps[ix].append(n)
    require([n for group in gaps.values() for n in group]==bycue[0],'reverse')
    for i,a,b,_ in cues:
        require(classify(ends,starts,a)==classify(ends,starts,b-1)==None,'speech')
        if i==len(cues) or starts[i]>b:
            require(classify(ends,starts,b)==i,'gap')
        else:require(classify(ends,starts,b)==None,'touching')
    grid=[['left','right','from_ms','until_ms_exclusive','n','saved','linked_A','linked_B','zoom_A','zoom_B','frames']]
    available=[['frame','ms','pack','left','right','after_ms','before_ms','part','sheet','cell','zoom','A_cues','B_cues']]
    for i in range(len(cues)+1):
        a=ends[i-1] if i else 0
        b=starts[i] if i<len(starts) else None
        if a==b:continue
        prev,nxt=i or '-',i+1 if b is not None else '-'
        ns=gaps.get(i,[])
        local=[n for n in ns if n in saved]
        counts=[sum(bool(refs[n][k]) for n in ns) for k in (0,1)]
        ups=[sum(k in zoom[n] for n in ns) for k in 'AB']
        grid.append([prev,nxt,a,b if b is not None else '-',len(ns),len(local),*counts,*ups,fmt(ns)])
        for n in local:
            t=times[n]
            available.append([n,t,saved[n][1],prev,nxt,t-a,b-t if b is not None else '-',
                              *address[n],zoom[n] or '-',*map(fmt,refs[n])])
    require(len(grid)==1430 and len(available)==40 and len(bycue[0])==2564,'count')
    require(len(gaps)==579 and sum(r[5]>0 for r in grid[1:])==31,'availability')
    require(sum(r[4]>0 and r[6]+r[7]==0 for r in grid[1:])==195,'link gaps')
    print('gaps with outer edges',len(grid)-1,'with addresses',len(gaps),'with local PNG',sum(r[5]>0 for r in grid[1:]))
    print('frames',len(bycue[0]),'local',len(available)-1,'links',
          Counter(('A' if r[-2]!='-' else '')+('B' if r[-1]!='-' else '') or '-' for r in available[1:]))
    print('PNG equidistant to neighbours',sum(r[5]==r[6] for r in available[1:]))
    print('nearest unreferenced when some reference exists',
          [r[0] for r in available[1:] if r[-2:]!=['-','-'] and r[5]!=r[6] and
           str(r[3] if r[5]<r[6] else r[4]) not in (r[-2]+','+r[-1]).split(',')])
    long=gaps[487]
    require(refs[98000]==[{500,507},set()] and zoom[98000]=='A','long gap context')
    print('long',len(long),Counter(address[n][0] for n in long),'inside digital silence',
          sum(1474783.625<=times[n]<1645978.3125 for n in long))
    require(len(long)==44 and not set(long)&saved.keys(),'long gap')
    return grid,available

def right_edge(pic):
    # Longest unbroken dark segment, separate from dotted crosshair.
    m=pic[670:673,1180:1310].max(axis=2)<217
    require(m.all(axis=1).tolist()==[False,True,False],'level')
    line=pic[671,1110:1650].max(axis=1)<217
    xs=np.flatnonzero(line)
    r=max(np.split(xs,np.where(np.diff(xs)>1)[0]+1),key=len)
    require(1146<=r[0]+1110<=1147,'left')
    def body(x,y):
        r,g,b=map(int,pic[y,x])
        return 140<r<170 and 140<g<170 and 150<b<180
    require(body(1357,674) and body(1368,690),'first two')
    require(body(1379,701)==body(1379,791),'third inconsistent')
    return (int(r[-1])+1110,2+int(body(1379,701)))

def detail(z,e,rec):
    _,_,_,address,times,zoom,saved,hashes=rec
    def image(n):
        file='frames/f%08d.png'%n
        blobs=[pack.read(file) for side,pack in [('0',z),('E',e)] if side in saved[n][1]]
        require(blobs and all(sha(b)==hashes[str(n)] for b in blobs),'stored PNG')
        return np.asarray(Image.open(io.BytesIO(blobs[0])).convert('RGB'))
    rows=[['frame','ms','part','sheet','cell','zoom','level_y','dark_end_x','dark_bodies','right_probes']]
    ids=[294633,294646,294647,294651,294652,294654,294655,294682,294693,294800,294831]
    require([n for n in times if ids[0]<=n<=ids[-1]]==ids,'CONF sequence')
    for n in ids:
        p=image(n)
        end,count=right_edge(p)
        require(count==(3 if n>=294800 else 2),'body count')
        rows.append([n,times[n],*address[n],zoom[n] or '-',671,end,count,'-'])
    require([r[7] for r in rows[1:]]==[1318,1447,1459,1459,1469,1469,1480,1474,1474,1363,1330],'segment')
    require([n for n in times if 156768<=n<=156852]==[156768,156852],'diagram interval')
    for n in (154281,156768,156852,157166,157364):
        p=image(n)
        require(p[527,1000:1040].max()<217,'HH')
        require(p[513,1080,1]>p[513,1080,0] and p[513,1128,0]>p[513,1128,1],'colour')
        # Probes only. The two adjacent coloured shapes overlap, so not a count.
        probe=''.join('1' if int(p[516,x,1])-int(p[516,x,0])>26 and p[516,x,1]<195 else '0'
                      for x in (1551,1600,1650))
        require(probe==('000' if n==154281 else '111' if n==156768 else '100'),'editing')
        rows.append([n,times[n],*address[n],zoom[n] or '-',527,'-','-',probe])
    for n in (259956,260073,260124):
        p=image(n)
        require((p[270:351,1194,0]<190).all()==(n!=259956),'first opposite')
        require((p[460:529,1194,0]<190).all()==(n!=259956),'wick')
    for n in (305596,305750):
        p=image(n)
        require(np.flatnonzero(p[435:470,1332:1510].max(axis=(1,2))<210).tolist()==[15],'BOS line')
    require([n for n in times if 259956<n<260124][-1]==260073 and times[260073]==4334550,'before 1422')
    for n in rec[1][0]:
        if n in saved:image(n)
    moves=[['frame','ms','guide_x','guide_y','level_y','delta_y']]
    for n in [223700,223750,223778,223858,223881,223934,223948,223955,223958,223985,223986,223994]:
        p=image(n)
        xs=(p[120:1110,1120:1580].max(axis=-1)<224).sum(axis=0)
        ys=(p[120:1110,1560:1830].max(axis=-1)<224).sum(axis=1)
        level=np.flatnonzero(p[762:793,1100:1270].max(axis=(1,2))<212)+762
        require(level.tolist()==[779] and xs.max()>320 and ys.max()>80,'BOS')
        x,y=int(xs.argmax()+1120),int(ys.argmax()+120)
        moves.append([n,times[n],x,y,779,y-779])
    require([r[0] for r in moves[1:] if r[-1]==0]==[223881],'pointer')
    require([r[4] for r in moves[1:]]==[779]*12,'level constant')
    return rows,moves


def archive(e,rec,available):
    import re
    local={r[0] for r in available[1:]}
    names=defaultdict(set)
    old=defaultdict(set)
    for k in 'AB':
        for item in json.loads(e.read('notes/'+k+'.json')):
            tag=item['label']
            if not tag.startswith(('part-','zoom-')):continue
            r=item['reply']
            for i,n in r.get('links',[]):
                if n in local:old[n].add(k+tag[0]+str(i))
            ids=local.intersection(item['images'])
            if not ids:continue
            for field in ('observations','gaps','rules'):
                for n in re.findall(r'(?<!\d)\d{5,6}(?!\d)',r[field]):
                    if int(n) in ids:names[int(n)].add(k+tag[0]+field[0])
    missing=[]
    available[0].extend(['original_links','number_in_text'])
    for r in available[1:]:
        n=r[0]
        if r[-2:]==['-','-'] and not names[n]:missing.append(n)
        r.extend((fmt(old[n]),fmt(names[n])))
    print('neither V2 link nor exact number in text',missing)
    require(missing==[260073,294651,294652,294654,305750],'number check')
    require(all(not old[n] for n in missing),'older link')

def test(rec):
    n=294646
    for i in (None,True,-1,42.0,'42'):
        try:classify([12],[3],i)
        except ValueError:pass
        else:raise AssertionError('type')
    for t in [4910719,4910980]:
        alt=list(rec)
        alt[4]=rec[4].copy()
        alt[4][n]=t
        try:interval_rows(alt)
        except ValueError as err:require(str(err)=='reverse','unexpected failure')
        else:raise AssertionError('edge not caught')
    print('five invalid times, two altered positions rejected')

if __name__=='__main__':
    with ZipFile(sys.argv[1]) as z,ZipFile(sys.argv[2]) as e:
        rec=records(z,e)
        tables=(*interval_rows(rec),*detail(z,e,rec))
        archive(e,rec,tables[1])
        test(rec)
    for f,rows in zip(('between.tsv','between-local.tsv','between-show.tsv','between-pointer.tsv'),tables):
        out=('\n'.join('\t'.join(map(str,r)) for r in rows)+'\n').encode()
        if sys.argv[3:]==['--tables']:(ROOT/f).write_bytes(out)
        else:require((ROOT/f).read_bytes()==out,f)

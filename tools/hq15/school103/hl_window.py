"""Audit fixed instructor evidence. Reconstruct observable prefixes, never grade a learner."""
import argparse
import io
from datetime import date,timedelta
from zipfile import ZipFile
from PIL import Image
import numpy as np
from source_clock import ROOT,require,sha
from cut_check import records
from clip_check import master

# Day numbers relative to January 1, 2021. The daily scale is read from the PNG.
X=[894,910,926,942,957,973,989,1005,1020,1036,1052,1067,1083,1099,1115,
   1130,1146,1162,1177,1193,1209,1225,1240,1256,1272,1288,1303,1319,1335,
   1350,1366,1382,1398,1413]
EXPECTED=[11,13,15,17,22,24,27,31,38]
def day(k):
    return (date(2021,1,1)+timedelta(days=k-1)).isoformat() if k else '-'

def lows(im,limit):
    # The crosshair on 254407 coincides with the last candle. Ignore isolated dots.
    dark=im[:,:,0]<limit
    out={}
    for k,x in enumerate(X,8):
        require(abs(x-(894+(k-8)*(1413-894)/33))<1,'scale')
        ys=np.flatnonzero(dark[290:1030,x])+290
        hits=[y for y in ys if dark[y-1,x] or (dark[y,x-1] and dark[y,x+1])]
        y=int(max(hits))
        require(not dark[y+1,x],'lower boundary')
        if k==19:
            require(dark[y,x-5:x+6].all(),'flat lower border')
        else:
            require(not dark[y,x-1] and not dark[y,x+1],'wick')
        out[k]=y
    return out

def troughs(low):
    return [d for d in sorted(low) if d-1 in low and d+1 in low
            and low[d]>max(low[d-1],low[d+1])]

def deepest(low):
    v=max(low.values())
    keys=[i for i in low if low[i]==v]
    return keys[0] if len(keys)==1 else None

def prefix(low,end):
    require(all(i in low for i in range(8,end+1)),'incomplete')
    current={i:low[i] for i in range(8,end+1)}
    picks=troughs(current)
    return deepest(current),picks

def verify(low):
    require(sorted(low)==list(range(8,42)),'wrong range')
    require(troughs(low)==EXPECTED,'all swings')
    require(deepest(low)==22 and low[22]-low[27]==14,'selection')
    require(sorted(low,key=low.get,reverse=True)[:2]==[22,27],'nearest')
    for end,leader,last in [(11,11,None),(12,11,11),(20,11,17),(21,21,17),
                            (22,22,17),(23,22,22),(28,22,27),(38,22,31),(39,22,38),(41,22,38)]:
        candidate,swings=prefix(low,end)
        require((candidate,swings[-1] if swings else None)==(leader,last),'prefix')

def negatives(low):
    for k,val in [(8,None),(20,None),(41,None),(42,800),(27,995),(27,996),
                  (13,858),(31,868),(22,922),(41,1029),(21,930)]:
        bad=low.copy()
        if val is None:del bad[k]
        else:bad[k]=val
        try: verify(bad)
        except ValueError:continue
        raise AssertionError((k,val))
    require(deepest({22:995,27:995}) is None,'tie')
    print('11 mutations rejected, equal lows unresolved')

def marker(im,x,y,width=26):
    patch=im[y-5:y+6,x-16:x+17,:].astype(int)
    r,g,b=patch.transpose(2,0,1)
    hits=np.flatnonzero(((g-r>35)&(b-r>20)).any(0))+x-16
    if not len(hits):return None
    require(len(hits)>=15 and max(hits)-min(hits)+1==width,'marker shape')
    return (max(hits)+min(hits))/2

def stages(get):
    for n in [254407,254482]:
        im=get(n)
        require(marker(im,1115,995) is None,'attached early')
        width,centre=(24,1617.5) if n==254407 else (26,1618.5)
        require(marker(im,1618,721,width)==centre,'spare')
        require(np.all(im[509,1190:1270,0]==107),'CONF')
        for x,a,b in [(1382,350,629),(1398,348,350),(1413,348,409)]:
            for edge in (x-5,x+5):
                require(np.all(im[a:b+1,edge,0]<138) and min(im[a-1,edge,0],im[b+1,edge,0])>150,'body')
    for n,dx,top,level,spare,ink in [(257444,0,399,809,654,False),(258271,-30,480,934,762,True)]:
        im=get(n)
        hh=marker(im,942+dx,top)
        hl=marker(im,1102+dx,level)
        require((hh,hl)==(942.5+dx,1102.5+dx),'markers')
        require(marker(im,1652+dx,spare)==1652.5+dx,'spare after')
        # Day 10 Feb on the right, Jan 8 on the left. Marker is 14 daily steps to the right.
        step=(1320+dx-hh)/33
        require([d for d in range(8,42) if abs(hh+(d-8)*step-hl)<1]==[22],'marker position')
        require(np.flatnonzero((im[700:990,1190:1270,0]==107).all(1)).tolist()==[level-700],'line')
        # Visual reading of BOS on the latter only. Pixel mask checks ink, not OCR.
        require(((im[level+2:level+20,1360:1410,0]<120).sum()>80)==ink,'caption')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source')
    p.add_argument('evidence')
    p.add_argument('--tables',action='store_true')
    args=p.parse_args()
    with ZipFile(args.source) as z,ZipFile(args.evidence) as e:
        cues,_,_,_,times,_,saved,hashes=records(z,e)
        require(sha(master(z)[4153500*32:4303350*32])=='ba249c50fe2689993952f3fdf5a60442299da2ce9950928f7023d3364b65094d','speech')
        require(sha(e.read('audio/srt-1368.flac'))=='7cd9c6926936d1f3f9656e4f419321693fbdeaba5626857fe7a853fca6eec9a1','E1368')
        for i,s in [(1371,'який не зразу'),(1372,'неправильно'),(1373,'Чекаємо'),(1376,'найнижчу'),
                    (1388,'найнижчу'),(1402,'може бути'),(1406,'Break Abstraction')]:
            require(s in ' '.join(cues[i-1][3]),'SRT changed')
        frames={}
        for n,i in [(249157,1351),(254407,1385),(254482,1386),(257444,1403),(258271,1409)]:
            require(cues[i-1][1]<=times[n]<cues[i-1][2] and saved[n]==(times[n],'E'),'address')
            raw=e.read('frames/f%08d.png'%n)
            require(sha(raw)==hashes[str(n)],'PNG')
            frames[n]=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'))
        require(cues[1385][1]-times[254407]==793,'third visible')
        stages(frames.__getitem__)
        low=lows(frames[254482],137)
        for n in (254407,254482):
            for t in (115,125,137,145):require(lows(frames[n],t)==low,'cursor or threshold')
        verify(low)
        negatives(low)
    rows=['day\tx\tlow_y\tlocal_low\tfirst_right_day_if_local\tlowest_so_far\tlast_local_with_right\tmargin_px']
    for k,x in enumerate(X,8):
        pick,known=prefix(low,k)
        local=k in troughs(low)
        gap=low[k]-max(low[k-1],low[k+1]) if local else '-'
        rows.append('\t'.join(map(str,[day(k),x,low[k],int(local),day(k+1 if local else None),
                                      day(pick),day(known[-1] if known else None),gap])))
    data=('\n'.join(rows)+'\n').encode()
    path=ROOT/'hl-window.tsv'
    if args.tables:path.write_bytes(data)
    require(path.read_bytes()==data,'output changed')
    print('34 daily bars, 32 internal triples,',len(troughs(low)),'local lows, minimum',day(deepest(low)))

if __name__=='__main__':main()

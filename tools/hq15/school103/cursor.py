"""Teacher-only timing audit. Boundaries are listening cuts, not forced alignment."""
import sys, io
from zipfile import ZipFile
import numpy as np
from PIL import Image
from source_clock import ROOT, sha, tsv, require
from cut_check import records
from return_view import measure

WINDOWS = [
    (4514020,4514500,'1492 третьою'),
    (4767110,4767600,'1587 третя'),
    (6414950,6415500,'2166 зверху'),
    (6418780,6419690,'2167 саме тіло + начало закрилося'),
    (6419690,6420450,'2167–2168 окончание закрилося + нижче'),
    (6421100,6421600,'2168 рівня'),
    (6422010,6422550,'2168 бос')]
OFFSETS = (-250,-100,0,100,250)

def pointer(g):
    area = g[488:822,1520:1630]
    pts = []
    for y,x in zip(*np.where(area<50)):
        q = area[y:y+12,x:x+11]
        if q.shape != (12,11):
            continue
        score = sum(map(int, (np.sum(q[:,0]<60),np.sum(q.diagonal()<115),np.sum(q[3:11,1]>230))))
        if score>=29:
            pts.append((int(x)+1520,int(y)+488))
    require(len(pts)==1,'ambiguous arrow')
    cols = np.flatnonzero(np.sum(g[200:428,1530:1620]<49,axis=0)==76)+1530
    require(len(cols)==1 and np.all(g[201:428:3,cols[0]]<49),'dashed vertical')
    return int(cols[0]),*pts[0]

def visible(times,lo,hi):
    return sorted(i for i,m in times.items() if lo<=m<hi)

def compare(z,e):
    cues,_,_,_,t,_,sv,h=records(z,e)
    old={int(r[0]):r for r in tsv('../school98/positions.tsv') if r[5]!='-'}
    ids=visible({i:t[i] for i in sv},6401300,6422770)
    require(len(ids)==16 and set(ids)==set(old),'all April PNG')
    def read(i):
        raw=(z if sv[i][1].startswith('0') else e).read('frames/f%08d.png'%i)
        require(sha(raw)==h[str(i)],'digest')
        im=Image.open(io.BytesIO(raw))
        require(im.size==(2560,1376),'geometry')
        return im
    for i in (270811,285989,384566):
        measure(np.array(read(i).convert('L')),i)
    gaps=[]
    for i in ids:
        g=np.array(read(i).convert('RGB'))[:,:,0]
        v,x,y=pointer(g)
        r=old[i]
        require((v,x,y)==tuple(map(int,r[6:])) and t[i]==int(r[1]),'98 positions')
        require(v==1555+14*(int(r[5])-24),'date on guide')
        require([j for j in range(710,715) if np.max(g[j,1430:1520])<138]==[712],'level')
        require(np.max(g[527:545,1583])<138 and g[526,1583]>140,'wick')
        require(np.max(g[545,1578:1589])<138 and np.sum(g[778,1578:1589]<138)>=8,'ends')
        require(np.median(g[546:778,1580:1583])>213 and np.sum(g[546:778,1578]<138)>200
                and np.sum(g[546:778,1588]<138)>200,'light body')
        gaps.append(abs(x-v))
    print('98 checked',len(ids),'max dx',max(gaps),'dx>7',sum(d>7 for d in gaps))
    table=[['слух','от_мс','до_мс_искл','предыдущий_PNG','следующий_PNG','все_адреса_без_сдвига',
            *['PNG_%+d_мс'%d for d in OFFSETS],'PNG_при_любом_из_501_сдвига','PNG_хотя_бы_при_одном']]
    available={i:t[i] for i in sv}
    def seq(items):
        return ','.join(map(str,sorted(items))) or '-'
    for a,b,label in WINDOWS:
        prev=max(i for i,m in available.items() if m<a)
        nxt=min(i for i,m in available.items() if m>=b)
        require(t[prev]==max(m for m in available.values() if m<a) and
                t[nxt]==min(m for m in available.values() if m>=b),'order')
        variants={d:set(visible(available,a+d,b+d)) for d in range(-250,251)}
        row=[label,a,b,prev,nxt,seq(visible(t,a,b)),*[seq(variants[d]) for d in OFFSETS],
             seq(set.intersection(*variants.values())),seq(set.union(*variants.values()))]
        table.append(row)
    require(visible(t,6414950,6415500)==[] and visible(t,6418780,6420450)==[],'speech gap')
    require(visible(t,4766860,4767850)==[] and visible(available,4514020,4514500)==[270856,270869],'other shows')
    for i,j in ((286006,286073),(384886,384941),(385126,385228)):
        require(visible(t,t[i],t[j]+1)==[i,j],'extra observations in gap')
        print(i,j,t[i],t[j],t[j]-t[i])
    return ''.join('\t'.join(map(str,row))+'\n' for row in table)

if __name__=='__main__':
    require(visible({1:9,2:10,3:11},10,11)==[2],'half-open')
    with ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as e:
        result=compare(z,e)
    if sys.argv[3:]==['--write']:
        (ROOT/'cursor.tsv').write_text(result,encoding='utf8')
    else:
        require(result==(ROOT/'cursor.tsv').read_text(encoding='utf8'),'table')
    print('ok',len(WINDOWS)*501)

"""Проверка связи рисунков Л1, без предзаданных пар точек. Python 3, NumPy, Pillow."""
from pathlib import Path
from PIL import Image
import numpy as np, hashlib, sys
root=Path(sys.argv[1])
files=[('file_000000001d6871f4b9617d60c166885c.png', '0dddf5f4005320f07dc3e3523070b599cec063f3c4cb2742a27da36cbf3c052f'),
 ('file_00000000ff1871f49e48e0b494d1577d.png', 'c6dff5528c14a920545457cc7d51178e57dd9f21b2ecee2685b63c04ffc6a570'),
 ('file_00000000ec88720aa4c599cb39fb11b2.png', 'e29147e68d7c1a60dd40f0b7b1e9a56a810ce0a2f28054dc966987b43530164c'),
 ('file_00000000001c7243bd81186335f9a14c.png', '4df92b3e608b1820bbac55cc8c3eaa9a6b5a54268aa0550a4119c8e710e102da'),
 ('file_00000000eb1871f4b37d25323fb94914.png', '22373ceabc857f59ac2a5eec2fa949bf3b714da657f33c3221f6d1dc81cd924f'),
 ('file_000000005c38724380ddb4a05693b4b2.png', '9874bce7337b249efad3ffb7a7dbe68afff4e43f7e013f1f72543e82714190eb'),
 ('file_00000000151871f4bd0cf27764526d65.png', '578bb55b34d9f5db30d687a1c344c52cc729f2cf95962680697f9bac15ec4a74'),
 ('file_00000000adbc72439ed7119c81496b92.png', 'bd301f646fd7913e90a07577fdbd3edf88a41bc17b436f7dfba06a4b6883107f'),
 ('file_00000000d67c71f49b43345d03a69af1.png', '6b40484a95b4f38e262d7e2e93d8301f0b113fd010c48b06028e1335a87ffee6'),
 ('file_00000000f8f071f4acfe3d9cc1d3dff4.png', 'd83030862a21c64cd27b712fe1b873b74894a5e6b9f1d1e485be1b1553561d65')]
def read(item):
    name,digest=item
    p=root/name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    rgb=np.asarray(Image.open(p).convert('RGB'),dtype=float)
    mask=(rgb.max(axis=2)<210)&(np.ptp(rgb,axis=2)<26)
    # Профиль высоты без привязки к абсолютной цене и без цветных подписей
    y,x=np.nonzero(mask)
    n=np.bincount(x,minlength=mask.shape[1])
    hits=np.where(n>0)[0]
    ybar=np.bincount(x,weights=y,minlength=len(n))[hits]/n[hits]
    return np.interp(np.arange(len(n)),hits,ybar),n
def corr(a,b):
    return np.corrcoef(a,b)[0,1]
def test(src,dst,lo,hi,search_lo,search_hi):
    # Подбор горизонтального масштаба и сдвига по первой половине профиля.
    x=np.arange(lo,hi)
    k=len(x)//2
    t=src[0][x[:k]]
    t=(t-t.mean())/np.linalg.norm(t-t.mean())
    best=(-2.,0,0)
    for scale in np.arange(.70,1.851,.001):
        z=np.arange(search_lo,search_hi,scale)
        if len(z)<len(x): continue
        a=np.interp(z,np.arange(len(dst[0])),dst[0])
        def sums(c):
            q=np.r_[0.,np.cumsum(c)]
            return q[k:]-q[:-k]
        den=np.sqrt(np.maximum(1e-6,sums(a*a)-sums(a)**2/k))
        scores=(np.correlate(a,t,'valid')/den)[:len(z)-len(x)+1]
        j=scores.argmax()
        best=max(best,(scores[j],scale,z[j]))
    score,scale,start=best
    z=start+scale*np.arange(len(x))
    print('calibration',round(score,4),'scale',round(scale,3),'x range',round(start,2),round(z[-1],2))
    def detail(i):
        # Сравниваем грубый уровень, локальные изменения и число тёмных пикселей.
        a=src[i][x[k:]]
        b=np.interp(z[k:],np.arange(len(dst[i])),dst[i])
        def delta(v):return v[9:]-v[:-9]
        def metrics(y):return [round(float(corr(a,y)),4),round(float(corr(delta(a),delta(y))),4)]
        print(('height','ink')[i],metrics(b),'reversed',metrics(b[::-1]),'rotated',metrics(np.roll(b,len(b)//2)))
    for i in [0,1]:detail(i)
all_images=list(map(read,files))
a,b,c=[all_images[n-1] for n in [3,5,8]]
test(a,b,35,605,0,1000)
test(b,c,1100,1895,1080,1960)
# Указаны координаты вершин в копиях пропорциональной ширины 840, y вниз.
# Для схем сравнивается только геометрия. Последние четыре точки не участвуют в подгонке.
def diagram(x,y):
    x,y=np.array(x),np.array(y)
    t=x[:4]
    scale=((t-t.mean(0))*(y[:4]-y[:4].mean(0))).sum(0)/((t-t.mean(0))**2).sum(0)
    err=x[4:]*scale+y[:4].mean(0)-t.mean(0)*scale-y[4:]
    print('diagram x,y scale',scale.round(4),'errors',np.linalg.norm(err,axis=1).round(2))
base=[[62,333],[105,197],[148,292],[194,144],[231,246],[273,86],[309,185],[343,57]]
diagram(base,[[45,327],[98,189],[150,286],[205,136],[251,241],[302,80],[344,181],[387,53]])
diagram(base,[[18,372],[73,194],[115,326],[176,127],[212,267],[269,69],[300,203],[366,13]])
print('8 inverted left into 8 right, then 5 right')
inv=(-c[0],c[1])
test(inv,c,55,1050,1100,2020)
test(inv,b,55,920,1020,1936)

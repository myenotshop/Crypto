"""Проверка чувствительности иллюстрации 02.3. Только геометрия, без доступа к ответам."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from io import BytesIO
import sys
from PIL import Image, __version__

DIGEST = 'e29147e68d7c1a60dd40f0b7b1e9a56a810ce0a2f28054dc966987b43530164c'
PANELS = [(17,611), (710,1554), (1556,1991)]

def check(data):
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("Другая версия рисунка")

def columns(im, threshold):
    pix = im.load()
    out = {}
    for x in range(im.width):
        ys = [y for y in range(im.height) if pix[x,y] < threshold]
        if ys:
            out[x] = (min(ys), max(ys))
    return out

def span(d, l, r):
    values = [d[x] for x in range(l, r+1) if x in d]
    return min(v[0] for v in values), max(v[1] for v in values)

def change(d, l, r):
    # Первый и последний непустые столбцы в заданных границах.
    start = next(x for x in range(l, r+1) if x in d)
    end = next(x for x in range(r, l-1, -1) if x in d)
    hi, lo = span(d, start, end)
    return (sum(d[start])-sum(d[end])) * 50 / (lo-hi)

def pct(a,b,c):
    return 100*(b-c)/(b-a)

def run(path):
    data = Path(path).read_bytes()
    check(data)
    try:
        check(data[:-1]+bytes([data[-1]^1]))
    except ValueError:
        print('changed image rejected')
    else:
        raise AssertionError('wrong image accepted')
    im = Image.open(BytesIO(data)).convert('L')
    print('Python',sys.version.split()[0],'Pillow',__version__,im.size,DIGEST)
    print('Prices (earlier measurement, also used for the two comparison hypotheses)')
    prices = [20340,22598,21804,24517.2,23777]
    legs = [pct(*prices[i:i+3]) for i in (0,2)]
    print([round(z,3) for z in legs], 'both<=30',all(z<=30 for z in legs),'last<=30',legs[-1]<=30)
    for limit in (185,206,220):
        d = columns(im,limit)
        flip = {x:(im.height-1-b,im.height-1-a) for x,(a,b) in d.items()}
        print('ink <',limit,'full, 1/2, 1/4, 1/8 (min..max for start +/- 1)')
        for l,r in PANELS:
            row = []
            for part in (1,2,4,8):
                start = r+1-round((r-l+1)/part)
                ratios = []
                for dx in (-1,0,1):
                    left = max(l,start+dx)
                    n = change(d,left,r)
                    if n != -change(flip,left,r):
                        raise AssertionError('mirror')
                    ratios.append(n)
                row.append(f'{ratios[1]:.1f} [{min(ratios):.1f},{max(ratios):.1f}]')
            print(l,*row)
        # Отрезки между визуально различимыми ступенями только на этом рисунке.
        ys = [span(d,l,r)[edge] for l,r,edge in
              [(1556,1599,1),(1600,1654,0),(1655,1733,1),(1734,1760,0),(1761,1845,1)]]
        print('y',ys)
        for i in (0,2):
            triple = ys[i:i+3]
            vals = [pct(*(x+y for x,y in zip(triple,dx))) for dx in product(range(-2,3),repeat=3)]
            print('pull',1+i//2,'%.2f [%.2f,%.2f]'%(pct(*triple),min(vals),max(vals)))
    print('108 mirror comparisons OK')


def grid(path):
    # Дополнительная проверка. Учитываем всю видимую ширину каждого графика.
    img = Image.open(path).convert('L')
    d = columns(img,206)
    print('Wick midpoint from a 3-column strip at a fitted grid center. Left count provisional.')
    for (l,r),first,step,n in zip(PANELS,[19.25,712,1556],[2.698,3.20,4.376],[220,264,100]):
        xs = [round(first+k*step) for k in range(n)]
        if min(xs)<l or max(xs)>r or len(set(xs))!=n: raise ValueError('grid')
        print('grid',l,n,first,step)
        for part in [1,2,4,8]:
            a = xs[-round(n/part)]
            b = xs[-1]
            def center(x):
                return sum(span(d,max(l,x-1),min(r,x+1)))/2
            def signed(left):
                hi,lo=span(d,max(l,left-1),r)
                return round(100*(center(left)-center(b))/(lo-hi),2)
            print(part,a,b,[signed(max(l,a+off)) for off in (-1,0,1)])


if __name__=='__main__':
    run(sys.argv[1])
    grid(sys.argv[1])

"""Teacher inventory only. Use the two project folders and the historical register. No student data."""
from pathlib import Path
import argparse, json, io, re, html
from hashlib import sha256
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates

HERE=Path(__file__).resolve().parent
DIGESTS="""1240f8cd39874b43f689e084c8580bc30c4c8959aeb56b962a9fcfd7c97c28d4
81508931171262adbd2d8cad89242a8e991d907afd46abee11c2c7b07a84233b
94f812b0b38cc3a8f90d4a88af03656903b348396fb581673924e760138987e5
ac8882648871699cf3ecde92037f83cdb7f3a6a92ec48046700610f3ca9fdada
0e29c0b3f7aae2f15a1da7d1e92afc8ea71cb0ead77c2a66e49e6a969bd0d28e
dc130ef7b38e9950bf4219c27c1f776c8c2d9d76deb8af48303cc8e7a6a8b7ec
5c9d239d3b1b52fa26ebfbdc18633817c8be12e4425d0d0ab85d9c0a58ea17bb""".split()
KEYS=['02.'+str(i) for i in range(1,8)]

def need(x,msg):
    if not x:raise ValueError(msg)

def sha(data):return sha256(data).hexdigest()
def read_text(p):return p.read_bytes().decode()

def lines(p):
    return [line for line in read_text(p).splitlines() if re.match(r'02\.[1-7] \| ',line)]

def clean(p):
    x=p['text'].encode('utf-16-le')
    spans=p.get('lesson_ranges_utf16',[(0,len(x)//2)])
    text=''
    last=0
    for i,j in spans:
        need(last<=i<j<=len(x)//2,'range')
        text+=x[2*i:2*j].decode('utf-16-le')
        last=j
    removed=len(x)//2-sum(j-i for i,j in spans)
    return text.replace('\r\n','\n').replace('\r','\n'),removed

def rendered(md):
    matches=re.findall(r'<p>(.*?)</p>|!\[.*?\]\(\.\./(img/.*?)\)',md,re.S)
    return [('img',n) if n else ('text',html.unescape(s.replace('<br>','\n'))) for s,n in matches]

def order(a,b):need(a==b,'order or text')
def reject(f,*args):
    try:f(*args)
    except ValueError:return
    raise AssertionError('mutation accepted')

def check(root):
    base=root/'учебная-база'
    old=lines(root/'входящие/2026-12-19-восстановление-учебной-базы.md')
    toc=read_text(base/'README.md').splitlines()
    original=[u for u in json.loads((base/'оригиналы.json').read_bytes()) if u['number'] in KEYS]
    order([u['number'] for u in original],KEYS)
    need(len(old)==7,'register')
    refs=json.loads((HERE.parent/'school61/evidence.json').read_bytes())['sources']
    rows=['unit\tmessage_count\ttext_parts\tkept_utf16_before_newline_normalization\texcluded_utf16\timages\tbytes\timage_lines_in_md']
    pics=[]; diffs=[]; msg=set()
    for k,u,line,sig in zip(KEYS,original,old,DIGESTS):
        need(sha(json.dumps(u,sort_keys=True,separators=(',',':')).encode())==sig,'unit')
        order(line.split(' | '),[k,u['title'],u['source'],u['conversation_id']])
        expected=[]; removed=kept=total=0; figures=[]
        for m in u['messages']:
            need(m['message_id'] not in msg,'duplicate message')
            msg.add(m['message_id'])
            order([p['part'] for p in m['parts']],list(range(len(m['parts']))))
            for p in m['parts']:
                if 'text' in p:
                    s,d=clean(p);removed+=d;kept+=len(p['text'].encode('utf-16-le'))//2-d
                    expected.append(('text',s))
                else:
                    path=p['path']
                    data=(base/path).read_bytes()
                    need(len(data)==p['bytes'] and sha(data)==p['sha256'],'PNG bytes')
                    with Image.open(io.BytesIO(data)) as im:
                        im.load()
                        need(im.format=='PNG' and im.size==(p['width'],p['height']),'PNG shape')
                    if p['declared_bytes']!=len(data):diffs.append((k,p['declared_bytes'],len(data)))
                    total+=len(data)
                    pics.append(p);figures.append(path);expected.append(('img',path))
        n=len(u['messages']); count=len(figures)
        need(toc.count(f"| [{k}](уроки/{k}.md) | {u['title']} | {n} | {count} |")==1,'catalog')
        name='учебная-база/уроки/'+k+'.md'
        data=(root/name).read_bytes()
        need(sha(data)==refs[name],'page')
        md=data.decode()
        actual=rendered(md);order(actual,expected)
        reject(order,actual[:-1],expected)
        reject(order,rendered(md.replace('<p>','<p> ',1)),expected)
        if count:reject(order,actual[:1]+[actual[2],actual[1]]+actual[3:],expected)
        ln=[str(i) for i,v in enumerate(md.splitlines(),1) if v.startswith('![')]
        need(len(ln)==count,'image labels')
        rows.append('\t'.join(map(str,[k,n,len(expected)-count,kept,removed,count,total,','.join(ln) or '-'])))
    order(diffs,[('02.3',207137,200886),('02.5',94318,120815)])
    need(len(pics)==10 and len(msg)==19,'total')
    return rows,pics

# Zero-based PNG positions in export order. Two pairs were identified visually.
pairs=[(2,4,[(127,399,196,403),(232,635,368,645),(340,255,543,255),(545,120,877,116)],[(65,211,382,702),(215,326,267,659),(348,459,188,497),(460,610,118,395)]),
       (4,7,[(1134,129,1165,198),(1266,455,1293,487),(1488,555,1508,572),(1689,344,1705,386)],[(1095,1306,113,465),(1310,1470,195,475),(1495,1695,325,570),(1710,1904,405,647)])]
def ink(p):
 s=p.astype(float)
 return gaussian_filter(np.where(np.ptp(s,axis=2)<15, np.clip((222-s.max(2))/130,0,1),0),1.4)
def coefs(points):
 a,b,c,d=np.transpose(points)
 return np.polyfit(a,c,1),np.polyfit(b,d,1)
def fit(A,B,anchors,roi):
 x1,x2,y1,y2=roi
 y,x=np.mgrid[y1:y2,x1:x2]
 p,q=coefs(anchors)
 def test(dx,dy):
  a=A[y,x].ravel()
  b=map_coordinates(B,[np.polyval(q,y)+dy,np.polyval(p,x)+dx],order=1).ravel()
  return np.corrcoef(a,b)[0,1]
 return [float(round(test(dx,dy),4)) for dx,dy in [(0,0),(-16,0),(16,0),(0,16),(0,-16)]]

def match(base,pics):
    rows=['from_to\tx_start\tx_end_excl\ty_start\ty_end_excl\tanchors_used\tcorrelation\tleft16\tright16\tdown16\tup16\tother_half']
    def img(i):
        with Image.open(base/pics[i]['path']) as im:return ink(np.asarray(im.convert('RGB')))
    for i,j,anchors,rois in pairs:
        a,b=img(i),img(j)
        print(i,j,'scale + offset',coefs(anchors))
        for x1,x2,y1,y2 in rois:
            roi=(x1,x2,y1,y2)
            left=[p for p in anchors if not x1<=p[0]<x2]
            results=fit(a,b,left,roi)
            alt=fit(a,np.roll(b,b.shape[1]//2,axis=1),left,roi)[0]
            need(results[0]>max(results[1:]+[alt]),'control preferable')
            rows.append('\t'.join(map(str,[f'{i+1}-{j+1}',*roi,len(left),*results,alt])))
    return rows

def fences(pics):
    group={k:{k} for edge in pairs for k in edge[:2]}
    for i,j,_,_ in pairs:
        joined=group[i]|group[j]
        for k in joined:group[k]=joined
    need(all(v=={2,4,7} for v in group.values()),'cluster')
    body=['picture\tcard\tsha256\tgroup\tuse']
    for k,card in [(2,45),(4,59),(7,75)]:
        body.append(f"{k+1}\t{card}\t{pics[k]['sha256']}\tL1-45-59-75\tteacher_only")
    return body

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path,nargs='?',default=HERE.parents[2])
    p.add_argument('--tables',action='store_true')
    args=p.parse_args()
    reg,pics=check(args.root)
    scores=match(args.root/'учебная-база',pics)
    for name,rows in [('origin.tsv',reg),('overlap.tsv',scores),('same-chart.tsv',fences(pics))]:
        buf=('\n'.join(rows)+'\n').encode()
        path=HERE/name
        if args.tables:path.write_bytes(buf)
        need(path.read_bytes()==buf,'changed '+name)
    print('7 registered units, 19 messages, 29 parts, 19 negative tests and 8 separated comparisons')

"""Проверка чисел в передаче по 02.3. Локальные иллюстрации и опубликованная таблица Светочки."""
from pathlib import Path
from hashlib import sha256
from PIL import Image
from datetime import datetime as D,timezone as Z,timedelta
import sys,re,zipfile,json,base64

def check(x):
    if not x:raise ValueError("Версия или измерение не совпали")

def edges(img,left,right,threshold):
    hist=[y for y in range(115,495) if img.crop((left,y,right,y+1)).getextrema()[0]<threshold]
    return min(hist),max(hist)

def measure(pic):
    check(sha256(pic.read_bytes()).hexdigest()=='e29147e68d7c1a60dd40f0b7b1e9a56a810ce0a2f28054dc966987b43530164c')
    img=Image.open(pic).convert('L')
    for t in [155,185,206,220]:
        vals=[]
        for m in range(1131,1135):
            a,b=edges(img,710,m,t)
            c,d=edges(img,m,1555,t)
            h=max(b,d)-min(a,c)
            vals.append((round(100*(a-c)/h,2),round(100*(b-d)/h,2)))
        print(t,'four splits:',vals)
        check(all(x<0<y for x,y in vals))

def counts(txt):
    start=D(2023,1,1,tzinfo=Z.utc)
    end=D(2023,4,10,8,tzinfo=Z.utc)
    unit=timedelta(hours=2)
    authors=D(2023,3,19,10,tzinfo=Z.utc)
    count=(end-start)//unit+1-50
    check(count==1143 and (end-authors)//unit+1==264)
    raw=txt.read_text(encoding='utf8')
    rows=[s for s in raw.splitlines() if ': начал ' in s]
    check(len(rows)==3)
    for block in rows:
        line=raw.split(block+'\n',1)[1].splitlines()[0]
        terms=line.strip().split('; ')
        declared=sum(int(x.rsplit(': ',1)[1]) for x in terms)
        ranges=sum(int(x.rsplit(': ',1)[1]) for x in terms if 'боковик' in x)
        print(block.split(':')[0],declared,'range',ranges)
        check(declared==count)
    print('fixed final close',end+unit,'earliest and latest starts',start,end-50*unit)

def source(index,files):
    meta=json.loads(index.read_bytes())
    want={meta['frame_hashes'][str(n)]:n for n in (233434,233770,234030,157166,157971)}
    seen=set()
    def inspect(data):
        key=sha256(data).hexdigest()
        if key in want:seen.add(want[key])
    for path in files:
        if path.suffix=='.zip':
            with zipfile.ZipFile(path) as z:
                for item in z.infolist():
                    if item.filename.lower().endswith('.png') and item.file_size<32*1024**2:
                        inspect(z.read(item))
        elif path.suffix=='.html':
            for item in re.findall(rb'data:image/png;base64,([A-Za-z0-9+/=]+)',path.read_bytes()):
                inspect(base64.b64decode(item))
    print('PNG by hash',sorted(seen),'missing',sorted(set(want.values())-seen))

if __name__=='__main__':
    pic,txt,index,*files=map(Path,sys.argv[1:])
    measure(pic)
    counts(txt)
    source(index,files)

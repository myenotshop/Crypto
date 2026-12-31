"""Test what can and cannot be concluded from the same eight candles."""
from verify import here,sha,require,sys,intervals,Image,io,zipfile,json
from csv import reader
def verify_notes(data,ids):
    seen=[]
    for row in data.splitlines():
        ns,label,note=row.split(' | ')
        require(label and note,'empty')
        seen.extend(map(int,ns.split(',')))
    require(seen==ids,'notes')
def relative(i,j):
    return '↑' if i<j else '↓' if i>j else '='
def metrics(bar,is_white):
    high,top,base,low=bar
    return high,top,base,low,top if is_white else base, (top+base)/2,(high+low)/2
def matrix(candles):
    ans=[]
    for base in ['dark','light']:
        runs=[]
        for i in [3,5,7]:
            k=i-(1 if base=='dark' else 2)
            runs.append([relative(x,y) for x,y in zip(metrics(candles[i],True),metrics(candles[k],base=='light'))])
        ans.append([''.join(s) for s in zip(*runs)])
    return ans
def check(p,q):
    data=(here/'outside.tsv').read_bytes()
    require(sha(data)=='70f4b8f6dfc1c6ba9d71ecf1f01bee39462c50637c7e9bf3f6c8a77f5121c9a2','index')
    ids=[int(row[0])for row in list(reader(data.decode().splitlines(),delimiter='\t'))[1:]]
    notes=(here/'notes.txt').read_text()
    verify_notes(notes,ids)
    for mutant in [notes.split('\n',1)[1],notes+notes.splitlines()[0],notes.replace('243,247','247,243'),notes.replace('243,247','244,247')]:
        try:verify_notes(mutant,ids)
        except ValueError:continue
        raise ValueError('mutation accepted')
    print('all 130 numbers accounted for, four mutations rejected')
    with zipfile.ZipFile(p)as z,zipfile.ZipFile(q)as e:
        raw=z.read('index.json')
        require(sha(raw)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index')
        idx=json.loads(raw)
        def image(n,mode='L'):
            img=(z if str(n)in idx['selected'] else e).read(f'frames/f{n:08}.png')
            require(sha(img)==idx['frame_hashes'][str(n)],'frame')
            return Image.open(io.BytesIO(img)).convert(mode)
        def shape(g,x):
            seq=intervals([(y,g.getpixel((x,y))) for y in range(400,1090)])
            return tuple(y for a,b in seq if b-a>1 for y in [a,b])
        for n in (259555,259627):
            g=image(n)
            prev=[]
            for x in (1225,1237,1248,1260,1271):
                seg=intervals([(y,g.getpixel((x,y))) for y in range(190,465)])
                prev.append(tuple(y for a,b in seg if b-a>1 for y in [a,b]))
            print(n,prev)
            require(prev==[(269,311,335,377),(303,335,340,372),(249,291,340,343),
                            (275,291,314,404),(211,272,314,343)],'before')
            for i,(x,y) in enumerate([(1227,320),(1239,338),(1250,320),(1262,300),(1273,300)]):
                level=g.getpixel((x,y))
                require((215<=level<=230 if i in (2,4) else 145<=level<=165),'before fill')
            require(prev[2][0]<prev[0][0] and prev[3][3]>prev[1][3] and prev[3][2]<prev[1][2],'reset ambiguity')
        xy=[(1196,310),(1207,417),(1218,488),(1230,515)]
        for n,expected in [(260149,[154,237,237,237]),(260303,[153,154,237,237]),
                           (260623,[153,154,225,154]),(264094,[154,154,225,154])]:
            g=image(n)
            levels=[g.getpixel(pt) for pt in xy]
            print(n,levels)
            require(levels==expected,'Feb fill')
        g=image(260623)
        bars=[]
        for x in (1194,1205,1216,1228):
            seq=intervals([(y,g.getpixel((x,y))) for y in range(200,660)])
            bars.append(tuple(y for a,b in seq if b-a>1 for y in [a,b]))
        print('Feb',bars)
        require(bars==[(254,258,351,528),(347,351,496,607),(426,474,496,549),(407,474,547,558)],'Feb shapes')
        require(bars[3][2]>bars[1][2] and bars[3][3]<bars[1][3],'body vs wick')
        g=image(260796)
        line=[x for x in range(1100,1350) if sum(g.getpixel((x,y))<150 for y in range(900,1050))>40]
        print('260796',line)
        require(line==[1228],'Feb crosshair')
        for n,total in [(264046,2),(264094,3)]:
            g=image(n,'RGB')
            def red(x,y):
                r,b,c=g.getpixel((x,y))
                return r-max(b,c)>40
            marks=intervals([(y,0 if any(red(x,y) for x in range(1140,1320)) else 255)for y in range(200,611)])
            print(n,marks)
            require(marks==[(345,349),(466,477),(554,557)][:total],'Feb marks')
        g=image(245754)
        shapes=[shape(g,x) for x in (1077,1088,1100)]
        print('245754',shapes)
        require(shapes==[(452,503,531,609),(460,531,638,803),(633,639,796,1073)],'three shapes')
        require(all(145<g.getpixel(xy)<164 for xy in ((1075,519),(1086,580),(1098,725))),'dark')
        g=image(274288)
        for x,l,r in [(1159,397,451),(1170,451,534),(1182,502,534),(1194,453,502),(1206,453,484)]:
            require(all(g.getpixel((x,y))<137 for y in (l,r)),'borders')
            require((g.getpixel((x,(l+r)//2))>200)==(x in (1182,1194)),'fill')
        print('274288 dark dark light light dark, third dark ends at 484 vs second 534')
        for n in (366202,366301):
            g=image(n)
            candles=[shape(g,x) for x in (1221,1233,1244,1256,1268,1279,1291,1302)]
            observed=matrix(candles)
            print(n,'vs dark, vs light. high top base low close midbody midrange',observed)
            require([i for i in range(7) if observed[0][i]==observed[1][i]=='↓↑↑']==[0,1,6],'alignment')
            require(all(candles[7][3]>candles[j][0] and candles[7][2]>=candles[j][1] for j in [5,6]),'ranges')
            require(observed[0][4]=='↑↑↑' and observed[0][2]=='===','touch')
            require(candles[5][3]<candles[4][3] and candles[5][3]>candles[3][3],'different interpretation')
            require((sum(candles[3][::3])-sum(candles[5][::3]))/2==4,'margin')
if __name__=='__main__':check(*sys.argv[1:3])

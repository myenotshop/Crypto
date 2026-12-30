"""Fixed evidence audit for the instructors. No trading or student inputs."""
import io, sys, zipfile
from pathlib import Path
import json, re
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import require, packs, fixed, sha, serial

def body(g,x,top,base,light):
    require(all(g.getpixel((x+2,i))<137 for i in (top,base)),f'edges {x}')
    v=g.getpixel((x+2,(top+base)//2))
    require(214<=v<=230 if light else 140<=v<=170,f'fill {x} {v}')
    return top if light else base

def main(p,q,root):
    stamps,origin,(A,B),clock=packs(p,q)
    fixed('../school91/first.md','256b7753a91e5bbfb10c94ff7a02cb13d5270949f4a41a116e64ac26aa7f4180')
    raw=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    rows={int(i):(int(a),int(b),note,cards)for i,a,b,note,cards in (x.split('\t') for x in raw)}
    files=[zipfile.ZipFile(x) for x in (p,q)]
    def image(n):
        require(n in stamps and clock[n]==stamps[n],f'PNG {n}')
        return Image.open(io.BytesIO(files['0' not in origin[n]].read(f'frames/f{n:08}.png'))).convert('RGB')
    def cue(n):
        return next((k for k,(a,b,*_) in rows.items() if a<=clock[n]<b),None)
    def show(n):
        print('frame, ms, SRT, note, cards',n,clock[n],cue(n),rows.get(cue(n),())[2:])
    def line(a,y,left,right):
        require(max(a.getpixel((i,y))for i in range(left,right))<150,'missing line')
    def ink(a,x,y):
        r,g,b=a.getpixel((x,y))
        return r-max(g,b)>55 and g<80
    def bands(a,y,lo,hi):
        hits=[x for x in range(lo,hi)if ink(a,x,y)]
        return [x for x in hits if x-1 not in hits]
    samples={}
    for n,y,end,xs in [
        (230460,739,0,[1706]),(230494,739,0,[1706]),(230556,739,0,[1706,1782]),
        (230591,739,0,[1706,1782]),(230640,739,1,[1706,1782]),(231284,739,1,[1706,1782]),
        (231972,777,1,[1520,1596]),(232318,777,1,[1520,1600]),(232457,777,1,[1520,1588]),
        (232559,777,1,[1520]),(232607,777,1,[1520]),(232676,777,1,[1520])]:
        a=image(n);g=a.convert('L')
        line(g,y,945,1160)
        if end:line(g,y,1400,1490)
        else:require(min(g.getpixel((x,y)) for x in range(1400,1490))>210,'early extension')
        require(bands(a,y,1400,1870)==xs,'intersections')
        samples[n]=(len(xs),bool(end))
        print('path',n,clock[n],cue(n),'line y, extended, ink x',y,end,xs)
    from scenario import replay
    replay(samples)
    for n in (230494,230556):
        a=image(n)
        require(ink(a,1700,706) and ink(a,1720,838),'down')
        require(any(ink(a,1790,y)for y in range(700,714))==(n==230556),'return')
    a=image(232676)
    hits=[y for x in range(1550,1601) for y in range(670,930)if ink(a,x,y)]
    require(len(hits)>65 and min(hits)>777,'under line')
    print('right path x1550..1600 y',min(hits),max(hits))
    for n in (219863,220465,223700,229927,328660,384691,384885,385126,385346,386750):
        image(n);show(n)
    for n in (222677,232728,232855,233146,285396,285576,285634):
        require(n not in stamps,'review new material')
        print('log only',n,clock[n],cue(n))
    require(cue(285576)==None and cue(285634)==1585,'intermediate state')
    for n in (303211,304250,304381,304500,304528,304630,304778,304808,
              305000,305001,305030,305187,305250,305347,305528,305596):
        a=image(n);g=a.convert('L')
        line(g,390,702,889);line(g,480,515,568)
        pts=[(x,y)for x in range(910,980) for y in range(352,412)if ink(a,x,y)]
        require(len(pts)>280 and all(916<=x<=970 and 365<=y<=403 for x,y in pts),'old circle')
        print('upper marker',n,cue(n),len(pts))
    require(cue(303211)<1691 and cue(305347)==1693,'question')
    for n,x,y in [(223778,1419,883),(223858,1302,802),(223881,1295,779),
                  (223934,1449,746),(223948,1449,746),(223955,1442,730),
                  (223958,1442,719),(223994,1434,776)]:
        g=image(n).convert('L')
        require(sum(g.getpixel((x,i))<176 for i in range(200,890))>184,'vertical')
        require(sum(g.getpixel((i,y))<176 for i in range(740,1720))>=315,'horizontal')
        right=sum(g.getpixel((i,779))<176 for i in range(1310,1430))
        require((right>110)==(n>=223934),'edited lower line')
        print('crosshair',n,cue(n),x,y,'lower right ink',right)
    a=image(284689).convert('L')
    line(a,837,1050,1260)
    require(body(a,1330,477,622,0)==622 and body(a,1408,783,805,0)==805,'wick bodies')
    for x,y in [(1330,843),(1408,934)]:
        require(a.getpixel((x,y))<137 and a.getpixel((x,y+1))>=137,'wick')
    require([x for x in range(1290,1430)if sum(a.getpixel((x,y))<137 for y in range(964,1110))>40]==[1346],'cursor date')
    print('two wick lows, 18,23 April',843,934,'level',837)
    for n,x,top,base,lev,mark,wick,left in [
        (285483,1603,514,669,647,265,1559,1336),
        (285484,1641,508,663,642,302,1597,1373),
        (285659,1651,507,662,608,312,1606,1383)]:
        a=image(n);g=a.convert('L')
        line(g,lev,420,1290)
        require(body(g,x,top,base,0)==base and top<lev<base and base-top==155,'24 April')
        require(body(g,wick,top-(90 if n==285483 else 89),top,0)==top,'23 April')
        require(g.getpixel((wick,1000))<137 and g.getpixel((left,lev+12))<137,'wicks')
        center_y=613 if n==285483 else 608
        def green_at(y):
            r,v,b=a.getpixel((mark-11,y))
            return v-r>35 and b-r>20
        require(green_at(center_y) and green_at(lev)==(n==285659),'marker vs line')
        require(base-lev=={285483:22,285484:21,285659:54}[n],'depth')
        print('April',n,cue(n),'open close line depth',top,base,lev,base-lev,'marker sample',mark-11,center_y)
    a=image(295855).convert('L')
    line(a,802,1165,1315)
    require(body(a,1353,725,805,0)==805 and body(a,1331,730,733,1)==730,'May 15, 13')
    print('May 15, x1353, first close beyond, pixel depth',805-802,'of',805-725)
    source=Path(sys.argv[4])/'курс-транскрипции/1. Лекція Структура ринку.srt'
    sys.path.insert(0,str(here.parent/'gaps52'))
    from gaps import parse
    raw=source.read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','source')
    speech=parse(raw)
    require(len(speech)==2324 and all((v['start_ms'],v['end_ms'])==rows[i][:2] for i,v in speech.items()),'clock')
    directory=root/'учебная-база/видео-разборы/v2'
    key='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
    meta=json.loads((directory/(key+'.json')).read_bytes())
    recs=[record for h in meta['chunks']for record in json.loads((directory/'parts'/key/(h+'.json')).read_bytes())]
    pattern=re.compile(r'не (?:засчит|счита|принима|являет|учитыв|засч|подтверж|закреп|было закреп|да[ёе]т|раху|врахов)|отказ|недостаточ|не хват|не выш|не закрыл|нет закреп|без закреп|прокол|ложн(?:ый|ого) (?:вынос|пробой|пробоя)',re.I)
    near=re.compile(r'тел[аоуе]?\b|свеч|пробо|закреп|вын[ео]|тень|тени|бос|BOS|конф|CONF',re.I)
    for s in ('Codex','Claude Code'):
        found=[]
        for j,rec in enumerate(recs):
            msg=rec[s]['observations'].split('Связи SRT')[0]
            if any(near.search(msg[max(0,m.start()-41):m.end()+55])for m in pattern.finditer(msg)):found.append(j)
        print('journal candidates',s,found)
    groups=fixed('map.tsv','586faf48834018184ec13d53f94641e0b78d37b7e5409d566c9182285dc03f5d')[1:]
    query=re.compile(r'фейк|свіч|\bтіл(?:о|а|ом|і|у)\b|закріп|закри[лвт]|злам|проб[іио]|бос|конф|\bconf|винос|раху[єв]|недостат|відмо[в]|трішк|девіац',re.I)
    table=[['от','до','SRT_поиск','уточнить_по_сцене']]
    seen=[]
    for group in groups:
        a,b,*f=group.split('\t')
        ids=range(int(a),int(b)+1);seen.extend(ids)
        cand=[str(i)for i in ids if query.search(speech[i]['text'])]
        table.append([a,b,','.join(cand) or '-',f[-1]])
    require(seen==list(range(1,2325)) and len(groups)==112,'coverage')
    output=here/'index.tsv'
    if sys.argv[5:]==['--generate']:output.write_bytes(serial(table).encode())
    require(output.read_bytes()==serial(table).encode(),'index')
    matches=[i for i,v in speech.items()if query.search(v['text'])]
    print('query',len(matches),'hits, scenes',sum(v[2]!='-' for v in table[1:]))
    require(all(i in matches for i in (782,1181,1233,1577,1636,1807,2166)),'anchors')
    require(1248 not in matches and 1584 not in matches,'context controls')
    print('PASS. Search index only.',len(groups),'scenes',len(seen),'captions')
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))

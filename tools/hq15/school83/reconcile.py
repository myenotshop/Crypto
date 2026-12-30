"""Build the bidirectional teacher index without inferring missing evidence."""
import sys,zipfile,json,io
from collections import Counter,defaultdict
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import require,sections,sha,fixed,serial
def read_additions(lines,missing):
    extra={}
    for s in lines:
        number,kind,ranges,detail,limit=s.split('|')
        i=int(number)
        require(i not in extra and i in missing,'wrong or duplicate card')
        require(kind in ('часть','тема','правило','только текст') and bool(detail and limit),'classification')
        require((kind=='только текст')==(ranges=='-'),'false link')
        spans=[]
        if ranges!='-':
            for item in ranges.split(','):
                a,b=map(int,item.split('-'))
                require(1<=a<=b<=2324 and (not spans or a>spans[-1][1]),'bounds')
                spans.append((a,b))
        extra[i]=kind,spans,detail,limit
    require(sorted(extra)==sorted(missing),'omitted card')
    return extra
def chart(archive):
    require(sha(archive.read_bytes())=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5','wrong archive')
    rows=fixed('../school79/timeline.tsv','c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')[1:]
    with zipfile.ZipFile(archive) as z:
        times=json.loads(z.read('index.json'))['selected_ms']
        for n,k,xs,lo,hi,want in [
            (241669,[1300],[1051,1062,1073],670,870,[724,825,785]),
            (242608,[],[960,972,984],842,1010,[891,992,951]),
            (243787,[1313],[977,989,1001],866,1020,[917,981,955])]:
            ms=times[str(n)]
            require([int(v[0]) for r in rows if int((v:=r.split('\t'))[1])<=ms<int(v[2])]==k,'clock')
            im=Image.open(io.BytesIO(z.read(f'frames/f{n:08}.png'))).convert('L')
            ends=[max(y for y in range(lo,hi) if im.getpixel((x,y))<121) for x in xs]
            require(ends==want and ends[1]>max(ends[0],ends[2]),'low geometry')
            for x,y in zip(xs,ends):
                require(max(im.getpixel((x,t)) for t in range(y-4,y+1))<121,'cursor interference')
            if n==241669:
                require(sum(im.getpixel((1083,t))<88 for t in range(170,419))==83 and 1083 not in xs,'vertical')
            print('PNG',n,'ms',ms,'cue',k,'x',xs,'lower wick y',ends)
def main():
    cards,rev,_=sections()
    prior=fixed('../school81/cards.md','8369e2240431034cffaa90182b63429db5fcb310e9aa389cf412ab54e8370499')
    missing={int(l.split('|')[1]) for l in prior if l.endswith('| — |')}
    require(len(missing)==15 and set(range(1,90))-set(rev)==missing,'prior')
    lines=(here/'links.txt').read_text().splitlines()
    ex=read_additions(lines,missing)
    for bad in (lines[1:],lines+[lines[0]],[lines[0].replace('271-289','271-3000')]+lines[1:],[l.replace('только текст|-','только текст|271-289') for l in lines]):
        try:read_additions(bad,missing)
        except ValueError:pass
        else:raise ValueError('negative control failed')
    print('rejected missing, duplicate, out of range, invented text-only link')
    out=['# Указатель к 89 карточкам','','Ссылки указывают на исходный текст и прежние пояснения. У первых 74 привязок из карты 81 оставлен статус темы. Подробные пределы остальных вынесены ниже.','','| № | Карточка | Вид связи | № в SRT |','|---|---|---|---|']
    bycue=defaultdict(list)
    notes=[]
    for i,(ln,title) in enumerate(cards,1):
        if i in ex:
            kind,ranges,detail,limit=ex[i]
            notes.extend([f'## {title}', '',detail,'',limit,''])
        else:
            kind='тема из 81'
            ranges=[tuple(map(int,s.split('–'))) for s in rev[i]]
        for a,b in ranges:
            for k in range(a,b+1):bycue[k].append(i)
        rg=', '.join(str(a)+'–'+str(b) for a,b in ranges) or '—'
        out.append(f'| {i} | [{title}](../school74/cards.md?plain=1#L{ln}) | {kind} | {rg} |')
    out.extend(['']+notes)
    orig=fixed('../school81/cues.tsv','d3fdb5f42f00649186c1f672e699a94cf0b947421a902f73c4d74fc3d1d5cf08')
    inv=[['SRT','участок_81','заметка','карточки_81','связи_83']]
    for k,s in enumerate(orig[1:],1):
        n,a,_,ref,*tail=s.split('\t')
        require(int(n)==k,'cue number')
        groups=[','.join(str(i) for i in bycue[k] if (i in ex)==flag) or '-' for flag in (False,True)]
        inv.append([k,a,ref,*groups])
    require(len(inv)==2325,'cue coverage')
    require(set(i for v in bycue.values() for i in v)==set(range(1,90))-{70,83,87},'missing reverse link')
    print('cards',len(cards),'old themes',len(rev),'added',dict(Counter(e[0] for e in ex.values())))
    print('cues',len(inv)-1,'additional relation',sum(line[-1]!='-' for line in inv[1:]),'no assigned card',sum(row[-2:]==['-','-'] for row in inv[1:]))
    meta={int(row.split('\t')[0]):row.split('\t')[2] for row in orig[1:]}
    outside={}
    for s in (here/'outside.txt').read_text().splitlines():
        rg,reason,note=s.split('|')
        lo,hi=map(int,rg.split('-'))
        require(lo<=hi and reason and note,'empty reason')
        for no in range(lo,hi+1):
            require(no not in outside,'duplicate reason')
            outside[no]=reason
    unmatched={row[0] for row in inv[1:] if row[-2:]==['-','-']}
    require(unmatched==set(outside)|{k for k in meta if meta[k]=='О'} and len(outside)==75,'unrouted cue')
    inv[0].append('отдельно')
    for row in inv[1:]:
        k=row[0]
        row.append(outside.get(k,'организация и обратная связь' if k in unmatched else '-'))
    print('outside card index',dict(Counter(meta[k] for k in unmatched)))
    chart(Path(sys.argv[1]))
    for name,val in [('index.md','\n'.join(out)),('inverse.tsv',serial(inv))]:
        if sys.argv[2:]==['--generate']:(here/name).write_bytes(val.encode())
        require((here/name).read_bytes()==val.encode(),name)
if __name__=='__main__':main()

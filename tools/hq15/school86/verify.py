"""Check the archived two-pass descriptions, independently of a claim about the UI."""
from pathlib import Path
from collections import Counter
import sys,io,re,json,zipfile
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import packs,sha,fixed,serial,require
pat=r'2\s*[хx×*]\s*2|два на два|(?:четыр\w{1,6}|чотир\w{1,4}|(?<!\d)4)\s+(?:\w+\s+){0,4}(?:окн|окон|копи|копі|панел|графи|графі|част[еи]|экран|екран|вік|област|сектор|ячей|квадр|виджет|зон|плитк|чарт)|квадрант|мультиокон|многоокон|компоновк|коллаж|мультиэкран|одинаковых (?:экран|график)|(?:экран|график|окно|панел\w*) (?:дублир|повтор[яе]|разби[тл]|раздел[её]н)|раскладк|правом нижнем окне|верхн\w+ (?:прав\w+ |лев\w+ )?(?:график|окн)|синхронн\w* (?:панел|график|окн)|(?:дв[аеух]|нескольк\w+) (?:панел|график|окн|окон)'
rx=re.compile(pat,re.I)
extra=re.compile(r'по две копии|одна копия|изменение отображения|ч[её]рн\w+ (?:часть|область|фон)|(?:смена|смены) (?:раскладки|вида|экрана)|левое верхнее окно|на т[её]мном фоне|пуст\w+ ячейк|ячейк\w* пуст|продублировано четыре',re.I)
fields=['observations','gaps','rules']
def flags(r):
    return ''.join(k[0] for k in fields if rx.search(r[k]) or extra.search(r[k])) or '-'
def nums(ns):
    return ','.join(map(str,ns)) or '-'
def ordered(seq):
    require(len(seq)>0 and all(i<j and a<b for (i,a),(j,b) in zip(seq,seq[1:])), 'ordering')
def slices(im):
    small=im.convert('L').resize((160,90),Image.Resampling.BICUBIC)
    def ratio(box):
        h=small.crop(box).histogram()
        return round(sum(h[141:])/sum(h),3)
    return [ratio(box) for box in [(86,49,148,75),(15,41,144,49),(76,12,85,74),(15,1,144,6)]]
def blank_or_split(v):
    return v[0]<.5 or v[1]<.5
def cue_at(rows,t):
    hits=[i for i,(lo,hi) in rows.items() if lo<=t<hi]
    require(len(hits)<=1,'multiple cues')
    return hits[0] if hits else '-'
def table(name,values):
    file=here/name
    data=serial(values).encode()
    if sys.argv[4:]==['--generate']:file.write_bytes(data)
    require(file.read_bytes()==data,name)
def main(p,q,root):
    stamps,origin,(A,B),clock=packs(p,q)
    fixed('../school86/first.md','4a2fa68e10c8472777ffda0d9f6f8076ed48935ef756dd7bd99c50edfb35763c')
    raw=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    rows={int(i):(int(lo),int(hi)) for i,lo,hi,*_ in (s.split('\t')for s in raw)}
    directory=root/'учебная-база/видео-разборы/v2'
    key='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
    meta=json.loads((directory/(key+'.json')).read_bytes())
    recs=[r for h in meta['chunks'] for r in json.loads((directory/'parts'/key/(h+'.json')).read_bytes())]
    with zipfile.ZipFile(p) as z0,zipfile.ZipFile(q) as ze:
        hashes=json.loads(z0.read('index.json'))['frame_hashes']
        logs=[{v['label']:v for v in json.loads(ze.read('notes/'+s+'.json'))} for s in 'AB']
    require(len(set(hashes.values()))==len(clock)==16673,'identical files')
    print('parts, entries A/B, different file hashes',len(recs),*[len(log) for log in logs],len(clock))
    parts=[['часть','SRT','первый','последний','снимков','остаток','конец_неполного_листа','PNG_конца','PNG_всего','увел_A','увел_B','поиск_A','итог_A','поиск_B','итог_B']]
    seen=[];numbers=[];ends=set();location={};hard=[]
    for j,pair in enumerate(recs):
        a,b=pair['Codex'],pair['Claude Code']
        require(all(a[k]==b[k] for k in ['first','last','shown','lines']),'different samples')
        shown=a['shown'];ns=[n for n,t in shown];size=len(ns);rem=size%4
        require(a['first']<=ns[0]<=ns[-1]<=a['last'],'interval')
        require(all(clock[n]==t for n,t in shown),'frame time')
        seen.extend(shown);numbers.extend(a['lines'])
        location.update({n:(j,i//4+1,i%4+1) for i,n in enumerate(ns)})
        tail=ns[size-rem:]
        ends.update(tail)
        indicators=[]
        for log,r in zip(logs,[a,b]):
            initial=log[f'part-{j}']
            zoom=log.get(f'zoom-{j}')
            require(initial['images']==ns and (zoom['images'] if zoom else [])==r['zoom'],'order')
            final=(zoom or initial)['reply']
            require(r['observations'].split('\nСвязи SRT →')[0].strip()==final['observations'].strip(),'notes')
            require(r['rules']==final['rules'] and r['gaps'] in (final['gaps'],final['gaps']+'\nНет проверяемой связи SRT с кадром в этой части.'),'fields')
            indicators.extend([flags(initial['reply']),flags(r)])
        if re.search('изменение отображения|по две копии|раскладка из четыр|разбит на четыр|одно окно с чёрн|черная область|чёрная область|четыре одинаковых окна',b['observations'],re.I):
            hard.append(j)
        parts.append([j,nums(a['lines']),ns[0],ns[-1],size,rem,nums(tail),nums(n for n in tail if n in stamps),
                      len(set(ns)&stamps.keys()),nums(a['zoom']),nums(b['zoom']),*indicators])
    ordered(seen)
    require(len(seen)==16673 and numbers==list(range(1,2325)),'universe')
    require([j for j,x in enumerate(recs) if not x['Codex']['zoom']]==[61,377],'no zoom A')
    require([j for j,x in enumerate(recs) if not x['Claude Code']['zoom']]==hard==[353,372,373],'B residuals')
    require(all(not any(n in stamps for n,t in recs[j]['Codex']['shown']) for j in hard),'new source')
    require(all(not A[i] and not B[i] for j in hard for i in recs[j]['Codex']['lines']),'new link')
    print('tail counts',dict(Counter(t[5] for t in parts[1:])),len(ends),'frames',len(ends&stamps.keys()),'PNG')
    print('screen search o/g/r any field, original and retained A then B',*[sum(t[i]!='-' for t in parts[1:]) for i in range(11,15)])
    print('B review',hard,'with',sum(len(recs[j]['Codex']['lines']) for j in hard),'assigned cues. No A/B links for these cues.')
    print('summary',[(s,flags(v)) for s,v in meta['summary'].items()])
    table('parts.tsv',parts)
    # Preserve the archived link and independently test its timestamp.
    def category(k,n):
        lo,hi=rows[k]
        return ('до' if clock[n]<lo else 'после' if clock[n]>=hi else 'внутри')
    counts=Counter()
    edges=[['№','тип_ссылки','сторона','PNG','только_журнал']]
    for k in rows:
        for who,ns in [('A',A[k]-B[k]),('B',B[k]-A[k]),('AB',A[k]&B[k])]:
            for flag in ['до','внутри','после']:
                take=sorted(n for n in ns if category(k,n)==flag)
                if take:
                    counts[who,flag]+=len(take)
                    edges.append([k,flag,who,nums(n for n in take if n in stamps),nums(n for n in take if n not in stamps)])
    for who in ('A','B','AB'):
        print(who,'only or joint, before/inside/after',*[counts[who,f] for f in ['до','внутри','после']])
    require(sum(len(v) for v in A.values())==7430 and sum(len(v) for v in B.values())==6208,'links')
    require(sum(counts.values())==sum(len(A[i]|B[i]) for i in rows),'loss')
    print('distinct cue-frame links',sum(counts.values()),'cue IDs with zero links',sum(not(A[k]|B[k]) for k in rows))
    for k in (1618,2001,2002,2003,2104,2105,2272):
        print('cue',k,'linked inside',nums(n for n in sorted(A[k]|B[k]) if category(k,n)=='внутри'),'available inside',nums(n for n in sorted(stamps) if category(k,n)=='внутри'))
    require(all(category(2002,n)=='до' for n in A[2002]|B[2002]) and len(A[2002]|B[2002])==3,'2002')
    require(290647 in B[1618] and category(1618,290647)=='до' and category(1618,291558)=='внутри','marker vs line')
    require(375563 in stamps and cue_at(rows,clock[375563])==2105 and 375563 in recs[354]['Codex']['zoom'] and 375563 in recs[354]['Claude Code']['zoom'],'next')
    table('links.tsv',edges)
    track=[['часть','лист_расчёт','ячейка','номер','мс','№_по_времени','PNG','ссылки_A','ссылки_B']]
    chosen={3,11,56,77,79,88,94,104,216,233,238,275,276,277,278,279,327,336,337,338,339,340,353,354,365,371,372,373,374}
    for n,t in seen:
        j,page,pos=location[n]
        if j not in chosen:continue
        refs=[nums(sorted(i for i,ns in log.items() if n in ns))for log in (A,B)]
        track.append([j,page,pos,n,t,cue_at(rows,t),origin.get(n,'-'),*refs])
    table('track.tsv',track)
    require([location[n]for n in [357951,357952,358024,358040]]==[(338,11,i)for i in range(1,5)],'transition')
    for n in [6179,24250,290326,290327,290436,290647,290853,291199,291406,291500,291558,291663,291684,293369,355447,357951,357952,358182,375413,375507,375563,397847,402119,402231]:
        print(n,clock[n],cue_at(rows,clock[n]),origin.get(n,'journal'))
    require(clock[375507]==rows[2105][0]-10 and cue_at(rows,clock[375507])==2104,'last slot')
    require(cue_at(rows,clock[358182])==2002 and 358182 in B[2003],'adjacent cue')
    require(cue_at(rows,clock[402231])==2272 and location[402231][0]==374,'across boundary')
    for pair in ([[1,0],[3,1],[2,2]],[[1,0],[1,1]],[[1,1],[2,1]]):
        try:ordered(pair)
        except ValueError:continue
        raise ValueError('bad order accepted')
    print('three order mutations rejected')
    scores=[['PNG','часть','неполный_лист','низ_справа','середина_гор','середина_верт','верх']]
    with zipfile.ZipFile(p) as z0,zipfile.ZipFile(q) as ze:
        def image(n):
            data=(z0 if '0' in origin[n] else ze).read(f'frames/f{n:08}.png')
            return Image.open(io.BytesIO(data)).convert('RGB')
        for n in sorted(stamps):
            im=image(n)
            require(im.size==(2560,1376),'dimensions')
            v=slices(im)
            require(not blank_or_split(v),'inspect '+str(n))
            scores.append([n,location[n][0],int(n in ends),*v])
        for n,xs in [(355447,[60,60,15,15]),(358182,[15,15,60,60])]:
            im=image(n)
            require([im.getpixel((x,62))[0]for x in [362,380,434,450]]==xs,'selection')
        im=image(293369)
        for x,y in [(1043,440),(1069,550),(1105,690)]:
            r,g,b=im.getpixel((x,y));require(r>max(g,b)+35,'descending segment')
        require(image(291199).getpixel((1075,780))==(127,24,34),'text swatch')
        one=image(358182).resize((1280,688))
        for fill in range(1,5):
            test=Image.new('RGB',(2560,1376))
            for i in range(fill):test.paste(one,(1280*(i%2),688*(i//2)))
            result=slices(test)
            print('test grid',fill,result)
            require(blank_or_split(result),'synthetic sheet')
    print('579 PNG, min brightness fractions',*[min(t[i] for t in scores[1:])for i in range(3,7)])
    print('vertical under 0.35, manual review',[t[0] for t in scores[1:] if t[5]<.35])
    table('images.tsv',scores)
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))

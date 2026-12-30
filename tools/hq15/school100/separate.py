"""Teacher-only view. Read immutable material, never student data."""
import hashlib, re, sys
from pathlib import Path
from collections import Counter
root = Path(__file__).resolve().parent
old = root.parent/'school74'
sys.path.insert(0,str(old))
import checklist as c
from checklist import must
source_rev = '23c15c49bc70d1261e7ed33f1dc0fd50313f0bd6'
url = 'https://github.com/myenotshop/Crypto/blob/'
policy = url+'ff4b5e006146d41ee14df873a8e5ad2b50b06422/проект/Штаб-3.1.md?plain=1#L40'
srt = 'курс-транскрипции/1. Лекція Структура ринку.srt'
names = dict(Д='существенный вывод',Т='толкование',Г='граница знания',Ч='частный случай')
fields = ['Проблема','Предложение или решение','Ожидаемый эффект','Затраты','Риск','Сравнение','Отклонить при следующем условии','Что известно']
def read(p):return (root/p).read_text(encoding='utf8')
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
def mapping():
    tag, caution = {},{}
    for line in read('tags.txt').splitlines():
        t,*nums=line.split()
        for i in map(int,nums):
            must(i not in tag,'double tag')
            tag[i]=t
    must(set(tag)==set(range(1,90)) and Counter(tag.values())==dict(Д=15,Т=32,Г=39,Ч=3),'categories')
    for line in read('cautions.txt').splitlines():
        i,msg=line.split('|')
        must(int(i) in tag and int(i) not in caution and msg.strip(),'caution')
        caution[int(i)]=msg
    must(all(i in caution for i,t in tag.items() if t=='Д'),'missing caveat')
    must(set(caution)=={9,10,12,50,89}|{i for i,t in tag.items() if t=='Д'},'caution list')
    return tag,caution
def methods(raw):
    result={}
    refs=set()
    lines=read('lines.txt').splitlines()
    for i,(a,b) in enumerate(zip(raw.splitlines(),lines,strict=True),1):
        pid,actor,numbers,paths,kind,*facts=a.split('|')
        key,*indices=b.split()
        must(actor in {'Стас','Люда','Света и Люда','Люда и Света','Стас и Люда','Линия разработки Светы и Люда','Люда по сообщениям Стаса'},'participant')
        must(key==pid==f'P{i:02}' and len(facts)==8 and all(x.strip() for x in [actor]+facts),'proposal')
        must(kind in ('рамка','методика','вывод','инструмент','гипотеза'),'class')
        cards=list(map(int,numbers.split(',')))
        must(len(set(cards))==len(cards) and 1<=min(cards)<=max(cards)<=89,pid)
        links=[]
        for p,j in zip(paths.split(','),map(int,indices),strict=True):
            must(re.fullmatch(r'[0-9]{2}/[a-zA-Z0-9.-]+',p) and j>=1,p)
            path='../school'+p
            must(read(path).splitlines()[j-1].strip(),path)
            refs.add(path)
            links.append(f'[{p} · {j}]({url}{source_rev}/tools/hq15/school{p}?plain=1#L{j})')
        if pid=='P05':
            refs.add('frame.md')
            links.append('[Выписка из чата и степень уверенности](frame.md)')
        if pid=='P21':links.append('[Решение Стаса]('+policy+')')
        result[pid]=(actor,cards,kind,links,facts)
    must(len(result)==27,'missing records')
    return result,refs
def sources(data):
    must(sha(data/srt)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT changed')
    src=c.inventory(data)
    u=c.items(read(old/'written.tsv'),src)
    pieces=read(old/'cards.md').split('\n## ')[1:]
    final=[(j,x) for j,x in enumerate(read('../school99/final.md').splitlines(),1) if x.startswith('| [')]
    groups,caution=mapping()
    cards={}
    count=Counter()
    for (uid,(n,addr,label,_,i)),piece,(j,row) in zip(u.items(),pieces,final,strict=True):
        title=piece.splitlines()[0]
        must(title.startswith(uid+' · '),title)
        a,b=map(int,(addr.split('-')[0],addr.split('-')[-1]))
        original=[]
        for s in src[n][a-1:b]:
            s=s.strip()
            pic=s.startswith('![')
            count[pic]+=1
            original.append(s[1:].replace('../img/','../../../учебная-база/img/') if pic else s)
        must(original==[x[2:].strip() for x in piece.splitlines() if x.startswith('> ')],uid)
        def one(prefix):
            v,=[x for x in piece.splitlines() if x.startswith(prefix)]
            return v
        link=one('[Оригинал').split(' · [первая')[0]
        must(f'Оригинал · {addr}]' in link and f'02.{n}.md?' in link,uid)
        meaning=one('**Смысл.** ')[len('**Смысл.** '):]
        bound=one('**Граница и возможная ошибка.** ')[len('**Граница и возможная ошибка.** '):]
        nr,name,kind,where,note,extra=map(str.strip,row.split('|')[1:-1])
        must(nr.startswith(f'[{i}](') and name.startswith('['+title+']('),uid)
        h=int(name.split('#L')[-1].strip(')'))
        must(read(old/'cards.md').splitlines()[h-1]=='## '+title,uid)
        if i==12:note='В обычном определении HL выше предыдущего минимума. В данном исключении '+note[0].lower()+note[1:]
        if i==29:note=note.removesuffix(' У проекта своя внутридневная рамка.')
        if i==63:meaning=meaning.replace('последнего ключевого максимума','последнего максимума')
        if i==78:bound=bound.replace('swing.md','[методике](../school74/swing.md)')
        t=groups[i]
        blocks=[f'## {title} · №{i}',f'**Письменный источник** · {link} · {name}',*['> '+s for s in original],
            f'**Пересказ преподавателей** · {meaning}',f'**Ограничения и возможные ошибки по оценке преподавателей · {names[t]}** · {bound}']
        if i in caution:blocks.append('**Оговорка преподавателей** · '+caution[i])
        blocks.extend([f'**Сопоставление преподавателей с речью и показом** · {note}',
            f'[Строка 99](../school99/final.md?plain=1#L{j}) · Контекст, включая возможные вопросы и уточнения, {where}. Дополнительно {extra}. Адреса сами по себе не подтверждают правило.'])
        cards[i]=(n,uid,addr,t,'\n\n'.join(blocks))
    must(count=={False:157,True:10},str(count))
    return cards
def render(cards,registry):
    sections={str(k):[] for k in range(1,8)}
    table=['№\tКарточка\tСтроки\tСлой\tОтдельные записи']
    reg=['# Л1 · Методы преподавателей, гипотезы и решения проекта','Все записи находятся вне материала автора и вне ключа. Условия отказа заданы для будущих сравнений. Любая потеря условия, качества, независимости или воспроизводимости запрещает принятие ускорения. Рамки Стаса обязательны, сравнивается соблюдение. Номер карточки открывает её вместе с контекстом.']
    for pid,(actor,nums,kind,links,facts) in registry.items():
        back=' · '.join(f'[{i}](02.{cards[i][0]}.md#c{i})' for i in nums)
        reg.extend([f'## {pid}',f'**{kind.capitalize()}** · {actor} · {back}',' · '.join(links)])
        reg.extend(f'- **{field}** · {value}' for field,value in zip(fields,facts,strict=True))
    for i,(n,uid,addr,t,block) in cards.items():
        ids=[k for k,v in registry.items() if i in v[1]]
        table.append(f'{i}\t{uid}\t{addr}\t{t}\t'+','.join(ids))
        suffix=' · '.join(f'[{k}](register.md#{k.lower()})' for k in ids) or 'отдельной записи нет'
        sections[n].append(f'<a id="c{i}"></a>\n\n'+block+'\n\n**Отдельно от курса · проект и методы** · '+suffix)
    out={f'02.{n}.md':'\n\n'.join(v)+'\n' for n,v in sections.items()}
    out.update({'map.tsv':'\n'.join(table)+'\n','register.md':'\n\n'.join(reg)+'\n'})
    return out
def verify(data,write=False):
    reg,refs=methods(read('proposals.txt'))
    refs.update(['first.md','proposals.txt','tags.txt','cautions.txt','lines.txt','separate.py','../school74/cards.md','../school74/written.tsv','../school74/checklist.py','../school74/receipts.json','../school61/evidence.json','../school99/final.md'])
    manifest=''.join(f'{sha(p)}  {p}\n' for p in sorted(refs))

    must(manifest==read('pins.sha256'),'source or method changed')
    cards=sources(data)
    out=render(cards,reg)
    for p,s in out.items():
        if write:(root/p).write_text(s)
        must(read(p)==s,p+' differs')
    return cards,reg,out
if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve(),sys.argv[2:]==['build'])
    print('7 sections, 89 cards, 157 text units, 10 image references, 27 separate records')

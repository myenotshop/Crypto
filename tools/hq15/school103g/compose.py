"""Teacher dependency and timing notes only. No candles, scoring or student keys."""
from collections import defaultdict
from pathlib import Path
import re,sys
root=Path(__file__).resolve().parent
def check(ok,why):
    if not ok:raise ValueError(why)
def lines(p):return (root/p).read_text().splitlines()
def pairs(f):
    r={}
    for line in lines(f):
        i,s=line.split('|')
        check(int(i) not in r and s,'duplicate')
        r[int(i)]=s
    return r
def span(s):
    a,_,b=s.partition('-')
    check(1<=int(a)<=int(b or a)<=2324,'bounds')
    return range(int(a),int(b or a)+1)
def build():
    import impact
    roles,names,dependencies=impact.graph()
    def typed(i,ks,reverse=False):
        return ', '.join(roles[(k,i) if reverse else (i,k)]+' '+local(k) for k in ks) or '—'
    cards={}
    for row in lines('../school100/map.tsv')[1:]:
        k,u,_,_,_=row.split('\t')
        page=f'../school100/{u[:4]}.md'
        title=[line.split(' · ')[1] for line in lines(page) if line.startswith('## '+u+' · ') and line.endswith('№'+k)]
        check(len(title)==1 and f'<a id="c{k}"></a>' in lines(page),'card')
        cards[int(k)]=(u[:4],title[0],page+'#c'+k)
    ids=list(range(1,90))
    check(list(cards)==ids,'order')
    def local(k):return f'[{k}](guide.md#r{k})'
    def refs(ks):return ', '.join(map(local,ks)) or '—'
    def cue(s):
        a=span(s)
        return f'[{s.replace("-","–")}](../school102/index.tsv#L{a.start+1})'
    timing=['# В какой момент доступен вывод','Сводка преподавателей по Л1. Вопросы о готовности данных и запрете будущего принадлежат нашей методике. Реплики и ограничения авторского объяснения даны в [карте](guide.md).']
    clocks=defaultdict(list)
    for ix,r in enumerate(lines('timing.txt')):
        code,label,items,rule,time,bound=r.split('|')
        ks=list(map(int,items.split(',')))
        check(code==chr(65+ix) and sorted(set(ks))==ks and set(ks)<=set(ids),'timing')
        for k in ks:clocks[k].append(f'[{code}](timing.md#t{code})')
        timing.extend([f'<a id="t{code}"></a>\n\n## {code} · {label}',rule,'**К моменту решения** · '+time,'**Предел** · '+bound,'Опоры · '+refs(ks)])
    check(ix==10 and set(clocks)==set(ids),'eleven')
    fixes=pairs('fixes.txt')
    extra=pairs('extra.txt')
    check(extra.keys()<=fixes.keys()<=cards.keys(),'patch')
    check(len(fixes)==19 and len(extra)==10,'coverage')
    edits=set()
    for line in lines('changes.txt'):
        k,spans,note=line.split('|')
        i=int(k)
        check(i not in edits and i in cards and note,'revision')
        edits.add(i)
        fixes[i]=(fixes.get(i,'')+' '+note).strip()
        if spans!='-':extra[i]=','.join(filter(None,[extra.get(i,''),spans]))
    check(len(edits)==18,'changes')
    context=set()
    rec={}
    back=defaultdict(list)
    cue_cards=defaultdict(list)
    for line in lines('before.txt'):
        s,to,kind,segments,claim,change,bound=line.split('|')
        i=int(s)
        links=list(map(int,to.split(',')))
        check(i not in rec and links and i not in links and sorted(set(links))==links and set(links)<=set(ids),'card '+s)
        check(all(x.strip() for x in (claim,change,bound,kind)),'empty')
        links=sorted(k for (u,k) in roles if u==i)
        for k in links:back[k].append(i)
        parts=[] if segments=='-' else segments.split(',')
        if i==16:parts.remove('1631-1640')
        if i in extra:parts.extend(extra[i].split(','))
        if not parts:
            page=(root.parent/'school100'/(cards[i][0]+'.md')).read_text()
            block=page.split(f'<a id="c{i}"></a>')[1].split('<a id="c')[0]
            note=next(r for r in block.splitlines() if 'Контекст, включая' in r).split('уточнения, ')[1]
            parts=[a+'-'+(b or a) for a,b in re.findall(r'(\d+)(?:–(\d+))?',note.split('Адреса сами')[0])]
            if parts:context.add(i)
        for p in sorted(parts,key=lambda v:span(v).start):
            for j in span(p):
                check(i not in cue_cards[j],'same cue twice')
                cue_cards[j].append(i)
        rec[i]=(links,kind,parts,claim,change,bound)
    check(list(rec)==ids,'all written topics in order')
    check(context=={2,3,4,10,24,33,58,59,60,76,79,81,82},'crosswalk')
    idx=lines('../school102/index.tsv')[1:]
    check(len(idx)==2324,'source size')
    guide=['# Л1 · 89 карточек и связи семи разделов','[Момент решения](timing.md) · [От реплики к карточке](speech.tsv) · [Связи в обе стороны](links.tsv) · [Первоначальный разбор](first.md)','Это объяснение преподавателей. «Связанные» — куда заглянуть для проверки смысла, включая противопоставления. «Обратно» показывает, откуда сюда сослались. О — основание, У — условие, С — сопоставление, П — пример, Н — навигация. П связывает правило с примером в любом направлении. При правке правила проверить, подходит ли пример. В 64 → 74 исходная карточка задаёт правило, в 75 → 64 приводит пример. При изменении правила по цепочке перепроверяем только О и У. Остальные ссылки проверяем на месте. [Роли](edges.tsv) · [Пересмотр](impact.tsv). Это не порядок событий. Значок «№» относится к карточке. Номера реплик даны отдельно. Граница и проверка с одним изменением — методика преподавателей.']
    graph=['карточка\tраздел\tсвязанные\tобратно\tтема_карточки\tреплики\tпроверка_времени']
    for i,(u,label,page) in cards.items():
        ks,kind,parts,claim,change,bound=rec[i]
        sr=sorted(parts,key=lambda v:span(v).start)
        graph.append('\t'.join([str(i),u,','.join(map(str,ks)),','.join(map(str,back[i])) or '-',kind,','.join(sr) or '-',','.join(x[1] for x in clocks[i]) or '-']))
        guide.append(f'<a id="r{i}"></a>\n\n## [{u} · №{i} · {label}]({page})')
        guide.extend([claim]+([fixes[i]] if i in fixes else [])+['**Изменение условия** · '+change,'**Граница** · '+bound])
        guide.append('Связанные · '+typed(i,ks)+'  \nОбратно · '+typed(i,back[i],True)+'  \nРеплики для сверки · '+(('только контекст из карточки 100 · ' if i in context else '')+', '.join(map(cue,sr)) or 'в этой карте реплика не выбрана, см. [указатель раздела 100](../school100/map.tsv)')+'  \nМомент вывода · '+(', '.join(clocks[i]) or 'отдельного события здесь не назначаем'))
    speech=['SRT\tначало_мс\tконец_мс\tисточник\tкарточки_для_сверки']
    for j,x in enumerate(idx,1):
        n,a,b,note,*_=x.split('\t')
        check(int(n)==j and int(a)<int(b),'address')
        speech.append('\t'.join([n,a,b,note,','.join(map(str,cue_cards.get(j,[]))) or '-']))
    print('cards',len(cards),'directed links',sum(map(len,back.values())),'without incoming', [k for k in ids if not back[k]],'timing',sum(bool(clocks[k]) for k in ids),'selected cues',len(cue_cards))
    return {p:('\n'.join(rows)+'\n').encode() for p,rows in dependencies.items()} | {p:(sep.join(rows)+'\n').encode() for p,rows,sep in [('timing.md',timing,'\n\n'),('guide.md',guide,'\n\n'),('links.tsv',graph,'\n'),('speech.tsv',speech,'\n')]}
if __name__=='__main__':
    for p,data in build().items():
        if sys.argv[1:]==['build']:(root/p).write_bytes(data)
        check((root/p).read_bytes()==data,'stale '+p)

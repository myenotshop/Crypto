"""Recover the context of old lesson references. Never promotes links to keys."""
from pathlib import Path
from collections import defaultdict,Counter
import hashlib,json,re,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'school99'))
from verify import nums,ranges,need
def read(p):return (root/p).read_text().splitlines()
def rows(p):return [x.split('\t') for x in read(p)[1:]]
def parse(data):
    rev=rows('../school99/reverse.tsv')
    need(len(rev)==2324,'cues')
    direct,seen,notes={},{},{}
    for i,r in enumerate(rev,1):
        need(int(r[0])==i and int(r[1])<int(r[2]),'cue')
        direct[i]=nums(r[5])
        seen[i]=direct[i]|nums(r[9])
        n,k=map(int,r[3].split('/'))
        p=f'../school{n}/cue_notes.json'
        if p not in notes:notes[p]=json.loads((root/p).read_text())
        a,b,*_=notes[p][k-1]
        need(a<=i<=b,'note')
    for i,z,_ in rows('../school99/supplement.tsv'):seen[int(i)]|=nums(z)
    for r in read('../school99/context.txt'):
        a,b,*_=r.split('|')
        for j in nums(a):seen[j]|=nums(b)
    segments={}
    indices=[]
    for a,b,t,keys,sz,_,_,_,purpose in rows('../school81/map.tsv'):
        a,b=int(a),int(b)
        span=range(a,b+1)
        need(len(span)==int(sz),'size')
        indices.extend(span)
        links=set.union(*(seen[i] for i in span))
        orig=nums(keys)
        status='нет темы 81' if not orig else 'нет адреса 99' if not links else 'другая тема' if not orig&links else 'частично' if orig-links else 'есть пересечение по всем темам'
        segments[a]=(b,orig,links,status,purpose)
    need(indices==list(direct) and len(segments)==112,'coverage')
    kinds=Counter(v[3] for v in segments.values())
    need(kinds=={'нет темы 81':24,'нет адреса 99':17,'другая тема':11,'частично':37,'есть пересечение по всем темам':23},str(kinds))
    missing={a for a,(b,orig,links,*_) in segments.items() if orig and not orig&links}
    partial={a for a,v in segments.items() if v[3]=='частично'}
    print('112 scenes, 24 unassigned, 17 empty, 11 different, 37 partial, 23 overlapping all topics')
    text={}
    for f in ['draft.txt','partial.txt','more.txt']:
        source=set()
        for r in read(f):
            a,cues,ids,role,note=r.split('|')
            a=int(a)
            need(a not in text and role and note and nums(cues)<=set(range(a,segments[a][0]+1)),'review')
            need(set(map(int,ids.split(',')))<=set(range(1,90)),'theme')
            source.add(a)
            text[a]=(cues,role,note)
        need(source=={'draft.txt':missing,'partial.txt':partial|{780},'more.txt':{1023,1790,1805,2117}}[f],'scope')
    amended=set()
    for line in read('corrections.txt'):
        s,detail=line.split('|')
        a=int(s)
        need(a not in amended and detail.strip(),'amendment')
        seq,role,note=text[a]
        text[a]=(seq,role,detail if a in {1241,1767,1930} else note+' '+detail)
        amended.add(a)
    need(amended=={703,876,1035,1122,1241,1501,1544,1590,1767,1930},'amendment scope')
    paths=set(notes)|{'corrections.txt'}|{'../school99/'+p for p in ['reverse.tsv','context.txt','supplement.tsv','verify.py']}|{'../school81/map.tsv','../school100/map.tsv','first.md','draft.txt','partial.txt','more.txt','routes.txt','focus.txt','link.py'}
    srt=data/'курс-транскрипции/1. Лекція Структура ринку.srt'
    need(hashlib.sha256(srt.read_bytes()).hexdigest()=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    return rev,segments,direct,seen,missing,text,paths
def render(data):
    rev,segments,direct,seen,missing,text,paths=parse(data)
    pin=''.join(f'{hashlib.sha256((root/p).read_bytes()).hexdigest()}  {p}\n' for p in sorted(paths))
    records={}
    index=defaultdict(set)
    tags=Counter()
    cardnos={int(i):uid[:4] for i,uid,*_ in rows('../school100/map.tsv')}
    def card(k):return f'[{k}](../school100/{cardnos[k]}.md#c{k})'
    def ref(j):return f'[№{j}](../school99/reverse.tsv#L{j+1})'
    def toblock(a):return f'[{a}–{segments[a][0]}](review.md#s{a})'
    def parse_routes(t,label,a):
        if t=='-':return '—'
        ls=[]
        for entry in t.split():
            ids,span=entry.split(':')
            use=nums(span)
            need(min(use)<=segments[a][0] and max(use)>=a and min(use)>=a-2 and max(use)<=segments[a][0]+5,'scope '+str(a))
            for k in nums(ids):
                need(k in cardnos,'card id')
                for j in use:
                    need((a,k,label) not in index[j],'duplicate')
                    index[j].add((a,k,label))
            ls.append(', '.join(card(k) for k in sorted(nums(ids)))+' → '+span.replace('-','–'))
        return ' · '.join(ls)
    for f in ['routes.txt','focus.txt']:
        for line in read(f):
            a,p,q=line.split('|')
            a=int(a)
            need(a not in records and a in text and (a in missing)==(f=='routes.txt'),'route')
            if f=='routes.txt':tags['осн' if p!='-' else 'конт' if q!='-' else 'нет']+=1
            records[a]=parse_routes(p,'чтение',a),parse_routes(q,'контекст',a)
    need(tags=={'осн':15,'конт':11,'нет':2} and missing<=records.keys() and len(records)==45,'routes')
    full=['начало\tконец\tтемы_81\tтемы_99_включая_контекст\tнет_совпадения\tсоотношение\tзаметки_первого_чтения\tтема']
    doc=['# Л1 · Пояснения к адресам','[Все 112 участков](all.tsv) · [Поиск от карточки](by-card.md) · [Ограничения](README.md)','Сверка преподавателей по репликам. «Чтение» ведёт к содержательному месту, включая вопросы, необходимые для ответа, личные наблюдения и примеры. «Контекст» ведёт к вопросу, иллюстрации, границе или аналогии. Строки без этих полей служат только навигацией. Ни тот, ни другой вид связи не является самостоятельным доказательством правила. Диапазоны пересекают стык только для завершения мысли. Ссылки № открывают прежнюю карту. Ссылки с номерами карточек ведут к разделам 100.']
    for a,(b,orig,links,status,purpose) in segments.items():
        notes=list(dict.fromkeys(rev[j-1][3] for j in range(a,b+1)))
        full.append('\t'.join([str(a),str(b),ranges(orig),ranges(links),ranges(orig-links),status,','.join(notes),purpose]))
        if a not in text:continue
        seq,role,note=text[a]
        here=[]
        for code in notes:
            n,k=code.split('/')
            here.append(f'[{code}](../school{n}/cue_notes.json#L{int(k)+1})')
        doc.extend([f'<a id="s{a}"></a>\n\n## {a}–{b} · {purpose}',f'{ref(a)} · {status} · {role} · {seq.replace("-","–")}',note])
        if a in records:
            p,q=records[a]
            doc.extend(['**Чтение** · '+p,'**Контекст** · '+q])
        doc.append('Прежние записи · '+' · '.join(here))
    lookup=['# Л1 · Дополнение к указателю 99','Только отобранные связи 101. Открывать вместе с целым блоком, включая вопрос и оговорки. [Исходный указатель](../school99/final.md).']
    back=defaultdict(set)
    table=['SRT\tс_мс\tдо_мс\tзаметка\tчтение_101\tконтекст_101\tучасток_101']
    for i,r in enumerate(rev,1):
        for a,k,label in index[i]:back[k,label,a].add(i)
        x,y=({k for a,k,tag in index[i] if tag==lab} for lab in ['чтение','контекст'])
        need(not x&y,'overlap')
        table.append('\t'.join(r[:4]+[ranges(x),ranges(y),','.join(map(str,sorted({a for a,_,_ in index[i]}))) or '-']))
    for k in sorted({k for k,t,a in back}):
        lookup.append('## Карточка '+card(k))
        for i,t,a in sorted(back,key=lambda z:(z[0],min(back[z]),z[1])):
            if i==k:lookup.append(f'- {t.capitalize()} · {ranges(back[i,t,a])} · целиком {toblock(a)}')
    print('70 notes, 28 reviewed exceptions, 17 focused checks, unique cues',sum(bool(w) for w in index.values()),'edges',sum(map(len,index.values())))
    return {'all.tsv':full,'review.md':doc,'by-card.md':lookup,'addresses.tsv':table},pin
if __name__=='__main__':
    out,pin=render(Path(sys.argv[1]).resolve())
    need((root/'source.sha256').read_text()==pin,'source revision')
    for n,lines in out.items():
        val=('\n'.join(lines)+'\n').encode() if n.endswith('.tsv') else ('\n\n'.join(lines)+'\n').encode()
        if sys.argv[2:]==['build']:(root/n).write_bytes(val)
        need((root/n).read_bytes()==val,n)

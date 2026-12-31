from pathlib import Path
from collections import Counter,defaultdict
import hashlib,re,sys
here=Path(__file__).resolve().parent
def must(x,m):
    if not x:raise ValueError(m)
def read(f):return (here/f).read_text().splitlines()
def expand(s):
    out=[]
    for part in s.replace('–','-').replace(' ','').split(','):
        pair=part.split('-')
        a,b=int(pair[0]),int(pair[-1])
        must(1<=len(pair)<=2 and a<=b,'range')
        out.extend(range(a,b+1))
    must(sorted(set(out))==out,'range order')
    return out
def assign(f):
    ret={}
    for line in read(f):
        code,seq=line.split()
        must(re.fullmatch('[ОТ]|[ПК](?:[1-9]|[1-8][0-9])',code),'class')
        for i in expand(seq):
            must(i not in ret,'duplicate')
            ret[i]=code
    must(set(ret)==set(range(1,159)),'coverage')
    return ret
def tab(file):return [line.split('\t') for line in read(file)[1:]]
def render(data):
    a,b=map(assign,['first.txt','second.txt'])
    diff={i for i in a if a[i]!=b[i]}
    must(len(diff)==59,'expected differences')
    base=tab('../school101/remaining.tsv')
    must(len(base)==158,'rows')
    decisions={}
    final=dict(a)
    for line in read('decisions.txt'):
        seq,code,note=line.split('|')
        must(re.fullmatch('[ОТ]|[ПК](?:[1-9]|[1-8][0-9])',code) and note.strip(),'resolution')
        for i in expand(seq):
            must(i not in decisions,'two resolutions')
            final[i],decisions[i]=code,note
    must(decisions.keys()==diff,'dispute scope')
    addresses=tab('../school101/addresses.tsv')
    srt=data/'курс-транскрипции/1. Лекція Структура ринку.srt'
    must(hashlib.sha256(srt.read_bytes()).hexdigest()=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    transcript=srt.read_text().strip().split('\n\n')
    def msec(raw):
        h,m,s,ms=map(int,re.split('[:,]',raw))
        return ((h*60+m)*60+s)*1000+ms
    for n,(entry,line) in enumerate(zip(transcript,addresses,strict=True),1):
        no,ts,*words=entry.splitlines()
        must(str(n)==no==line[0] and words and list(map(msec,ts.split(' --> ')))==list(map(int,line[1:3])),'offset')
    must(len(addresses)==2324,'cues')
    cards={i:path[:4] for i,path,*_ in tab('../school100/map.tsv')}
    must(set(cards)==set(map(str,range(1,90))),'cards')
    def link(i):
        code=final[i]
        return code if len(code)==1 else f'[{code}](../school100/{cards[code[1:]]}.md#c{code[1:]})'
    def cue(j):
        return f'[№{j}](../school99/reverse.tsv#L{j+1})'
    def clock(j):return transcript[j-1].splitlines()[1].split(',')[0]
    notes={}
    sequence=[]
    src=['# Л1 · Проверка с двух сторон','[Как читать](start.md) · [Все решения](comparison.tsv) · [От темы к реплике](topics.md) · [Каждая реплика](index.tsv)','В каждой строке сначала номер фрагмента, затем его собственные номера SRT. Время и диапазон над списком нужны для чтения соседних реплик. Роль относится только к указанному фрагменту целиком. Увидеть исходную заметку и точные миллисекунды можно по номеру реплики.']
    for row in read('notes.txt'):
        span,window,note=row.split('|')
        ids=expand(span)
        sequence.extend(ids)
        extent=expand(window)
        must(extent and 1<=min(extent)<=max(extent)<=2324 and note.strip(),'window')
        x,y=min(extent),max(extent)
        src.append(f'## {span.replace("-","–")} · {clock(x)} · {cue(x)} — {cue(y)}')
        src.append(note)
        for i in ids:
            src.append(f'<a id="r{i}"></a>\n\n**{i}** · {base[i-1][4]} · {link(i)} · {cue(min(expand(base[i-1][4])))} · [первичные оценки](comparison.tsv#L{i+1})')
            notes[i]=(extent,note)
    must(sequence==list(range(1,159)),'comment order')
    for i,low,high in [(45,261,263),(68,665,685),(73,737,757),(77,774,822),(80,855,868),(84,957,1004),(88,1068,1104),(92,1169,1176),(97,1231,1261),(105,1409,1421),(110,1514,1518),(117,1627,1630),(129,1783,1851),(144,2096,2106),(145,2107,2116)]:
        must(set(range(low,high+1))<=set(notes[i][0]),'cut context '+str(i))
    assigned={}
    result=['участок\tсцена\tтип_сцены\tSRT\tзаметка\tЛюда\tСвета\tитог\tконтекст\tоснование_при_различии']
    groups=defaultdict(list)
    for i,(scene,t,old,sz,span,record,_) in enumerate(base,1):
        nums=expand(span)
        window,comment=notes[i]
        must(len(nums)==int(sz) and set(nums)<=set(window),'excerpt')
        for j in nums:
            must(j not in assigned and addresses[j-1][3]==record,'note or overlap')
            assigned[j]=i
        result.append('\t'.join(map(str,[i,scene,t,span,record,a[i],b[i],final[i],f'{window[0]}–{window[-1]}',decisions.get(i,'совпали')])))
        groups[final[i]].append(i)
    must(len(assigned)==770,'residual size')
    idx=['SRT\tс_мс\tдо_мс\tпрежняя_заметка\tуказатель\tучасток_102\tроль_102\tначало_контекста\tконец_контекста']
    for j,line in enumerate(addresses,1):
        i=assigned.get(j)
        targets=['99+101','-','-','-','-'] if not i else ['102',str(i),final[i],str(notes[i][0][0]),str(notes[i][0][-1])]
        idx.append('\t'.join(line[:4]+targets))
    by=['# Л1 · Дополнение к поиску по темам','[Ранее доступные адреса](../school101/README.md) · [Все 158 по порядку](reading.md) · [Роли П, К, Т и О](start.md). Для 99+101 открывать обе таблицы с тем же номером SRT.']
    for code in sorted(groups,key=lambda x:(int(x[1:] or 100),x[0])):
        members=groups[code]
        by.append('## '+link(members[0])+' · '+str(len(members))+' фрагм.')
        by.append(' · '.join(f'[{i} / №{base[i-1][4]}](reading.md#r{i})' for i in members))
    def counts(table,chosen):
        return {k:(sum(table[i].startswith(k) for i in chosen),sum(int(base[i-1][3]) for i in chosen if table[i].startswith(k))) for k in 'ПКТО'}
    print('exact agreements',158-len(diff),'class matches',sum(a[i][0]==b[i][0] for i in a))
    for label,t in [('first',a),('second',b),('merged',final)]:
        print(label,counts(t,list(a)))
        print('old O',counts(t,[i for i in a if base[i-1][1]=='О']))
    return {name:((sep.join(lines)+'\n').encode()) for name,lines,sep in [('reading.md',src,'\n\n'),('comparison.tsv',result,'\n'),('index.tsv',idx,'\n'),('topics.md',by,'\n\n')]}
if __name__=='__main__':
    out=render(Path(sys.argv[1]).resolve())
    for f,v in out.items():
        if sys.argv[2:]==['build']:(here/f).write_bytes(v)
        must((here/f).read_bytes()==v,'difference '+f)

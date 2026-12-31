from verify import *
from sys import argv
def final():
    source=read('review.txt')
    original=render()
    amendments={}
    for line in read('amendments.txt'):
        k,note=line.split('|')
        need(int(k) not in amendments and note.strip(),'amendment')
        amendments[int(k)]=note
    need(set(amendments)=={12,16,23,29,30,43,47,50,64,65,89},'amendments')
    rows=['# Л1 · Связи семи разделов после обратной сверки','','[Решения и пределы](decision.md) · [Все 24 пояснения к контексту](context.md) · [Исходное мнение Светы о строках 84](index.md) · [Обратная таблица до уточнения 99Г](reverse.tsv)','',
        'В столбце «Вид 84» сохранена прежняя степень совпадения источников. Она относится к мысли в старой строке, не ко всем репликам рядом. Последний столбец — дополнительные адреса для чтения, включая вопросы и оговорки. Их нельзя считать самостоятельным доказательством. Номер ведёт к прежней строке, название к полной письменной карточке.']
    extra={16:('1190-1194','пример'),29:('184-193','тема частоты'),30:('1025-1026,1943-1944,1950-1953','вопросы'),23:('1943-1944,1950-1953','вопросы'),25:('2135-2149','только тема масштаба'),50:('1579-1580','сравнение с BOS')}
    rev=original['reverse.tsv']
    old=read('../school84/index.md')
    new=[]
    for r in original['index.md'][5:]:
        if r.startswith('| № '):
            rows.append('| № | Карточка | Вид 84 | Опора и контекст 99 | Итог с поправками 99Г | Сопоставить дополнительно |')
        elif r.startswith('| ['):
            key,name,sign,where,note,add=map(str.strip,r.split('|')[1:7])
            i=int(key.split('[')[1].split(']')[0])
            ln=int(key.split('#L')[1][:-1])
            typ=old[ln-1].split('|')[3].strip().split()[0]
            if typ=='только':typ='только текст'
            need(typ in ['только текст','тема','часть','правило'],'type')
            if i in extra:
                interval,label=extra[i]
                add=(add+' · ' if add!='—' else '')+label+' '+ranges(nums(interval))
            rows.append(f'| {key} | {name} | {typ} | {where} | {amendments.get(i,note)} | {add} |')
            new.append(i)
        else:rows.append(r)
    need(new==list(range(1,90)),'order')
    rev2=['SRT\tконтекст_99Г_сверх_основного_указателя\tроль']
    for j,line in enumerate(rev[1:],1):
        refs=[i for i,(s,_) in extra.items() if j in nums(s)]
        if refs:
            need(not set(refs)&nums(line.split('\t')[5]),'duplicate')
            rev2.append(str(j)+'\t'+ids(refs)+'\t'+', '.join(str(i)+' '+extra[i][1] for i in refs))
    print('cards',len(new),'amendments',len(amendments),'additional context cues',len(rev2)-1)
    return {'final.md':rows,'supplement.tsv':rev2}
if __name__=='__main__':
    for name,rows in final().items():
        data=('\n'.join(rows)+'\n').encode()
        if argv[1:]==['build']:(base/name).write_bytes(data)
        need((base/name).read_bytes()==data,name)

from verify import base,read,need,nums,ids,render
rows=render()['reverse.tsv'][1:]
context={};groups={}
md=['# Где нужен контекст · дополнение к указателю 99','','[Итог сверки](decision.md) · [Основные ссылки](index.md) · [Полный обратный поиск](reverse.tsv)','','Номера карточек здесь тематические. Это пояснение Люды по отрывку целиком. Для конкретной фразы проверить адрес, говорящего и канал. Связь эпизода не подтверждает каждое сочетание внутри него.','','| № | Реплики | Карточки | Роль | Что не потерять |','|---|---|---|---|---|']
for i,line in enumerate(read('context.txt'),1):
    key,links,role,comment=line.split('|')
    interval=nums(key)
    need(max(nums(links))<=89 and len(comment)>45,'context')
    need(not context.keys()&interval,'overlap')
    groups[i]=nums(links)
    context.update(dict.fromkeys(interval,i))
    md.append(f'| {i} | '+line.replace('-','–',1).replace('|',' | ')+' |')
audit=['SRT\tверсия_84_без_основной_99\tпоказ_вне_99\tномер_контекста']
count=lost=total=0
for j,row in enumerate(rows,1):
    fields=row.split('\t')
    only=nums(fields[9])-nums(fields[5])
    missing=nums(fields[4]) if fields[5]=='-' else set()
    if only or missing:
        need(j in context,'orphan '+str(j))
        need((only|missing)<=groups[context[j]],'lost card link')
        audit.append(f'{j}\t{ids(missing)}\t{ids(only)}\t{context[j]}')
        count+=bool(only)
        total+=len(only)
        lost+=bool(missing)
print('old only cues',lost,'scene cues with additional cards',count,'additional pairs',total,'union',len(audit)-1,'contexts',len(md)-8)
need((lost,count,total)==(36,356,805),'context count')
import sys
for name,lines in [('context.md',md),('crosswalk.tsv',audit)]:
    data=('\n'.join(lines)+'\n').encode()
    if sys.argv[1:]==['build']:(base/name).write_bytes(data)
    need((base/name).read_bytes()==data,name)

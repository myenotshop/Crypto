from compose import *
def bridges():
    rows=['# Сверка применения на стыках разделов','Только для проверки преподавательского объяснения. Изменения условий придуманы проверяющими. Это не новые примеры автора, не задания, показанные ученику, и не экзаменационный ключ.','[По карточкам](guide.md) · [Когда доступен вывод](timing.md) · [Шесть ранее изученных показов](examples.md)']
    pages={k:r.split('\t')[1] for k,r in enumerate(lines('links.tsv')[1:],1)}
    touched=set()
    for ix,r in enumerate(lines('bridges.txt'),1):
        k,x,y,title,question,change,result=r.split('|')
        a,b=[list(map(int,s.split(','))) for s in [x,y]]
        check(int(k)==ix and not set(a)&set(b) and a and b and len({pages[j] for j in a+b})>=2,'bridge')
        touched|={pages[j] for j in a+b}
        def refs(ks):return ', '.join(f'[{j}](guide.md#r{j})' for j in ks)
        rows.extend([f'## {k} · {title}',refs(a)+' → '+refs(b),question,'**Изменение** · '+change,'**Проверка объяснения** · '+result])
    check(len(touched)==7 and ix==11,'scope')
    print('cross-section questions',ix,'sections',len(touched))
    return ('\n\n'.join(rows)+'\n').encode()
if __name__=='__main__':
    data=bridges()
    if sys.argv[1:]==['build']:(root/'bridges.md').write_bytes(data)
    check((root/'bridges.md').read_bytes()==data,'bridges.md')

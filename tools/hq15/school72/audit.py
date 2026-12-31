"""Source-bounded written review. Keep primary records immutable and publish errata separately."""
from layer import *
from difflib import unified_diff
def assemble(source):
    src=inventory(source)
    old=here.parent/'school71'
    for name in ('review.md','evidence.md','reading.md','first.md','written.tsv'):
        must(hashfile(here/name)==hashfile(old/name),name)
    raw=(here/'written.tsv').read_text()
    units=items(raw,src)
    corrections=(here/'boundaries.tsv').read_text().splitlines()
    must([v.split('\t')[0] for v in corrections]==list(units)[:45],'order')
    intro=['# Карточки преподавателей · 02.1–02.3','',
        'Текст оригинала идёт в исходном порядке, с разбиением по непустым строкам. Объяснение и ошибочные прочтения составила Люда после сверки со Светой. Это слой поправок поверх [первого чтения](written.tsv). Слова автора и границы вывода читать вместе. [История](prior.md) · [Ограничения](README.md).','']
    for row in corrections:
        uid,meaning,wrong=row.split('\t')
        unit,addr,label,_,i=units[uid]
        a,b=[int(k) for k in (addr.split('-')[0],addr.split('-')[-1])]
        name=f'учебная-база/уроки/02.{unit}.md'
        texts=src[unit][a-1:b]
        original=(source/name).read_text().splitlines()
        loc=[j for j,l in enumerate(original,1) if texts[0] in l and not l.startswith('#')]
        must(len(loc)==1,'source link '+uid)
        url=f'https://github.com/myenotshop/Crypto/blob/c066d5247ccddef3c0a5bd30d5f742e32781e4cf/{name}?plain=1#L{loc[0]}'
        heading={'02.1.01':'Названия раздела и словаря','02.1.31':'Fake BOS · ложный пробой','02.2.08':'Подпись и цитата','02.2.10':'Пример автора','02.2.14':'Прогноз и обещание занятия'}.get(uid,label)
        intro.extend([f'## {uid} · {heading}','',f'[Оригинал · {addr}]({url}) · [первая версия](written.tsv#L{i})',''])
        for s in texts:
            if s.startswith('!['):
                s=s.replace('![','[').replace('../img/','../../../учебная-база/img/')
            intro.extend(['> '+s.strip(),''])
        intro.extend(['**Смысл.** '+meaning,'','**Граница и возможная ошибка.** '+wrong,''])
    return '\n'.join(intro)+'\n'
def update():
    rec=read(here.parent/'school71/receipts.json')
    text=(here/'written.tsv').read_text().splitlines()[30:45]
    allowed={'02.2.06/C','02.2.06/R'}|{f"02.3.{int(s.split()[1].split('-')[0]):02}/{tag}" for s in text for tag in 'SCR'}
    f=here/'joint72.md'
    for j,line in enumerate(f.read_text().splitlines(),1):
        if ' | подтверждено | ' not in line:continue
        key,role,_,detail=line.split(' | ')
        must(key in allowed and not rec[key] and detail.strip() and role==('Света' if key.endswith('/S') else 'Обе'),'bad '+key)
        allowed.remove(key)
        rec[key]=dict(file=f.name,reviewer=role,line=j,sha256=hashfile(f))
    must(not allowed,'missing '+str(allowed))
    return rec
def compare(a,b):
    if a!=b:
        print('\n'.join(list(unified_diff(a.splitlines(),b.splitlines(),n=1,lineterm=''))[:8]))
        raise ValueError('first difference in cards')
if __name__=='__main__':
    source=Path(sys.argv[1])
    for name,payload in [('boundaries.tsv',upgrade()),('joint72.md',additions())]:
        if sys.argv[2]=='generate':(here/name).write_text(payload)
        compare(payload,(here/name).read_text())
    cards=assemble(source)
    if sys.argv[2]=='generate':
        (here/'cards.md').write_text(cards)
        (here/'receipts.json').write_text(json.dumps(update(),ensure_ascii=False,indent=1)+'\n')
    else:
        compare(cards,(here/'cards.md').read_text())
        must(read(here/'receipts.json')==update(),'receipts')
        must(check(source,'check')==2,'unexpected transition')
        print('45 written cards verified against source. Original illustration placement not inferred. No grading.')

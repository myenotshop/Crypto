"""One new teacher receipt at most. Evidence 74 and all student gates remain intact."""
import sys, tempfile, shutil, json
from pathlib import Path
import separate as s
from checklist import must
c=s.c
here=s.root
def overlay(data,delta):
    cards,_,_=s.verify(data)
    must(s.sha('pins.sha256')=='e8049678b12bcd3c6d55d7845df1c2c0205bd3c1dc0ed98dfa10d977a553f38c','unreviewed source')
    must(s.sha('test.py')=='3f17415d41297ccc5e9067592391203ca85740a4f6e750d48f073ca0a643557c','test version')
    units=c.items(s.read(s.old/'written.tsv'),c.inventory(data))
    claims=c.read(s.old/'receipts.json')
    must(c.render(units,claims)==s.read(s.old/'CHECKLIST.md'),'unexpected base')
    must(len(claims)==365 and claims['improve'] is None,'base receipts')
    must(set(delta) in [set(),{'improve'}],'unexpected claim')
    for uid,(n,addr,title,_,i) in units.items():
        must(cards[i][:3]==(n,uid,addr),'wrong card')
        units[uid]=(n,addr,title,f'[Оригинал, пересказ и оговорки](02.{n}.md#c{i}).',i)
    refs={x['file'] for x in claims.values() if x}
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp).resolve()
        for f in refs:shutil.copyfile(s.old/f,p/f)
        if delta:
            v=delta['improve']
            must(v['file']=='agreement.md' and v['reviewer']=='Обе','wrong agreement')
            must(v['sha256']==APPROVAL and APPROVAL is not None,'unknown approval')
            shutil.copyfile(here/'agreement.md',p/'agreement.md')
        claims.update(delta)
        try:
            c.here=p
            page=c.render(units,claims)
        finally:c.here=s.old
    for f in refs:page=page.replace(']('+f+'#','](../school74/'+f+'#')
    page=page.replace('[Полные карточки и исправления 02.1–02.7](cards.md)','[Карточки с локальными пометками 02.1–02.7](README.md)')
    left=[k for k,v in claims.items() if v is None]
    must(left==[k for k in c.whole if k!='text' and k not in delta] and page.count('[ ]')==len(left),'stage bypass')
    return page,left
APPROVAL='69c8ba27ef32a5d72e15324ca4fcaf4b7ff24138ce20b9c96e5f1dffb5bc4c17'
if __name__=='__main__':
    data=Path(sys.argv[1]).resolve()
    delta=c.read(here/'delta.json')
    must(bool(delta)==bool(APPROVAL),'missing or unexpected approval')
    page,left=overlay(data,delta)
    if sys.argv[2:]==['show']:print(page,end='')
    else:
        must(page==s.read('CHECKLIST.md'),'edited output')
        print('topics 89 open',len(left),','.join(left))
        print('STOP',left[0])
        sys.exit(2)

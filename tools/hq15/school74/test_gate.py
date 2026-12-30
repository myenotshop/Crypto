from checklist import *
from copy import deepcopy
src=inventory(Path(sys.argv[1]))
raw=(here/'written.tsv').read_text()
units=items(raw,src)
rec=read(here/'receipts.json')
def reject(name,fn):
    try:fn()
    except ValueError:print('STOP',name);return
    raise RuntimeError(name)
reject('missing subtopic',lambda:items(raw.split('\n',1)[1],src))
reject('duplicate subtopic',lambda:items(raw+raw,src))
reject('deleted checkbox',lambda:validate(units,{k:v for k,v in rec.items() if k!='02.1.03/S'}))
reject('unfounded tick',lambda:validate(units,dict(rec,screen=True)))
def amend(k,**kwargs):
    new=deepcopy(rec)
    new[k]=dict(new['02.1.01/L'],**kwargs)
    validate(units,new)
reject('wrong reviewer',lambda:amend('02.1.01/S'))
reject('receipt from another topic',lambda:amend('02.1.03/L'))
reject('old receipt',lambda:amend('02.1.01/L',sha256='0'*64))
reject('early decision',lambda:amend('decision',reviewer='Обе'))
reject('skip by editing markdown',lambda:must(render(units,rec)==(here/'CHECKLIST.md').read_text().replace('[ ]','[x]',1),'manual edit'))
reject('duplicate key',lambda:unique([('text',None),('text',True)]))
print('no grade, no new pupil runs')
from audit import compare,assemble
from contextlib import redirect_stdout
from io import StringIO
cards=assemble(Path(sys.argv[1]))
for word in ('не підтверджують','на даний момент','згодом може','на меншому','дочекавшись корекції','старшого таймфрейму','наприклад','фальшивий пробій','зазвичай','50-70%','приблизно 20-30%','попереднього сильного руху','відскоках','варто обережно','вище за попередній мінімум','після корекції ціна не падає нижче','початок або продовження','виходу з флета','порушується логіка'):
    must(word in cards,word)
    with redirect_stdout(StringIO()) as out:
        reject(word,lambda:compare(cards,cards.replace(word,'',1)))
    must(word in out.getvalue() and '---' in out.getvalue(),'diff')
    print('STOP omitted',word)
for word in ('ключовий максимум або мінімум трендового руху','тіло свічки (закриття)','у новій структурі','допомагаю❗','для виявлення дій великих гравців','потенційного розвороту','вище, ніж максимуми двох сусідніх','мінімум нижче, ніж у двох сусідніх','часто розвертається','вимагає значного досвіду'):
    must(word in cards,word)
    with redirect_stdout(StringIO()):
        reject(word,lambda:compare(cards,cards.replace(word,'',1)))
    print('STOP omitted',word)
for key in ('02.5.20/S','02.6.18/C','02.7.03/R'):
    broken=deepcopy(rec)
    broken[key]=rec['02.5.01/S']
    reject('bad receipt '+key,lambda:validate(units,broken))

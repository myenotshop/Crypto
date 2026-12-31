"""Check this revision against the preserved 103B inputs, with no model calls."""
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
old=root.parent/'school103'
def table(path):
    return [r.split('\t') for r in path.read_text().splitlines()[1:]]
def check(ok,msg):
    if not ok:raise ValueError(msg)
def edges(path):
    return {(int(i),int(k)):v for i,k,v,_ in table(path/'edges.tsv')}
def validate():
    a,b=edges(old),edges(root)
    targets={(16,15):'основание',(34,9):'основание',(22,54):'навигация'}
    for e in [(12,67),(12,69),(16,69),(34,28),(46,18),(53,51),(53,52),(65,62),(74,62)]:targets[e]='условие'
    for e in [(3,51),(4,52),(22,51),(22,52)]:targets[e]='сопоставление'
    check(len(a)==358 and len(b)==365 and not (a.keys()-b.keys()),'removed')
    check({e:v for e,v in b.items() if a.get(e)!=v}==targets,'unexpected change')
    print('directed links',len(a),len(b),'added',len(b)-len(a),'changed role',len(targets)-len(b)+len(a))
    for (i,j),r in sorted(targets.items()):print(i,j,a.get((i,j),'-'),r)
    def references(p):
        return {(int(r[0]),int(k)) for r in table(p/'speech.tsv') for k in r[-1].split(',') if k!='-'}
    x=references(old)
    y=references(root)
    added={(n,k) for k in (64,69) for n in [*range(1035,1039),*range(1491,1497)]}
    check(x|added==y and len(y-x)==20 and (2003,30) in x,'voice diff')
    check(len({i for i,k in y})==1244,'unique')
    print('speech links',len(x),len(y),'distinct',len({i for i,k in y}))
    witness={int(row[0]):row for row in table(root/'impact.tsv')}
    check(witness[62][1:3]==['65,74','71'] and witness[69][1]=='12,16,67,68','propagation')
    print('chains',sum(int(r[3]) for r in witness.values()),'max',max(int(r[3]) for r in witness.values()))
    for i in [62,69,18]:print('review after change',*witness[i][:4])
    cards=(root/'guide.md').read_text().split('<a id="r')
    need={16:['фейковий винос','трохи','трьох'],22:['карточке 54'],30:['вірогідність збільшується'],46:['№1285','Не каждый Swing']}
    for k in (64,69):need[k]=['№1035–1038','№1491–1496','выше','ниже']
    for k,phrases in need.items():check(all(p in cards[k] for p in phrases),'card '+str(k))
    g=(root/'timing.md').read_text().split('id="tG"')[1].split('id="tH"')[0]
    check(all(t in g for t in ['1035–1038','1491–1496','2165–2168']),'timing')
    bridges=(root/'bridges.txt').read_text().splitlines()
    for n,phrase in [(1,'отсутствие выраженного'),(5,'Роль HL или LH назначают после CONF. HH и LL отмечают раньше, после начала коррекции'),(6,'внутри тела'),(9,'9|12,16,48|64,65,67|')]:
        check(phrase in bridges[n-1],'bridge '+str(n))
    check('Требуется больше одного' in cards[30] and 'фиксированного минимума нет' not in cards[30],'factors')
    check('формувалося вище' in g and '271385' in g and 'school90/README.md#L41' in g,'attribution')
    check('Роль структурной опоры назначают после CONF' not in bridges[4],'timing scope')
    print('103G follow-up: HH LL before CONF, HL LH after, confluence, frame attribution')
    examples=(root/'examples.md').read_text()
    check(all(s in examples for s in ['271906','вне таблицы','Цього достатньо','294213, 294380 и 295855','295207 и 295240']),'examples')
    print('8 required and 3 additional corrections checked for presence. Further review pending.')
if __name__=='__main__':validate()

from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parent
def must(x,m):
    if not x:raise ValueError(m)
def read(f):return (root/f).read_text().splitlines()
def graph():
    names={'О':'основание','У':'условие','С':'сопоставление','П':'пример','Н':'навигация'}
    universe=set(range(1,90))
    roles={}
    for ix,r in enumerate(read('roles.txt'),1):
        n,*groups=r.split()
        must(int(n)==ix and groups,'row')
        for token in groups:
            role=token[0]
            must(role in names,'type')
            for k in map(int,token[1:].split(',')):
                must(k in universe and k!=ix and (ix,k) not in roles,'arc')
                roles[ix,k]=role
    must(ix==89,'all rows')
    old={(int(r.split('|')[0]),int(j)) for r in read('before.txt') for j in r.split('|')[1].split(',')}
    must(len(old)==321 and old<=roles.keys(),'lost old edges')
    need={p for p,k in roles.items() if k in 'ОУ'}
    must({(48,47),(49,50),(63,47),(65,50),(65,52),(65,63),(74,66),(74,50),(12,16),(48,67),(49,68)}<=need,'missing grounds')
    must(all(roles[i,69]=='С' for i in [9,47,50,77]) and all(roles[i,75]=='П' for i in (64,69)),'role confusion')
    def travel(pairs,acyclic):
        graph=defaultdict(set)
        for i,k in pairs:graph[k].add(i)
        effect={}
        for home in universe:
            stack=[home]
            found=set()
            while stack:
                for nextnode in graph[stack.pop()]:
                    if nextnode==home:
                        must(not acyclic,'circular support')
                    elif nextnode not in found:
                        found.add(nextnode)
                        stack.append(nextnode)
            effect[home]=found
        return graph,effect
    od,oc=travel(old,False)
    d,c=travel(need,True)
    must(all(k not in c[48] for k in [47,67]) and all(k not in c[49] for k in [50,68]),'future')
    must(not c[75] and 48 in c[47] and 49 in c[50],'witness')
    def ss(z):return ','.join(map(str,sorted(z))) or '-'
    arcs=['карточка\tссылка\tроль\tвходит_в_пересмотр']
    for (i,k),v in sorted(roles.items()):
        arcs.append(f'{i}\t{k}\t{names[v]}\t{int((i,k) in need)}')
    plan=['изменилось\tсразу_пересмотреть\tдалее_по_цепочке\tвсего_других\tраньше_при_наивном_обходе']
    for i in sorted(universe):
        plan.append(f'{i}\t{ss(d[i])}\t{ss(c[i]-d[i])}\t{len(c[i])}\t{len(oc[i])}')
    print('old',len(old),'all 88',sum(len(v)==88 for v in oc.values()),'typed',len(roles),Counter(roles.values()),'grounds',len(need),'max descendants',max(map(len,c.values())))
    return roles,names,{'edges.tsv':arcs,'impact.tsv':plan}

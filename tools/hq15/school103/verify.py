"""Reconstruct the graph from the human-readable pages, without the renderer."""
from pathlib import Path
from collections import defaultdict,Counter
import re
base=Path(__file__).resolve().parent
def require(x,why):
    if not x:raise ValueError(why)
def content(name):return (base/name).read_text()
def tab(name):return [r.split('\t') for r in content(name).splitlines()[1:]]
def validate():
    ids=set(range(1,90))
    blocks=content('guide.md').split('<a id="r')[1:]
    gt=tab('links.tsv')
    directions=defaultdict(set)
    kinds={'основание':'О','условие':'У','сопоставление':'С','пример':'П','навигация':'Н'}
    lookup={}
    for i,k,name,flag in tab('edges.tsv'):
        arc=int(i),int(k)
        require(arc not in lookup and flag==str(int(name in ('основание','условие'))),'role flag')
        lookup[arc]=kinds[name]
    edges=set()
    reverse=set()
    sms=set()
    route=set()
    def ns(s):return set(map(int,s.split(','))) if s!='-' else set()
    for j,(block,row) in enumerate(zip(blocks,gt,strict=True),1):
        i=int(block.split('"')[0])
        require(i==j==int(row[0]),'sequence')
        title=next(x for x in block.splitlines() if x.startswith('## '))
        require(f'№{i} · ' in title and f'/{row[1]}.md#c{i})' in title,'section')
        require(block.count('**Граница**')==block.count('**Изменение условия**')==1,'conditions')
        def sel(s):return next(x for x in block.splitlines() if x.startswith(s))
        def get(s):return list(map(int,re.findall(r'guide.md#r(\d+)',sel(s))))
        for prefix,column,reverse_it in [('Связанные',2,False),('Обратно',3,True)]:
            refs=get(prefix)
            require(set(refs)==ns(row[column]) and len(set(refs))==len(refs),'edges')
            tagged=re.findall(r'([ОУСПН]) \[(\d+)\]\(guide.md#r(\d+)\)',sel(prefix))
            require(len(tagged)==len(refs),'tags')
            for role,x,y in tagged:
                arc=(int(x),i) if reverse_it else (i,int(x))
                require(x==y and lookup[arc]==role,'direction')
            for k in refs:
                if reverse_it:reverse.add((k,i))
                else:edges.add((i,k))
        s=sel('Реплики для сверки')
        segments=[]
        for low,high,n in re.findall(r'\[(\d+)–(\d+)\]\(../school102/index.tsv#L(\d+)\)',s):
            require(int(low)+1==int(n),'link offset')
            sms.update((k,i) for k in range(int(low),int(high)+1))
            segments.append(low+'-'+high)
        require((','.join(segments) or '-')==row[5],'SRT')
        codes=re.findall('timing.md#t([A-Z])',sel('Момент вывода'))
        require(','.join(codes)==row[6] and codes,'codes')
        route.update((k,i) for k in codes)
    require(len(blocks)==89 and edges==reverse and {i for i,j in edges}==ids,'reverse')
    require(set(lookup)==edges,'complete edge table')
    old={(int(r.split('|')[0]),int(j)) for r in content('before.txt').splitlines() for j in r.split('|')[1].split(',')}
    def closure(pairs):
        paths={j:{i for i,k in pairs if k==j} for j in ids}
        full={i:s.copy() for i,s in paths.items()}
        for p in sorted(ids):
            for i in ids:
                if p in full[i]:full[i].update(full[p])
        return paths,full
    _,naive=closure(old)
    direct,allpaths=closure({a for a,v in lookup.items() if v in 'ОУ'})
    report=tab('impact.tsv')
    require(len(report)==89,'impact rows')
    for j,(k,d,more,total,prior) in enumerate(report,1):
        require(j==int(k) and j not in allpaths[j],'cycle')
        require(ns(d)==direct[j] and ns(more)==allpaths[j]-direct[j],'reach')
        require(len(allpaths[j])==int(total) and len(naive[j]-{j})==int(prior),'impact count')
    print('before/after total possible reviews',sum(len(naive[i]-{i}) for i in ids),sum(map(len,allpaths.values())))
    times=content('timing.md').split('<a id="t')[1:]
    require(route=={(b[0],int(n)) for b in times for n in re.findall('guide.md#r([0-9]+)',b)} and len(times)==11,'timing')
    pairs=set()
    clocks=tab('../school102/index.tsv')
    for i,(r,clock) in enumerate(zip(tab('speech.tsv'),clocks,strict=True),1):
        require(r[:4]==clock[:4] and i==int(r[0]),'SRT order')
        pairs.update((i,k) for k in ns(r[4]))
    require(pairs==sms and len(clocks)==2324,'speech')
    sections={i:r[1] for i,r in enumerate(gt,1)}
    for i,j in edges:directions[sections[i],sections[j]].add((i,j))
    require(len(set(sections.values()))==7 and all((s,s) in directions for s in set(sections.values())),'inside section')
    count=sum(len(v) for (i,j),v in directions.items() if i!=j)
    print('direct and reverse',len(edges),'within',len(edges)-count,'across',count,'directions',len(directions))
    print('speech and reverse',len(sms),'unique cues',len({s for s,j in sms}),'time links',len(route))
    matrix=['из / в\t'+'\t'.join(sorted(set(sections.values())))]
    for i in sorted(set(sections.values())):
        matrix.append(i+'\t'+'\t'.join(str(len(directions[i,j])) for j in sorted(set(sections.values()))))
    return ('\n'.join(matrix)+'\n').encode()
if __name__=='__main__':
    import sys
    data=validate()
    if sys.argv[1:]==['build']:(base/'matrix.tsv').write_bytes(data)
    require((base/'matrix.tsv').read_bytes()==data,'matrix')

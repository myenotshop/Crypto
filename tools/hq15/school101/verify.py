from link import *
import tempfile,shutil
def flatten(s):return nums(s.replace('–','-').replace(' ','').replace('—','-'))
def verify():
    links=set()
    card=None
    for line in read('by-card.md'):
        if line.startswith('## '):
            card=int(line.split('[')[1].split(']')[0])
            need(1<=card<=89,'card')
            md=line.split('(')[1].split('#')[0]
            need(f'<a id="c{card}"></a>' in read(md),'anchor')
        elif line.startswith('- '):
            lab,span,block=line.split(' · ')
            a=int(block.split('#s')[1][:-1])
            need(f'<a id="s{a}"></a>' in read('review.md'),'scene')
            for i in flatten(span):links.add((i,card,lab[2:].lower(),a))
    table=rows('addresses.tsv')
    need(len(table)==2324,'cue count')
    reconstructed=set()
    old=rows('../school99/reverse.tsv')
    for i,line in enumerate(table,1):
        need(line[:4]==old[i-1][:4],'offset')
        for lab,v in zip(('чтение','контекст'),line[4:6]):
            for k in flatten(v):
                for a in flatten(line[6]):
                    if (i,k,lab,a) in links:reconstructed.add((i,k,lab,a))
                need(any(e[:3]==(i,k,lab) for e in reconstructed),'unmapped')
        need(flatten(line[6])=={a for j,k,l,a in links if j==i},'owner')
    need(links==reconstructed and len(links)==1214,'reverse')
    def has(k,a,b,role='чтение'):
        return set(range(a,b+1))<={j for j,u,l,_ in links if u==k and l==role}
    need(has(48,1352,1389) and has(69,780,820) and has(68,838,863),'cut answer')
    need(has(62,1078,1098) and has(62,1526,1530) and has(63,1590,1597),'moved BOS')
    need(has(9,2121,2125) and has(9,2117,2120,'контекст') and not has(9,2117,2120),'question')
    need(not has(62,1467,1467) and not has(9,2090,2090),'false transfer')
    print('forward and reverse',len(links),'unique triples',len({e[:3] for e in links}))
if __name__=='__main__':verify()

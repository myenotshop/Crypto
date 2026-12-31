"""Reconstruct prior membership from the original tables, verify all page references."""
from pathlib import Path
import re,hashlib
from merge import here,read,tab,must
def nums(expr):
    for span in expr.split(','):
        if span.strip() in ('—','-'):continue
        ends=list(map(int,re.findall('[0-9]+',span)))
        yield from range(ends[0],ends[-1]+1)
def verify():
    rev=tab('../school99/reverse.tsv')
    prior={int(r[0]) for r in rev if any(list(nums(r[k])) for k in (5,9))}
    prior.update(int(r[0]) for r in tab('../school99/supplement.tsv'))
    for row in read('../school99/context.txt'):prior.update(nums(row.split('|')[0]))
    prior.update(int(r[0]) for r in tab('../school101/addresses.tsv') if r[6]!='-')
    must(len(prior)==1554,'prior layers')
    idx=tab('index.tsv')
    table=tab('comparison.tsv')
    must(len(idx)==2324 and len(table)==158,'counts')
    for j,(row,old) in enumerate(zip(idx,rev,strict=True),1):
        must(row[:4]==old[:4] and int(row[0])==j,'row identity')
        must((row[4]=='99+101')==(j in prior),'overlap')
        if j in prior:must(row[5:]==['-']*4,'prior override')
        else:
            i=int(row[5])
            must(1<=i<=158 and int(row[7])<=j<=int(row[8]),'bounds')
            item=table[i-1]
            must(item[7]==row[6] and item[4]==row[3] and j in nums(item[3]),'role')
    for i,r in enumerate(table,1):
        must(int(r[0])==i and list(nums(r[3]))==[int(x[0]) for x in idx if x[5]==str(i)],'reverse')
    md=(here/'topics.md').read_text()
    refs=re.findall(r'\[(\d+) / №([^\]]+)\]\(reading.md#r(\d+)\)',md)
    must(sorted(int(v[0]) for v in refs)==list(range(1,159)),'topic count')
    for n,span,pos in refs:must(n==pos and table[int(n)-1][3]==span,'topic')
    pages={}
    total=0
    for name in ['reading.md','topics.md','start.md']:
        body=(here/name).read_text()
        links=re.findall(r'\[([^\]]+)\]\(([^)]+)\)',body)
        must(len(links)==body.count(']('),'parse')
        for label,url in links:
            total+=1
            f,sep,frag=url.partition('#')
            if f not in pages:pages[f]=read(f)
            page=pages[f]
            if frag.startswith('L'):
                n=int(frag[1:])
                must(1<=n<=len(page),'address')
                if label.startswith('№'):must(page[n-1].split('\t')[0]==label[1:],'label')
            elif sep:must(page.count(f'<a id="{frag}"></a>')==1,'anchor')
    print('all relative links',total,'prior',len(prior),'new',len(idx)-len(prior),'overlap 0')
if __name__=='__main__':verify()

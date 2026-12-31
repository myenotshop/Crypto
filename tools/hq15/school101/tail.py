from coverage import *
seen={j for j,k in previous|all101}
out=['Сцена 81\tТип\tТемы 81\tБез прямой ссылки\tSRT\tЗапись\tСмысл прежней заметки (проверять целиком)']
import json
tot=Counter()
evidence=set()
for a,b,t,keys,*_ in load('../school81/map.tsv'):
    js=set(range(int(a),int(b)+1))
    miss=js-seen
    for code in sorted({r[j-1][3] for j in miss},key=lambda k:min(j for j in miss if r[j-1][3]==k)):
        subset={j for j in miss if r[j-1][3]==code}
        require(not subset&evidence)
        evidence|=subset
        n,i=map(int,code.split('/'))
        start,end,label,summary=json.loads((root/f'../school{n}/cue_notes.json').read_text())[i-1]
        require(subset<=set(range(start,end+1)))
        tot[t,keys=='-']+=len(subset)
        out.append('\t'.join([a+'–'+b,t,keys,str(len(subset)),runs(subset),code,summary.replace('\t',' ').replace('\n',' ')]))
require(seen|evidence==set(range(1,2325)) and not seen&evidence)
print('without links',len(evidence),'note segments',len(out)-1,'tagged',sum(n for (t,f),n in tot.items() if not f))
for (t,f),n in sorted(tot.items()):print(t,'no old topic' if f else 'old topic',n)
p=root/'remaining.tsv'
v='\n'.join(out)+'\n'
import sys
if sys.argv[1:]==['build']:p.write_text(v)
require(p.read_text()==v)

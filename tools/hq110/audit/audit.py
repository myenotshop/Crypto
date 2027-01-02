"""Read-only. Baseline is a separately pinned checkout of the prior audit."""
from pathlib import Path
from hashlib import sha256
from graphlib import TopologicalSorter
from collections import Counter
import json,sys,re
HERE=Path(__file__).resolve().parent
def need(test,what):
    if not test: raise ValueError(what)
def digest(s):return sha256(s.encode()).hexdigest()
def read(p):return p.read_text(encoding='utf-8')
def inputs(tree,brief):
    tree=tree.resolve()
    ts=[f'0{i}' for i in range(1,9)]+['Связи','Требования','Знания','Видео','Проверки','Опора','Архитектура-69','Брифинг-70']
    bs=['questions','carry','review','speed','README','architecture']
    return {n:read(root/(n+'.md')) for root,names in [(tree,ts),(brief,bs),(tree.parent.parent/'отчёты',['HQ-OBS-29-совместный-итог','ENOT-BRIEF-29'])] for n in names}
def inventory(docs):
    ids={};nodes={};out=[];back=[];rows={}
    def add(key,line,targets):
        need(key not in ids,'дубль '+key)
        ids[key]=[name,digest(line),targets]
    def links(s):return re.findall(r'\[([A-Z0-9-]+)\]\(',s)
    for name,text in docs.items():
        if name.startswith('0') or name=='Связи':
            for block in text.split('\n## ')[1:]:
                key=block.splitlines()[0]
                if not re.fullmatch('[A-Z0-9-]+',key):continue
                need(key not in nodes,'дубль узла '+key)
                nodes[key]=name
                for typ,edges in [(r'Входы|Нужно',back),(r'Кому передать|Передать дальше',out)]:
                    hits=re.findall(r'^\*\*(?:'+typ+r')\*\*(.*)$',block,re.M)
                    need(len(hits)==1,key+' '+typ)
                    edges.extend([(key,t) if edges is out else (t,key) for t in links(hits[0])])
                tasks=re.findall(r'^- \[ \] (\S+) · (.+)$',block,re.M)
                if name!='Связи':
                    need([k for k,s in tasks]==[key+f'.{i:02}' for i in range(1,7)],key+' ожидаются шесть проверок')
                for k,s in tasks:add(k,s,[key])
        elif name=='Брифинг-70':
            for k,s in re.findall(r'^- \[ \] (\S+) · (.+)$',text,re.M):
                add(k,s,{'U01':['UI01','DATA01','RISK01','CARD-30'],'L01':['K01','K02'],'IN01':['OPS02'],'IN02':['OPS02']}[k.split('.')[0]])
        elif name=='Архитектура-69':
            for k,s in re.findall(r'^- \[ \] ([A-H])\. (.+)$',text,re.M):
                add('69-'+k,s,['AI03','EVAL00'])
            for i,s in enumerate(re.findall(r'^\| .+$',text,re.M)[1:]):
                add('69-'+str(i+1),s,['DATA01','HYP02','MEMORY','HYP03','EVAL02','AI03','RISK03','BRAIN-07','EVAL01','EVAL03'][i:i+1])
        elif name.startswith('HQ-OBS-29'):
            thesis={}
            for i,group in re.findall(r'^## (\d+)\. .*?\(С([–, \d]+)\)',text,re.M):
                route='HYP01 BRAIN-06 K04 HYP02 DATA01 AI03 DATA02 HYP03 AI02 BRAIN-07 HM-DEV-TWIN'.split()[int(i)-1]
                for part in group.split(','):
                    z=list(map(int,part.split('–')))
                    for j in range(z[0],z[-1]+1):thesis.setdefault(j,[]).append(route)
            need(set(thesis)==set(range(1,41)),'разрыв тезисов 29.12')
            for j,dests in thesis.items():add('С'+str(j),str(dests),dests)
        elif name=='Требования':
            for i,s in enumerate(re.findall(r'^\| \[.*$',text,re.M),1):
                add('TREQ'+str(i),s,links(s.split('|')[2]))
        elif name in ('Знания','Проверки','Видео','Опора'):
            for s in text.splitlines():
                m=re.match(r'^(?:- \[ \] \[?|\*\*\[)(Идея \d+|[А-ЯA-Z0-9.-]+)',s)
                if m:
                    if s.startswith("**") and not s.startswith("**[Идея "):continue
                    key=m[1]
                    dest={'Знания':'K01','Видео':'OPS02','Опора':'OPS01'}.get(name)
                    if dest is None:dest={'J':'J00','C':'CARD-30','H':'HAND-30','E':'ENTRY-30','T':'DATA01','Э':'V02'}[key[0]]
                    if key.startswith('Идея '):
                        dest='OPS03 AI02 HM-DEV-TWIN OPS02 DATA01 HYP02 BRAIN-07 K04 DATA03 UI03 HYP03'.split()[int(key[-2:])-1]
                    if key=='J08':key='Проверки/J08';dest='J08'
                    add(key,s,[dest])
        elif name in ('review','speed','carry','questions','README'):
            body=text.split('\n## ')[1] if name in ('questions','README') else text
            pat=r'^(\d+)\. ' if name in ('questions','README') else r'^\| ([РИПУ]?\d+) \|'
            for s in body.splitlines():
                if m:=re.match(pat,s):
                    code={'questions':'Q','README':'D','carry':'B'}.get(name,'')+m[1]
                    add(code,s,[])
    need(not (nodes.keys() & ids.keys()),'коллизия узла и проверки')
    need(len(nodes)==50 and len(out)==76 and Counter(out)==Counter(back) and len(set(out))==76,'разрыв прямых/обратных связей')
    graph=TopologicalSorter()
    for a,b in out:
        need(a in nodes and b in nodes,a+' → '+b)
        graph.add(b,a)
    list(graph.static_order())
    for k,(_,h,targets) in ids.items():
        if k.startswith('TREQ'):need(targets,k+' без узла')
        need(set(targets)<=nodes.keys(),k+str(targets))
    return dict(nodes=nodes,edges=sorted([a,b] for a,b in out),items=ids,files={n:digest(s) for n,s in docs.items()})
def table(s):
    rows={}
    for line in s.splitlines():
        if not line.startswith('| ') or line.startswith('| Код '):continue
        parts=[v.strip() for v in line.strip('|').split('|')]
        need(len(parts)==7 and all(parts),'пустое поле '+line)
        key,status,who,check,ref,issue,nextstep=parts
        need(key not in rows,'повтор '+key)
        need(status in ('открыто','опыт','пауза','спор','часть'),'зачёт запрещён '+key)
        need({who,check}=={'Л','С'},'нет второй стороны '+key)
        need(len(issue)>9 and len(nextstep)>9,'нет следующего опыта '+key)
        rows[key]=parts[1:]
    return rows
def compare(snap,base,work,refs,prev,priorrefs):
    for field in ('nodes','edges','items','files'):
        a,b=snap[field],base[field]
        if a!=b:
            diff=[k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)] if isinstance(a,dict) else ['граф']
            raise ValueError(field+': сверить '+str(sorted(diff)[:20]))
    expected=set(base['nodes'])|{k for k,v in base['items'].items() if not v[2]}
    need(set(work)==set(prev)==expected,'выпало или добавлено '+str((set(prev)^set(work))|(expected^set(work))))
    need(refs==priorrefs,'изменились источники. Нужна сверка версий')
    for k,r in work.items():
        need(r[3] in refs,k+' неизвестное основание')
        need(r==prev[k],k+' решение отличается. Показать дельту и получить независимую проверку')
    return Counter(v[0] for v in work.values())
def run(tree,brief,prior,work=HERE):
    snap=inventory(inputs(tree,brief))
    files=['briefing.py','matrix.md','references.md','snapshot.json','routes.json','impact.py','audit.py','mutations.py','sweep.py','challenge.cjs','arrival.cjs','informativeness.py','code.md','matching.cjs','minutes.py','test_minutes.py','lab.md','independent.md','first.md','compare.cjs','proposal.py','pack.cjs','check.cjs','boundary.cjs','gap_check.py','interfaces.cjs','identity.py','stage.py','methods.md','architecture.md','exchange.md','README.md']
    for f in files:need(read(work/f)==read(prior/f),f+' отличается от зафиксированного состояния')
    refs=lambda p:dict(re.findall(r'^- ([A-Za-z0-9]+) · (.+)$',read(p/'references.md'),re.M))
    result=compare(snap,json.loads(read(prior/'snapshot.json')),table(read(work/'matrix.md')),refs(work),table(read(prior/'matrix.md')),refs(prior))
    print('Состав сохранён. Узлов',len(snap['nodes']),'связей',len(snap['edges']),'строк',len(snap['items']))
    print(Counter(v[0] for v in snap['items'].values()))
    print('Незакрытые строки ревизии',sum(result.values()),result,'Допуск не выдаётся.')
if __name__=='__main__':
    if len(sys.argv)!=4:sys.exit('audit.py TREE BRIEF PRIOR_AUDIT')
    run(*map(Path,sys.argv[1:]))

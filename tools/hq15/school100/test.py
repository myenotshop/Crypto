"""Offline controls on copies only. No attempt to assess student ability."""
import separate as s
import sys,re
from pathlib import Path
from tempfile import TemporaryDirectory
from checklist import must
data=Path(sys.argv[1]).resolve()
cards,methods,out=s.verify(data)
raw=s.read('proposals.txt')
def rejects(f):
    try:f()
    except ValueError:return
    raise AssertionError('change accepted')
for i,line in enumerate(raw.splitlines(keepends=True)):
    rejects(lambda:s.methods(raw.replace(line,'')))
    rejects(lambda:s.methods(raw.replace(line,line*2)))
    x=line.split('|')
    actor=x[1]
    x[1]='Хомяк'
    rejects(lambda:s.methods(raw.replace(line,'|'.join(x))))
    x[1]=actor
    x[4]='правило автора'
    rejects(lambda:s.methods(raw.replace(line,'|'.join(x))))
print('27 missing, 27 doubled, 27 wrong classes, 27 wrong participants rejected')
sep='\n\n**Отдельно от курса · проект и методы** · '
def detach(out):
    blocks={}
    for k in range(1,8):
        pairs=re.split(r'<a id="c(\d+)"></a>\n\n',out[f'02.{k}.md'])[1:]
        for j in range(0,len(pairs),2):
            i=int(pairs[j])
            core,links=pairs[j+1].strip().split(sep)
            must(i not in blocks and cards[i][0]==str(k),'address')
            blocks[i]=(core,links)
    must(list(blocks)==list(range(1,90)),'order')
    return blocks
actual=detach(out)
base=detach(s.render(cards,{}))
def check(i,core):
    for title in ['Письменный источник','Пересказ преподавателей','Ограничения и возможные ошибки по оценке преподавателей','Сопоставление преподавателей с речью и показом']:
        must(core.count('**'+title)==1,'label')
    must(core==cards[i][-1],'card changed')
edges=0
for i,(core,links) in actual.items():
    check(i,core)
    must(core.encode()==base[i][0].encode(),'content changed on removal')
    for x in ['Письменный источник','Пересказ преподавателей','Ограничения и возможные ошибки','Сопоставление преподавателей','> ']:
        rejects(lambda:check(i,core.replace(x,'',1)))
    for pid,(_,nums,_,_,_) in methods.items():
        back=out['register.md'].split('## '+pid+'\n')[1].split('## ')[0]
        addr=f'[{i}](02.{cards[i][0]}.md#c{i})'
        must(back.count(addr)==links.count(f'[{pid}](register.md#{pid.lower()})')==int(i in nums),'reverse')
        edges+=int(i in nums)
print('89 isolated, 445 mutations rejected, 89 cores identical without registry, bidirectional links',edges)
for i,word in [(9,'1441–1444'),(12,'1816–1824'),(51,'1816–1824'),(64,'735–736'),(64,'2165–2168'),(69,'2177–2183'),(75,'24–26')]:
    must(word in actual[i][0],word)
must('Вся структура рынка' not in actual[10][0] and 'рамка' not in actual[29][0],'old wording')
with TemporaryDirectory() as temp:
    test=Path(temp)
    (test/s.srt).parent.mkdir()
    (test/s.srt).write_bytes((data/s.srt).read_bytes().replace('трьох'.encode(),b'?',1))
    rejects(lambda:s.sources(test))
print('anchor cases present, tampered SRT rejected')

from pathlib import Path
import sys,re
import gate as g
from checklist import must
data=Path(sys.argv[1]).resolve()
delta=g.c.read(g.here/'delta.json')
page,left=g.overlay(data,delta)
must(page==g.s.read('CHECKLIST.md'),'edited checklist')
before,prev=g.overlay(data,{})
must('Вся структура рынка' not in page and '02.1.md#c10' in page,'MS')
must(len(prev)==8 and prev[0]=='intake' and set(prev)-set(left)==delta.keys(),'other changes')
for k in ['intake','audio','screen','relations','issues','summary','decision','02.1.01/S']:
    try:g.overlay(data,{k:None})
    except ValueError:pass
    else:raise ValueError('unrelated approval')
print('8 out of scope changes rejected')
if delta:
    a=delta['improve']
    for bad in [dict(sha256='f'*64),dict(line=0),dict(file='first.md'),dict(reviewer='Люда')]:
        try:g.overlay(data,{'improve':a|bad})
        except ValueError:pass
        else:raise ValueError('invalid approval')
    must(len(left)==7 and 'improve' not in left and sum(x!=y for x,y in zip(page.splitlines(),before.splitlines(),strict=True))==1,'unexpected difference')
    print('4 invalid receipts rejected, 1 changed box')
for n,i in re.findall(r'\(02\.(\d)\.md#c(\d+)\)',page):
    must(f'<a id="c{i}"></a>' in g.s.read(f'02.{n}.md'),'card address')
must(page.count('.md#c')==89,'card count')
print('89 references intact, teacher stop preserved')

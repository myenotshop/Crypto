"""Check both directions of the lesson index. No student material or labels."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict, Counter
import sys, re
base=Path(__file__).resolve().parent
def need(ok,why):
    if not ok:raise ValueError(why)
def read(p):return (base/p).read_text().splitlines()
def nums(s):
    if s=='-':return set()
    vals=[]
    for part in s.split(','):
        need(re.fullmatch('[1-9][0-9]*(-[1-9][0-9]*)?',part),part)
        l,*r=map(int,part.split('-'))
        h=r[0] if r else l
        need(1<=l<=h<=2324,part)
        vals.extend(range(l,h+1))
    need(sorted(set(vals))==vals,'check order or duplicate')
    return set(vals)
def ranges(v):
    spans=[]
    for i in sorted(v):
        if spans and i==spans[-1][1]+1:spans[-1][1]=i
        else:spans.append([i,i])
    return ', '.join(str(a) if a==b else f'{a}–{b}' for a,b in spans) or '—'
def ids(v):return ','.join(map(str,sorted(v))) or '-'
def changes(lines):
    entries={}
    for i,row in enumerate(lines,1):
        n,verdict,where,note=row.split('|')
        need(int(n)==i and verdict in ['!','+','='] and len(note)>30,'card '+str(i))
        hits=nums(where)
        need(bool(hits)==(i not in (6,7,70,83,87)),'written only')
        entries[i]=verdict,hits,note
    need(len(entries)==89,'missing card')
    return entries
def render():
    for line in read('sources.sha256'):
        code,p=line.split('  ')
        need(sha256((base/p).read_bytes()).hexdigest()==code,p)
    old=defaultdict(set)
    for ln,line in enumerate(read('../school84/index.md'),1):
        if re.match(r'^\| [0-9]+ \|',line):
            k,link,details=map(str.strip,line.split('|')[1:4])
            old[int(k)]=ln,link,details
    need(list(old)==list(range(1,90)),'index')
    primary=read('../school84/addresses.tsv')[1:]
    need(len(primary)==2324,'srt')
    orig=defaultdict(set); proposed=defaultdict(set); extra=defaultdict(set); step={}
    for j,line in enumerate(primary,1):
        n,l,h,ref,labels=line.split('\t')
        need(int(n)==j,'address')
        orig[j]=nums(labels)
    for d in range(92,99):
        f='trace.tsv' if d<98 else 'final.tsv'
        for row in read(f'../school{d}/'+f)[1:]:
            k=int(row.split('\t')[0])
            need(k not in step and row.split('\t')[:5]==primary[k-1].split('\t'),'scene '+str(k))
            step[k]=d
            raw=row.split('\t')[5]
            extra[k]=nums(','.join(sorted(raw.split(','),key=int)) if raw!='-' else '-')
            need(extra[k]<=old.keys(),'unknown card')
    need(len(step)==665,'missing scene')
    lines=read('review.txt')
    def reject(trial):
        try:changes(trial)
        except ValueError:return
        raise ValueError('failed control')
    for trial in [lines[:-1],lines+[lines[-1]],lines[::-1],[lines[0].replace('230-237','230-2325')]+lines[1:],
                  [lines[0].replace('230-237','230-237,237')]+lines[1:],lines[:5]+[lines[5].replace('|-|','|457|')]+lines[6:]]:
        reject(trial)
    review=changes(lines)
    need(sha256((base/'review.txt').read_bytes()).hexdigest()=='d63490585e55673174f0aaafa7c27d34e682af0ab41d455eb965ee0c4d63280e','unreviewed edits')
    print('6 controls passed, reviews',Counter(x[0] for x in review.values()))
    md=['# Указатель преподавателей · 89 карточек Л1','','[Границы проверки и решения](README.md) · [Обратный поиск по репликам](reverse.tsv) · [Прежняя версия](../school84/index.md)','',
        'Света оценивает исходную строку. Знак = означает, что основная мысль сохранена, + означает дополнение, ! означает поправку. Это сводка Люды. В последнем столбце указаны дополнительные места для сопоставления из таблиц 92–98 вне основных адресов данной строки. Они могут относиться только к теме или вопросу. Полные условия письменной карточки открываются по названию.']
    cards=read('../school74/cards.md')
    for i,(status,hits,note) in review.items():
        ln,link,details=old[i]
        title,pos=re.fullmatch(r'\[(.+?)\]\(../school74/cards.md\?plain=1#L(\d+)\)',link).groups()
        need(cards[int(pos)-1]=='## '+title,'written card '+str(i))
        prev={n for n in orig if i in orig[n]}
        raw=details.replace('только текст','').strip().split(' ',1)
        need(prev==nums(raw[1].replace('–','-').replace(' ','') if len(raw)==2 else '-'),'old links')
        for n in hits:proposed[n].add(i)
        if i in (1,21,31,46,61,77,88):
            md+=['','## '+link[1:5],'','| № | Карточка | Света | Опора и контекст в SRT | Уточнение при сверке | Дополнительно проверить |','|---|---|---|---|---|---|']
        md.append(f'| [{i}](../school84/index.md?plain=1#L{ln}) | {link} | {status} | {ranges(hits)} | {note} | {ranges({k for k in step if i in extra[k]}-hits)} |')
    rev=['SRT\tс_мс\tдо_мс\tзаметка\tранее_84\tуказатель_99\tтолько_в_84_против_99\tтолько_в_99_против_84\tшаг_показа_92_98\tсопоставить_по_показу']
    for j,row in enumerate(primary,1):
        a,b=orig[j],proposed[j]
        rev.append('\t'.join((row,ids(b),ids(a-b),ids(b-a),str(step.get(j,'-')),ids(extra[j]))))
    for name,refs in [('84',orig),('99',proposed),('92-98',extra)]:
        print(name,'cues',sum(bool(v) for v in refs.values()),'links',sum(map(len,refs.values())))
    for a,b in [(orig,proposed),(proposed,orig),(extra,proposed)]:
        print('left only',sum(len(a[k]-b[k]) for k in range(1,2325)))
    print('unchanged sets',sum({n for n in orig if i in orig[n]}==hits for i,(_,hits,_) in review.items()))
    return {'index.md':md,'reverse.tsv':rev}
if __name__=='__main__':
    need(sys.argv[1:] in (['build'],['check']),'build or check')
    for f,rows in render().items():
        data=('\n'.join(rows)+'\n').encode()
        if sys.argv[1]=='build':(base/f).write_bytes(data)
        need((base/f).read_bytes()==data,f)

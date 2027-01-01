"""Post-check of whole source files only. Never used by the learner."""
from pathlib import Path
import sys, json, zipfile, collections, decimal
root,folder=map(Path,sys.argv[1:])
tasks=[json.loads(s) for p in sorted((root/'practice82/e').glob('*/second.jsonl')) for s in p.read_text().splitlines()]
by_file=collections.defaultdict(list)
for t in tasks:by_file[t['файл']].append(t)
pairs=collections.Counter()
flat=[]
for name,items in sorted(by_file.items()):
    with zipfile.ZipFile(folder/name) as z: rows=[r.split(b',',5)[:5] for r in z.read(z.namelist()[0]).splitlines()[1:]]
    if not all(int(b[0])-int(a[0])==900000 for a,b in zip(rows,rows[1:])):raise ValueError(name)
    n=sum(decimal.Decimal(r[2].decode())==decimal.Decimal(r[3].decode()) for r in rows)
    if n*20>len(rows): raise ValueError(name)
    flat.append((n/len(rows),n,len(rows),name))
    def group(t):
        return t['id'][:3] if t['id'][:3]!='Э79' else t['вопрос']
    for i,t in enumerate(items):
        for other in items[:i]:
            if t['с']<other['с']+900*other['свечей'] and other['с']<t['с']+900*t['свечей']:
                pairs[tuple(sorted((group(t),group(other))))]+=1
print('archives',len(flat),'no M15 gaps, maximum flat',max(flat))
print('overlap pairs',sum(pairs.values()),dict(pairs))

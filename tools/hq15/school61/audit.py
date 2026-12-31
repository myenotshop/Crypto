"""Audit citations, not coverage of author intent. No trading or source modification."""
from pathlib import Path
import csv,sys,hashlib,re,json
root=Path(sys.argv[1])
def read(p):
    raw=(root/p).read_bytes()
    hashes[p]=hashlib.sha256(raw).hexdigest()
    return raw.decode('utf-8-sig')
hashes={}
subs=read('курс-транскрипции/1. Лекція Структура ринку.srt')
assert hashes[next(iter(hashes))]=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c'
cues={int(z.splitlines()[0]):z.splitlines()[1][:8] for z in re.split(r'\n\s*\n',subs.strip())}
assert set(cues)==set(range(1,2325))
for k in range(1,8):read('учебная-база/уроки/02.%d.md'%k)
rows=list(csv.DictReader(read('tools/hq14/skills_l1.tsv').splitlines(),delimiter='\t'))
def expand(s):
    out=set()
    for block in s.split(','):
        a,*b=map(int,block.split('-'))
        out.update(range(a,b[0]+1 if b else a+1))
    return out
extra={1:'973-978,1015-1021',2:'',3:'2036-2044',4:'',5:'',6:'990-1004',7:'1005-1012,1015-1021',8:'',9:'',10:'1826-1829',11:'943-947,990-1004,1954-1958,1965-1967',12:'184-191,943-947,968-1013,1027-1034,1954-1958,2288-2308'}
report={}
for row in rows:
    k=int(row['id'])
    known=expand(row['реплики'])
    additional=expand(extra[k]) if extra[k] else set()
    assert (known|additional)<=set(cues)
    report[k]=dict(name=row['навык'],old_cues=len(known),supplement=extra[k],new_to_row=len(additional-known))
assert set(report)==set(range(1,13))
print(json.dumps(dict(sources=hashes,review=report),indent=2,ensure_ascii=False))

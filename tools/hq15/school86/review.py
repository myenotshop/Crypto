"""Reverse check all time-aligned PNGs in the two missing-link classes."""
from pathlib import Path
from hashlib import sha256
from csv import reader
from collections import defaultdict,Counter
import sys
root=Path(__file__).resolve().parent
def read(file,digest):
    data=(root/file).read_bytes()
    if sha256(data).hexdigest()!=digest:raise ValueError(file)
    return list(reader(data.decode().splitlines(),delimiter='\t'))[1:]
source=read('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')
links=read('links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')
inventory=read('images.tsv','6617c11a833add6cc10193a4a94d9d68870654bcab37a8b3fec015fe27c902f8')
pictures={r[0] for r in inventory}
bycue=defaultdict(list)
for n,t,tag,k in list(reader((root/'../school81/frames.tsv').read_text().splitlines(),delimiter='\t'))[1:]:
    if n not in pictures:raise ValueError(n)
    if k!='-':bycue[k].append(n)
kinds=defaultdict(set)
for k,f,w,left,right in links:kinds[k].add(f)
def status(k):
    return 'внутри' if 'внутри'in kinds[k] else 'вне' if kinds[k] else 'нет'
def collect():
    selected=[(k,status(k),','.join(bycue[k]),note,cards) for k,lo,hi,note,cards in source if k in bycue and status(k)!='внутри']
    if Counter(t[1] for t in selected)!={'вне':17,'нет':22}:raise ValueError('IDs')
    return selected
def compare(records,sel):
    if [tuple(r[:5]) for r in records]!=sel or not all(len(r)==6 and r[-1].strip() for r in records):raise ValueError('review')
sel=collect()
records=list(reader((root/'review.tsv').read_text().splitlines(),delimiter='\t'))[1:]
compare(records,sel)
for change in (records[1:],records+[records[-1]],records[::-1],[records[0][:2]+['6179']+records[0][3:]]+records[1:]):
    try:compare(change,sel)
    except ValueError:pass
    else:raise ValueError('mutation')
print('all cue IDs',Counter(status(r[0]) for r in source))
print('w/ PNG',Counter(status(k) for k in bycue if k.isdecimal()))
print('review entries',len(sel),'pictures',Counter(status(k) for k,*_ in sel for n in bycue[k]))
print('missing, duplicate, reversed, substituted rejected')

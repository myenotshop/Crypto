"""Check the inventory against the original files. No student runs."""
import json,sys,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from course import read
root=Path(sys.argv[1])
images=Path(sys.argv[2]) if len(sys.argv)>2 else root/'учебная-база/img'
cards=json.loads((base/'course.json').read_bytes())
if cards!=read(root):raise ValueError('changed course or labels')
items=json.loads((base/'illustrations.json').read_bytes())
if [f for f,_,_ in items]!=[f for row in cards for f in row['charts']]:raise ValueError('image order')
for name,oid,caption in items:
    x=(images/name).read_bytes()
    if not caption or hashlib.sha1(b'blob '+str(len(x)).encode()+b'\x00'+x).hexdigest()!=oid:
        raise ValueError(name)
print('source inventory only',len(cards),len(cards[0]['terms']),len(items))
from html import unescape
import re
def normalized(t):
    return ' '.join(t.split())
def excerpt(p):
    if "lesson_ranges_utf16" not in p:return p["text"]
    encoded=p["text"].encode("utf-16-le")
    return "".join(encoded[2*a:2*b].decode("utf-16-le") for a,b in p["lesson_ranges_utf16"])
original=json.loads((root/'учебная-база/оригиналы.json').read_bytes())
for card in cards:
    unit,=[u for u in original if u['number']==card['id']]
    parts=[p for m in unit['messages'] for p in m['parts']]
    source=(root/card['source']).read_text(encoding='utf-8')
    matches=re.findall(r'<p>(.*?)</p>|!\[.*?\]\(../img/(.*?)\)',source,re.S)
    actual=[name or normalized(unescape(re.sub('<br */?>',' ',p))) for p,name in matches]
    desired=[Path(p['path']).name if 'path' in p else normalized(excerpt(p)) for p in parts]
    if actual!=desired:raise ValueError((card['id'],len(desired),len(actual),[(a[:32],b[:32]) for a,b in zip(actual,desired) if a!=b]))
    for p in parts:
        if 'path' in p:
            x=(images/Path(p['path']).name).read_bytes()
            if hashlib.sha256(x).hexdigest()!=p['sha256']:raise ValueError(p['path'])
    print(card['id'],len(parts),'parts in source order')

from pathlib import Path
import json,hashlib
d=Path(__file__).resolve().parent
source=(d/'first.json').read_bytes()
assert hashlib.sha256(source).hexdigest()=='d034fe4ab2c2195646b857576d158bc720b12d9b386defc4f93e0000980a7942'
first=json.loads(source)
key=json.loads((d/'key.json').read_bytes())
assert set(first)==set(key)==set('ABCDEFGH')
for k,expected in key.items():
    entries=first[k];x=entries[-1]
    assert [x['trend'],x['event'] or x['state'],x['at'],x['reason']]==expected,k
    assert all(not t['trade'] and t['event']==(x['event'] if x['at'] and i>=x['at'] else None)
               for i,t in enumerate(entries,1)),k
    if k=='A':assert entries[3]['reason']=='unresolved_return'
    if k=='D':assert entries[0]['reason']=='wick'
print(len(first),'matched, prefixes',sum(map(len,first.values())))

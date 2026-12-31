"""Ordered reading of the written course. Preserve wording. Do not train on exam examples."""
from pathlib import Path
import json,re,hashlib,sys
from html import unescape
HERE=Path(__file__).resolve().parent
def read(root):
    evidence=json.loads((HERE/'evidence.json').read_bytes())
    units=[]
    for i in range(1,8):
        name=f'учебная-база/уроки/02.{i}.md'
        raw=(root/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=evidence['sources'][name]:raise ValueError(name)
        text=raw.decode('utf-8')
        units.append(dict(id=f'02.{i}',title=text.splitlines()[0][2:],source=name,
                     charts=re.findall(r'!\[.*?\]\(../img/(.*?)\)',text)))
        if i==1:
            pairs=re.findall(r'([^<>\n]+?)\s*<br><br>—\s*([^<]+)',text)
            terms=[dict(term=unescape(a).strip(),meaning=unescape(b).strip()) for a,b in pairs]
            if len(terms)!=19 or len(set(x['term'] for x in terms))!=19:raise ValueError('glossary')
            units[-1]['terms']=terms
    return units
if __name__=='__main__':print(json.dumps(read(Path(sys.argv[1])),ensure_ascii=False,indent=2))

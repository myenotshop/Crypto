import json,re,os,hashlib,collections,pathlib,urllib.parse,sys
R=pathlib.Path('.')
o=json.load(open('учебная-база/оригиналы.json',encoding='utf8')); print('оригиналы.json:',type(o).__name__,list(o)[:12] if isinstance(o,dict) else (len(o),list(o[0])))
def walk(x):
    if isinstance(x,dict):
        yield x
        for v in x.values(): yield from walk(v)
    elif isinstance(x,list):
        for v in x: yield from walk(v)
files={h:p for p in R.rglob('*') if p.is_file() for h in [hashlib.sha256(p.read_bytes()).hexdigest()]}
hs=[(d,v) for d in walk(o) for k,v in d.items() if isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v)]
print('хешей в указателе',len(hs),'найдены в файлах',sum(v in files for _,v in hs)); 
miss=[(d.get('file') or d.get('name') or d.get('path') or list(d.items())[:2]) for d,v in hs if v not in files]; print('без файла',len(miss),miss[:4])
les=sorted(p.stem for p in (R/'учебная-база/уроки').glob('*.md')); print('уроков',len(les),' '.join(les))
sz=sorted((len(p.read_text('utf8')),p.stem) for p in (R/'учебная-база/уроки').glob('*.md')); print('самые короткие',sz[:10])
# битые ссылки
bad=collections.Counter(); tot=0; ex=[]
for p in R.rglob('*.md'):
    if p.parts[0].startswith('курс'): continue
    for m in re.finditer(r'\]\(([^)\s]+)\)',p.read_text('utf8','replace')):
        u=m.group(1)
        if re.match(r'(https?|mailto|#)',u): continue
        tot+=1; q=(p.parent/urllib.parse.unquote(u.split('#')[0]))
        if not q.exists(): bad[str(p)]+=1; ex.append((str(p),u))
print('внутренних ссылок',tot,'битых',sum(bad.values()),ex[:12])
t=(R/'правила/свод-правил.md').read_text('utf8'); print('свод: символов',len(t),'; «уточнить|неясно|спорн|❓|вопрос»',len(re.findall('уточнить|неясн|спорн|❓|[Вв]опрос',t))); print([l[:110] for l in t.splitlines() if l.startswith('## ')][:40])
print('курс-транскрипции',len(list((R/'курс-транскрипции').iterdir())),[x.name[:40] for x in list((R/'курс-транскрипции').iterdir())[:4]])

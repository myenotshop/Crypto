"""Из каталога копии с исходниками: python3 -IB check.py tools/hq19 vault revised /путь/архив.zip новый_каталог"""
import csv, hashlib, json, sys, runpy
from pathlib import Path
from collections import Counter
if not __debug__: raise RuntimeError("Не отключайте проверки")
src,base,rev,arc,dst=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(csv.DictReader(p.open(encoding='utf8'),delimiter='\t'))
def write(name,header,values):
 with (dst/name).open('x',encoding='utf8',newline='') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n')
  w.writerow(header.split()); w.writerows(values)
def join(seq):return ','.join(map(str,seq)) or '-'
for p,h in [(arc,'e53f32e6f021e9918262635c570261c6abe83bd1089c490a468974c814bcb6ec'),
 (src/'resolve/status65.tsv','8d8c4c62ba52e169e1574776a1468a987fc3ef401efca7f6dde6bb361a577ea2'),
 (base/'frameset/index.json','bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'),
 (rev/'map.tsv','4f3b2315d2fc3f8b5771a21d45b7e55fc225917301dec48812921b16776a9d34'),
 (rev/'L1-R19.srt','155a833242497e665387974905df3c8a5b96bc4670248bb5688b124152f0f98e')]:
 assert sha(p)==h,p.name
lib=runpy.run_path(str(src/'resolve/receive.py'))
want,video=lib['inventory'](base)
assert len(json.loads((base/'frameset/index.json').read_bytes())['frame_hashes'])==16673
folder=base/'received/frames'
assert set(lib['accept'](arc,folder,want,video)['ok'])==set(want)
prev=src/'recheck'
trace=rows(prev/'trace.tsv');cards=rows(prev/'cards.tsv');ep=rows(prev/'episodes.tsv')
old=rows(src/'resolve/status65.tsv');need=rows(prev/'missing.tsv')
mapping=rows(rev/'map.tsv');back=json.loads((rev/'reverse.json').read_bytes())
assert len(old)==len(need)==65 and len(mapping)==2343 and len(trace)==len(back)==2324
for z,m in zip(old,need,strict=True):
 k=int(z['кадр']);n=z['SRT']; q=trace[int(n)-1]
 assert (n,z['кадр'],z['эпизод'])==(m['№'],m['кандидат_кадр_60fps'],m['эпизод'])
 assert (q['мс'],q['конец'],ep[int(z['эпизод'])-1]['карточки_в_обоих'])==(m['начало_мс'],m['конец_мс'],m['карточки'])
 assert want[k]==(m['SHA256_из_описи'],int(n),'65') and z['байты_SHA256']=='нет'
 z['байты_SHA256']='да'
priority={int(z['SRT']) for z in old if z['приоритет_17']=='1'}
notes=[(int(n),scene,v) for n,scene,v in csv.reader((here/'notes.tsv').open(encoding='utf8'),delimiter='\t')]
seq=[n for n,s,v in notes]
by={v[1]:k for k,v in want.items()}
assert len(seq)==len(set(seq))==len(by)==73 and set(seq)==set(by)
assert seq[:2]==[1027,2089] and set(seq[:17])==priority and set(seq[:65])=={int(z['SRT']) for z in old}
result=[];pairs=set();contexts=set()
for i,(n,scene,note) in enumerate(notes):
 k=by[n];digest=want[k][0];q=trace[n-1];u=str(n)
 assert sha(folder/('f%08d.png'%k))==digest and q['SRT']==u and note.strip()
 assert int(q['мс'])*60<=k*1000<int(q['конец'])*60
 ids=back[u];assert join(ids)==q['рабочие']
 active=[int(r['рабочая']) for r in mapping if int(r['с_мс'])*60<=k*1000<int(r['до_мс'])*60]
 assert active==[ids[0]] and mapping[ids[0]-1]['исходная']==u
 direct=[r['карточка'] for r in cards if u in r['SRT'].split(',')]
 assert join(direct)==q['карточки']
 ctx=[r for r in ep if u in r['SRT_контекст'].split(',')]
 assert join(r['эпизод'] for r in ctx)==q['контекст']
 assert join(r['эпизод'] for r in ep if r['SRT_адрес']==u)==q['эпизод']
 indirect=sorted({int(c) for r in ctx for c in r['карточки_в_обоих'].split(',') if c!='-' and c not in direct})
 pairs.update((int(c),n) for c in direct); contexts.update((c,n) for c in indirect)
 result.append(['17' if i<17 else '48' if i<65 else '8',n,k,(k*1000+30)//60,q['мс'],q['конец'],active[0],join(ids[1:]),q['эпизод'],q['контекст'],join(direct),join(indirect),scene,note,digest])
reverse=[]
for r in cards:
 c=int(r['карточка']); a=sorted({int(u) for u in r['SRT'].split(',') if u!='-'}&set(seq))
 b=sorted({int(u) for e in ep if str(c) in e['карточки_в_обоих'].split(',') for u in e['SRT_контекст'].split(',') if u!='-'}&set(seq)-set(a))
 assert a==sorted(n for j,n in pairs if j==c) and b==sorted(n for j,n in contexts if j==c)
 if a or b:reverse.append([c,r['тема'],join(a),join(b)])
assert {c for c,n in pairs|contexts}=={r[0] for r in reverse}
dst.mkdir()
write('screen.tsv','группа SRT кадр мс_округл начало конец R19_сейчас R19_позже эпизод контекст карточки только_по_эпизоду тип наблюдение_и_граница SHA256',result)
write('cards.tsv','карточка тема SRT_прямо SRT_только_по_эпизоду',reverse)
write('status65.tsv',' '.join(old[0]),[list(z.values()) for z in old])
print('PNG',len(result),'R19',len(set(r[6] for r in result)),'после',[(r[1],r[7]) for r in result if r[7]!='-'])
print(Counter(r[12] for r in result))
print('Связи / карточки напрямую',len(pairs),len({j for j,n in pairs}),'только через эпизод по паре',len(contexts),'всего карточек',len(reverse))
print('Реплик с прямой связью',len({n for j,n in pairs}),'без прямой и контекстной',sorted(set(seq)-{n for j,n in pairs|contexts}))

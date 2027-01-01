"""Связи поправок с рабочими строками, темами и контекстом. Не меняет прежние карточки."""
import csv,json,sys
from pathlib import Path
def table(path):return list(csv.DictReader(path.open(),delimiter='\t'))
d=Path(sys.argv[1]);prev=Path(sys.argv[2])
trace={int(x['SRT']):x for x in table(prev/'trace.tsv')}
cards=table(prev/'cards.tsv')
after=json.load((d/'reverse.json').open())
assert len(after)==len(trace)==2324
for n,t in trace.items():
 assert after[str(n)]==list(map(int,t['рабочие'].split(',')))
rows=[int(i['исходная'].split()[-1]) for i in table(d/'map.tsv') if i['новая_правка']=='1']
assert len(rows)==len(set(rows))==11
print('SRT','рабочие','проверки','карточки','эпизод','контекст','PNG_в_реплике','группа','роль',sep='\t')
for n in sorted(set(rows)|{1695,1696,1697,1698,1699,1700,2156}):
 t=trace[n];cs=[x['карточка'] for x in cards if str(n) in x['SRT'].split(',')]
 assert (','.join(cs) or '-')==t['карточки']
 print(n,*(t[k] for k in ['рабочие','проверки','карточки','эпизод','контекст','PNG_в_реплике']),{192:189,1133:1134,2156:2154}.get(n,1738 if 1695<=n<=1700 else n),'правка' if n in rows else 'опора',sep='\t')

"""Сколько заданий Э82 на монетах, знакомых под другим именем. python3 -B names.py [ПАПКА_ЦЕН]
Из сети берутся только списки имён месячных файлов Binance, цены не загружаются."""
import json, re, sys, urllib.request
from collections import Counter, defaultdict
from pathlib import Path
E = Path(__file__).resolve().parents[2] / 'hq15'
PAIRS = {'EOS': 'A', 'OMNI': 'NOM', 'OM': 'MANTRA', 'FXS': 'FRAX'}
words = lambda p: set((E / p).read_text().split())
used, e81, e82 = words('practice81/used.txt'), words('practice81/coins-exam.txt'), words('practice82/coins-exam.txt')
tasks = [json.loads(l) for p in sorted((E / 'practice82/e').glob('*/second.jsonl')) for l in p.read_text().splitlines()]
coin = lambda t: t['файл'].split('-')[0]

def months(sym):
    url = f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/klines/{sym}/15m/&max-keys=1000'
    return sorted(set(re.findall(r'15m-(\d{4}-\d\d)\.zip<', urllib.request.urlopen(url, timeout=40).read().decode())))

print('заданий', len(tasks), 'монет в заданиях', len({coin(t) for t in tasks}), 'номеров', len({t['id'] for t in tasks}))
old = {a + 'USDT' for a in PAIRS}
seen_files = defaultdict(set)                               # какие месяцы нового имени встречались в прежних заданиях
for p in E.rglob('*.jsonl'):
    if 'practice82' in str(p): continue
    for m in re.finditer(r'"([A-Z0-9]+USDT)-(?:15m|1h)-(\d{4}-\d\d)\.zip"', p.read_text()):
        seen_files[m[1]].add(m[2])
for a, b in PAIRS.items():
    a, b = a + 'USDT', b + 'USDT'
    ma, mb = months(a), months(b)
    mine = sorted({t['файл'][-11:-4] for t in tasks if coin(t) == a})
    print(f'{a}: заданий {sum(coin(t) == a for t in tasks)}, месяцы {mine[0]}…{mine[-1]} | контракт {ma[0]}…{ma[-1]} | {b}: {mb[0]}…{mb[-1]}, в used {b in used}, в Э81 {b in e81}, общих месяцев {sorted(set(ma) & set(mb))}, в прежних заданиях {sorted(seen_files[b])}')
group = lambda q: {'12': '02.2', '02.3': '02.3', 'график': '02.7'}.get(q, '02.4–02.6')
left = [t for t in tasks if coin(t) not in old]
print('без них', len(left), dict(Counter(group(t['вопрос']) for t in left)))
a, b = Counter(t['вопрос'] for t in tasks), Counter(t['вопрос'] for t in left)
print('по вопросам было → осталось', {q: (a[q], b[q]) for q in sorted(a)})
print('Э78-273 осталось:', any(t['id'] == 'Э78-273' for t in left))
known = {m for s in seen_files.values() for m in s}
mine = Counter(t['файл'][-11:-4] for t in tasks)
print('месяцы заданий Э82', dict(sorted(mine.items())))
print('из них месяцы, где уже были задания на других монетах:', sum(n for m, n in mine.items() if m in known), 'из', len(tasks), sorted(set(mine) & known))

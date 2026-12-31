import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
L = (H / sys.argv[1]).read_text().splitlines()
K = [l.split('\t')[1] for l in (H / sys.argv[2]).read_text().splitlines()]
G = [json.loads(l) for l in (H / sys.argv[3]).read_text().splitlines()]
t = b = n = 0
for l, k, g in zip(L, K, G, strict=True):
    if k == '-':
        continue
    n += 1
    a, why = k.split(' ', 1)
    t += int(a) == g[0]
    b += [int(a), why] == g
    if [int(a), why] != g:
        print(k, '|', g, '|', l[:150])
print('термин', t, 'с причиной', b, 'из', n)

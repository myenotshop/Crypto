"""Сравнение чтения глазами с ответом ученика на тех же шести чистых графиках."""
import json, sys
from pathlib import Path
import pupil
from survey import load

HERE = Path(__file__).resolve().parent
folder, eye = Path(sys.argv[1]), Path(sys.argv[2])
mine = {r[0]: r[1:] for r in (l.split('\t') for l in (HERE / sys.argv[3] / 'eye.tsv').read_text(encoding='utf-8').rstrip('\n').split('\n')[1:])}
same = total = 0
for n, name, t0, cut in json.loads((eye / 'picked.json').read_text()):
    rows = [r for r in load(folder / name)[0] if r[0] >= t0][:cut + 1]
    a = pupil.read(rows)
    tips, backs = ([e for e in a['log'] if e['kind'] == k] for k in ('точка хода', 'продолжение'))
    events = [e for e in a['log'] if e['kind'] in ('продолжение', 'слом')]
    got = [{1: 'рост', -1: 'снижение', 0: '-'}[a['direction']], str(tips[-1]['point']), str(backs[-1]['point']),
           str(a['guard'] and a['guard']['origin']), f"{events[-1]['kind']} {events[-1]['at']}"]
    hit = [x == y for x, y in zip(mine[str(n)], got)]
    same, total = same + sum(hit), total + len(hit)
    print(n, 'глаз', mine[str(n)][:5], 'ученик', got, 'совпало', sum(hit), 'из 5')
print('всего', same, 'из', total)

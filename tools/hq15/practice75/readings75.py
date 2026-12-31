"""Насколько название типа держится на выборе прочтения встречных свечей.  python3 -B readings75.py ПАПКА_ЦЕН ИМЯ_СЕРИИ"""
import sys
from collections import Counter
from pathlib import Path
import key75
from series75 import HERE, read, window

folder, home = Path(sys.argv[1]), HERE / sys.argv[2]
tasks, total = {t['id']: t for t in read(home / 'tasks.jsonl')}, Counter()
for k in read(home / 'expected.jsonl'):
    if 'опори' not in k['ответ']:
        continue
    w, was = window(folder, tasks[k['id']]), k['ответ']['тип']
    for how in ('и тени', 'дальше', 'любые'):
        try:
            st = key75.movekey.state(w, (how, 'закрытие'), 0, True)
        except ValueError:
            st = ('не считается', '')
        total[was, how, st[2] if st[0] == 'відкат' else st[0]] += 1
for how in ('и тени', 'дальше', 'любые'):
    for was in ('імпульсний', 'класичний'):
        print(f'{how} · было {was}:', {n: v for (a, b, n), v in total.most_common() if (a, b) == (was, how)})

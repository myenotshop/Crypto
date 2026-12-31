"""Серия 5 для слепого теста 02.1: новые фразы лектора с контекстом. Ответов не печатает.

30 случайных новых фраз (хеш, как в сериях 1-4) и до 10 фраз на каждую трудность: отрицание, самопоправка, причина.
Каждая строка: адрес, слой, целевая фраза, две предыдущие фразы.
"""
import hashlib, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / 'school103'))
from listener_g70 import cues
out, buf, a = [], '', None
for n, x, y, t in cues():
    a = a or n
    buf = (buf + ' ' + t).strip()
    if re.search(r'[.?!]$', t):
        out.append((a, n, buf))
        buf, a = '', None
TERM = r'максимум|мінімум|злам|конфірм|confirm|структурн\w+ точк|тренд|hover|lower|хавер|ловер'
ok = lambda s: re.search(TERM, s[2].lower()) and 5 <= len(s[2].split()) <= 28 and s[0] > 260
want = sorted((s for s in out if ok(s)), key=lambda s: hashlib.sha256(f'живое/{s[0]}'.encode()).hexdigest())
used = {s[0] for s in want[:120]}
WIDE = TERM + r'|бос|корекц|імпульс|свінг|накопич|розподіл'
LAYERS = {'случайная': None,
          'отрицание': r'\bне\b|\bні\b|немає|ніяк\w*|\bбез\b',
          'самопоправка': r'\bсорі\b|вірніше|точніше|перепрошую|вибач|\bне [^,.]{1,30}, а \b|\bтобто ні\b|\bой\b|\bа ні\b|, ні, |помилився|неправильно сказав|не так сказав',
          'причина': r'тому що|\bбо\b|так як|через те|оскільки'}
picked, rows = set(), []
for layer, pattern in LAYERS.items():
    if pattern is None:
        pool = want[120:]
    else:                                                    # отрицание: только фразы со словами терминов; самопоправок в Л1 мало, берутся все; причина: широкий список слов
        base = want[150:] if layer == 'отрицание' else [x for x in out if 5 <= len(x[2].split()) <= 40 and x[0] > 260 and (layer == 'самопоправка' or re.search(WIDE, x[2].lower()))]
        pool = sorted((x for x in base if re.search(pattern, x[2].lower())), key=lambda x: hashlib.sha256(f'слой/{layer}/{x[0]}'.encode()).hexdigest())
    take = [s for s in pool if s[0] not in used and s[0] not in picked][:30 if pattern is None else 10]
    picked |= {s[0] for s in take}
    for s in take:
        i = out.index(s)
        rows.append((f'{s[0]}-{s[1]}', layer, s[2], ' '.join(x[2] for x in out[max(0, i - 2):i])))
print(len(out), len(want), {k: sum(r[1] == k for r in rows) for k in LAYERS}, file=sys.stderr)
rows.sort(key=lambda r: hashlib.sha256(f'порядок/{r[0]}'.encode()).hexdigest())
for r in rows:
    print('\t'.join(r))

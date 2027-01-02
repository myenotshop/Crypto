"""python3 -B receipt.py ПАПКА_PNG missing.tsv status65.tsv — приём 73 кадров. Картинки в репозиторий не кладём."""
import csv, glob, hashlib, json, subprocess, sys
from pathlib import Path
from PIL import Image
root = Path(__file__).resolve().parents[4]; d = Path(sys.argv[1]); T = lambda f: list(csv.DictReader(open(f), delimiter='\t'))
ix, old, st = T(d / 'index.tsv'), {r['№']: r for r in T(sys.argv[2])}, {r['SRT']: r for r in T(sys.argv[3])}
ms = lambda s: (lambda h, m, x: int(h) * 3600000 + int(m) * 60000 + int(x.split(',')[0]) * 1000 + int(x.split(',')[1]))(*s.split(':'))
cue = {b.split('\n')[0]: [ms(x) for x in b.split('\n')[1].split(' --> ')] for b in (root / 'курс-транскрипции/1. Лекція Структура ринку.srt').read_text().strip().split('\n\n')}
shown = set()
for f in glob.glob(str(root / 'учебная-база/видео-разборы/v2/parts/*/*.json')):
    for rec in json.load(open(f)):
        for w in ('Claude Code', 'Codex'):
            if rec.get(w): shown |= {(w, *q) if isinstance(q, list) else (w, q) for q in rec[w]['shown']}
n = dict(файлов=len(list(d.glob('*.png'))), строк=len(ix), sha_по_index=0, sha_и_адрес_по_старой_описи=0, адрес_по_status65=0, внутри_реплики=0, размер=set(), без_старого_хеша=[], середина_макс=0, в_журнале_с_тем_же_хешем=0)
H = {}
for q in shown:
    for v in q[2:]:
        if isinstance(v, str) and len(v) == 64: H.setdefault(q[1], set()).add(v)
for r in ix:
    b = (d / r['filename']).read_bytes(); h = hashlib.sha256(b).hexdigest(); k = int(r['frame'])
    n['sha_по_index'] += h == r['sha256'] and r['filename'] == f'f{k:08}.png'
    o = old.get(r['SRT'])
    if o: n['sha_и_адрес_по_старой_описи'] += h == o['SHA256_из_описи'] and int(o['кандидат_кадр_60fps']) == k
    else: n['без_старого_хеша'].append(int(r['SRT']))
    n['адрес_по_status65'] += r['SRT'] in st and int(st[r['SRT']]['кадр']) == k
    a, z = cue[r['SRT']]; n['внутри_реплики'] += a <= k / .06 <= z; n['середина_макс'] = max(n['середина_макс'], abs(k - (a + z) * .03))
    n['в_журнале_с_тем_же_хешем'] += h in H.get(k, ()); n['размер'].add(Image.open(d / r['filename']).size)
n['середина_макс'] = round(n['середина_макс'], 2); print('\n'.join(f'{k}: {v}' for k, v in n.items()))

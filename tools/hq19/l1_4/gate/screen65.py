"""Свидетельства экрана для адресов missing.tsv из журналов двух просмотров (учебная-база/видео-разборы/v2): python3 -B screen65.py missing.tsv screen65.tsv [№ …]
A — Claude Code, B — Codex. Это записи тех, кто видел кадры, а не сами кадры. Берутся только описания увеличенных кадров; пересказ речи отброшен.
внутри — увеличенный кадр попадает в реплику; до и после — ближайшие описанные увеличенные кадры соседних секунд."""
import csv, glob, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4] / 'учебная-база/видео-разборы/v2'
M = list(csv.DictReader(open(sys.argv[1]), delimiter='\t'))
seg = {t: sorted((x[w] for p in glob.glob(str(ROOT / 'parts/*/*.json')) for x in json.load(open(p)) if x.get(w)), key=lambda s: s['first']) for w, t in (('Claude Code', 'A'), ('Codex', 'B'))}

def notes(s):
    """Кадр -> текст от его упоминания до следующего кадра. Таблица догадок «Связи SRT → кадр» и список реплик не нужны."""
    t = re.split(r'Связи SRT', s['observations'])[0]
    zoom, at = set(s['zoom']), []
    for m in re.finditer(r'(?<![\d.,:])(\d{3,6})(?![\d:]|[.,]\d)', t):
        if int(m[1]) in zoom: at.append((m.start(), int(m[1])))
    out = {}
    for i, (p, f) in enumerate(at):
        q = max(t.rfind('\n', 0, p), t.rfind('. ', 0, p) + 1, 0); e = len(t)
        for p2, f2 in at[i + 1:]:
            if f2 != f: e = max(t.rfind('\n', 0, p2), t.rfind('. ', 0, p2) + 1, p + 6); break
        x = re.sub(r'\s+', ' ', t[q:e]).strip(' -*;')
        if len(x) > len(out.get(f, '')): out[f] = x
    return out
LOG = {t: {} for t in 'AB'}
for t in 'AB':
    for s in seg[t]:
        for f, x in notes(s).items():
            if len(x) > 60 and len(x) > len(LOG[t].get(f, '')): LOG[t][f] = x
out = []
for r in M:
    n, a, z = int(r['№']), int(r['начало_мс']), int(r['конец_мс']); lo, hi = a * .06, z * .06; row = {'№': n, 'мс': f'{a}-{z}'}
    for t in 'AB':
        shown = {f[0] for s in seg[t] if s['first'] <= hi and s['last'] >= lo for f in s['shown']}; K = sorted(LOG[t])
        ins = [f for f in K if lo <= f < hi]; b = max((f for f in K if f < lo), default=None); c = min((f for f in K if f >= hi), default=None)
        sec = lambda f, e: f'{abs(f - e) / 60:.1f} с'
        row |= {t + '_показано_кадров_внутри': sum(lo <= f < hi for f in shown), t + '_внутри': ' ‖ '.join(f'{f}: {LOG[t][f]}' for f in ins) or '-',
                t + '_до': f'{b} за {sec(b, lo)}: {LOG[t][b]}' if b else '-', t + '_после': f'{c} через {sec(c, hi)}: {LOG[t][c]}' if c else '-'}
    both = row['A_внутри'] != '-', row['B_внутри'] != '-'
    row['вывод'] = 'внутри, обе' if all(both) else 'внутри, одна' if any(both) else 'только соседние'
    out.append(row)
if len(sys.argv) > 3:
    for r in out:
        if str(r['№']) in sys.argv[3:]:
            print('\n##', r['№'], r['вывод'], '| показано', r['A_показано_кадров_внутри'], r['B_показано_кадров_внутри'])
            for k in ('A_внутри', 'B_внутри') if r['вывод'] != 'только соседние' else ('A_до', 'A_после', 'B_до', 'B_после'): print(' ', k, r[k][:700])
else:
    with open(sys.argv[2], 'w', newline='') as f:
        w = csv.DictWriter(f, list(out[0]), delimiter='\t', lineterminator='\n'); w.writeheader(); w.writerows(out)
from collections import Counter
print('\n', Counter(r['вывод'] for r in out)); print({v: [r['№'] for r in out if r['вывод'] == v] for v in ('внутри, обе', 'внутри, одна', 'только соседние')})
print('показаны кадры внутри обеим:', sum(r['A_показано_кадров_внутри'] > 0 < r['B_показано_кадров_внутри'] for r in out))

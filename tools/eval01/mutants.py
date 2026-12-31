"""Портит seen.py по одному месту. Каждую порчу тесты обязаны поймать."""
import subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).parent
M = [("r['a'] < b and a < r['b']: (seen", "r['a'] <= b and a < r['b']: (seen"), ("r['a'] < b and a < r['b']: (seen", "r['a'] < b and a <= r['b']: (seen"),
 ("r['a'] < b and a < r['b']: (seen", "r['a'] <= a and b <= r['b']: (seen"), ("if has(r, c) else other).append((r, None))\n        elif has", "if True else other).append((r, None))\n        elif has"),
 ("r['coins'] is None or c in", "c in (r['coins'] or ()) or c in"), ("if a >= asof:", "if a > asof:"), ("if a >= asof:", "if b > asof:"), ("future=b > asof", "future=b >= asof"),
 ("future=b > asof", "future=a > asof"), ("clean=False", "clean=not seen"), ("< NEAR_DAYS", "<= NEAR_DAYS"), ("elif near and near[0]", "elif near and not vague and near[0]"), ("elif vague: verdict = 'воз", "elif False: verdict = 'воз"),
 ("elif other: verdict", "elif False: verdict"), ("if a >= b: raise ValueError('Конец", "if a > b: raise ValueError('Конец"), ("seen.sort(key", "sorted(seen, key"), ("near.sort(key", "sorted(near, key"),
 ("(a - r['b'] if r['b'] <= a else r['a'] - b)", "(r['a'] - b if r['b'] <= a else a - r['b'])"), ("/ 86400))", "/ 3600))"), ("(not r['a'] or r['a'] < b)", "True"), ("(not r['b'] or a < r['b'])", "True"),
 ("if open_hit: (vague", "if not open_hit: (vague"), ("if r['id'] in ids:", "if False:"), ("if r['level'] not in LEVELS:", "if False:"), ("if not r['source'] or not r['symbols']:", "if not r['symbols']:"),
 ("if not r['source'] or not r['symbols']:", "if not r['source']:"), ("r['a'] >= r['b']: raise", "r['a'] > r['b']: raise"), ("r['a'] >= r['b']: raise", "False: raise"), ("return re.sub(r'^(1000000", "return s or re.sub(r'^(1000000"),
 ("(?=[A-Z]{2})", ""), ("len(s) > 4 and s[-4:]", "s[-4:]"), ("('USDT', 'USDC')", "('USDT',)"), ("raise ValueError(f'Напиши", "s = s[:-3] or str(f'Напиши"), ("max(p['a'], q['a'])", "min(p['a'], q['a'])"),
 ("min(p['b'], q['b'])", "max(p['b'], q['b'])"), ("p['coins'] & q['coins']", "p['coins'] | q['coins']"), ("gap = max(0,", "gap = min(0,"), ("if q['coins'] is None else p['coins'] &", "if False else p['coins'] &"),
 ("q['coins'] if p['coins'] is None else", "q['coins'] if False else"), ("if res['verdict'] != 'видели': out", "if res['verdict'] == 'видели': out"), ("if res['future']: out", "if False: out"),
 ("'цена': 'Ц'", "'цена': 'И'"), ("r'\\.P$'", "r'XX$'"), (".replace('-', '')", ""), (".replace('/', '')", ""), ("[A-Z0-9]+', s): raise", ".*', s): raise"), (".upper())", ")"),
 ("LEVELS.index(x[0]['level'])", "-LEVELS.index(x[0]['level'])"), ("replace(tzinfo=UTC)", "replace(tzinfo=dt.timezone(dt.timedelta(hours=2)))"), ("f'{y + 1}-01-01'", "f'{y}-12-31'"), ("lists[s[1:]] if s[0]", "s[1:].split() if s[0]")]
src = (HERE / 'seen.py').read_text(encoding='utf8')

def run(m):
    old, new = m
    if src.count(old) != 1: return 'нет места' if old not in src else 'место не одно', m
    with tempfile.TemporaryDirectory() as d:
        for f in ('test_seen.py', 'registry.csv', 'lists.json'): shutil.copy(HERE / f, d)
        (Path(d) / 'seen.py').write_text(src.replace(old, new), encoding='utf8')
        r = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-q', 'test_seen'], cwd=d, capture_output=True, timeout=60)
    return ('поймана' if r.returncode else 'ПРОПУЩЕНА'), m

with ThreadPoolExecutor(4) as p: res = list(p.map(run, M))
for k, m in res:
    if k != 'поймана': print(k, m)
print(sum(k == 'поймана' for k, _ in res), 'из', len(M))

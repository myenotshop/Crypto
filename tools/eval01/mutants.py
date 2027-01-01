"""Портит seen.py по одному месту. Каждую порчу тесты обязаны поймать."""
import subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).parent
M = [("(not x or x < b)", "(not x or x <= b)"), ("a < (y or asof)\n", "a <= (y or asof)\n"), ("(not x or x < b)", "(x and x < b)"), ("a < (y or asof)\n", "a < (y or b)\n"), ("a < (y or asof)\n", "True\n"),
 ("(seen if known and has(r, c)", "(seen if has(r, c)"), ("vague if has(r, c) else other", "other"), ("else other if known else []", "else other"), ("elif has(r, c): near", "else: near"),
 ("return r['coins'] is None or any(", "return r['coins'] is not None and any("), ("| MAYBE.keys()) & r", ") & r"), ("| MAYBE.get(c, set()) |", "|"), ("or x in MAYBE.get(y, ())", ""), ("x == y or y in MAYBE.get(x, ())", "x == y"), ("if s in OTHER: return s", "if False: return s"), ("'1000000BOB', ", ""), ("'NEIROETH', ", ""), (", 'PUMPBTC'", ""),
 ("if not named and c not in OTHER and any(", "if c not in OTHER and any("), ("if not named and c not in OTHER and any(", "if False and any("), ("len(c) > len(q) + 1", "len(c) > len(q)"), ("and known(c[:-len(q)])", ""), ("'POLY': 'POLYX', ", ""), ("'LUNA': {'LUNC', 'LUNA2'}", "'LUNA': {'LUNC'}"), ("'LUNA': {'LUNC', 'LUNA2'}", "'LUNA': {'LUNA2'}"), ("'EOS': 'A', ", ""), ("elif a >= asof: verdict", "elif a > asof: verdict"), ("elif a >= asof: verdict", "elif b > asof: verdict"), ("if a < now else", "if a <= now else"), ("if a < now else", "if False else"),
 ("future=b > asof", "future=b >= asof"), ("future=b > asof", "future=a > asof"), ("clean=False", "clean=not seen"), ("if seen: verdict = 'видели'\n    elif a >= asof", "if seen and a < asof: verdict = 'видели'\n    elif a >= asof"),
 ("elif vague: verdict", "elif vague and not near: verdict"), ("elif vague: verdict", "elif False: verdict"), ("< NEAR_DAYS", "<= NEAR_DAYS"), ("elif other: verdict", "elif False: verdict"),
 ("if a >= b: raise ValueError('Конец", "if a > b: raise ValueError('Конец"), ("seen.sort(key", "sorted(seen, key"), ("near.sort(key", "sorted(near, key"), ("if a >= (y or asof) else x - b", "if x is None else x - b"), ("/ 86400", "/ 3600"),
 ("if r['id'] in ids:", "if False:"), ("if r['level'] not in LEVELS:", "if False:"), ("if not isinstance(names, list) or not names:", "if not names:"), ("if not isinstance(names, list) or not names:", "if not isinstance(names, list):"),
 ("if not r['source'].strip():", "if not r['source']:"), ("r['a'] >= r['b']: raise", "r['a'] > r['b']: raise"), ("r['a'] >= r['b']: raise", "False: raise"), ("if x) > when(asof)", "if x) > when('2100-01-01')"), ("(r['a'], r['b'], when('0001", "(r['b'], when('0001"),
 ("return RENAMED.get(s, s)", "return s"), ("(?=[A-Z])", ""), ("(?=[A-Z])", "(?=[A-Z]{2})"), ("|1M)", ")"), ("('USDT', 'USDC', 'PERP')", "('USDT', 'USDC')"), ("('USDT', 'USDC', 'PERP')", "('PERP',)"), ("if len(s) > 4 and s[-4:] in ('USDT', 'USDC'): s", "if s[-4:] in ('USDT', 'USDC'): s"),
 ("s[-4:] in ('USDT', 'USDC'): s", "s[-4:] in ('USDT',): s"), ("s.endswith('USD'): raise", "False: raise"), ("if not m: raise", "if False: raise"), ("if m[2]: return plain(s)", "if False: return plain(s)"), ("(?:\\.P)?', s)", "', s)"), ("[/-](USDT|USDC))?", "[/-](USDT))?"),
 ("s = str(s).strip().upper()", "s = str(s).strip()"), ("fullmatch(r'[A-Z0-9]+', s)", "match(r'', s)"), ("max(p['a'], q['a']), min", "min(p['a'], q['a']), min"), ("min(p['b'], q['b'])", "max(p['b'], q['b'])"), ("if has(q, c)} |", "} |"), ("| {c for c in q['coins'] if has(p, c)}", ""), ("{c for c in p['coins'] if has(q, c)} |", ""),
 ("if q['coins'] is None else {c for", "if False else {c for"), ("q['coins'] if p['coins'] is None else", "q['coins'] if False else"), ("(p['a'], q['b']), (q['a'], p['b'])", "(p['a'], q['b']),"), ("(p['a'], q['b']), (q['a'], p['b'])", "(q['a'], p['b']),"), ("s >= e]", "s > e]"), ("out['maybe'] = True", "out['maybe'] = False"),
 ("if i not in by:", "if False:"), ("if res['verdict'] not in ('видели', 'ещё не наступило'): out", "if res['verdict'] == 'видели': out"), ("elif res['future']: out", "elif False: out"), ("== 'реестр устарел': out", "== '': out"), ("if not res['named']:", "if False:"), ("known = lambda c: any(r['coins'] and", "known = lambda c: any(not r['coins'] or"),
 ("if len(res[key]) > n:", "if len(res[key]) >= n:"), ("if len(res[key]) > n:", "if False:"), ("math.floor(gap * 10) / 10", "gap"), ("if r['start'] and r['end'] else ' · гр", "if True else ' · гр"), ("'цена': 'Ц'", "'цена': 'И'"), (", 'неизвестно': '?'}", "}"), ("min([2020] +", "max([2020] +"),
 ("LEVELS.index(x[0]['level'])", "-LEVELS.index(x[0]['level'])"), ("replace(tzinfo=UTC)", "replace(tzinfo=dt.timezone(dt.timedelta(hours=2)))"), ("f'{y + 1}-01-01'", "f'{y}-12-31'"), ("lists.get(s[1:]) if s[:1] == '@'", "lists.get('m') if s[:1] == '@'")]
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

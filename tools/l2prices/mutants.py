"""python3 mutants.py — портит prices.py по одной правке, тесты обязаны упасть. Без сети, меньше минуты."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = [("root(symbol).encode", "symbol[:-4].encode"), ("root(symbol).encode", "seen.plain(symbol[:-4]).encode"), ("if share < width:", "if share < .33:"), ("share -= width", "share -= 0"),
     ("GAP = 3, .05, dt.timedelta(days=30)", "GAP = 3, .05, dt.timedelta(days=5)"), ("or not seen.has(r, c)", ""), ("r['level'] == 'неизвестно' or ", ""),
     ("x < b + GAP", "x < b"), ("a - GAP < y", "a < y"), ("x < b + GAP", "x <= b + GAP"), ("a - GAP < y", "a - GAP <= y"), ("r['b'] or asof", "r['b'] or r['a']"),
     ("(x is None or x < b) and a < y", "True"), ("hard.append", "soft.append"), ("soft.append", "hard.append"), ("lines[headed:]", "lines[1:]"), ("headed = not lines", "headed = lines"),
     ("h is None or ", "h is not None and "), ("h[1:5] != want", "h[1:4] != want[:3]"), ("h[1:5] != want", "h[2:5] != want[1:]"), ("max(r[2] for r in g)", "g[0][2]"), ("min(r[3] for r in g)", "g[0][3]"),
     (" or abs(h[5] - sum(r[5] for r in g)) > 3", ""), ("return not any(r[5] for r in real.values())", "return True"), ("for x in r[:5])", "for x in r[:4])"), ("for x in r[:5])", "for x in r)"),
     ("name != 'учёба' and", "name == 'экзамен' and"), ("len(reason.split()) < 2", "not reason"), ("if name not in PARTS:", "if False:"), ("if e.code == 'network':", "if False:"), (" or got[11]:", ":"), ("got[10] != r['отпечаток'] or ", ""), ("if r['часть'] == name and not r['не берём']]", "if r['часть'] == name]"), ("!= born", "!= 1"), ("== born:", "== 1:"), ("or listed % C.HOUR == 0 ", ""), ("a <= int(", "0 <= int("), ("[0]) <= b]", "[0])]"), ("check['listed']) else", "None) else"),
     ("    folder.mkdir()", "    folder.mkdir(exist_ok=True)"),
     ("'2022-09', '2023-05'", "'2022-08', '2023-05'"), ("'2022-09', '2023-05'", "'2022-09', '2023-06'"), ("'2024-06', '2024-11'", "'2024-06', '2024-12'"), ("'USDCUSDT'}", "'USDCUSDT', 'GMXUSDT'}")]


def test(folder):
    return subprocess.run([sys.executable, '-B', '-m', 'unittest', 'test_prices'], cwd=folder / 'l2prices', capture_output=True).returncode == 0


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    for d in ('l2prices', 'data01', 'eval01'):
        shutil.copytree(HERE.parent / d, t / d, ignore=shutil.ignore_patterns('__pycache__', 'blind', 'img'))
    f, text, missed = t / 'l2prices/prices.py', (HERE / 'prices.py').read_text(encoding='utf8'), []
    if not test(t):
        raise SystemExit('Целый код не проходит тесты.')
    for a, b in M:
        assert a in text, a
        f.write_text(text.replace(a, b, 1), encoding='utf8')
        if test(t):
            missed.append((a, b))
    print('поймано', len(M) - len(missed), 'из', len(M), *missed, sep='\n' if missed else ' ')

"""python3 mutants.py НОВЫЙ_core — порчи только новых строк 82a6f971. Ловят тесты Людочки, а если рядом лежит test_data01_extra.py, то и он. Около минуты."""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src = Path(sys.argv[1]); C, B = 'candles.py', 'backtest.js'
M = [(C, *x) for x in [
 ("if type(x) not in (int, float, Decimal):", "if False:"), ("math.isfinite(value) and (value != 0 or x == 0)", "math.isfinite(value)"), ("math.isfinite(value) and (value != 0 or x == 0)", "True"), ("except (OverflowError, ValueError):\n        return False\n    return math", "except ZeroDivisionError:\n        return False\n    return math"),
 ("len(bar) != 7:", "len(bar) < 7:"), ("if type(t) is not int or t % size:\n            raise Refused('grid', t)\n        if not start <= t < end:\n            raise Refused('outside', t)\n        if last is not None and t < last[0]", "if t % size:\n            raise Refused('grid', t)\n        if not start <= t < end:\n            raise Refused('outside', t)\n        if last is not None and t < last[0]"),
 ("if not start <= t < end:\n            raise Refused('outside', t)", "if not start <= t <= end:\n            raise Refused('outside', t)"), ("if not start <= t < end:\n            raise Refused('outside', t)", "if not t < end:\n            raise Refused('outside', t)"), ("if last is not None and t < last[0]:", "if False:"), ("if type(close) is not int:", "if False:"),
 ("if not all(map(number, bar[1:6])):", "if False:"), ("if list(bar) != list(last):\n                raise Refused('conflict', t)", "if False:\n                raise Refused('conflict', t)"), ("if close != t + size - 1:", "if False:"), ("0 < l <=", "0 <= l <="), ("turnover >= 0):", "True):"), ("<= max(o, c) <= h", "<= max(o, c)"),
 ("for t in (listed, ended) if t is not None", "for t in (listed,) if t is not None"), ("or not number(now)", ""), ("raise Refused('window')\n    if start % size", "pass\n    if start % size"), ("raise Refused('funding_window')", "pass"), ("len(item) != 3:", "False:"), ("if type(t) is not int or type(hours) is not int:", "if type(t) is not int:"), ("if type(t) is not int or type(hours) is not int:", "if type(hours) is not int:"),
 ("if not number(rate) or not abs", "if not abs"), ("abs(float(rate)) < 1", "abs(float(rate)) <= 1"), ("not text.isascii() or ", ""), ("if type(text) is not str or '_' in text:", "if type(text) is not str:"), ("if type(text) is not str or '_' in text:", "if '_' in str(text):"),
 ("*map(decimal, r[1:5]), decimal(r[7])", "*map(float, r[1:5]), decimal(r[7])"), ("decimal(r[7])", "Decimal(float(r[7]))"), ("decimal(r[2])", "Decimal(float(r[2]))"), ("if rows and bar[0] != rows[-1][0] + MINUTE:", "if False:"), ("if duplicate:\n            count += 1\n            continue", "if duplicate:\n            count += 1"), ("MINUTE, *edge(month))", "MINUTE, 0, 9e15)"),
 ("copies[month] = count ", "copies[month] = copies.get(month, 0) + count "), ("birth(symbol, first, copies)\n    if", "birth(symbol, first)\n    if"), ("death(symbol, first, last, copies)\n", "death(symbol, first, last)\n"), ("if r[5].is_integer():", "if True:"), ("if r[5].is_integer():", "if False:"), ("rows.append([t, *map(float, bar[1:6])])", "rows.append(list(bar[:6]))")]] + [(B, *x) for x in [
 ("  delete s.ended;\n", ""), ("r.length!==6||", ""), ("!Number.isFinite(r[5])||r[5]<0", "r[5]<0"), ("||r[5]<0", ""), ("!Array.isArray(s.funding)||", ""), ("!Array.isArray(r)||r.length!==2||", ""), ("!Number.isSafeInteger(r[0])||", ""), ("!Number.isFinite(r[1])||", ""), ("Math.abs(r[1])>=1", "Math.abs(r[1])>1"), ("||i&&r[0]<=s.funding[i-1][0]", ""), ("r[0]<=s.funding", "r[0]<s.funding")]]
def run(m):
    f, old, new = m; t = (src / f).read_text(encoding='utf8')
    if t.count(old) != 1: return f'место {t.count(old)}'
    with tempfile.TemporaryDirectory() as d:
        for p in src.iterdir():
            if p.suffix in ('.py', '.js') : shutil.copy(p, d)
        shutil.copytree(src / 'seen', d + '/seen'); (Path(d) / f).write_text(t.replace(old, new), encoding='utf8')
        cmd = [sys.executable, '-B', '-m', 'unittest', '-q', '-f', 'test_data01', 'test_turnover', *(['test_data01_extra'] if (src / 'test_data01_extra.py').exists() else [])] if f == C else ['node', '--test', 'data01.test.js', 'backtest.test.js']
        if subprocess.run(cmd, cwd=d, capture_output=True, timeout=90).returncode: return 'поймана'
        return 'поймана старыми' if f == C and subprocess.run([sys.executable, '-B', '-m', 'unittest', '-q', '-f', 'test_candles'], cwd=d, capture_output=True, timeout=90).returncode else 'ПРОПУЩЕНА'
with ThreadPoolExecutor(4) as p: out = list(p.map(run, M))
for m, r in zip(M, out):
    if r != 'поймана': print(r, '·', m[0], '·', repr(m[1][:90]), '→', repr(m[2][:60]))
print('поймано', sum(r.startswith('поймана') for r in out), 'из', len(M))

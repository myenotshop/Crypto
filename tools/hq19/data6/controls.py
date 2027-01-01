"""Небольшие отрицательные контроли для новых тестов. Запуск из data6/."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

src = Path('screener/core')
for name, file, old, new in [
        ('ended', 'backtest.js', 'delete s.ended;', ''),
        ('Decimal', 'candles.py', 'return Decimal(text)', 'return float(text)'),
        ('bool', 'candles.py', '(int, float, Decimal)', '(bool, int, float, Decimal)'),
        ('M1 copies', 'candles.py', 'count += 1\n            continue', 'count += 1\n            rows.append(bar)\n            continue'),
        ('close', 'candles.py', 'if close != t + size - 1:', 'if False:'),
        ('M1 threshold', 'candles.py', 'if tail - ended < IDLE:', 'if tail - ended <= IDLE:'),
        ('rate bool', 'candles.py', 'if type(t) is not int or type(hours) is not int:', 'if type(t) is not int:')]:
    with tempfile.TemporaryDirectory() as d:
        for item in ['backtest.js', 'data01.test.js', 'trade.js', 'market.js', 'candles.py', 'test_data01.py']:
            shutil.copy(src / item, d)
        target = Path(d) / file
        code = target.read_text(encoding='utf8')
        assert code.count(old) == 1
        target.write_text(code.replace(old, new), encoding='utf8')
        cmd = ['node', '--test', 'data01.test.js'] if file.endswith('js') else [sys.executable, '-m', 'unittest', 'test_data01']
        r = subprocess.run(cmd, cwd=d, capture_output=True, text=True)
        assert r.returncode != 0 and ('AssertionError' in r.stdout + r.stderr or (name == 'M1 threshold' and 'candles.Refused: end_unproven' in r.stderr)) and 'SyntaxError' not in r.stdout + r.stderr, (name, r)
        print(name, 'detected')

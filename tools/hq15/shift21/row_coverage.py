"""Offline controls for per-row admission, before issuing a batch."""
import io, contextlib, runpy
from pathlib import Path

if not __debug__:
    raise RuntimeError("assertions required")
with contextlib.redirect_stdout(io.StringIO()):
    x = runpy.run_path(str(Path(__file__).with_name("exceptions.py")))
from bundle import Incomplete

rows = x["rows"]
assert len(rows) == 30
counts = [0] * 10
for row, saved in zip(rows, x['sealed'], strict=True):
    assert len(row) == 10 and x['m']['strict'](x['issue'](row), saved)
    for i in range(len(row)):
        changed = row[:i] + (row[i] + '!',) + row[i+1:]
        assert changed not in rows
        try:
            x['issue'](changed)
        except Incomplete:
            counts[i] += 1
        else:
            raise AssertionError((row[0], i))
assert counts == [30] * 10
print('exact single-row reissues', len(rows))
print('unregistered row changes refused by field', *counts, 'total', sum(counts))

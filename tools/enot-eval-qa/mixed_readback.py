"""Read-only comparison after setup in a new temporary synthetic profile.
Run with python -I -B mixed_readback.py A/tools/enot-eval B/tools/enot-eval.
A and B must be reviewed copies. No user profile is opened.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

WORKER = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from case_desktop import Episodes,inventory
from unittest.mock import patch
root = Path(sys.argv[2])
store = Episodes(root)
job, cases = sys.argv[3], json.loads(sys.argv[4])
if job == "create":
    for final in (False,True):
        name = store.new()
        pin = store.read(name)[0]
        result = store.reveal(name,expected_pin=pin) if final else None
        cases.append([name,pin,result])
    print(json.dumps(cases))
else:
    before = inventory(root)
    reasons = []
    for name,pin,result in cases:
        if job == "same":
            assert store.read(name)[:2] == (pin,result)
        else:
            with patch("case_desktop.case.reveal",side_effect=AssertionError("future reached")):
                for action in (lambda:store.read(name), lambda:store.reveal(name,expected_pin=pin)):
                    try:
                        action()
                    except ValueError as exc:
                        reasons.append(str(exc))
                    else:
                        raise AssertionError("foreign record accepted")
        assert before == inventory(root)
    print(json.dumps([before,reasons]))
"""


def exercise(a,b):
    with TemporaryDirectory() as root:
        def run(path,job,cases):
            args = [sys.executable,"-I","-B","-c",WORKER,str(path),root,job,json.dumps(cases)]
            return json.loads(subprocess.check_output(args,text=True))
        left = run(a,"create",[])
        right = run(b,"create",[])
        rows = [run(a,"same",left),run(b,"same",right),run(a,"foreign",right),
                run(b,"foreign",left),run(a,"same",left),run(b,"same",right)]
        assert len({r[0] for r in rows}) == 1
        assert [len(r[1]) for r in rows] == [0,0,4,4,0,0]
        print("Four originals reopened, eight cross-version refusals, unchanged inventory")
        print(rows[2][1],rows[3][1])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    exercise(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))

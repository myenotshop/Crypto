"""После фиксации своего вывода: границы строк против prepare.py Штаба ef84c462. python3 compare_hq.py <папка кода Штаба> <репозиторий>"""
import sys, json, subprocess
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), sys.argv[1]]
import receipt as R, prepare as Q
asks = json.loads((H / "data/asks.json").read_text()); same = diff = 0
for lec, b in (("HM-V1", "45d0ac0def60d0c09432429e7ca7e7dc8a0949a3"), ("HM-V2", "ca01d1a6ee04aa5d94672d2297af41f8aed83d9a")):
    d = subprocess.run(["git", "-C", sys.argv[2], "cat-file", "blob", b], capture_output=True, check=True).stdout; I = Q.Index.build(d, b)
    for i, v in asks.items():
        if i.startswith(lec + "-"):
            a, z = max(v["ranges"], key=lambda r: r[1]); lo, hi, _ = R.fragment(d, a, z)
            if (lo, hi) == (I.cues[a - 1].line, I.cues[z - 1].last): same += 1
            else: diff += 1
print(json.dumps(dict(same=same, diff=diff)))

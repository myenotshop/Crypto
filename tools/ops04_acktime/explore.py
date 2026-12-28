"""Вне плана, поисково: короче ли переход, если запись «до» заявляет раннее чтение. python3 -I explore.py"""
import json, random
from pathlib import Path
from statistics import median
D = Path(__file__).resolve().parent / "data"; T = json.loads((D / "transitions.json").read_text()); P = json.loads((D / "prereading.json").read_text())
T = [x for x in T if x["t2"] - x["t1"] <= 443]
F = dict(tail=lambda x: x["t2"] - x["itog"], accept=lambda x: x["itog"] - x["t1"], total=lambda x: x["t2"] - x["t1"])
Y = [x for x in T if x["next"] in P["yes"]]; N = [x for x in T if x["next"] in P["silent"]]; out = dict(n_yes=len(Y), n_silent=len(N))
for k, f in F.items():
    a, b = [f(x) for x in Y], [f(x) for x in N]; d = median(a) - median(b); z = a + b; rng = random.Random(11); m = 10000
    c = sum(abs(median(s[:len(a)]) - median(s[len(a):])) >= abs(d) for s in (rng.sample(z, len(z)) for _ in range(m)))
    out[k] = dict(yes=median(a), silent=median(b), diff=d, perm_p=round((c + 1) / (m + 1), 3))
out["tail_parts_median"] = dict(itog_to_branch=median(x["commit_next"] - x["itog"] for x in T), branch_to_do=median(x["do_next"] - x["commit_next"] for x in T), do_to_ask=median(x["t2"] - x["do_next"] for x in T))
s = json.dumps(out, ensure_ascii=False, indent=1) + "\n"; (D / "explore.json").write_text(s); print(s)

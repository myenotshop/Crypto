"""A1. Count the full set eligible at confirmation, including no subsequent retest."""

import subprocess, json
from pathlib import Path
from fetch import acquire, coins, ThreadPoolExecutor
from run import stamp, M, features, load
from reduce import reduce, cache
import pandas as pd, sys

script = """const A=require(process.argv[1]),rows=require('./m15.json'),list=[];
for (const [s,r] of Object.entries(rows))for(const x of A.detect(r)){
 if(x.confirm>=Date.UTC(2025,2,1)&&x.confirm<Date.UTC(2025,5,1)&&x.fvg&&!x.early)
 list.push([s,x.confirm,x.side,x.code])}
 console.log(JSON.stringify(list))"""
path = Path(sys.argv[1] if len(sys.argv) > 1 else "../../a1") / "detect.js"
cases = json.loads(subprocess.check_output(["node", "-e", script, str(path.resolve())]))
print("full A1", len(cases), flush=True)
tasks = set()
for s, t, d, code in cases:
    for k, lags in [("metrics", [5, 10, 20, 25]), ("aggTrades", [1])]:
        for delta in lags:
            day = stamp(t - delta * M)[:10]
            if day < "2025-05":
                tasks.add((s, k, day))
with ThreadPoolExecutor(3) as pool:
    assert all(pool.map(acquire, sorted(tasks)))
for s, k, day in tasks:
    p = cache / f"{s}USDT-{k}-{day}.zip"
    if k == "aggTrades" and not Path("minutes/" + p.stem + ".npz").exists():
        reduce(p)
rows = []
for s in coins:
    x, z, oi = load(s, 5)
    for sym, t, d, code in cases:
        if s == sym:
            rows.append(
                dict(
                    symbol=s,
                    code=code,
                    **features(x, z, oi, int((t - x[0, 0]) // M), d),
                )
            )
a = pd.DataFrame(rows)
a["all3"] = a.tape * a.CVD * a.OI
a.to_csv("cohort.csv", index=False)
for k in ["side", "tape", "CVD", "OI", "all3"]:
    print(k, a[a[k] != 0].code.value_counts().to_dict())

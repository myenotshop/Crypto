import sys, json, hashlib, subprocess
from pathlib import Path
import numpy as np, pandas as pd
from fetch import coins, cache, acquire
from concurrent.futures import ThreadPoolExecutor


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verified(p):
    assert digest(p) == Path(str(p) + ".CHECKSUM").read_text().split()[0], p
    return p


if __name__ == "__main__":
    a1 = Path(sys.argv[1] if len(sys.argv) > 1 else "../../a1")
    refs = {n: h for n, h, _ in json.loads((a1 / "manifest.json").read_text())}
    m15 = {}
    for s in coins:
        monthly = []
        for m in range(2, 6):
            p = cache / f"{s}USDT-1m-2025-{m:02}.zip"
            assert digest(verified(p)) == refs[p.name]
            a = pd.read_csv(p)
            assert (a.close_time - a.open_time == 59999).all()
            monthly.append(
                a[
                    [
                        "open_time",
                        "open",
                        "high",
                        "low",
                        "close",
                        "quote_volume",
                        "taker_buy_quote_volume",
                    ]
                ].values
            )
        x = np.vstack(monthly)
        assert (
            np.isfinite(x).all()
            and (np.diff(x[:, 0]) == 60000).all()
            and (x[:, 5] >= x[:, 6]).all()
            and (x[:, 6] >= 0).all()
        )
        np.save(s + ".npy", x)
        b = x.reshape(-1, 15, 7)
        m15[s] = np.column_stack(
            (
                b[:, 0, 0],
                b[:, 0, 1],
                b[:, :, 2].max(1),
                b[:, :, 3].min(1),
                b[:, -1, 4],
                b[:, :, 5].sum(1),
            )
        ).tolist()
    Path("m15.json").write_text(json.dumps(m15))
    script = """const fs=require('fs'),A=require(process.argv[1]),cases=[];
 for(const [s,rows] of Object.entries(JSON.parse(fs.readFileSync('m15.json'))))
 for(const x of A.detect(rows))if(x.at>=Date.UTC(2025,2,1)&&x.at<Date.UTC(2025,5,1)&&x.code!=='pending'&&x.test)
 cases.push([s,x.confirm,x.side,x.test,x.code]);
 console.log(JSON.stringify(cases))"""
    cases = json.loads(
        subprocess.check_output(
            ["node", "-e", script, str((a1 / "detect.js").resolve())]
        )
    )
    Path("cases.json").write_text(json.dumps(cases))
    assert len(cases) == 21 and sum(x[4] == "reaction" for x in cases) == 13
    jobs = set()
    for s, t, side, test, code in cases:
        for k in ("metrics", "aggTrades"):
            for shift in ([5, 20] if k == "metrics" else [1]):
                d = pd.Timestamp(t - 60000 * shift, unit="ms", tz="UTC").strftime(
                    "%Y-%m-%d"
                )
                if d < "2025-05":
                    jobs.add((s, k, d))
    print("A1", len(cases), "extra files", len(jobs), flush=True)
    with ThreadPoolExecutor(3) as pool:
        assert all(pool.map(acquire, sorted(jobs)))

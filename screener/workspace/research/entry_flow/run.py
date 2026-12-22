"""SCR-004. Execute in entry_flow, after prepare and reduce. All times UTC."""

from prepare import verified, digest
from fetch import cache, coins
import numpy as np, pandas as pd, json, sys
from pathlib import Path

M = 60000


def stamp(t):
    return pd.Timestamp(int(t), unit="ms", tz="UTC").strftime("%Y-%m-%d %H:%M")


def load(s, month):
    x = np.load(s + ".npy" if month == 5 else s + "06.npy")
    tag = "2025-06-"
    start = int(x[0, 0])
    z = np.full_like(x, np.nan)
    oi = {}
    for p in sorted(cache.glob(s + "USDT-metrics-*.zip")):
        if (tag in p.name) != (month == 6):
            continue
        df = pd.read_csv(verified(p))
        assert (df.symbol == s + "USDT").all()
        for k, v in zip(pd.to_datetime(df.create_time, utc=True), df.sum_open_interest):
            t = k.value // 1000000
            assert t not in oi and t % (5 * M) == 0
            if np.isfinite(v) and v > 0:
                oi[t] = v
    for p in sorted(cache.glob(s + "USDT-aggTrades-*.zip")):
        if (tag in p.name) != (month == 6):
            continue
        with np.load("minutes/" + p.stem + ".npz") as f:
            assert f["sha"] == digest(verified(p)) and not f["gaps"]
            i = (int(f["start"]) - start) // M
            assert x[i, 0] == f["start"]
            z[i : i + 1440] = f["z"]
    return x, z, oi


def features(x, z, oi, i, d):
    t = int(x[i, 0])
    a = z[i - 1]
    assert a[3] > 0 and x[i - 1, 0] == t - M
    cv = 2 * x[i - 15 : i, 6] - x[i - 15 : i, 5]
    delta = 2 * a[2] - a[1]
    o = oi[t - 5 * M] - oi[t - 20 * M]
    flow = z[i - 15 : i]
    raw = (2 * flow[:, 2] - flow[:, 1]).sum()
    return dict(
        rawCVD=int(d * raw > 0) if np.isfinite(raw) else None,
        T=stamp(t),
        side=int(d),
        delta=delta,
        cvd=cv.sum(),
        oiChange=o,
        tape=int(d * delta > 0),
        CVD=int(d * cv.sum() > 0),
        OI=int(o > 0),
        m1=int(d * cv[-1] > 0),
        lagOI=int(oi[t - 10 * M] > oi[t - 25 * M]),
        early=int(d * cv[:-1].sum() > 0),
        last10=int(d * a[4] > 0),
        empty10=int(a[5] == 0),
    )


def signals(x, j):
    t = 65
    while t <= 1405:
        i = j + t
        prev = x[i - 65 : i - 5]
        hi, lo = prev[:, 2].max(), prev[:, 3].min()
        c = x[i - 1, 4]
        if c > hi or c < lo:
            d = 1 if c > hi else -1
            level = hi if d == 1 else lo
            yield i, d, level, int(round(abs(c - level) * 10 - (hi - lo), 8) >= 0)
            t += 35
        else:
            t += 5


def label(x, i, d, level):
    closes = x[i + np.array([4, 9, 14]), 4]
    back = (closes - level) * d <= 0
    entry, exit = x[i + 1, 1], x[i + 31, 1]
    r = exit / entry
    gross = d * (r - 1) * 10000
    return dict(
        back=int(back.any()),
        back15=int(back[-1]),
        entry=entry,
        exit=exit,
        gross=gross,
        net=gross - 4 * (1 + r),
        c5=closes[0],
        c10=closes[1],
        c15=closes[2],
    )


def peer(folder, s, x, z, oi):
    if s not in ("ETH", "BTC"):
        return
    p = folder / (s.lower() + "-oi-5m.csv")
    a = pd.read_csv(p).sort_values("t")
    assert (
        digest(p)
        == {
            "ETH": "af30565c0e8cc11e2d1e38a07be74245bf4fb1cf18a2db12c5fbbf15fd1ac545",
            "BTC": "f995694e5498d5666a5c18f11e697d9ec71ecb3af3e0fa91ccd77fdeb4675416",
        }[s]
    )
    begin = 1747526400000
    assert np.array_equal(a.t, begin + np.arange(288) * 5 * M)
    np.testing.assert_allclose(a.oi, [oi[k] for k in a.t], rtol=0, atol=1e-8)
    if s == "ETH":
        p = folder / "eth-tape-1m.csv"
        assert (
            digest(p)
            == "5162debda1f2067e90f720e56d63bf1b52c29044b1fbb9b51dc33c4fede1efd9"
        )
        a = pd.read_csv(p).sort_values("t")
        assert np.array_equal(a.t, begin + np.arange(1440) * M)
        i = int((begin - x[0, 0]) // M)
        np.testing.assert_allclose(
            a.values[:, 1:], z[i : i + 1440, :4], rtol=0, atol=1e-5
        )
    print("peer OK", s)


def build(folder, month):
    n = 31 if month == 5 else 30
    drop = 0
    total = 0
    rows = []
    prior = []
    cases = json.loads(Path("cases.json").read_text())
    for s in coins:
        x, z, oi = load(s, month)
        if folder and month == 5:
            peer(folder, s, x, z, oi)
        for sym, t, d, test, code in cases:
            if month == 5 and sym == s:
                i = int((t - x[0, 0]) // M)
                assert x[i, 0] == t and t < test
                prior.append(
                    dict(
                        symbol=s,
                        **features(x, z, oi, i, d),
                        test=stamp(test),
                        code=code,
                    )
                )
        block = z[-n * 1440 :]
        assert (
            stamp(x[-n * 1440, 0]) == f"2025-0{month}-01 00:00"
            and np.isfinite(block).all()
        )
        print(
            s,
            "aggs",
            int(block[:, 3].sum()),
            "minutes differing > 0.01 USDT",
            np.sum((abs(block[:, 1:3] - x[-len(block) :, 5:7]) > 0.01).any(1)),
        )
        for day in range(1, n + 1):
            j = len(x) - (n + 1 - day) * 1440
            for i, d, level, price in signals(x, j):
                total += 1
                if any(int(x[i, 0]) - k * M not in oi for k in (5, 10, 20, 25)):
                    drop += 1
                    continue
                rows.append(
                    dict(
                        symbol=s,
                        day=day,
                        level=level,
                        price=price,
                        close=x[i - 1, 4],
                        **features(x, z, oi, i, d),
                        **label(x, i, d, level),
                    )
                )
    print(month, "candidates", total, "excluded", drop)
    for r, file in [(rows, f"m{month}.csv"), (prior, "a1.csv")]:
        if not r:
            continue
        df = pd.DataFrame(r).sort_values(["T", "symbol"])
        df["all3"] = df.tape * df.CVD * df.OI
        df.to_csv(file, index=False, float_format="%.12g")


def groups(a):
    return dict(
        base=a.tape >= 0,
        tape=a.tape,
        CVD=a.CVD,
        OI=a.OI,
        tapeCVD=a.tape * a.CVD,
        tapeOI=a.tape * a.OI,
        cvdOI=a.CVD * a.OI,
        all3=a.all3,
        rawCVD=a.rawCVD,
        raw3=a.tape * a.rawCVD * a.OI,
        lagOI=a.lagOI,
        early=a.early,
        last10=a.last10,
        altOI=a.lagOI * a.tape * a.CVD,
        altCVD=a.early * a.tape * a.OI,
        altTape=a.last10 * a.CVD * a.OI,
    )


def summarize(a):
    m = groups(a)
    if "price" in a:
        m.update(price=a.price, price3=a.price * a.all3)
    result = []
    days = np.sort(a.day.unique())
    rng = np.random.default_rng(4404)
    n = len(days)
    w = rng.multinomial(n, np.ones(n) / n, 5000)
    for name, ok in m.items():
        b = a[ok == 1]
        if b.empty:
            continue
        v = (
            b.groupby("day")
            .agg(num=("day", "size"), bad=("back", "sum"), gain=("net", "sum"))
            .reindex(days, fill_value=0)
        )
        ns, bs, rs = (w @ v.values).T
        boot = np.column_stack((100 * bs, rs)) / np.where(ns > 0, ns, np.nan)[:, None]
        if name == "base":
            ref = boot
        ci = np.nanpercentile(boot - ref, [2.5, 97.5], axis=0)
        result.append(
            dict(
                filter=name,
                n=len(b),
                coverage=100 * len(b) / len(a),
                back=b.back.sum(),
                rate=100 * b.back.mean(),
                avoided=a.back.sum() - b.back.sum(),
                missed=len(a) - len(b) - a.back.sum() + b.back.sum(),
                final15=100 * b.back15.mean(),
                wins=100 * (b.net > 0).mean(),
                gross=b.gross.mean(),
                net=b.net.mean(),
                rateLo=ci[0, 0],
                rateHi=ci[1, 0],
                netLo=ci[0, 1],
                netHi=ci[1, 1],
            )
        )
    return pd.DataFrame(result)


def report():
    parts = []
    for k in ("5", "6", "56"):
        a = pd.concat([pd.read_csv(f"m{m}.csv") for m in k], ignore_index=True)
        print(
            k,
            len(a),
            "disagree",
            sum(a.tape != a.m1),
            "rawCVD",
            sum(a.rawCVD != a.CVD),
            "empty10",
            sum(a.empty10),
        )
        a["date"] = a["T"].str[:10]
        first = a.day <= 15
        a.day = a.date
        sets = {
            "full": a,
            "first": a[first],
            "second": a[~first],
            "priceOnly": a[a.price == 1],
            "shallow": a[a.price == 0],
            "long": a[a.side == 1],
            "short": a[a.side == -1],
            **{s: a[a.symbol == s] for s in coins},
        }
        for name, b in sets.items():
            parts.append(summarize(b).assign(sample=name, period=k))
    df = pd.concat(parts)
    df.to_csv("stats.csv", index=False, float_format="%.6f")
    print(
        df[
            (df["sample"] == "full")
            & (
                df["filter"].isin(
                    ["base", "tape", "CVD", "OI", "all3", "price", "price3"]
                )
            )
        ]
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    for month in (5, 6):
        build(Path(sys.argv[1]) if len(sys.argv) > 1 else None, month)
    report()

"""Independent checks using resampled prices and the archived May 18 reference."""

import pandas as pd, numpy as np, sys
from pathlib import Path
from run import features, label, signals, coins, M


def tests():
    x = np.tile([0.0, 100, 101, 99, 100, 100, 75], (180, 1))
    x[:, 0] = np.arange(len(x)) * M
    x[64, 4] = 102
    x[69, 4] = 101
    x[74, 4] = 104
    x[79, 4] = 105
    z = np.ones_like(x)
    oi = {t * M: t for t in [40, 45, 55, 60]}
    assert next(signals(x, 0)) == (65, 1, 101.0, 1)
    assert label(x, 65, 1, 101)["back"] == 1 and label(x, 65, 1, 101)["back15"] == 0
    assert abs(label(x, 65, 1, 101)["net"] + 8) < 1e-10
    assert label(x, 65, -1, 105)["back"] == 1
    a = features(x, z, oi, 65, 1)
    assert a["tape"] == a["OI"] == a["CVD"] == 1
    x[65:, 1:] = 0
    z[65:] = -1
    assert a == features(x, z, oi, 65, 1)
    del oi[60 * M]
    try:
        features(x, z, oi, 65, 1)
    except KeyError:
        pass
    else:
        raise AssertionError("missing OI accepted")


def independent(month):
    a = pd.read_csv(f"m{month}.csv", parse_dates=["T"])
    for sym in coins:
        x = np.load(sym + (".npy" if month == 5 else "06.npy"))
        m = pd.DataFrame(
            x, columns="time open high low close quote buy".split()
        ).set_index(pd.to_datetime(x[:, 0], unit="ms"))
        m = m[m.index.month == month]
        v = m.resample("5min", closed="left", label="right").agg(
            {"high": "max", "low": "min", "close": "last"}
        )
        up = v.high.shift(1).rolling(12).max()
        dn = v.low.shift(1).rolling(12).min()
        hit = v[(v.close > up) | (v.close < dn)].between_time("01:05", "23:25")
        ts = []
        for t in hit.index:
            if not ts or (t - ts[-1]).total_seconds() >= 2100:
                ts.append(t)
        b = a[a.symbol == sym].set_index("T")
        assert b.index.is_unique
        assert b.index.tolist() == ts, (sym, len(b), len(ts))
        side = np.where(v.close.loc[ts] > up.loc[ts], 1, -1)
        level = np.where(side == 1, up.loc[ts], dn.loc[ts])
        np.testing.assert_allclose(b.level, level)
        assert np.array_equal(side, b.side)
        outside = np.vstack(
            [(v.close.shift(-k).loc[ts] - level) * side for k in (1, 2, 3)]
        )
        assert np.array_equal(b.back, outside.min(axis=0) <= 0)
        assert np.array_equal(b.back15, outside[2] <= 0)
        enter = m.open.shift(-1).loc[ts]
        out = m.open.shift(-31).loc[ts]
        np.testing.assert_allclose(
            b.net, ((out - enter) * side * 1e4 - 4 * (enter + out)) / enter, atol=1e-8
        )
        cv = (2 * m.buy - m.quote).rolling(15).sum().shift().loc[ts]
        np.testing.assert_allclose(b.cvd, cv, atol=0.001)
        assert np.array_equal(b.CVD, cv * side > 0)
    print("independent M5 OK", month, len(a))


def peer(folder):
    a = pd.read_csv("m5.csv", parse_dates=["T"])
    a = a[(a.symbol == "ETH") & (a["T"].dt.day == 18)]
    tape = pd.read_csv(folder / "eth-tape-1m.csv").set_index("t")
    oi = pd.read_csv(folder / "eth-oi-5m.csv").set_index("t").oi
    for row in a.itertuples():
        t = row.T.value // 1000000
        front = tape.loc[t - 15 * M : t - M]
        assert len(front) == 15
        delta = 2 * front.takerBuyQuote - front.quote
        assert int(delta.iloc[-1] * row.side > 0) == row.tape
        assert int(delta.sum() * row.side > 0) == row.rawCVD
        assert int(oi[t - 5 * M] > oi[t - 20 * M]) == row.OI
    print(
        "ETH control OK",
        len(a),
        a.back.sum(),
        a.all3.sum(),
        (a.all3 * a.back).sum(),
        sum(a.rawCVD != a.CVD),
    )


if __name__ == "__main__":
    tests()
    independent(5)
    if len(sys.argv) > 1:
        peer(Path(sys.argv[1]))
    independent(6)


def check_retests():
    for m in (5, 6):
        ref = pd.read_csv(f"m{m}.csv")
        got = pd.read_csv(f"r{m}.csv")
        hits = {}
        for s, b in ref.groupby("symbol"):
            x = np.load(s + (".npy" if m == 5 else "06.npy"))
            for r in b.itertuples():
                if r.T[-5:] > "23:10":
                    continue
                start = int(
                    (pd.Timestamp(r.T, tz="UTC").value // 1000000 - x[0, 0]) // M
                )
                mins = x[start : start + 15, 3 if r.side > 0 else 2]
                z = np.flatnonzero((mins - r.level) * r.side <= 0)
                if not len(z):
                    continue
                k = (z[0] // 5 + 1) * 5
                if (x[start + k - 1, 4] - r.level) * r.side <= 0:
                    continue
                nxt = start + k
                ret = int(
                    any((x[nxt + j, 4] - r.level) * r.side <= 0 for j in [4, 9, 14])
                )
                hits[(s, r.T)] = (k, ret, x[nxt + 1, 1], x[nxt + 31, 1])
        assert len(hits) == len(got)
        for row in got.itertuples():
            assert hits.pop((row.symbol, row.origin)) == (
                row.wait,
                row.back,
                row.entry,
                row.exit,
            )
        assert not hits
        print("retest OK", m, len(got))


if __name__ == "__main__":
    check_retests()

"""Secondary analysis. No information from the test bar is used at the original breakout."""

from run import load, signals, features, label, coins, M, stamp, summarize
import pandas as pd


def first(x, i, d, level):
    for k in [5, 10, 15]:
        bar = x[i + k - 5 : i + k]
        if (d == 1 and bar[:, 3].min() <= level) or (
            d == -1 and bar[:, 2].max() >= level
        ):
            return i + k if d * (bar[-1, 4] - level) > 0 else None
    return None


def retest():
    sets = []
    for m in (5, 6):
        n = 31 if m == 5 else 30
        rows = []
        skip = 0
        for s in coins:
            x, z, oi = load(s, m)
            for day in range(1, n + 1):
                j = len(x) - (n + 1 - day) * 1440
                for i, d, level, price in signals(x, j):
                    if i - j > 1390:
                        continue
                    b = first(x, i, d, level)
                    if b is None:
                        continue
                    if any(int(x[b, 0]) - k * M not in oi for k in [5, 10, 20, 25]):
                        skip += 1
                        continue
                    rows.append(
                        dict(
                            symbol=s,
                            day=day,
                            level=level,
                            price=price,
                            close=x[b - 1, 4],
                            wait=b - i,
                            origin=stamp(x[i, 0]),
                            **features(x, z, oi, b, d),
                            **label(x, b, d, level),
                        )
                    )
        a = pd.DataFrame(rows).sort_values(["T", "symbol"])
        a["all3"] = a.tape * a.CVD * a.OI
        assert not a.duplicated(["symbol", "T"]).any()
        a.to_csv(f"r{m}.csv", index=False, float_format="%.12g")
        print("retest", m, len(a), "excluded", skip)
        sets.append(a.assign(day=a["T"].str[:10]))
    result = pd.concat(
        [
            summarize(b).assign(period=k)
            for k, b in zip([5, 6, 56], sets + [pd.concat(sets)])
        ]
    )
    result.to_csv("retests.csv", index=False, float_format="%.6f")
    print(
        result[result["filter"].isin(["base", "tape", "CVD", "OI", "all3"])][
            [
                "filter",
                "period",
                "n",
                "rate",
                "net",
                "rateLo",
                "rateHi",
                "netLo",
                "netHi",
            ]
        ]
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    retest()

from fetch import coins, acquire, ThreadPoolExecutor, cache
from prepare import verified
import sys, numpy as np, pandas as pd
from pathlib import Path

if __name__ == "__main__":
    tasks = [(c, "1m", "2025-06") for c in coins] + [
        (c, k, f"2025-06-{d:02}")
        for d in range(1, 31)
        for k in ("metrics", "aggTrades")
        for c in coins
    ]
    with ThreadPoolExecutor(5) as pool:
        ok = list(pool.map(acquire, tasks))
    assert all(ok)
    for s in coins:
        a = pd.read_csv(verified(cache / f"{s}USDT-1m-2025-06.zip"))
        assert (a.close_time - a.open_time == 59999).all()
        x = a[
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
        assert (
            len(x) == 43200
            and np.isfinite(x).all()
            and (np.diff(x[:, 0]) == 60000).all()
            and (x[:, 5] >= x[:, 6]).all()
            and (x[:, 6] >= 0).all()
        )
        np.save(s + "06.npy", x)

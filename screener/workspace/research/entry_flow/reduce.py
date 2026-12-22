from prepare import verified, digest
from fetch import cache, coins
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, numpy as np, time, sys

out = Path("minutes")
out.mkdir(exist_ok=True)


def reduce(p):
    start = pd.Timestamp(p.stem[-10:], tz="UTC").value // 1000000
    prev = None
    gaps = 0
    z = np.zeros((1440, 7))
    for a in pd.read_csv(
        verified(p),
        chunksize=250000,
        usecols=[
            "agg_trade_id",
            "transact_time",
            "price",
            "quantity",
            "is_buyer_maker",
        ],
    ):
        assert a.is_buyer_maker.dtype == bool and not a.isna().any().any()
        ids = a.agg_trade_id.values
        dif = np.diff(ids, prepend=ids[0] - 1 if prev is None else prev)
        assert (dif > 0).all()
        gaps += int((dif != 1).sum())
        prev = ids[-1]
        tm = a.transact_time.values - start
        i = tm // 60000
        assert i.min() >= 0 and i.max() < 1440
        qty = a.quantity.values
        val = a.price.values * qty
        assert (qty > 0).all() and (val > 0).all()
        buy = ~a.is_buyer_maker.values
        for j, x in enumerate(
            [
                qty,
                val,
                val * buy,
                np.ones(len(val)),
                (buy * 2 - 1) * val * (tm % 60000 >= 50000),
                val * (tm % 60000 >= 50000),
                (buy * 2 - 1),
            ]
        ):
            z[:, j] += np.bincount(i, x, minlength=1440)
    np.savez(out / (p.stem + ".npz"), z=z, gaps=gaps, sha=digest(p), start=start)
    print(p.name, len(z), int(z[:, 3].sum()), gaps, flush=True)


def run():
    with ThreadPoolExecutor(3) as pool:
        while True:
            jobs = [
                p
                for p in sorted(cache.glob("*aggTrades*.zip"))
                if not (out / (p.stem + ".npz")).exists()
            ]
            list(pool.map(reduce, jobs))
            if "watch" not in sys.argv or len(list(out.glob("*.npz"))) >= 382:
                break
            if Path("stop").exists():
                break
            time.sleep(3)


if __name__ == "__main__":
    run()

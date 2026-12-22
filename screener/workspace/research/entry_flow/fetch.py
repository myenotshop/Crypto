"""Fetch public Binance USD-M data into local cache. No API credentials."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib, urllib.request as req, time, sys, json, datetime as dt, shutil, os

cache = Path("cache")
cache.mkdir(exist_ok=True)
base = "https://data.binance.vision/data/futures/um/"
coins = "BTC ETH SOL XRP DOGE LINK".split()


def acquire(args):
    coin, kind, date = args
    sym = coin + "USDT"
    if kind == "1m":
        suffix = "monthly/klines/" + sym + "/1m/"
    else:
        suffix = "daily/" + kind + "/" + sym + "/"
    name = f"{sym}-{kind}-{date}.zip"
    url = base + suffix + name
    file = cache / name
    for i in range(3):
        try:
            checksum = Path(str(file) + ".CHECKSUM")
            if not checksum.exists():
                with req.urlopen(url + ".CHECKSUM", timeout=20) as r:
                    check = r.read().decode().strip().split()[0]
                if len(check) != 64:
                    raise ValueError("invalid checksum")
                checksum.write_text(check + "  " + name + "\n")
            check = checksum.read_text().split()[0]
            if not file.exists():
                with req.urlopen(url, timeout=65) as r, file.with_suffix(".part").open(
                    "wb"
                ) as out:
                    shutil.copyfileobj(r, out, 512 * 1024)
                file.with_suffix(".part").replace(file)
            with file.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if check != digest:
                raise ValueError("checksum mismatch")
            print("ok", name, file.stat().st_size, flush=True)
            return True
        except Exception as e:
            if getattr(e, "code", 0) in (403, 404, 418, 429, 451) or i == 2:
                print("FAILED", name, str(e), flush=True)
                return False
            time.sleep(1 + i)


if __name__ == "__main__":
    kinds = sys.argv[1:]
    tasks = []
    if "1m" in kinds:
        tasks.extend((c, "1m", f"2025-{m:02}") for m in range(2, 6) for c in coins)
    for day in range(1, 32):
        for k in ("metrics", "aggTrades"):
            if (k in kinds and (k == "metrics" or day in (3, 8, 13, 18, 23, 28))) or (
                "remaining" in kinds
                and k == "aggTrades"
                and day not in (3, 8, 13, 18, 23, 28)
            ):
                tasks.extend((c, k, f"2025-05-{day:02}") for c in coins)
    with ThreadPoolExecutor(3 if "aggTrades" in kinds else 6) as pool:
        result = list(pool.map(acquire, tasks))
    print("DONE", sum(result), len(tasks))

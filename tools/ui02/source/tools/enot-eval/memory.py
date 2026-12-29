"""HQ-ENOT-01. Offline, predeclared exploratory replay. No provider or order calls."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from itertools import groupby
from math import fsum, isfinite
from pathlib import Path
from statistics import mean
from zipfile import ZipFile
import argparse
import json

from costs import decode, read_table, require, stamp

START = datetime(2025, 4, 1, tzinfo=timezone.utc)
END = datetime(2025, 5, 31, tzinfo=timezone.utc)
LAG = timedelta(hours=7)
SHRINK = 20
MODELS = ("base", "memory", "frozen")


@dataclass(frozen=True)
class Observation:
    key: str
    at: datetime
    symbol: str
    side: str
    volume: float | None

    @property
    def cell(self):
        return self.side, "missing" if self.volume is None else (
            ">=1" if self.volume >= 1 else "<1")


def parse(s):
    vol = float(s["volume_ratio"]) if s["volume_ratio"] else None
    require(vol is None or isfinite(vol) and vol >= 0, "Bad volume")
    require(s["side"] in ("long", "short"), "Bad direction")
    t = stamp(s["signal_t"])
    require(stamp(s["pivot1_known"]) <= stamp(s["zone_active"]) <= t, "Late zone")
    return Observation(s["id"], t, s["symbol"], s["side"], vol)


def source(path):
    with ZipFile(path) as z:
        signals = read_table(z, "signals.csv")
        outcomes = read_table(z, "outcomes.csv")
    events = [parse(s) for s in signals if s["independent"] == "1"]
    lookup = {x.key: x for x in events}
    require(len(lookup) == len(events) == 1318, "Missing or duplicate signals")
    labels = {}
    for r in outcomes:
        if (r["role"], r["entry"], r["exit"]) != ("signal", "A", "3pct"):
            continue
        x = lookup[r["id"]]
        require(x.key not in labels and r["symbol"] == x.symbol and r["side"] == x.side
                and stamp(r["entry_t"]) == x.at, "Mismatch")
        decode(r, x.at)
        labels[x.key] = float(r["pct"])
    require(labels.keys() == lookup.keys(), "Missing outcome")
    return events, labels


def fit(past):
    require(len(past) > 0, "Empty training period")
    prior = mean(y for _, y in past)
    grouped = defaultdict(list)
    for x, y in past:
        grouped[x.cell].append(y)
    return prior, {k: ((fsum(ys) + SHRINK * prior)/(len(ys) + SHRINK), len(ys))
                   for k, ys in grouped.items()}


def predict(events, labels):
    ordered = sorted(events, key=lambda x: (x.at, x.key))
    require(len(ordered) == len({x.key for x in ordered}), "Duplicate")
    valid = [x for x in ordered if START <= x.at < END]
    frozen, results = None, []
    for day, batch in groupby(valid, key=lambda x: x.at.replace(hour=0, minute=0)):
        cutoff = day - LAG
        # Never access a label at or after cutoff. Every A outcome matures in <= 6h.
        old = [(x, labels[x.key]) for x in ordered if x.at < cutoff]
        prior, cells = fit(old)
        if frozen is None:
            frozen = fit([(x, labels[x.key]) for x in ordered if x.at < START - LAG])
        for x in batch:
            y, n = cells.get(x.cell, (prior, 0))
            results.append(dict(id=x.key, t=x.at.isoformat(), symbol=x.symbol,
                                side=x.side, volume=x.volume, group=x.cell[1],
                                cutoff=cutoff.isoformat(), train=len(old), peers=n,
                                base=prior, memory=y, frozen=frozen[1].get(x.cell, (frozen[0], 0))[0]))
    return results


def score(rows, labels):
    require(bool(rows), "Empty evaluation")
    out = {"n": len(rows)}
    for model in MODELS:
        err = [r[model] - labels[r["id"]] for r in rows]
        out[model] = {"mse": mean(x*x for x in err), "mae": mean(map(abs, err))}
    # One observation per shared timestamp. Exact ties share equal weight.
    groups = [list(group) for _, group in groupby(sorted(rows, key=lambda r: r["t"]),
                                                 key=lambda r: r["t"])]
    groups = [g for g in groups if len(g) > 1]
    rank = {"groups":len(groups), "opportunities":sum(map(len, groups)),
            "distinguished":sum(len({x["memory"] for x in g})>1 for g in groups)}
    for model in MODELS:
        selected = []
        for g in groups:
            top = max(x[model] for x in g)
            selected.append(mean(labels[x["id"]] for x in g if x[model] == top))
        rank[model] = mean(selected) if selected else None
    out["simultaneous"] = rank
    return out


def as_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def persist(path, content):
    if path.exists():
        require(path.read_bytes() == content, "Do not overwrite a different run")
    else:
        with path.open("xb") as f:
            f.write(content)


def run(archive, dest):
    events, labels = source(archive)
    rows = predict(events, labels)
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / "forecasts.json"
    persist(path, as_bytes(rows))
    # Scoring is a separate pass over the recorded predictions.
    raw = path.read_bytes()
    rows = json.loads(raw)
    stats = {"version":"HQ-ENOT-01", "dataset":"BT-LEVEL-02/known/A/3pct",
             "providers":[], "forecast_sha256":sha256(raw).hexdigest(),
             "all":score(rows, labels)}
    for period in ("2025-04","2025-05"):
        stats[period] = score([r for r in rows if r["t"].startswith(period)], labels)
    persist(dest / "metrics.json", as_bytes(stats))
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    print(json.dumps(run(a.archive, a.dest), ensure_ascii=False, indent=2))

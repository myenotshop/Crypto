"""Independent offline check of the rounded attachment in ACK 676. No code from the ACK runs."""
import base64
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
from json import dumps
import lzma
from pathlib import Path
from random import Random
from statistics import fmean, median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from funding_review import Event, Result, number, paired


DIGEST = "76334ea26d6621555b34b56b7d2aba1d6cf0ee5fab92540dd431f060637ee058"
EXITS = (-3, -1, 1, 5, 15, 30)
DAY = 86400000


def extract(raw):
    if len(raw) > 1_000_000:
        raise ValueError("Oversized input")
    if raw.startswith(b"#"):
        part = raw.decode().split("## Журнал сделок\n")[1].split("```")[1]
        data = base64.b64decode("".join(part.split()), validate=True)
        decoder = lzma.LZMADecompressor(memlimit=128 << 20)
        raw = decoder.decompress(data, max_length=500000)
        if not decoder.eof or decoder.unused_data:
            raise ValueError("Invalid compressed stream")
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Wrong attachment")
    return list(csv.DictReader(StringIO(raw.decode())))


def bootstrap(pairs):
    groups = defaultdict(list)
    for event, _, _, delta in pairs:
        groups[event.settlement_ms // DAY].append(delta)
    daily = [(sum(group), len(group)) for group in groups.values()]
    rng = Random(676)
    means = []
    for _ in range(5000):
        draw = rng.choices(daily, k=len(daily))
        means.append(sum(s for s, _ in draw) / sum(n for _, n in draw))
    means.sort()
    return [means[125], means[4874]]


def review(rows):
    # The journal only has the alive flag, not per-trade exact exit timestamps.
    # Reproduce the author's timing convention here, not a verified cash transfer.
    roster, cashflows, waits, bounds = [], [], [], []
    arms = {h: [] for h in EXITS}
    counts = Counter()
    times = set()
    for row in rows:
        def val(col):
            return number(float(row[col]))
        ts = datetime.strptime(row["utc"], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
        event = Event(row["s"], int(ts.timestamp()) * 1000)
        entry, sweep = val("p_e"), val("p_t")
        if (event.symbol == "BIGTIMEUSDT" or ts.year != 2026 or ts.month > 11
                or not -20 <= sweep <= -6 or not 1 <= entry - sweep <= 6 or entry > -4
                or val("p_fc") > -.003 or val("p_risk") <= 0):
            raise ValueError("Inconsistent trade clock or scope")
        roster.append(event)
        times.add((event.symbol, event.settlement_ms))
        alive = {"True": True, "False": False}[row["p_a1"]]
        price, mark, rate = val("p_px"), val("mark"), val("rate")
        eps = 0.0000005
        if price <= eps or mark <= eps:
            raise ValueError("Insufficient price precision")
        payment = -rate * mark / price if alive else 0
        cashflows.append(payment)
        # Worst-case bounds for six decimal places, conditional on these same rows.
        corners = [-r * m / p for r in (rate-eps, rate+eps)
                   for m in (mark-eps, mark+eps) for p in (price-eps, price+eps)] if alive else [0]
        bounds.append((min(corners)-payment-eps, max(corners)-payment+eps))
        if not alive and len({val(f"p_g{x}") for x in EXITS if x > 0}) != 1:
            raise ValueError("Post-stop drift")
        for h in EXITS:
            net = val(f"p_g{h}") - .002 + (payment if h > 0 else 0)
            arms[h].append(Result(event, 100 * net))
        if row["q_st"] == "вход":
            waits.append(Result(event, 100 * val("q_n60")))
        elif not row["q_n60"] and row["q_st"] in ("нет прокола", "не удержал", "без возврата"):
            waits.append(Result(event, None, row["q_st"]))
        else:
            raise ValueError("Missing waiting result")
        counts["alive"] += int(alive)
        counts["later_than_T-8"] += entry > -8
        counts["realized_above_threshold"] += rate > -.003
        counts["missing_delayed_net"] += not row["d_n60"]
        counts["previous_gap_60"] += val("gap") == 60
    counts["observed_next_T_at_60"] = sum((s, t + 3600000) in times for s, t in times)
    pairs = paired(roster, arms[-1], arms[5])
    waiting = paired(roster, arms[-1], waits)
    means = {str(h): fmean(x.net for x in arm) for h, arm in arms.items()}
    half = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp()) * 1000
    periods = {}
    for label, late in (("Jan-Aug", False), ("Sep-Nov", True)):
        block = [p for p in pairs if (p[0].settlement_ms >= half) == late]
        periods[label] = [len(block), fmean(p[1] for p in block), fmean(p[2] for p in block)]
    return dict(n=len(roster), symbols=len({x.symbol for x in roster}),
                days=len({x.settlement_ms // DAY for x in roster}), checks=dict(counts),
                model_funding_pct=100*fmean(cashflows), means_pct=means, periods=periods,
                medians_pct={str(h): median(x.net for x in arm) for h, arm in arms.items()},
                paired_pp=fmean(x[3] for x in pairs), day_bootstrap_pp=bootstrap(pairs),
                T5_rounding_bounds_pct=[means["5"]+100*fmean(x[i] for x in bounds) for i in (0, 1)],
                T5_without_worst_pct=fmean(sorted(x[2] for x in pairs)[1:]),
                T5_no_funding_pct=means["5"]-100*fmean(cashflows),
                T5_before_costs_pct=means["5"]+.2,
                wait_entries=sum(x.net is not None for x in waits),
                wait_per_signal_pct=fmean(x[2] for x in waiting),
                wait_per_entry_pct=fmean(x.net for x in waits if x.net is not None))


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as source:
        print(dumps(review(extract(source.read(1_000_001))), ensure_ascii=False, indent=2))

"""Read-only teacher check. Use school67 at 9f2eff67 and local Binance USD-M klines."""
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

PINS = {
    "cases.json": "d48af802b3586448f7ab6ee01d02a37e13837ebd27460cb8b523cb02b0eb5e22",
    "first.jsonl": "ae94157ca5b52b5b63ec741b5d77070849be127aa5ecf58b9d7d6cebebf4b47b",
    "market-first.jsonl": "c7c739962a683ea1f39d724bffa2d48b73dfcbdbcbb124516e23226ae664e10b",
    "market.json": "21a96e66e9ad7369f7dcb78ed3ae50b6a66a43f947f3be54603070c25bbf5fb0",
    "plan.md": "5d7870b1e1178f2a74a26fe9e5844700a84b6dd284d9c9a833c1cd620e233119",
}
KEY = "6e112f396876ab77440e90aa9b22fe000ea9e5b5054bb09e165da8ee479d102e"


def require(condition, where):
    if not condition:
        raise ValueError(where)


def encode(obj):
    # Strict comparison: null, false, 0 and 0.0 are distinct.
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sign(a, b):
    return (b > a) - (b < a)


def verify_eight(data, root):
    expected = []
    for minute, opening, price, previous in json.loads(data["cases.json"]):
        done = minute % 15 == 0
        change = sign(opening, price)
        expected.append([change if done else previous, change, minute % 15 or 15, done])
    require(len(expected) == 8 and sha256(encode(expected) + b"\n").hexdigest() == KEY, "key")
    for name in ("l", "s"):
        require((root / f"key-{name}.sha256").read_text().strip() == KEY, name)
    saved = [json.loads(line) for line in data["first.jsonl"].splitlines()]
    require(encode(expected) == encode(saved), "eight")


def load_bars(path, origin, width):
    rows = json.loads(path.read_bytes())
    require(len(rows) == 360 // width, path.name)
    out = []
    for i, row in enumerate(rows):
        time = origin + i * width * 60
        require(len(row) == 12 and type(row[0]) is type(row[6]) is int and
                row[0] == time * 1000 and row[6] == (time + width * 60) * 1000 - 1,
                (path.name, i, "UTC"))
        op, hi, lo, cl = map(Decimal, row[1:5])
        require(all(x.is_finite() for x in (op, hi, lo, cl)) and
                0 < lo <= min(op, cl) <= max(op, cl) <= hi, (path.name, i, "OHLC"))
        out.append((op, hi, lo, cl))
    return out


def reference(raw, group, origin):
    symbol = group["q"]["symbol"].split(":")[1].split("USDT")[0]
    bars = {}
    for w in (1, 5, 15, 60):
        path = raw / (symbol + ("1h" if w == 60 else f"{w}m") + ".raw")
        bars[w] = load_bars(path, origin, w)
    rows = [[origin + 60 * i, *(format(x.normalize(), "f") for x in row)]
            for i, row in enumerate(bars[1])]
    require(sha256(encode(rows)).hexdigest() == group["digest"], symbol + " source")
    for w in (5, 15, 60):
        for i, bar in enumerate(bars[w]):
            block = bars[1][i*w:(i+1)*w]
            require(bar == (block[0][0], max(x[1] for x in block),
                            min(x[2] for x in block), block[-1][3]), (symbol, w, i))
    return bars[1]


def change(rows):
    return sign(rows[0][0], rows[-1][3])


def check_record(record, origin, prefix):
    n = len(prefix)
    obs = {}
    for width in (1, 3, 5, 15, 60):
        closed, tail = divmod(n, width)
        end = closed * width
        last = change(prefix[end-width:end]) if closed else None
        if width >= 15:
            age = tail or width
            obs[str(width)] = [last, change(prefix[-age:]), age, tail == 0]
        else:
            obs[str(width)] = last
    expected = dict(at=origin + n*60, observed=obs, trend=None, correction=None,
                    reason="price_change_only")
    require(encode(record) == encode(expected), (origin, n, "saved record"))


def audit(root, raw):
    data = {file: (root / file).read_bytes() for file in PINS}
    for file, digest in PINS.items():
        require(sha256(data[file]).hexdigest() == digest, file)
    verify_eight(data, root)
    answers = [json.loads(line) for line in data["market-first.jsonl"].splitlines()]
    require(len(answers) == 216, "count")
    table = ["symbol\tstart_utc\tend_exclusive_utc\tchecked\tminutes\tunfinished\tdifferent\topposite"]
    for i, group in enumerate(json.loads(data["market.json"])):
        q = group["q"]
        origin = int(datetime.fromisoformat(q["date_from"].replace("Z", "+00:00")).timestamp())
        require(group["eligible"] is True and origin % 3600 == 0, "alignment")
        rows = reference(raw, group, origin)
        samples = answers[i*72:(i+1)*72]
        for j, answer in enumerate(samples, 1):
            check_record(answer, origin, rows[:j*5])
        # Only the teacher compares with later closes, after checking each saved answer.
        for width in (15, 60):
            pairs = [(a["observed"][str(width)][1], change(rows[n-n%width:n-n%width+width]))
                     for n, a in zip(range(5, 361, 5), samples) if n % width]
            different = sum(a != b for a, b in pairs)
            opposite = sum(a*b == -1 for a, b in pairs)
            table.append("\t".join(map(str, (q["symbol"], origin, origin+21600, len(samples),
                                             width, len(pairs), different, opposite))))
    return "\n".join(table) + "\n"


if __name__ == "__main__":
    print(audit(Path(sys.argv[1]), Path(sys.argv[2])), end="")

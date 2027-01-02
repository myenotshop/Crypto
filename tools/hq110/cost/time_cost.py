"""Полный цикл до приёмки. Только локальный JSONL, целые миллисекунды UTC."""
from collections import Counter, defaultdict
from statistics import median
import json
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def name(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    return type(value) is int and 0 <= value <= 2**53 - 1


def measure(row):
    for key in ("run", "pair", "source", "version", "input", "unit", "protocol"):
        require(name(row.get(key)), f"Нет поля {key}")
    require(row.get("origin") in ("observed", "synthetic"), "Неясное происхождение")
    require(row.get("cache") in ("cold", "warm", "recovery"), "Неизвестное состояние кэша")
    for key in ("issued", "ready", "review", "verified", "volume", "accepted", "missed", "errors",
                "losses", "interventions", "required_readers"):
        require(number(row.get(key)), f"Нужна неотрицательная целая величина {key}")
    start, ready, check, end = (row[k] for k in ("issued", "ready", "review", "verified"))
    require(start <= ready <= check < end, "Нарушен порядок границ цикла")
    following = row.get("next")
    require(following is None or number(following) and following >= end, "Следующая выдача раньше проверки")
    n, accepted = row["volume"], row["accepted"]
    require(n > 0 and accepted + row["missed"] <= n, "Несогласованный объём")
    tests = row.get("checks")
    require(isinstance(tests, dict) and tests and all(name(k) and type(v) is bool for k, v in tests.items()),
            "Нет обязательных проверок или неверный результат")
    spent = row.get("spent")
    require((spent is None and row.get("meter") is None) or (number(spent) and name(row.get("meter"))),
            "Нужны расход и его единица вместе")
    require(isinstance(row.get("spans"), list), "Нет списка интервалов")
    points = defaultdict(Counter)
    points[start], points[end] = Counter(), Counter()
    active, gaps, readers, repairs, waits = Counter(), [], set(), set(), []
    durations, workers = Counter(), Counter()
    first_check, last_check = None, None
    for span in row["spans"]:
        require(isinstance(span, dict) and name(span.get("actor")), "Нет исполнителя")
        actor, kind, a, b = (span.get(k) for k in ("actor", "kind", "start", "end"))
        require(kind in ("work", "read", "check", "rework", "wait"), "Неизвестный вид интервала")
        require(number(a) and number(b) and start <= a < b <= end, "Интервал вне цикла")
        if kind == "wait":
            require(name(span.get("reason")), "Ожидание без причины")
            waits.append(dict(actor=actor, start=a, end=b, reason=span["reason"]))
        if kind == "check":
            require(a >= check, "Проверка до заявленного начала")
            first_check = a if first_check is None else min(a, first_check)
            last_check = b if last_check is None else max(b, last_check)
        if kind == "read" and b <= check:
            readers.add(actor)
        if kind == "rework":
            require(name(span.get("return_id")), "Нужен номер возврата")
            repairs.add(span["return_id"])
        if kind != "wait":
            workers[actor] += b - a
        points[a][actor, kind] += 1
        points[b][actor, kind] -= 1
    times = sorted(points)
    for a, b in zip(times, times[1:]):
        active.update(points[a])
        active = +active
        users = Counter()
        for (actor, kind), count in active.items():
            users[actor] += count
        require(all(count == 1 for count in users.values()), "Пересечение у одного исполнителя")
        kinds = {kind for _, kind in active}
        work, wait = bool(kinds - {"wait"}), "wait" in kinds
        band = "work" if work else "wait_only" if wait else "unknown"
        durations[band] += b - a
        if work and wait:
            durations["wait_with_work"] += b - a
        if "rework" in kinds:
            durations["rework"] += b - a
        if not active:
            gaps.append([a, b])
    blocked = ["check:" + k for k, passed in tests.items() if not passed]
    if (first_check, last_check) != (check, end):
        blocked.append("unverified_bounds")
    if len(readers) < row["required_readers"]:
        blocked.append("missing_readers")
    if accepted != n:
        blocked.append("incomplete")
    blocked.extend(k for k in ("missed", "errors", "losses") if row[k])
    return dict(run=row["run"], pair=row["pair"], origin=row["origin"], source=row["source"],
                version=row["version"], cache=row["cache"], unit=row["unit"], cycle_ms=end-start, to_ready_ms=ready-start,
                ready_to_review_ms=check-ready, review_to_result_ms=end-check,
                ready_to_next_ms=None if following is None else following-ready,
                after_result_ms=None if following is None else following-end,
                work_ms=durations["work"], worker_ms=sum(workers.values()), workers=dict(workers),
                wait_only_ms=durations["wait_only"], wait_with_work_ms=durations["wait_with_work"], waits=waits,
                unknown_ms=durations["unknown"], gaps=gaps, rework_ms=durations["rework"],
                returns=len(repairs), readers=len(readers), interventions=row["interventions"],
                accepted=accepted, volume=n, errors=row["errors"], missed=row["missed"], losses=row["losses"],
                cost_per_accepted=None if spent is None or not accepted else spent/accepted,
                meter=row.get("meter"), blocked=sorted(blocked))


def compare(before, after):
    """Одна серия на вариант. Разные пары должны быть независимыми повторами."""
    reasons = set()
    runs, groups, summaries = set(), [], []
    for rows in (before, after):
        require(rows, "Пустая серия")
        data, measured = {}, []
        for row in rows:
            result = measure(row)
            require(row["run"] not in runs and row["pair"] not in data, "Повтор запуска или пары")
            runs.add(row["run"])
            data[row["pair"]] = dict(row, readers=result["readers"])
            measured.append(result)
            reasons.update(result["blocked"])
            if row["origin"] != "observed":
                reasons.add("synthetic")
        ordered = sorted(rows, key=lambda r: r["issued"])
        if any(a["verified"] > b["issued"] for a, b in zip(ordered, ordered[1:])):
            reasons.add("overlapping_cycles")
        for key in ("version", "protocol", "unit", "cache"):
            if len({x[key] for x in rows}) > 1:
                reasons.add("mixed:" + key)
        elapsed = sorted(x["cycle_ms"] for x in measured)
        size = len(elapsed)
        units = sum(x["accepted"] for x in rows)
        meters = {x.get("meter") for x in rows}
        meter = next(iter(meters)) if len(meters) == 1 else None
        cost = sum(x["spent"] for x in rows)/units if meter and units else None
        summaries.append(dict(n=size, total_ms=sum(elapsed), median_ms=median(elapsed),
                              accepted=units, meter=meter, cost_per_accepted=cost,
                              returns=sum(x["returns"] for x in measured),
                              interventions=sum(x["interventions"] for x in measured),
                              p95_ms=elapsed[(95*size+99)//100-1] if size >= 20 else None, cycles=measured))
        groups.append(data)
    left, right = groups
    if left.keys() != right.keys():
        reasons.add("unmatched_pairs")
    for pair in left.keys() & right.keys():
        a, b = left[pair], right[pair]
        for key in ("input", "unit", "volume", "protocol", "cache", "required_readers"):
            if a[key] != b[key]:
                reasons.add("mismatch:" + key)
        if a["readers"] > b["readers"]:
            reasons.add("fewer_readers")
        if a["checks"].keys() != b["checks"].keys():
            reasons.add("mismatch:checks")
    return dict(before=summaries[0], after=summaries[1], blocked=sorted(reasons),
                speed_ratio=None if reasons else summaries[0]["total_ms"]/summaries[1]["total_ms"])


def _unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Повтор ключа JSON")
    return obj


def load(path):
    with open(path, encoding="utf-8") as stream:
        rows = [json.loads(line, object_pairs_hook=_unique) for line in stream if line.strip()]
    require(rows and all(isinstance(x, dict) for x in rows), "Ожидается один объект на строку")
    return rows


def main(args):
    require(len(args) in (1, 2), "python3 -B time_cost.py до.jsonl [после.jsonl]")
    rows = load(args[0])
    result = [measure(x) for x in rows] if len(args) == 1 else compare(rows, load(args[1]))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Отказ: {exc}")

"""В61. Проверка арифметики Л1 на атомарных заданиях без выдачи допуска."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

VERSION = "V61-draft1"
SKILLS = range(1, 13)
FIELDS = "correct replacement omission extra disputed outside unchecked".split()
MIN_CASES = 100  # предложение В60, не утверждённый объём
FRAMES = {"15s":15, "30s":30, "1m":60, "3m":180, "5m":300, "15m":900,
          "1h":3600, "4h":14400, "1d":86400}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strict_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "повтор ключа JSON")
    return obj


def fields(obj, required, optional=""):
    must = set(required.split())
    require(isinstance(obj, dict) and must <= obj.keys() <= must | set(optional.split()),
            f"неверные поля, обязательны {required}")


def string(s):
    require(type(s) is str and s.strip() == s and s, "требуется непустая строка")
    return s


def instant(s):
    require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)",string(s)),
            "нужна дата с секундами и часовым поясом")
    dt = datetime.fromisoformat(s.replace("Z","+00:00"))
    delta = dt.astimezone(timezone.utc) - datetime(1970,1,1,tzinfo=timezone.utc)
    return delta.days * 86400 + delta.seconds


def decimal(s):
    require(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",string(s)), "цена и шаг задаются десятичными строками")
    return Fraction(s)


def normalized(mark, c, ref=False):
    fields(mark, "label tf", "point confirm price")
    label, tf = string(mark["label"]), string(mark["tf"])
    point, confirm = (instant(mark[k]) if k in mark else None for k in ("point","confirm"))
    units = decimal(mark["price"])/decimal(c["tick"]) if "price" in mark else None
    if ref:
        require(tf == c["tf"], "период эталона")
        require(units is None or units.denominator == 1, "цена эталона вне шага")
        left, start, end = (instant(c[k]) for k in ("visible","start","end"))
        for t in (point,confirm):
            if t is not None:
                require(left <= t < end and t % FRAMES[tf] == 0, "время эталона вне графика")
        event = confirm if confirm is not None else point
        require(event is None or event >= start, "событие до начала проверки")
        require(point is None or confirm is None or point <= confirm, "подтверждение раньше точки")
        if label in ("HH","LL","HL","LH","BOS","CONF"):
            require(None not in (point,confirm,units), "неполная структурная метка")
    return label,tf,point,confirm,units


def validate(plan):
    fields(plan,"version source_checked used_families cases")
    require(plan["version"] == VERSION and type(plan["source_checked"]) is bool, "версия или статус")
    require(type(plan["used_families"]) is list and type(plan["cases"]) is list, "нужны списки")
    families = set(map(string,plan["used_families"]))
    keys, windows = {}, set()
    for c in plan["cases"]:
        fields(c,"id family skill source symbol tf direction visible start end tick reviews")
        for k in ("id","family","source","symbol","tf","direction"):
            string(c[k])
        require(type(c["skill"]) is int and c["skill"] in SKILLS, "номер навыка")
        require(c["id"] not in keys and c["family"] not in families, "повтор задания или семейства")
        families.add(c["family"])
        require(c["tf"] in FRAMES and decimal(c["tick"]) > 0, "период или шаг")
        times = [instant(c[k]) for k in ("visible","start","end")]
        require(times[0] <= times[1] < times[2] and all(t % FRAMES[c["tf"]] == 0 for t in times),
                "границы окна")
        key = (c["symbol"],times[1],times[2])
        require(key not in windows, "повтор окна")
        windows.add(key)
        reviews = c["reviews"]
        require(type(reviews) is list and len(reviews) == 2, "нужны две записи преподавателей")
        people, verdicts = set(), []
        for r in reviews:
            fields(r,"by reason state","expected")
            people.add(string(r["by"]).casefold())
            string(r["reason"])
            state = string(r["state"])
            require(state in ("clear","disputed","outside","unchecked"), "статус")
            require((state == "clear") == ("expected" in r), "недопустимый эталон")
            verdicts.append((state, normalized(r["expected"],c,True) if state=="clear" else None))
        require(len(people)==2 and len(set(verdicts))==1, "нет двух согласованных выводов")
        keys[c["id"]] = (c,*verdicts[0])
    return keys


def summary(counts):
    row = {k:counts[k] for k in FIELDS}
    n = sum(row[k] for k in FIELDS[:3])
    den = n + row["extra"]
    row.update(cases=n, denominator=den, at_least_99=(100*row["correct"] >= 99*den if den else None))
    return row


def check(plan, replies):
    keys = validate(plan)
    require(type(replies) is list, "нужен массив ответов")
    answers = defaultdict(list)
    for row in replies:
        fields(row,"id marks")
        i = string(row["id"])
        require(i in keys and type(row["marks"]) is list, "чужое задание или неверный формат")
        answers[i].extend(normalized(m,keys[i][0]) for m in row["marks"])
    all_rows = Counter()
    skills = {str(k):Counter() for k in SKILLS}
    grouped = {k:defaultdict(Counter) for k in ("tf","source","direction")}
    problems = []
    for i,(c,state,expected) in keys.items():
        marks = answers[i]
        count = Counter()
        if state != "clear":
            count[state] = 1
        elif not marks:
            count["omission"] = 1
        else:
            declarations=[m for m in marks if m[0] in ('NONE','WAIT')]
            events=[m for m in marks if m[0] not in ('NONE','WAIT')]
            contradiction=bool(declarations and events) or len({m[0] for m in declarations})>1
            count["correct" if expected in marks and not contradiction else "replacement"] = 1
            # If NONE and a false event coexist, do not give a point for NONE.
            # When a declaration contradicts the event treat it as a single joint answer.
            count["extra"] = len(marks)-1-int(contradiction)
        if count["correct"] != 1 or count["extra"]:
            problems.append(dict(id=i, counts=dict(count),submitted=len(marks)))
        all_rows.update(count)
        skills[str(c["skill"])].update(count)
        for k,table in grouped.items():
            table[c[k]].update(count)
    per_skill = {k:summary(v) for k,v in skills.items()}
    total = summary(all_rows)
    return dict(mode=VERSION,source_checked=plan["source_checked"],total=total,
                by_skill=per_skill, below_proposed_size=[k for k,v in per_skill.items() if v["cases"] < MIN_CASES],
                source_or_reviews_incomplete=bool(total["unchecked"] or not plan["source_checked"]),
                groups={k:{a:summary(b) for a,b in table.items()} for k,table in grouped.items()},
                issues=problems)


def parse(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=strict_object)


def frozen(plan_bytes, digest, response_bytes):
    require(hashlib.sha256(plan_bytes).hexdigest()==digest, "смена версии плана")
    result = check(parse(plan_bytes),parse(response_bytes))
    result["plan_sha256"] = digest
    result["answers_sha256"] = hashlib.sha256(response_bytes).hexdigest()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("digest")
    parser.add_argument("answers", type=Path)
    args = parser.parse_args()
    try:
        result = frozen(args.plan.read_bytes(),args.digest,args.answers.read_bytes())
    except (ValueError,OSError,OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))

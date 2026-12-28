"""Offline historical PR transition manifest. Never dispatches or authorizes work."""
from datetime import datetime
from hashlib import sha256
from statistics import median
import argparse
import json
import re
from pathlib import Path

FIELDS = {"number", "title", "state", "created_at", "head_sha", "head", "base",
          "repo", "author", "author_id"}
SHA = re.compile(r"[a-f0-9]{40}\Z")
HM = re.compile(r"ENOT-HM-(ASK|ACK) (HM-V[12]-[0-9]+|HM-OPS04-1)\Z")
REPO = 1448269839
AUTHOR = 353347556


class InvalidSnapshot(ValueError):
    """Incomplete, unexpected or ambiguous snapshot."""


def require(condition, message):
    if not condition:
        raise InvalidSnapshot(message)


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value), "invalid UTC")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InvalidSnapshot("invalid UTC") from exc


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode("utf-8")).hexdigest()


def pointer(row):
    return {k: row[k] for k in ("number", "title", "state", "created_at", "head_sha", "head")}


def validate(rows, first=785, last=1101):
    require(type(first) is int and type(last) is int and 0 < first <= last,
            "invalid range")
    require(isinstance(rows, list) and len(rows) == last-first+1, "incomplete range")
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS, "unexpected fields")
        require(type(row["number"]) is int, "invalid number")
        require(type(row["repo"]) is int and row["repo"] == REPO, "foreign repo")
        for k in ("title", "state", "head_sha", "head", "base", "author"):
            require(isinstance(row[k], str) and bool(row[k]), "invalid " + k)
        require(type(row["author_id"]) is int and row["author_id"] > 0, "invalid author")
        require(row["state"] in {"open", "closed"}, "unknown state")
        require(SHA.fullmatch(row["head_sha"]), "invalid SHA")
        timestamp(row["created_at"])
    ordered = sorted(rows, key=lambda x: x["number"])
    require([r["number"] for r in ordered] == list(range(first, last+1)),
            "missing, duplicate or out-of-range number")
    require(all(timestamp(a["created_at"]) <= timestamp(b["created_at"])
                for a,b in zip(ordered, ordered[1:])), "non-monotone timestamps")
    return ordered


def build_manifest(rows, first=785, last=1101):
    ordered = validate(rows, first, last)
    seen = set()
    series, service, other = [], [], []
    for r in ordered:
        if not r["title"].startswith("ENOT-HM"):
            other.append(r["number"])
            continue
        match = HM.fullmatch(r["title"])
        require(match is not None, "unknown HM title")
        kind, id_ = match.groups()
        require(len(id_) <= 48, "ID too long")
        require(r["author"] == "myenotshop" and r["author_id"] == AUTHOR, "foreign HM actor")
        require(r["base"] == "main", "invalid base")
        require(kind != "ASK" or r["head"] == f"enot-hm-ask-{id_}", "invalid ASK branch")
        require((id_,kind) not in seen, "duplicate HM identity (all states)")
        seen.add((id_,kind))
        (service if id_ == "HM-OPS04-1" else series).append((kind,id_,r))

    require(len(service) == 2 and [x[0] for x in service] == ["ASK","ACK"],
            "unexpected service boundary")
    require(len(series) >= 3 and len(series) % 2 == 1, "incomplete series boundary")
    cycles = []
    for i in range(0, len(series)-1, 2):
        kind1, id1, a = series[i]
        kind2, id2, b = series[i+1]
        kind3, id3, c = series[i+2]
        require((kind1,kind2,kind3) == ("ASK","ACK","ASK") and id1 == id2 and id1 != id3,
                "unpaired or overlapping HM transition")
        t1,t2,t3 = (timestamp(r["created_at"]) for r in (a,b,c))
        require(t1 < t2 < t3, "non-positive duration")
        cycles.append({"id": id1, "ask": pointer(a), "ack": pointer(b),
                       "observed_next_ask": pointer(c),
                       "ask_to_ack_s": int((t2-t1).total_seconds()),
                       "ack_to_next_s": int((t3-t2).total_seconds())})
    def stats(cs):
        x = [c["ask_to_ack_s"] for c in cs]
        y = [c["ack_to_next_s"] for c in cs]
        return {"cycles":len(cs), "ask_to_ack_s":sum(x), "ack_to_next_s":sum(y),
                "total_s":sum(x)+sum(y), "after_ack_fraction":sum(y)/(sum(x)+sum(y)),
                "median_ask_to_ack_s":median(x),"median_ack_to_next_s":median(y)}
    return {"schema":"ops04-historical-manifest/1", "range":[first,last],
            "snapshot_digest":digest(ordered),
            "authorization":False, "purpose":"historical metadata pointers only",
            "other_pr_numbers":other, "service":[pointer(x[2]) for x in service],
            "series_boundary":pointer(series[-1][2]), "cycles":cycles,
            "summary":stats(cycles),
            "by_ask_version":{v:stats(cs) for v in ("V1","V2")
                              if (cs:=[c for c in cycles if c["id"].startswith("HM-"+v+"-")])}}


def revalidate_manifest(saved, fresh_rows):
    """Exact same range freshly retrieved from trusted connector; never a dispatch check."""
    require(isinstance(saved, dict) and saved.get("schema") == "ops04-historical-manifest/1",
            "unknown manifest")
    require(isinstance(saved.get("range"), list) and len(saved["range"]) == 2, "invalid range")
    fresh = build_manifest(fresh_rows, *saved["range"])
    require(saved == fresh, "stale or altered manifest")
    return fresh


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot",type=Path)
    parser.add_argument("--check",type=Path,help="compare saved historical manifest with fresh same-range metadata")
    args=parser.parse_args()
    rows=json.loads(args.snapshot.read_text(encoding="utf-8"))
    result=(revalidate_manifest(json.loads(args.check.read_text(encoding="utf-8")), rows)
            if args.check else build_manifest(rows))
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))


if __name__=="__main__":
    main()

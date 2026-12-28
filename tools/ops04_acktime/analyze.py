"""Интервалы ASK→ACK→следующий ASK по срезу метаданных. Без сети. Запуск: python3 -I analyze.py"""
import json, re, hashlib, random
from datetime import datetime
from pathlib import Path
from statistics import median, quantiles
D = Path(__file__).resolve().parent / "data"
TITLE = re.compile(r"ENOT-HM-(ASK|ACK) (HM-V(\d+)-(\d+))")
def ts(s): return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())

def build(prs, main):
    prs = sorted(prs, key=lambda r: r["n"])
    first, rej, by = main["first"], [], {}
    for r in prs:
        m = TITLE.fullmatch(r["title"])
        if not m:
            if r["title"].startswith("ENOT-HM"): rej.append([r["n"], "служебный или иной заголовок"])
            continue
        kind, i = m[1], m[2]
        ok = r["user"] == "myenotshop" and r["same_repo"] and r["base"] == "main" and (kind == "ACK" or r["ref"] == "enot-hm-ask-" + i)
        if not ok: rej.append([r["n"], "реквизиты"]); continue
        by.setdefault(i, {"ASK": [], "ACK": []})[kind].append(r)
    asks = sorted((ts(v["ASK"][0]["created"]), v["ASK"][0]["n"], i) for i, v in by.items() if v["ASK"])
    out = []
    for k, (t0, n, i) in enumerate(asks):
        v = by[i]
        if len(v["ASK"]) != 1 or len(v["ACK"]) != 1: rej.append([n, "нет единственной пары в срезе: ACK=%d" % len(v["ACK"])]); continue
        ack = v["ACK"][0]; t1 = ts(ack["created"])
        if t1 <= t0: rej.append([n, "ACK раньше ASK"]); continue
        if k + 1 == len(asks): rej.append([n, "цензура справа"]); continue
        t2, n2, j = asks[k + 1]
        if t2 <= t1: rej.append([n, "перекрытие"]); continue
        nx = by[j]["ASK"][0]
        L = lambda f: ts(first[f]["t"]) if f in first else None
        out.append(dict(id=i, next=j, ask=n, ack=ack["n"], next_ask=n2, t0=t0, t1=t1, t2=t2, ask_head=v["ASK"][0]["head"], ack_head=ack["head"],
            itog=L(i + "-итог.md"), do_next=L(j + "-до.md"), commit_next=ts(nx["commit_time"])))
    return out, sorted(rej)

def summ(T):
    a = [x["t1"] - x["t0"] for x in T]; b = [x["t2"] - x["t1"] for x in T]; c = [x["t2"] - x["t0"] for x in T]
    assert sum(a) + sum(b) == sum(c)
    r = dict(n=len(T), ask_ack=sum(a), ack_ask=sum(b), cycle=sum(c), share=round(sum(b) / sum(c), 4), med_ask_ack=median(a), med_ack_ask=median(b), med_cycle=median(c))
    P = [x for x in T if x["itog"] and x["t1"] <= x["itog"] <= x["t2"]]
    p = [x["itog"] - x["t1"] for x in P]; q = [x["t2"] - x["itog"] for x in P]
    tot = sum(p) + sum(q)
    r["phases"] = dict(n=len(P), accept_sum=sum(p), tail_sum=sum(q), accept_med=median(p), tail_med=median(q), tail_share=round(sum(q) / tot, 4), tail_min=min(q), tail_max=max(q))
    return r

def main():
    prs = json.loads((D / "prs.json").read_text()); m = json.loads((D / "main.json").read_text())
    T, rej = build(prs, m)
    sh = prs[:]; random.Random(7).shuffle(sh); assert build(sh, m) == (T, rej)
    b = [x["t2"] - x["t1"] for x in T]; q1, _, q3 = quantiles(b, n=4, method="inclusive"); fence = q3 + 3 * (q3 - q1)
    S = {"S1_HM-V1": [x for x in T if x["id"].startswith("HM-V1-") and x["next"].startswith("HM-V1-")], "S2_V1+V2": T}
    R = dict(inputs={f: dict(bytes=(D / f).stat().st_size, sha256=hashlib.sha256((D / f).read_bytes()).hexdigest()) for f in ("prs.json", "main.json")},
             numbers=[len(prs), prs[0]["n"], prs[-1]["n"]], rejected=rej, fence=round(fence, 1))
    for k, X in S.items():
        R[k] = dict(all=summ(X))
        for name, lim in (("fence", fence), ("900", 900), ("600", 600)): R[k]["without_gt_" + name] = summ([x for x in X if x["t2"] - x["t1"] <= lim])
    R["long"] = [dict(id=x["id"], next=x["next"], ack=x["ack"], next_ask=x["next_ask"], sec=x["t2"] - x["t1"], accept=x["itog"] and x["itog"] - x["t1"], tail=x["itog"] and x["t2"] - x["itog"]) for x in T if x["t2"] - x["t1"] > 600]
    R["order"] = dict(no_itog=[x["id"] for x in T if not x["itog"]], itog_outside=[x["id"] for x in T if x["itog"] and not x["t1"] <= x["itog"] <= x["t2"]],
        do_before_itog=sum(1 for x in T if x["do_next"] and x["itog"] and x["do_next"] < x["itog"]), do_after_ask=sum(1 for x in T if x["do_next"] and x["do_next"] > x["t2"]), no_do=[x["next"] for x in T if not x["do_next"]],
        commit_before_ack=sum(1 for x in T if x["commit_next"] < x["t1"]))
    (D / "transitions.json").write_text(json.dumps(T, ensure_ascii=False, indent=0) + "\n")
    s = json.dumps(R, ensure_ascii=False, indent=1) + "\n"; (D / "intervals.json").write_text(s); return s
if __name__ == "__main__": print(main())

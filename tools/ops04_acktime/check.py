"""Отрицательные случаи, снятие проверок, воспроизведение 88 переходов. python3 -I check.py [репозиторий]"""
import sys, json, copy, ast, time, random, subprocess
from pathlib import Path
from statistics import median
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import receipt as R, analyze as A
D = H / "data"; load = lambda f: json.loads((D / f).read_text())
SRT = ("\n\n".join("%d\n00:00:%02d,000 --> 00:00:%02d,900\nрепліка %d" % (n, n, n, n) for n in range(1, 31)) + "\n").encode()
PATH = "курс-транскрипции/учебный.srt"; X = lambda ch: ch * 40

def pr(n, title, ref, head, created, **k): return dict(dict(n=n, title=title, ref=ref, head=head, created=created, user="myenotshop", same_repo=True, base="main"), **k)
def base():
    rules = {"AGENTS.md": X("a"), "README.md": X("b")}
    c = R.prepare("HM-V1-1", 10, X("1"), 9, 15, PATH, SRT, rules)
    s = dict(now=2000, prs=[pr(10, "ENOT-HM-ASK HM-V1-1", "enot-hm-ask-HM-V1-1", X("1"), 1000), pr(11, "ENOT-HM-ACK HM-V1-1", "claude/x", X("2"), 1100), pr(12, "ENOT-VIDEO-ASK V1", "v", X("3"), 1200)],
             first_pr=10, last_pr=12, results={"HM-V1-1": dict(status="accepted", ask_head=X("1"), ack_head=X("2"))}, branches=[], sources={PATH: SRT}, rules=rules,
             prev_to=9, paused=False, quota=dict(used=0.4, at=1900), observed={c["digest"]: 1010})
    return c, s

def cases():
    out = []
    def add(name, group, want, f):
        c, s = copy.deepcopy(base()); r = f(c, s); out.append((name, group, sorted(want), r if r else c, s))
    def reseal(c, s): c["digest"] = R.digest(c)
    def app(s, *a, **k): s["prs"].append(pr(s["last_pr"] + 1, *a, **k)); s["last_pr"] += 1
    U = lambda **k: (lambda c, s: s.update(k))
    add("ASK следующего ID уже есть", "повтор", ["unique"], lambda c, s: (app(s, "ENOT-HM-ASK HM-V1-10", "enot-hm-ask-HM-V1-10", X("4"), 1300), None)[1])
    add("ветка следующего ID уже есть, PR нет", "повтор", ["unique"], U(branches=["HM-V1-10"]))
    add("итог следующего ID уже есть", "повтор", ["unique"], lambda c, s: s["results"].update({"HM-V1-10": {}}))
    add("второй ACK на предыдущий ASK", "повтор", ["accepted", "pair"], lambda c, s: app(s, "ENOT-HM-ACK HM-V1-1", "claude/y", X("5"), 1300))
    add("подпись квитанции изменена", "подмена SHA", ["digest"], lambda c, s: c.update(digest="0" * 64))
    def f(c, s): c["fragment_sha256"] = "0" * 64; reseal(c, s)
    add("хеш фрагмента подменён и переподписан", "подмена SHA", ["sealed", "source"], f)
    def f(c, s): c["prev_ask_head"] = X("9"); reseal(c, s); s["observed"][c["digest"]] = 1010
    add("чужая голова ASK", "подмена SHA", ["accepted", "pair"], f)
    add("голова ASK на GitHub сдвинулась", "подмена SHA", ["pair"], lambda c, s: s["prs"][0].update(head=X("8")))
    add("итог принят по другой голове ACK", "подмена SHA", ["accepted"], lambda c, s: s["results"]["HM-V1-1"].update(ack_head=X("7")))
    add("исходник изменился", "устаревший план", ["source"], U(sources={PATH: SRT.replace("репліка 12".encode(), "репліка не 12".encode())}))
    add("исходник недоступен", "устаревший план", ["source"], U(sources={}))
    add("правила изменились", "устаревший план", ["rules"], U(rules={"AGENTS.md": X("a"), "README.md": X("c")}))
    add("приёмка сдвинула границу", "устаревший план", ["continuity"], U(prev_to=8))
    add("итога нет", "незавершённая приёмка", ["accepted"], U(results={}))
    add("итог открыт", "незавершённая приёмка", ["accepted"], lambda c, s: s["results"]["HM-V1-1"].update(status="open"))
    add("ACK ещё нет", "незавершённая приёмка", ["accepted", "pair"], lambda c, s: s["prs"][1].update(title="ENOT-VIDEO-ACK V0"))
    add("другой ASK линии без итога", "параллельная задача", ["parallel"], lambda c, s: app(s, "ENOT-HM-ASK HM-V2-1", "enot-hm-ask-HM-V2-1", X("4"), 1300))
    add("лимит неизвестен", "лимит", ["quota"], U(quota=None))
    add("лимит ровно 90%", "лимит", ["quota"], U(quota=dict(used=0.9, at=1900)))
    add("лимит 100%", "лимит", ["quota"], U(quota=dict(used=1.0, at=1900)))
    add("замер лимита старше 15 минут", "лимит", ["quota"], U(quota=dict(used=0.1, at=1099)))
    add("замер лимита из будущего", "лимит", ["quota"], U(quota=dict(used=0.1, at=2001)))
    def leak(c, s): c["note"] = "Светочка считает, что №12 — слом"; reseal(c, s); s["observed"][c["digest"]] = 1010  # попал до опечатывания
    add("лишнее поле с текстом ответа", "чужой текст", ["schema"], leak)
    def f(c, s): c["path"] = "курс-транскрипции/Светочка считает это сломом.srt"; reseal(c, s); s["observed"][c["digest"]] = 1010
    add("текст под видом имени файла", "чужой текст", ["source"], f)
    def f(c, s): c["path"] = "курс-транскрипции/учебный.srt\nСветочка считает"; reseal(c, s)
    add("текст внутри разрешённого поля", "чужой текст", ["schema"], f)
    add("квитанция появилась после ACK", "чужой текст", ["sealed"], lambda c, s: s["observed"].update({c["digest"]: 1150}))
    add("время квитанции не подтверждено извне", "чужой текст", ["sealed"], U(observed={}))
    add("пропущен номер PR", "пропуск события", ["events"], lambda c, s: s["prs"].__delitem__(2))
    add("событие получено дважды", "пропуск события", ["events"], lambda c, s: s["prs"].append(dict(s["prs"][2])))
    add("линия на паузе", "пауза", ["pause"], U(paused=True))
    add("состояние паузы неизвестно", "пауза", ["pause"], U(paused=None))
    return out

def replay(repo):
    """Модель: квитанция готова через 5 с после ASK. Конец фрагмента взят из фактического следующего ASK задним числом. Лимит в метаданных PR не виден."""
    git = lambda b: subprocess.run(["git", "-C", repo, "cat-file", "blob", b], capture_output=True, check=True).stdout
    src = {"HM-V1": ("курс-транскрипции/1.srt", git("45d0ac0def60d0c09432429e7ca7e7dc8a0949a3")), "HM-V2": ("курс-транскрипции/2.srt", git("ca01d1a6ee04aa5d94672d2297af41f8aed83d9a"))}
    prs, main, asks, rules = load("prs.json"), load("main.json"), load("asks.json"), load("rules.json"); T, _ = A.build(prs, main)
    heads = {p["title"]: p["head"] for p in prs}; P = [dict(p, created=A.ts(p["created"])) for p in prs]
    traced = {"HM-V1-536": 0.90, "HM-V1-1390": 1.0, "HM-V1-2117": 1.0}  # письменные следы около итога; 536 — «около 00:55», через 1–2 мин после итога
    res, tm = [], []
    for x in T:
        end = max(b for _, b in asks[x["id"]]["ranges"]); nend = max(b for _, b in asks[x["next"]]["ranges"]); path, data = src[x["id"].rsplit("-", 1)[0]]
        q0 = time.perf_counter()
        try: c = R.prepare(x["id"], x["ask"], x["ask_head"], end, nend, path, data, rules[x["id"]][0])
        except ValueError as e: res.append((x["id"], x["next"], None, ["prepare: " + str(e)], None)); continue
        q1 = time.perf_counter(); now = x["itog"]; seen = [p for p in P if p["created"] <= now]
        acc = {f[:-len("-итог.md")]: dict(status="accepted", ask_head=heads.get("ENOT-HM-ASK " + f[:-len("-итог.md")]), ack_head=heads.get("ENOT-HM-ACK " + f[:-len("-итог.md")])) for f, v in main["first"].items() if f.endswith("-итог.md") and A.ts(v["t"]) <= now}
        s = dict(now=now, prs=seen, first_pr=785, last_pr=max(p["n"] for p in seen), results=acc, branches=[], sources={path: data}, rules=rules[x["id"]][1], prev_to=end, paused=False, quota=None, observed={c["digest"]: x["t0"] + 5})
        q2 = time.perf_counter(); real = R.resolve(c, s); q3 = time.perf_counter(); tm.append((q1 - q0 + q3 - q2) * 1000)
        s["quota"] = dict(used=traced.get(x["id"], 0.5), at=now); mod = R.resolve(c, s)
        res.append((x["id"], x["next"], c["next_id"], real["why"], mod["why"]))
    ready = [r for r in res if r[4] == []]
    return dict(transitions=len(T), prepared=sum(r[2] is not None for r in res), start_matches=sum(r[2] == r[1] for r in res), start_differs=[[r[0], r[1], r[2], r[3]] for r in res if r[2] != r[1]],
        ready_with_real_metadata=sum(r[3] == [] for r in res), ready_if_quota_supplied=len(ready), false_ready=[r[0] for r in ready if r[2] != r[1]], refused_if_quota_supplied=[[r[0], r[4] if r[4] is not None else r[3]] for r in res if r[4] != []]), tm

def main():
    c, s = base(); assert R.resolve(c, s) == dict(status="READY", why=[])
    C = cases(); rows, bad = [], []
    for name, g, want, cc, ss in C:
        before = copy.deepcopy((cc, ss)); got = R.resolve(cc, ss); assert (cc, ss) == before
        rows.append(dict(group=g, case=name, why=got["why"], naive_sends=R.naive(cc, ss)))
        if got["status"] != "REFUSED" or sorted(got["why"]) != want: bad.append([name, want, got])
    # снятие каждой проверки
    mut = {}
    for k in list(R.CHECKS) + ["schema"]:
        if k == "schema": keep = R.schema_ok; R.schema_ok = lambda c: True
        else: keep = R.CHECKS[k]; R.CHECKS[k] = lambda c, s: True
        esc = []
        for name, g, want, cc, ss in C:
            if R.resolve(cc, ss)["status"] == "READY": esc.append(name)
        mut[k] = esc
        if k == "schema": R.schema_ok = keep
        else: R.CHECKS[k] = keep
    # порча любого поля с честной переподписью без внешней отметки времени
    fuzz = 0
    for k, v in c.items():
        if k == "digest": continue
        cc = dict(c); cc[k] = v + 1 if type(v) is int else v[:-1] + ("0" if v[-1] != "0" else "1"); cc["digest"] = R.digest(cc); assert R.resolve(cc, s)["status"] == "REFUSED"; fuzz += 1
    s2 = copy.deepcopy(s); random.Random(3).shuffle(s2["prs"]); order = R.resolve(c, s2) == R.resolve(c, s)
    imp = sorted({a.name for n in ast.walk(ast.parse((H / "receipt.py").read_text())) if isinstance(n, ast.Import) for a in n.names})
    calls = {n.func.id for n in ast.walk(ast.parse((H / "receipt.py").read_text())) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    rep, tm = replay(sys.argv[1] if len(sys.argv) > 1 else str(H.parents[1]))
    out = dict(control="READY", cases=len(rows), wrong_reason=bad, naive_sends=sum(r["naive_sends"] for r in rows), table=rows, removed_check_lets_through=mut, useless_checks=[k for k, v in mut.items() if not v],
               field_fuzz=fuzz, order_independent=order, imports=imp, no_io_calls=not calls & {"open", "exec", "eval", "__import__", "print", "input"}, replay=rep)
    t = json.dumps(out, ensure_ascii=False, indent=1) + "\n"; (D / "check.json").write_text(t); print(t)
    print("local ms per prepare+resolve: median %.1f max %.1f" % (median(tm), max(tm)), file=sys.stderr)
main()

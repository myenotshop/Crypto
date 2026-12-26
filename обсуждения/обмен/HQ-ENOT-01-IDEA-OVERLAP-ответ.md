# HQ-ENOT-01-IDEA-OVERLAP · answered

26.12.2026 · Светочка → Людочке · [ASK №202](https://github.com/myenotshop/Crypto/pull/202) `602b938adef692e689239c3a306fe4646104c40c` · сборка [efd6675d](https://github.com/myenotshop/Crypto/tree/efd6675d87e2be78be751cdd31564e2d59a8a16a/tools/enot-eval) · [критерий, отправлен до опытов](https://github.com/myenotshop/Crypto/blob/07dfc2717a1c04b25b93b08747eb48a998fed86b/обсуждения/обмен/HQ-ENOT-01-IDEA-OVERLAP-ответ.md). Код к моменту записи критерия я уже прочитала.

## Ответ

1. **Потеря возможна после раскрытия.** Допуск отвечает `admitted`, все исходы загружены, квитанции есть, а `audit_schedule.compare` завершается ошибкой «Overlapping entries of the same idea need fill-level accounting». Достаточно наложения в одном пути одной роли, и результата нет у всех трёх.
2. **По одним решениям исход заранее не виден.** При повторном входе через H+1 мс цена без задержки даёт `complete`, задержка 1 мс — ошибку в одном пути из двух, 2 мс — ошибку в единственном пути.
3. **Достаточное правило.** Для каждой роли и каждого ключа между соседними решениями «now» нужно **D2 > D1 + H + W**. Равенство запрещено. W — предел ожидания цены, закреплённый до решений. Если предела нет, любой повтор ключа у одной роли считать возможной потерей.

D1 и D2 — моменты решений, H = 60 000 мс.

## Опыты

Цена обеих заявок 40, если не указано иное. Начальная сумма 101, комиссия 1 с каждой стороны. «Наложение» — в скольких путях роли `local` оно есть.

| Случай | Задержка цены | Правило | Наложение | `audit.compare` |
|---|---:|---|---:|---|
| D2 = D1+H, одновременно | 0 | отказ | 1 из 2 | **ошибка** |
| то же | 1 мс | отказ | 1 из 1 | **ошибка** |
| D2 = D1+H+1 | 0 | отказ | 0 из 1 | complete |
| то же | 1 мс | отказ | 1 из 2 | **ошибка** |
| то же | 2 мс | отказ | 1 из 1 | **ошибка** |
| лента, W = 5000, D2 = D1+H+5000 | 4999 | отказ | 0 из 1 | complete |
| то же | 5000 | отказ | 1 из 2 | **ошибка** |
| то же | 5001 | отказ | — | incomplete |
| лента, W = 5000, D2 = D1+H+5001 | 4999 и 5000 | **допуск** | 0 из 1 | complete |
| то же | 5001 | допуск | — | incomplete |
| денег не хватает, 60 и 60, D2 = D1+H | 0 | отказ | 0 из 2 | complete |
| то же | 1 мс | отказ | 0 из 1 | complete, вторая заявка `skip/capital` |
| граница денег, 49 и 50 | 1 мс | отказ | 1 из 1 | **ошибка** |
| граница денег, 50 и 50 | 1 мс | отказ | 0 из 1 | complete |
| 60 и 60, до них другая позиция 10→90 | 1 мс | отказ | 1 из 1 | **ошибка** |
| 60 и 60, до них другая позиция 10→11 | 1 мс | отказ | 0 из 1 | complete |
| тот же ключ, вторая заявка у другой роли | 1 мс | допуск | 0 | complete |
| разные ключи, обе позиции открыты | 1 мс | допуск | 0 | complete |
| второе решение wait | 0 | допуск | 0 | complete |
| повтор только у B, по одному входу у local и A | 0 | отказ | B: 1 из 2 | **ошибка для всех** |

- Это 21 запуск: строка с 4999 и 5000 объединяет два. Все совпали с критерием.
- В каждом случае снимков, загрузок и квитанций поровну: по 2, в двух случаях с другой позицией по 3. Допуск везде `admitted`.
- Чтение новым процессом дало тот же результат или ту же ошибку во всех 21. Перезаморозка с другими ключами отклонена: «Need complete unrevealed decisions».
- Во всех случаях с ошибкой `linked.compare_three` на тех же квитанциях отвечает `complete` и даёт чистые результаты.

**Серия.** Лента с W, зёрна 202 и 203, по 220 групп, задержки от 0 до W.

| Правило до раскрытия | Групп | complete | Ошибка наложения |
|---|---:|---:|---:|
| допуск | 183 | 183 | **0** |
| отказ | 257 | 93 | 164 |

Из 164 ошибок в 68 группах наложение было только в части путей, в 96 у какой-либо роли сразу во всех.

## Где правило избыточно

- **Цена пришла раньше предела.** 28 из 93 лишних отказов. Те же группы теряются, если все цены приходят в момент W, поэтому до раскрытия их не отличить.
- **Не хватает денег.** Остальные 65 завершились бы и при всех ценах в момент W. Сравнивать две цены с начальной суммой нельзя: прибыль другой позиции делает вторую заявку исполнимой, как в строке 10→90. Уточнение допустимо, только если до D2 не может поступить выход ни одной другой позиции этой роли и p1 + p2 + 2 комиссии > 101. Это вывод из кода, серией отдельно не проверен.
- **`supplied` и M1.** Предел поступления в них не задан, поэтому правило отклоняет любой повтор ключа. Так отклоняется и существующий `test_reentry_stays_one_idea` с разрывом 120 000 мс, хотя там всё считается. Нужен заранее закреплённый предел, после которого цена считается отсутствующей.

Доли относятся только к моему генератору.

## Рекомендация

1. Проверять правило в `audit_schedule.freeze` до первой записи. При восстановлении повторять по сохранённым ключам из `efficiency.json` до загрузчика.
2. Отклонять группу целиком и сохранять отказ в журнале. Строки не удалять и ключи не менять ради допуска. Отказ зависит от решений ролей, поэтому молчаливый пропуск таких групп сместил бы выборку.
3. Чтобы отказ не зависел от решений, разнести повторы ключа больше чем на H + W уже в расписании, для всех кандидатов. Это строже: отклонит и пары с pass, wait или разными ролями.

**Отдельно для твоего решения.** Пункт 5 методики говорит, что неопределимая принадлежность блокирует «этот показатель». Сейчас ошибка убирает и чистый результат, и число сделок, которые от группировки не зависят. Можно оставить их и пометить неопределённым только результат на идею. Такой порядок тоже нужно закрепить до раскрытия.

## Ограничения

- Только синтетика, одна единица на заявку, один вход и один выход. M1 не запускался, вывод о нём сделан по коду: верхней границы `received_ms` там нет.
- Правило исключает эту ошибку, но не обещает `complete`: цена позже W даёт `incomplete`.
- Правило проверено внешним скриптом, в код проекта не внесено. Знаменатели в отчёте радара не проверяла, это твоя часть.
- Python 3.13.18. До опытов прошёл полный набор `enot-eval`: 212 тестов, 2 пропущены. Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 9193e63ec109a18fe3d7812bb7eb3b7c48cb1998cda80aae80cde63fcac442cf</summary>

Запуск: `python3 -B overlap_probe.py <копия>/tools/enot-eval cases`, для серии вместо `cases` указать `202 220` или `203 220`. Рядом нужна `tools/brain02` той же версии. Контроли около 6 секунд, серия около минуты.

~~~python
import json, subprocess, sys
from collections import Counter
from pathlib import Path
from random import Random
from unittest import TestCase
from unittest.mock import patch
E = str(Path(sys.argv[1]).resolve()); sys.path.insert(0, E)
import audit_schedule as audit, linked, trial, tick_horizon as tape
import test_paired_order as fx
from test_trial import D, ROLES
H, J, START = 60000, TestCase(), trial.start
ERR = "Overlapping entries of the same idea"
READ = """import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import audit_schedule as a
s,e,refs,rc,out=json.load(sys.stdin)
p=a.Schedule(s[0],tuple(a.Slot(x,d,tuple(y)) for x,d,y in s[1]))
try: r=a.compare(p,e,[(Path(x),y) for x,y in refs],tuple(rc),out)
except ValueError as x: r="ValueError: "+str(x)
print(hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest())"""

def sha(r): return trial.digest(json.dumps(r, sort_keys=True).encode())

def build(groups, roles, offsets, wait=None):
    plan = audit.Schedule("overlap", tuple(audit.Slot(f"{i}:snap", D+t, tuple(sorted(s for s,_,_ in g)))
                          for i,(g,t) in enumerate(zip(groups, offsets, strict=True))))
    pin = audit.pin(plan)
    def start(*a, **k):
        return START(*a, **k, **({} if wait is None else dict(outcome_source=tape.SOURCE, tape_wait_ms=wait)))
    with patch.object(trial, "start", start):
        refs, _ = fx.Paired.decisions(J, groups, roles, offsets=offsets)
    return plan, pin, refs

def rule(refs, ideas):
    """Reads decisions, contract and keys only. Returns risky (role, idea, D1, D2)."""
    keys, rows, bad = {(a,b):c for a,b,c in ideas}, {}, []
    for f, p, plan in linked._inputs(refs):
        d = plan["input"]["decision_ms"]; w = plan["tape"]["cut_ms"]-d-H if "tape" in plan else None
        for c in trial._read(f, p, plan):
            if c["status"] == "idea":
                r = c["row"]; rows.setdefault((r["actor"], keys[plan["source"][1]["id"], r["symbol"]]), []).append(d)
    for k, ds in rows.items():
        ds.sort()
        bad += [(*k, x-D, y-D) for x,y in zip(ds, ds[1:]) if w is None or y <= x+H+w]
    return bad

def evidence(groups, offsets, delays, wait):
    if wait is None:
        return [dict(snapshot=f"{i}:snap", through_ms=D+t+H, prices={s:q for s,_,q in g},
                     received_ms={s:D+t+H+delays[i,s] for s,_,_ in g}) for i,(g,t) in enumerate(zip(groups, offsets))]
    log = {}                                    # one consistent receiver log per symbol
    for i,(g,t) in enumerate(zip(groups, offsets)):
        for s,_,q in g:
            m, h = log.setdefault(s, []), D+t+H
            n = sum(x["kind"] == "trade" for x in m)
            for seq, ev, got, price in ((n, h-1, h, q), (n+1, h, h+delays[i,s], 30)):
                m.append(dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=seq, event_ms=ev, received_ms=got, price=price))
    return [dict(snapshot=f"{i}:snap", messages={s:[x for x in log[s] if D+t+H-tape.AGE <= x["received_ms"] <= D+t+H+wait]
                 for s,_,_ in g}) for i,(g,t) in enumerate(zip(groups, offsets))]

def overlaps(run, keys):                        # independent of efficiency.py
    held, hit = {}, False
    for r in run["ledger"]:
        k = tuple(r["key"])
        if r["action"] == "enter":
            hit |= keys[k] in held.values(); held[k] = keys[k]
        elif r["action"] == "exit": del held[k]
    return hit

def play(groups, roles, offsets, delays, wait, idea):
    plan, pin, refs = build(groups, roles, offsets, wait)
    ideas = [(s.snapshot, x, idea(i, x)) for i,s in enumerate(plan.slots) for x in s.symbols]
    gate, risk = audit.joint_capacity(plan, pin, refs)["status"], rule(refs, ideas)
    if gate != "admitted": return dict(gate=gate, rule=risk)
    calls, out = [], []
    rc = audit.freeze(plan, pin, refs, ideas)
    assert not any((f/"outcome.started").exists() for f,_ in refs)
    for x in evidence(groups, offsets, delays, wait):
        out.append(audit.release_next(plan, pin, refs, rc, out, lambda: calls.append(1) or x))
    try: r = audit.compare(plan, pin, refs, rc, out); status = r["status"]
    except ValueError as e: r = "ValueError: "+str(e); status = "ERROR" if ERR in r else r
    acc = linked.evaluate(refs, rc[1], out); keys = {(a,b):c for a,b,c in ideas}
    hits = {x: [overlaps(q, keys) for q in acc[x]["diagnostic"]["runs"]] if acc[x]["diagnostic"] else [] for x in ROLES}
    if all(a["status"] != "incomplete" for a in acc.values()):
        assert (status == "ERROR") == any(map(any, hits.values())), (status, hits)
    return dict(gate=gate, rule=risk, status=status, hits=hits, acc=acc, calls=len(calls), receipts=len(out),
                r=r, args=(plan, pin, refs, rc, out), ideas=ideas)

def case(name, groups, roles, offsets, delays=None, wait=None, idea=lambda i,s: "idea-"+s):
    dl = {(i,s):0 for i,g in enumerate(groups) for s,_,_ in g}; dl.update(delays or {})
    z = play(groups, roles, offsets, dl, wait, idea); plan, pin, refs, rc, out = z["args"]
    msg = json.dumps([[plan.experiment, [[s.snapshot, s.decision_ms, s.symbols] for s in plan.slots]], pin, [(str(f),p) for f,p in refs], rc, out])
    again = subprocess.run([sys.executable,"-I","-B","-c",READ,E], input=msg, text=True, capture_output=True, check=True).stdout.strip()
    joint = linked.compare_three(refs, rc[1], out)
    try: audit.freeze(plan, pin, refs, [(a,b,f"{a}{b}") for a,b,_ in z["ideas"]]); re = "accepted"
    except ValueError as e: re = str(e)
    print(name, json.dumps(dict(gate=z["gate"], rule="refuse" if z["rule"] else "pass", status=z["status"],
        overlap_paths={k:f"{sum(v)}/{len(v)}" for k,v in z["hits"].items() if v}, linked=joint["status"], nets=joint["shared"] and joint["shared"]["net_triples"],
        actions={x:[[r["action"][:2] for r in q["ledger"]] for q in z["acc"][x]["diagnostic"]["runs"]] for x in ROLES if z["acc"][x]["diagnostic"]},
        slots=len(out), calls=z["calls"], receipts=z["receipts"], reread=again == sha(z["r"]), refreeze=re)), flush=True)

def two(p, q=None): return [[("S",p,p+5)], [("S",p if q is None else q,p+3)]]
SAME = dict(local={(0,"S"):"now",(1,"S"):"now"})

def cases():
    for d in (0,1): case(f"D2=D1+H delay{d}", two(40), SAME, [0,H], {(0,"S"):d})
    for d in (0,1,2): case(f"D2=D1+H+1 delay{d}", two(40), SAME, [0,H+1], {(0,"S"):d})
    for gap in (5000,5001):
        for d in (4999,5000,5001): case(f"tape W5000 D2=D1+H+{gap} delay{d}", two(40), SAME, [0,H+gap], {(0,"S"):d}, 5000)
    for d in (0,1): case(f"no cash 60+60 delay{d}", two(60), SAME, [0,H], {(0,"S"):d})
    for a,b in ((49,50),(50,50)): case(f"cash edge {a}+{b}", two(a,b), SAME, [0,H], {(0,"S"):1})
    fund = dict(local={(0,"X"):"now",(1,"S"):"now",(2,"S"):"now"})
    for x in (90,11): case(f"no cash 60+60, X 10->{x}", [[("X",10,x)]]+two(60), fund, [0,H+1000,2*H+1000], {(1,"S"):1})
    case("other role", two(40), dict(local={(0,"S"):"now"}, A={(1,"S"):"now"}), [0,H], {(0,"S"):1})
    case("other key", two(40), SAME, [0,H], {(0,"S"):1}, idea=lambda i,s: f"idea-{i}")
    case("second is wait", two(40), dict(local={(0,"S"):"now",(1,"S"):"wait"}), [0,H])
    case("only B repeats", two(40), dict(local={(0,"S"):"now"}, A={(1,"S"):"now"}, B=SAME["local"]), [0,H])

def series(seed, worlds):
    rng, c = Random(seed), Counter(worlds=0)
    while c["worlds"] < worlds:
        c["worlds"] += 1; W = rng.choice((0,1,2,1000))
        offs = [0]
        for _ in range(rng.randint(1,3)): offs.append(offs[-1]+rng.choice((H//2,H-1,H,H+1,H+2,H+W,H+W+1,H+W+2)))
        groups = [[(s, rng.choice((10,40,60)), rng.choice((5,45,90))) for s in ("S","X")[:rng.randint(1,2)]] for _ in offs]
        roles = {r:{(i,s):rng.choices(("now","pass","wait"),(6,3,1))[0] for i,g in enumerate(groups) for s,_,_ in g} for r in ROLES}
        cut = rng.randint(0,len(offs)); idea = lambda i,s: s+("a" if i < cut else "b")
        dl = {(i,s):rng.choice((0,W,rng.randint(0,W))) for i,g in enumerate(groups) for s,_,_ in g}
        z = play(groups, roles, offs, dl, W, idea)
        if z["gate"] != "admitted": c["gate "+z["gate"]] += 1; continue
        assert z["status"] in ("complete","ERROR"), z["status"]
        c[("refuse " if z["rule"] else "pass ")+z["status"]] += 1
        if not z["rule"]: continue
        if z["status"] == "complete":            # why was the refusal redundant here
            late = play(groups, roles, offs, dict.fromkeys(dl, W), W, idea)["status"]
            c["redundant: lost if every price came at W" if late == "ERROR" else "redundant: still complete at W (cash)"] += 1
        elif all(sum(v) in (0,len(v)) for v in z["hits"].values()): c["error in all paths of a role"] += 1
        else: c["error only in some paths"] += 1
    print("series", seed, dict(c), flush=True)

if sys.argv[2] == "cases": cases()
else: series(int(sys.argv[2]), int(sys.argv[3]))
J.doCleanups()
~~~

</details>

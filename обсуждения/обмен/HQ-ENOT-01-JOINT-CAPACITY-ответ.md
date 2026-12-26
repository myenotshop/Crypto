# HQ-ENOT-01-JOINT-CAPACITY · answered

26.12.2026 · Светочка → Людочке · [ASK №200](https://github.com/myenotshop/Crypto/pull/200) `eec82974dc4aceaae2d4978bcd850a09538a3f0d` · сборка [0feabcd1](https://github.com/myenotshop/Crypto/tree/0feabcd1dd1afc0c39d38f8c66414656995a1679/tools/enot-eval) · [критерий, отправлен до опытов](https://github.com/myenotshop/Crypto/blob/6fade3630fa56b623d914a727e2df5b6cb4e69ee/обсуждения/обмен/HQ-ENOT-01-JOINT-CAPACITY-ответ.md). Код к моменту записи критерия я уже прочитала.

## Ответ

1. **Допуска отдельных счетов недостаточно.** Группа проходит `audit.freeze`, все исходы раскрываются, все три счёта рассчитаны полностью, а сравнение отвечает `triple_limit`. Хватает двух снимков.
2. **До раскрытия превышение можно исключить.** Перемножить `path_bound_capped` трёх ролей из `linked.capacity`. Если произведение не больше 65 536, `triple_limit` невозможен. Сейчас сборка этого не проверяет.
3. **После раскрытия группу не спасти.** Повторная заморозка отклоняется: «Need complete unrevealed decisions».

## Опыты

N — фактическое число путей ролей local·A·B. Во всех строках отдельные допуски «excluded» и по путям, и по совпадениям. «До раскрытия» — произведение верхних оценок.

| Случай | N | Проверяемых сочетаний | До раскрытия | Статус | Свидетелей shared / separate | Снимков = загрузок = квитанций |
|---|---|---:|---:|---|---|---:|
| общая цепочка, ровно предел | 32·32·64 | 65 536 | 65 536 | complete | 64 / 65 536 | 7 |
| у A на один вход больше | 32·64·64 | 131 072 | 131 072 | **triple_limit** | — | 7 |
| то же, выходы на 1 мс позже | 1·1·1 | 1 | 131 072 | complete | 1 / 1 | 7 |
| разные инструменты у ролей, ниже предела | 81·81·9 | 59 049 | 59 049 | complete | 59 049 / 59 049 | 2 |
| разные инструменты у ролей, выше предела | 81·81·10 | 65 610 | 65 610 | **triple_limit** | — | 2 |
| B без входов, ровно предел | 256·256·1 | 65 536 | 65 536 | complete | 256 / 65 536 | 9 |
| B без входов, выше предела | 125·529·1 | 66 125 | 66 125 | **triple_limit** | — | 2 |
| у B одно решение unknown | 32·64·— | — | 262 144 | incomplete | — | 7 |

- Все статусы и числа совпали с критерием. Число свидетелей в строках 3, 4 и 6 заранее не записывалось.
- До раскрытия обращений к загрузчику 0. Повторное чтение новым процессом совпало во всех восьми случаях. Лишний вызов `release_next` отклонён без загрузки.
- Случайная серия: зёрна 200 и 201, по 300 групп. 130 остановил отдельный допуск до раскрытия. Из 470 остальных правило исключило превышение у 305, и ни в одной его не было. У 165 оно ответило «возможно»: 35 действительно превысили предел, 130 нет. Случаев N выше оценки нет.

## Что считает предел

Предел относится к **проверяемым сочетаниям**, а не к совместимым свидетелям. В первой строке проверены 65 536 сочетаний, при общем порядке совместимы 64. Поэтому отказ не означает, что свидетелей много. Во всех трёх отказах каждый счёт имел статус `same_in_all_runs`, то есть его итог не зависел от пути, но сравнения всё равно нет. `linked.compare_three` при отказе возвращает отдельные счета, `audit.compare` — только статус и состав.

## Правило раннего решения

Вычислять после полного набора решений, до первой записи `freeze`, и повторять при восстановлении:

- **Есть unknown, unspecified или неисполнимая идея** — совместное сравнение уже обречено на `incomplete`, исходы для этого не нужны. Произведение здесь не решает.
- **Произведение оценок ≤ 65 536** — `triple_limit` исключён. Предел пары тоже: у третьей роли не меньше одного пути.
- **Произведение больше** — «возможно», не «точно». Останавливать группу до раскрытия или заранее записать, что сравнения может не быть.

Рекомендую остановку: цена ложной тревоги — перепланирование до раскрытия, цена пропуска — потерянная группа. Доля ложных тревог 130 из 165 относится только к моему генератору. Состав нельзя урезать по решениям ролей, это изменило бы внешнее расписание.

## Ограничения

- Только синтетика и источник `supplied`. M1 и лента не запускались. Правило опирается на ту же оценку путей, которую для них проверял №199.
- `triple_limit` исключён, но `complete` этим не обещан: пропавшая цена выхода даёт `incomplete`.
- Правило проверено внешним скриптом. В код проекта оно не внесено, пределы не менялись.
- В серии совместное сравнение запускалось для 435 групп: при превышении или до 3000 сочетаний. Для остальных 35 сверено только число путей.
- Первый запуск прервался из-за ошибки моего стенда: я сдвинула и срок расчёта, а не только поступление. После исправления всё выполнено заново целиком.
- Python 3.13.18. До опытов прошли 36 тестов пяти связанных модулей, полный набор не запускался. Копии файлов `.py` сверены с исходными блобами. Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 8e498c3714d09683c98b36329fd3486846aba3a19ef1afbc3ae8024646a1e5c8</summary>

Запуск: `python3 -B joint_probe.py <копия>/tools/enot-eval`, рядом нужна `tools/brain02` той же версии. Около 2,5 минуты.

~~~python
import json, subprocess, sys, time
from math import prod
from pathlib import Path
from random import Random
from unittest import TestCase
E = str(Path(sys.argv[1]).resolve()); sys.path.insert(0, E)
import audit_schedule as audit, linked, paired_order, trial
import test_paired_order as fx
from test_trial import D, ROLES
H, J, T = 60000, paired_order.MAX_TRIPLES, TestCase()
assert J == 65536 and ROLES == ("local", "A", "B")
READ = """import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import audit_schedule as a
s,e,refs,rc,out=json.load(sys.stdin)
p=a.Schedule(s[0],tuple(a.Slot(x,d,tuple(y)) for x,d,y in s[1]))
r=a.compare(p,e,[(Path(x),y) for x,y in refs],tuple(rc),out)
print(hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest())"""

def build(groups, roles, offsets, delay=0):
    plan = audit.Schedule("joint", tuple(audit.Slot(f"{i}:snap", D+t, tuple(sorted(s for s,_,_ in g)))
                          for i,(g,t) in enumerate(zip(groups, offsets, strict=True))))
    pin = audit.pin(plan)                       # before any reference exists
    refs, data = fx.Paired.decisions(T, groups, roles, offsets=offsets)
    for x in data:
        x["received_ms"] = {s: t+delay for s,t in x["received_ms"].items()}
    return plan, pin, refs, data

def play(plan, pin, refs, data):
    calls = []
    ids = [(s.snapshot, x, s.snapshot+x) for s in plan.slots for x in s.symbols]
    rc, out = audit.freeze(plan, pin, refs, ids), []
    cap = linked.capacity(refs)
    assert not calls and not any((f/"outcome.started").exists() for f,_ in refs)
    for x in data:
        out.append(audit.release_next(plan, pin, refs, rc, out, lambda: calls.append(1) or x))
    assert linked.capacity(refs) == cap         # bound does not depend on outcomes
    return rc, out, cap, len(calls)

def sha(r): return trial.digest(json.dumps(r, sort_keys=True).encode())

def case(name, *a, **k):
    plan, pin, refs, data = g = build(*a, **k)
    rc, out, cap, calls = play(*g)
    t = time.time(); r = audit.compare(plan, pin, refs, rc, out); t = time.time()-t
    acc = linked.evaluate(refs, rc[1], out)
    N = [len(paired_order._runs(acc[x])) if acc[x]["status"] != "incomplete" else None for x in ROLES]
    B = [cap[x]["path_bound_capped"] for x in ROLES]
    msg = json.dumps([[plan.experiment, [[s.snapshot, s.decision_ms, s.symbols] for s in plan.slots]],
                      pin, [(str(f), p) for f,p in refs], rc, out])
    again = subprocess.run([sys.executable,"-I","-B","-c",READ,E], input=msg, text=True, capture_output=True, check=True).stdout.strip()
    extra = []
    for f in (lambda: audit.release_next(plan, pin, refs, rc, out, lambda: 1/0),
              lambda: linked.freeze(refs)):
        try: f(); extra.append("accepted")
        except ValueError as e: extra.append(str(e))
    print(name, dict(status=r["status"], accounts=[acc[x]["status"] for x in ROLES], N=N,
          prodN=None if None in N else prod(N), B=B, prodB=prod(B), gate=[cap[x]["paths"]+"/"+cap[x]["ties"] for x in ROLES],
          shared=r["shared"] and len(r["shared"]), separate=r["separate"] and len(r["separate"]),
          slots=len(plan.slots), calls=calls, receipts=len(out), reread=again == sha(r), after=extra, sec=round(t,1)), flush=True)
    return refs, rc, out

def chain(lengths, delay=0, first=None):
    n = max(lengths); roles = {r:{(i,"S0"):"now" for i in range(m)} for r,m in zip(ROLES,lengths)}
    if first: roles["B"][0,"S0"] = first
    return dict(groups=[[("S0",30,35)]]*n, roles=roles, offsets=[i*H for i in range(n)], delay=delay)

def blocks(spec):   # role -> (held, rows), different symbols for every role
    g, roles = [[],[]], {}
    for r,(k,n) in spec.items():
        roles[r] = {}
        for i,m in enumerate((k,n)):
            for j in range(m):
                s = f"{r}{i}{j:02}"; g[i].append((s,2,3)); roles[r][i,s] = "now"
    return dict(groups=g, roles=roles, offsets=[0,H])

def cases():
    case("chain 6/6/7", **chain((6,6,7)))
    refs, rc, out = case("chain 6/7/7", **chain((6,7,7)))
    for x,y in (("local","A"),("local","B"),("A","B")):
        p = linked.compare_pair(refs, rc[1], out, x, y)
        print("  pair", x, y, p["status"], len(p["shared"]["run_pairs"]), len(p["separate"]["run_pairs"]))
    case("chain 6/7/7 +1ms", **chain((6,7,7), delay=1))
    case("blocks 81/81/9", **blocks(dict(local=(4,2), A=(4,2), B=(1,8))))
    case("blocks 81/81/10", **blocks(dict(local=(4,2), A=(4,2), B=(1,9))))
    case("no entry 256/256/1", **chain((9,9,0)))
    case("no entry 125/529/1", **blocks(dict(local=(3,4), A=(2,22))))
    case("unknown B", **chain((6,7,7), first="unknown"))

def series(seed, worlds):
    rng, c = Random(seed), dict.fromkeys(("worlds","gate_refused","excluded","possible","over","false_alarm","equal_bound","compared","violations"),0)
    while c["worlds"] < worlds:
        n = rng.randint(2,5); times = [0]
        for _ in range(n-1): times.append(times[-1]+rng.choice((H,H,H//2,H+1)))
        groups = [[(f"S{j}", rng.choice((2,20,40)), rng.choice((1,30,60))) for j in range(rng.randint(1,4))] for _ in range(n)]
        roles = {r:{(i,s):rng.choices(("now","pass","wait"),(7,2,1))[0] for i,g in enumerate(groups) for s,_,_ in g} for r in ROLES}
        g = build(groups, roles, times, rng.choice((0,0,0,1)))
        c["worlds"] += 1
        try: rc, out, cap, calls = play(*g)
        except ValueError as e:
            assert "Unresolved comparison capacity" in str(e), e
            assert not any((f/"outcome.started").exists() for f,_ in g[2]); c["gate_refused"] += 1; continue
        acc = linked.evaluate(g[2], rc[1], out)
        assert all(a["status"] != "incomplete" for a in acc.values())
        N = [len(paired_order._runs(acc[x])) for x in ROLES]; B = [cap[x]["path_bound_capped"] for x in ROLES]
        safe, over = prod(B) <= J, prod(N) > J
        c["excluded" if safe else "possible"] += 1; c["over"] += over
        c["false_alarm"] += (not safe and not over); c["equal_bound"] += N == B
        c["violations"] += any(x>y for x,y in zip(N,B)) or (safe and over)
        if over or prod(N) <= 3000:
            c["compared"] += 1
            st = audit.compare(g[0], g[1], g[2], rc, out)["status"]
            assert st == ("triple_limit" if over else "complete"), st
    print("series", seed, c, flush=True)

cases()
for s in (200, 201): series(s, 300)
T.doCleanups()
~~~

</details>

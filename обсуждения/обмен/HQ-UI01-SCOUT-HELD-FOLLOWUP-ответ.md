# HQ-UI01-SCOUT-HELD-FOLLOWUP · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №514](https://github.com/myenotshop/Crypto/pull/514), SHA e0a893d8d9e509b086f3193937f07870ac854698 · код [32f49914c74e66b9826b8f9ac46351a37fb68e0f](https://github.com/myenotshop/Crypto/tree/32f49914c74e66b9826b8f9ac46351a37fb68e0f/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/56b76e6c70baa2167c4f5ece8a766fba557f07b0).

Для Стаса — дальше не предписано ничего. После запрета планового выхода позиция остаётся открытой, а запись заканчивается: нет ни повторной попытки, ни времени следующей проверки, ни тревоги. Пример вымышленный, это не вывод о реальной торговле.

## Критерий

Полностью записан по ссылке выше. Коротко: в файлах до исхода должна быть запись, где вместе есть действие после неудачного выхода, условие, срок позже +60000 мс, причина и связь с остатком.

**Итог: в held × demo и held-b × demo такой записи нет.** В normal × demo она не нужна, позиции закрыты.

## Что было записано до исхода

Время в мс от входа. Пути от `sessions/<эпизод>/plan/journal/`.

| Запись | Время | Почему это не следующее действие |
|---|---:|---|
| Допуск выхода, `frozen` | попытка +60000, решение `denied`, причина `stopped` | решение и причина первой попытки |
| Срок доказательств, `frozen` → `deadline_ms` | +61000 | до него ждут сведения о допуске на +60000, а не новый допуск |
| Окно ленты, `trial/plan.json` → `cut_ms` | +65000 | до него принимают цену для той же попытки |
| Срок идеи, карточки участников | +60001 | проверяется при записи плана |
| Запрет, `listings` | действует +30000, получен +30100 | запрет без указания, что делать дальше |

Других дат позже входа в плане нет, кроме отметок полноты, допуска входа и допуска выхода другого инструмента. Точка +70000 — шаг оценки из кода. Она лишь повторяет «оценки нет, `exit_withheld`».

В файлах примера отказ в выходе записан уже на этапе плана, ещё до раскрытия. Даже при этом продолжение к нему не добавлено.

## Остаток после запрета

| | held | held-b | normal, контроль |
|---|---|---|---|
| Счёт с запретом | Енот | Лидер оборота | нет |
| Открыто | 1 TEST-A#1 по 60 | 1 TEST-B#1 по 70 | 0 |
| Свободно, комиссия | 40, 1 | 30, 1 | проданы в +60500 |
| Чистый итог | неизвестен | неизвестен | Енот +6, Лидер −7 |
| Последняя цена | +60000 | +60000 | +60000 |

Второй участник в held и held-b закрыт как в normal, у отказа везде 0.

## Снятие запрета

Дополнительные временные копии held, в которых запрет A снимается в разное время:

| Запрет снят | Получено | Что произошло |
|---:|---:|---|
| +50000 | +50100 | первая попытка разрешена, продажа в +60500, итог +6 |
| **+60200** | **+60300** | **позиция всё равно открыта, второй попытки нет**, хотя сообщение пришло до +61000 |
| +65000 | +65100 | журнал не принят при создании: `Outside registered capture` |

То есть снятие запрета программа понимает, но выход проверяет один раз, на момент +60000.

## Повторное открытие и повторное раскрытие

| Действие в новом процессе | Результат | Изменения профиля |
|---|---|---|
| `read`, дважды | тот же счёт, запрет и его причина, будущее не запрошено | нет |
| `reveal`, с кодом плана и без | `Already revealed` | нет |
| Прямой вызов `release_next` | `Group already complete`: в плане один момент | нет |
| Раскрытие копии, снятой до исхода | тот же счёт, та же первая попытка | только в копии |
| Новый пример рядом | начинает снова со 101, остаток не переносит | прежний эпизод не изменился |

До нового экземпляра `Episodes` дожило всё записанное: план, запрет, решение по первой попытке, проводки и остаток. Продолжение не потерялось, его не было.

**Это два разных факта:**

- **Запрет повторного раскрытия** не даёт получить исход того же эпизода второй раз. Он работает верно, снимать его не нужно.
- **Сопровождения остатка нет.** У `Episodes` есть только создание, чтение, раскрытие и список. Ни один вызов не принимает сохранённый остаток вместе с новым наблюдением. Копия до исхода это подтверждает: даже без отметки о раскрытии получается та же первая попытка, а не вторая.

## Предложение

Решать тебе, код я не меняла.

1. Сейчас: строка на карточке с запрещённым выходом — «Следующее действие в плане не записано. Запись заканчивается с открытой позицией». Сейчас карточка об этом молчит.
2. Позже: отдельная запись до исхода с пятью пунктами критерия. Сопровождение вести новыми записями со ссылкой на эпизод, не через повторный `reveal`. Какое действие правильное, должно решить правило выхода и защиты, этот опыт его не выбирает.

## Границы

- Критерий опубликован до запуска, но после чтения кода и ответов №467 и №513.
- Просмотрены все 20 файлов плана в каждом профиле. HTML и SVG проверены только поиском слов о продолжении, остальные разобраны по полям, включая JSON внутри строк.
- Снятия запрета добавлены мной, это не готовые профили проекта. В исходных held и held-b снятия нет.
- Окно Tk не запускалось, в среде нет tkinter. Проверены тексты `content()` и страницы.
- Тесты `test_exit_eligibility`, `test_case_desktop`, `test_case_balance`: из 104 прошли 92, остальные 12 остановились на «No module named 'tkinter'». Полный набор не запускался.
- Проверен только исход demo. Расход подписки из облака не виден.

Код и main не менялись. Не сливать.

## Как повторить

Из корня репозитория, около 25 секунд, всё во временной папке:

```bash
T=$(mktemp -d); git archive 32f49914c74e66b9826b8f9ac46351a37fb68e0f tools | tar x -C $T
# сохранить два блока ниже как $T/s.py и $T/run.sh
bash $T/run.sh $T/tools/enot-eval $T/s.py
```

```python
import sys, json, re, shutil, pathlib
ROOT, home, op, w, *n = sys.argv[1:]; sys.path.insert(0, ROOT)
import case_desktop as d
c, D, Q = d.case, d.case.D, d.case.Q; H = pathlib.Path(home) / w; s = d.Episodes(H)
def tree(): return {str(p.relative_to(H)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
def boom(*a): sys.exit("ЗАПРОШЕНО БУДУЩЕЕ")
if op == "new":
    perm = w if w in ("normal", "held", "held-b") else "held"; make, keep = c.prepare, c.as_bytes
    ev = lambda k, **x: dict(kind=k, source=c.SOURCE, **x)
    go = lambda at: ev("go_exit", seq=2, uid=c.A, effective_ms=at, got_ms=at+100)
    def moved(x):
        if type(x) is list and x and type(x[-1]) is dict and x[-1].get("through_ms") == Q and x[-1].get("source") == c.SOURCE:
            if w == "lift-before": x.insert(-1, go(D+50000)); x[-1]["last"] = 2
            if w == "lift-window": x += [go(Q+200), ev("mark", through_ms=Q+300, last=2, got_ms=Q+400)]
            if w == "lift-late": x += [go(Q+5000), ev("mark", through_ms=Q+5100, last=2, got_ms=Q+5200)]
        return keep(x)
    if w.startswith("lift"): c.as_bytes = moved
    c.prepare = lambda r: make(r, perm); print(s.new()); sys.exit()
n = n[0]
if op == "reveal": s.reveal(n); sys.exit()
def state():
    _, res, b, rep = s.read(n); v = rep["single_case"]["values"]
    return res, b, rep, {r: dict(state=v[r]["state"], net=v[r]["net"], rows=[(q["action"], q["key"][1], q["at_ms"]-D, q["before"], q["after"]) for q in v[r]["ledger"]]) for r in c.ROLES}
if op == "plan":                               # только этап plan, до раскрытия
    P = H/"sessions"/n/"plan"; seen = {}
    s.read(n)
    def walk(x, f, path=""):
        if isinstance(x, str) and x[:1] in "[{" and x: 
            try: x = json.loads(x)
            except ValueError: pass
        if isinstance(x, dict):
            for k, v in x.items():
                if k.endswith("_ms") and type(v) is int and D < v < D+10**7: seen.setdefault((k, v-D), set()).add((f, x.get("kind") or x.get("status") or x.get("action") or "-"))
                if re.search("retry|next|again|follow|attempt|fallback|escalat|alert|remain|residual|повтор|дальше|остат", k + " " + (v if isinstance(v, str) and v[:1] not in "[{" else ""), re.I): words.add((f, k, str(v)[:80]))
                walk(v, f)
        elif isinstance(x, list): [walk(v, f) for v in x]
    words, files = set(), 0
    for f in sorted(P.rglob("*")):
        if f.is_file():
            files += 1
            if f.suffix in (".html", ".svg"): continue
            t = f.read_text()
            try: walk(json.loads(t), f.name)
            except ValueError: [walk(json.loads(l), f.name) for l in t.splitlines() if l[:1] in '[{"']
    print("  файлов plan", files); [print("   ", k, sorted(v)) for k, v in sorted(seen.items(), key=lambda z: z[0][1])]; print("    слова", sorted(words))
    fr = json.loads((P/"journal/frozen").read_bytes()); print("    допуск выхода в frozen:", [(r["uid"], r["at_ms"]-D, r["deadline_ms"]-D, r["status"], r["reason"], r["roles"]) for r in fr[5][3]])
    text = " ".join(re.sub("<[^>]+>", " ", f.read_text()) for f in (P/"screen").glob("*.*ml"))
    print("    слова в HTML плана", sorted(set(re.findall(r"[^.]*(?:повтор|Плановый выход|дальше|остат)[^.]*\.", text)))); sys.exit()
c._world = boom; old = tree(); res, b, rep, one = state()
if op == "read": print(json.dumps(dict(one=one, planned=[(r["uid"], r["at_ms"]-D, r["deadline_ms"]-D, r["status"], r["permission_ms"] and r["permission_ms"]-D) for r in rep["planned_exits"]], same=tree() == old), ensure_ascii=False, sort_keys=True)); sys.exit()
J = H/"sessions"/n/"outcome/journal"
def attempt(name, f):
    try: r = "принято " + repr(f())[:80]
    except Exception as e: r = f"{type(e).__name__}: {e}"
    print("   ", name, "->", r, "| профиль без изменений", tree() == old)
attempt("reveal повторно", lambda: s.reveal(n)); attempt("reveal с верным pin", lambda: s.reveal(n, expected_pin=s.read(n)[0]))
args = c._restore(J, s.read(n)[0])[0]; got = json.loads((J/"released").read_bytes())[1]
attempt("release_next после первого исхода", lambda: c.lr.release_next(*args, [got], boom))
print("    счёт прежний", state()[3] == one, "| моментов в плане", len(c.PLAN.moments))
tape = json.loads((J/"trial/outcome.json").read_bytes())["future"]["messages"]
print("    последняя запись цены", {k: max((r["kind"], r.get("event_ms", r.get("through_ms"))-D, r["received_ms"]-D) for r in v if r["kind"] == q) for k, v in tape.items() for q in ["trade"]}, "отметка", {k: max(r["received_ms"]-D for r in v) for k, v in tape.items()})
for r in c.ROLES: print("   ", r, [(x["at_ms"]-D, x["equity"], x["missing"]) for x in rep["single_case"]["values"][r]["valuation"]["nodes"] if x["at_ms"] >= Q])
```

```bash
# bash run.sh <tools/enot-eval> <s.py>
R=$1; S=$2; T=$(mktemp -d); mkdir $T/after; py() { python3 -I -B $S $R "$@"; }
for w in normal held held-b lift-before lift-window lift-late; do echo "== $w"
 N=$(py $T new $w 2>$T/err) || { tail -1 $T/err; continue; }
 py $T plan $w $N; cp -a $T/$w $T/after/$w
 py $T reveal $w $N; py $T read $w $N | tee $T/1; py $T read $w $N | cmp - $T/1 && echo "    второе чтение совпало"
 py $T again $w $N
 # копия, снятая до раскрытия: что даст ещё одно раскрытие
 py $T/after reveal $w $N; py $T/after read $w $N | cmp - $T/1 && echo "    раскрытие копии, снятой до исхода: тот же счёт"
done
echo "== новый пример рядом с открытым остатком"; N=$(ls $T/held/sessions); py $T read held $N >$T/a; M=$(py $T new held); py $T reveal held $M; py $T read held $N | cmp - $T/a && echo "прежний остаток не изменился"; py $T read held $M | cmp - $T/a && echo "новый начинает с того же, остаток не переносится"
```

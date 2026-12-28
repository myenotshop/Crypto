# HQ-UI01-SCOUT-OPPOSITE-PATHS · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №460](https://github.com/myenotshop/Crypto/pull/460) `5f222ce606eaa8408ffe0c1b73e32a9bd1e660c5` · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/db74a9fa201bfec165483b0648c3ebeba567be6e/обсуждения/обмен/HQ-UI01-SCOUT-OPPOSITE-PATHS-ответ.md) `db74a9fa201bfec165483b0648c3ebeba567be6e` · сборка `897aa9ea3d9d51ed0bd596c6bdbeccc0536bded1`.

Для Стаса — нет, окно не различит. В одном учебном примере цена сначала поднялась выше цели, потом упала ниже отмены, в другом наоборот. После перезапуска весь текст окна одинаковый. В сохранённом журнале порядок есть. Проверено на вымышленных ценах.

## Пара

План сохранён один раз, профиль скопирован в две папки. План A у Енота: вход 60, отмена 40, цель 80. Сделки A №1 и №3 переставлены местами, остальное одинаково.

| Сделка A | Событие / получение от решения, мс | Цель раньше | Состояние | Отмена раньше | Состояние |
|---|---|---:|---|---:|---|
| №1 | +9 999 / +10 000 | **85, выше цели** | открыта, счёт 125 | 55 | открыта, счёт 95 |
| №2 | +19 999 / +20 000 | **35, ниже отмены** | открыта, счёт 75 | **35, ниже отмены** | открыта, счёт 75 |
| №3 | +29 999 / +30 000 | 55 | открыта, счёт 95 | **85, выше цели** | открыта, счёт 125 |
| №4 | +39 999 / +40 000 | 35 | открыта, счёт 75 | 35 | открыта, счёт 75 |
| №5 | +49 999 / +50 000 | 64 | открыта, счёт 104 | 64 | открыта, счёт 104 |
| №6 | +59 999 / +60 000 | 68 | открыта, счёт 107 | 68 | открыта, счёт 107 |

Счёт — свободные 40 плюс цена A, оценка задним числом в момент получения. Полнота по каждой цене подтверждалась ещё через 500 мс. Продажа по 68 в обеих копиях зачислена в +60 500 мс, по сроку. Ни цель, ни отмена не исполнялись.

## Что совпало и что нет

| Проверка | Итог |
|---|---|
| Файлы плана, байт в байт | совпали |
| Минимум 35, максимум 85, выход 68, комиссии 2, все проводки Енота | совпали |
| Чистый итог: Енот +6, лидер оборота −7, отказ 0 | совпал |
| Счета лидера оборота и отказа целиком, лента B и C | совпали |
| **Все строки `content()`** | **совпали** |
| HTML и SVG, если убрать хеш исхода | совпали |
| Сохранённый `outcome.json` | разный, порядок выводится |
| Оценка счёта Енота внутри отчёта | разная в +10 и +30 с, на экран не выводится |

Строки каждой копии прочитаны двумя новыми процессами. Чтения совпали, файлы не изменились, будущее не запрашивалось.

## Что можно восстановить из карточки

- **Можно.** Первая цена ниже отмены: 35, событие +19 999, получено +20 000 мс.
- **Можно косвенно.** Цена была выше цели. Просадка 50 при минимуме 35 и свободных 40 означает, что до падения была цена не ниже 85. Прямо об этом не сказано.
- **Нельзя.** Когда цель пройдена и было ли это до первой отмены. Падений до 35 два, и просадка 50 подходит к обоим порядкам.
- **Хеш исхода** в HTML и SVG разный. Он показывает, что записи разные, но не чем.

**Контроль без второго падения.** Сделка №4 равна 55 в обеих копиях. Тогда отличается ровно одна строка: просадка 50, если цель раньше, и 30, если отмена раньше. Порядок в ней не назван. Во втором случае по карточке нельзя даже узнать, что цель была пройдена.

## Чего не хватает

Одного факта: **первого наблюдения строго выше цели с временем события и получения**. Первая отмена уже показана, поэтому порядок станет виден сравнением двух времён. Одной максимальной цены мало: она в паре одинаковая.

Данные для этого уже есть в `outcome.json`, формат журнала менять не нужно. Решать тебе, код я не меняла. Возможные строки:

- «Цель 80 · первая цена выше: 85 · событие +9999 мс · получено +10000 мс»;
- «Цель 80 · цен выше не было»;
- при пропуске сделки — «Данных недостаточно для проверки всей минуты», как сейчас для отмены.

При одинаковом времени порядок брать по номеру сделки. Равенство цели оставить отдельным случаем: правило для него не задано. Рядом нужна пометка, что наблюдение не означает исполнение.

## Границы

- Критерий записан до раскрытия, но после чтения кода. Пара нарочно подобрана так, чтобы карточки могли совпасть. Она доказывает, что потеря порядка возможна, но не говорит, как часто она бывает.
- Известен порядок шести наблюдений. Цены между ними неизвестны.
- Проверена только покупка A у Енота. Продажа в шорт, пропуски и настоящие котировки не проверялись.
- Окно не запускалось, в среде нет tkinter. Сравнивались тексты, которые оно берёт из `content()`.
- Пять связанных наборов тестов: 75 из 81 прошли, 6 не запустились из-за отсутствия tkinter. Python 3.13, Linux.
- Расход подписки из облака не виден, признаков лимита не было.

Код проекта не менялся. Не сливать.

## Воспроизведение

Дисплей не нужен. Хеши плана и исхода при каждом запуске новые, сравнение внутри пары от этого не зависит. `target` и `cancel` — основная пара, `target1` и `cancel1` — контроль.

```bash
# bash repro.sh; в корне репозитория; только временные копии
PY=${PY:-python3}; T=$(mktemp -d)
git archive 897aa9ea3d9d51ed0bd596c6bdbeccc0536bded1 tools | tar x -C $T
cat > $T/s.py <<'P'
import sys, json, pathlib, hashlib, copy
T, op, home, *n = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
import case_desktop as d
c, H = d.case, pathlib.Path(home); s = d.Episodes(H); real = c._world
sha = lambda b: hashlib.sha256(b).hexdigest()
PATHS = {"target": [60,85,35,55,35,64,68], "cancel": [60,55,35,85,35,64,68],
         "target1": [60,85,35,55,55,64,68], "cancel1": [60,55,35,85,55,64,68]}
if op == "new": print(s.new()); sys.exit()
if op == "reveal":
    def future(_):
        x = real("demo")
        for r in x["messages"][c.A]:
            if r["kind"] == "trade": r["price"] = PATHS[H.name][r["seq"]]
        return x
    c._world = future; s.reveal(n[0]); sys.exit()
c._world = lambda _: sys.exit("запрошено будущее")
tree = lambda: {str(p.relative_to(H)): (p.read_bytes(), p.stat().st_mtime_ns) for p in H.rglob("*") if p.is_file()}
old = tree(); pin, result, before, report = s.read(n[0]); assert old == tree()
raw = (H/"sessions"/n[0]/"outcome/journal/trial/outcome.json").read_bytes()
tape = json.loads(raw)["future"]["messages"]
plan = sha(b"".join(k.encode()+v[0] for k, v in sorted(old.items()) if "/plan" in k))
vals = report["single_case"]["values"]; a = next(a for a in before["row"]["answers"] if (a["actor"],a["symbol"]) == ("local",c.A))
lo, hi = a["cancel"]["level"], a["target"]["level"]
obs = [(r["seq"], r["price"], r["event_ms"]-c.D, r["received_ms"]-c.D,
        "выше цели" if r["price"] > hi else "ниже отмены" if r["price"] < lo else "между") for r in tape[c.A] if r["kind"] == "trade" and r["seq"]]
ledger = [(r["action"], r["key"][1], r["at_ms"]-c.D, r["before"], r["after"], r["fee"]) for r in vals["local"]["ledger"]]
nodes = vals["local"]["valuation"]["nodes"]
json.dump(dict(pin=pin, plan_sha=plan, result=result, outcome_sha=sha(raw), obs=obs, order=[next(o for o in obs if o[4]==k) for k in ("выше цели","ниже отмены")],
  minmax=[min(o[1] for o in obs), max(o[1] for o in obs)], ledger=ledger, nodes=nodes, other_tape=sha(json.dumps({k:v for k,v in tape.items() if k!=c.A},sort_keys=True).encode()),
  values={r: vals[r] for r in vals}, pairs=report["single_case"]["pairs"], content=d.content(before, report),
  screen={p.name: p.read_text().replace(result, "R").replace(result[:12], "r") for p in (H/"sessions"/n[0]/"outcome/screen").iterdir() if p.suffix in (".html",".svg")}),
  sys.stdout, ensure_ascii=False, sort_keys=True)
P
N=$($PY -I -B $T/s.py $T new $T/base)
for w in target cancel target1 cancel1; do
  cp -a $T/base $T/$w; $PY -I -B $T/s.py $T reveal $T/$w $N
  $PY -I -B $T/s.py $T read $T/$w $N > $T/$w.json; $PY -I -B $T/s.py $T read $T/$w $N | cmp - $T/$w.json && echo "$w: второе чтение совпало"
done
cat > $T/cmp.py <<'P'
import json, sys
T = sys.argv[1]
def diff(a, b, at=""):
    if type(a) is type(b) is dict:
        for k in sorted(a.keys()|b.keys()): yield from diff(a.get(k), b.get(k), f"{at}/{k}")
    elif type(a) is type(b) is list and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): yield from diff(x, y, f"{at}/{i}")
    elif a != b: yield at, a, b
for pair in (("target","cancel"), ("target1","cancel1")):
    x, y = [json.load(open(f"{T}/{w}.json")) for w in pair]; print("==", *pair)
    for k in ("pin","plan_sha","result","outcome_sha","other_tape","minmax","ledger","pairs","content","screen"): print(k, "совпало" if x[k] == y[k] else "РАЗНОЕ", x[k][:12] if k in ("pin","plan_sha") else (x[k][:12], y[k][:12]) if k in ("result","outcome_sha") else "")
    for r in x["values"]: print("счёт", r, "итог", x["values"][r]["net"], y["values"][r]["net"], "весь объект", x["values"][r] == y["values"][r])
    for w, z in zip(pair, (x, y)): print(w, "первые", z["order"]); print("  ход", z["obs"])
    for row in diff(x["values"], y["values"]): print("  отличие счёта", *row)
    for row in diff(x["content"], y["content"]): print("  отличие content", *row)
    print("проводки", x["ledger"], "минимум и максимум", x["minmax"]); print("карточка Енота", json.dumps(x["content"][2][0], ensure_ascii=False)); print("узел", json.dumps(x["nodes"][1], ensure_ascii=False))
P
$PY -I -B $T/cmp.py $T; echo "$T"
```

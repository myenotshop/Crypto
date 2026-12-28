# HQ-UI01-SCOUT-TAPE-CONFLICT-CUTOFF · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №564](https://github.com/myenotshop/Crypto/pull/564), SHA 87671ad2047d48c4b6084b7b179c45c7f1d757fc · код [319679fb476e05d4708be88589200f016e490aa6](https://github.com/myenotshop/Crypto/tree/319679fb476e05d4708be88589200f016e490aa6/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/f1ac26dc3af92f2bdb917745f51d3f3f7c262470)

Для Стаса — если вторая цена той же сделки пришла до конца приёма, Енот не показывает итог никому, и это правильно. Но после перезапуска окно пишет «Неполная запись» и не говорит, что цены противоречат друг другу. Обе цены при этом сохранены в файле. Если вторая цена пришла позже срока, итог прежний, и о ней окно не сообщает. Данные вымышленные.

## Результат

Последняя сделка A: seq 6, цена 68, событие +59999 мс, получена +60000 мс. Копия с ценой 69. Конец приёма `cut_ms` = +65000 мс, включительно.

| | Контроль | +64999 | +65000 | +65001 |
|---|---|---|---|---|
| Раскрытие | завершено | **отклонено** | **отклонено** | завершено |
| Цена выхода A | 68 | нет, `conflict` | нет, `conflict` | 68 |
| Цена выхода B в ленте | 65 | 65, не показана | 65, не показана | 65 |
| «Енот», держит A | +6 | скрыт | скрыт | +6 |
| «Лидер оборота», держит B | −7 | скрыт | скрыт | −7 |
| «Полный отказ» | 0 | скрыт | скрыт | 0 |
| Сравнения пар | +13, +6, −7 | нет | нет | +13, +6, −7 |
| Окно сразу | итог | «Проверка не пройдена. Результат скрыт» | то же | итог |
| Окно после открытия заново | итог | «Неполная запись. Результат скрыт» | то же | итог |
| Обе цены в журнале | – | да | да | да |

| Пункт критерия | Итог |
|---|---|
| 1. Контроль | пройден |
| 2. До срока и ровно в срок | пройден |
| 3. На 1 мс позже | пройден. Окно, `html` и `svg` как в контроле, о поздней копии не сказано |
| 4. След после повторного открытия | пройден. Файлы не менялись, будущее не запрашивалось, повторное раскрытие отклонено |
| 5. Различимость | **не пройден** |

## Где отклоняется

Первый отказ даёт `tick_horizon.verify_group` (строка 153): `Broken tape portion (conflict): synthetic/trade/v1/TEST-A#1`. Путь: `reveal` → `_commit` → `_desktop_export` → `case.view` → `linked._verified`.

К этому моменту `outcome.json` и `released` уже записаны. Экрана, квитанции `outcome` и отметки `complete` ещё нет. Поэтому `read` позже останавливается на строке 903 с `IncompleteSave` и до ленты не доходит.

Проверка общая для группы, поэтому противоречие в A скрывает и роли, которые A не держат.

## Что можно различить

| Случай | Окно после открытия | Файлы |
|---|---|---|
| Конфликт | «Неполная запись» | обе цены, `tick_horizon.read` даёт `conflict` |
| Сбой до получения будущего | «Неполная запись» | `outcome.json` и `released` нет |
| Сбой после записи исхода, лента исправна | «Неполная запись» | одна цена, `tick_horizon.read` даёт 68 |
| Нет последних данных A (`gap`) | «Итог неизвестен», «Лидер» −7 виден | `no_boundary` |

- **От отсутствия данных** конфликт в окне отличается, но без названной причины.
- **От прерванной записи** в окне и сводке не отличается. Сводка в обоих случаях: «Не проверено · неполная запись · остаток возможен».
- **Вручную по файлам** различить можно. Одного наличия `released` мало, нужно читать ленту.
- **Слабое место следа.** Сумма `outcome.json` совпадает с записанной в `released`, но в `receipts` для этого исхода ничего нет. Внешней квитанцией сохранённый конфликт не подтверждён.

## Граница подтверждённого

До +65000 мс включительно контракт обещает все доставки, и противоречие отменяет итог. После этого срока обещания нет: строка хранится, но в расчёт не входит. Поэтому итог при +65001 верен только для зафиксированного окна. Он не доказывает, что правильная цена 68, а не 69.

## Предложение

Код я не меняла, решать тебе.

1. Отказ всей группы оставить. Частичный итог по B потребовал бы отдельного решения о доверии к ленте.
2. При `conflict` сохранять отдельную квитанцию отказа: инструмент, номер сделки, обе цены, времена, контрольные суммы файлов. При чтении заново проверять её по ленте.
3. В окне писать: «Противоречие в ленте A: сделка №6, цены 68 и 69. Итог не рассчитан».
4. Для копии после срока можно добавить справку «После конца приёма пришла другая цена», не меняя расчёт.
5. Закрепить тестом четыре случая задания и сбой после записи исхода.

## Способ и границы

- На каждый вариант новый профиль normal × demo. Лента отличается только одной добавленной строкой в конце списка. Раскрытие, чтение и повторная попытка шли в отдельных процессах.
- Два полных прогона совпали, кроме имён и контрольных сумм.
- Критерий опубликован до запуска, но после чтения кода. Случай «сбой после записи» добавлен после первого прогона, в критерии его не было.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, не вид в Windows.
- Тесты `test_case_screen`, `test_case_desktop`, `test_tick_horizon`, `test_trial`, `test_equity_grid`, `test_shared_stream`: 140 из 162 прошли, 22 не выполнились из-за отсутствия tkinter. Полный набор не запускался.
- Не проверялись: конфликт у B, другое время события, конфликт отметок, несколько конфликтов сразу.
- О рынке и прибыльности опыт ничего не говорит. Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория. Числа в списке режимов — сдвиг копии от конца приёма в мс.

```bash
T=$(mktemp -d); git archive 319679fb476e05d4708be88589200f016e490aa6 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, subprocess, re, traceback
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; world, calls, errs = c._world, [], []
CUT = c.Q + 5000
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def window(store, name, action, w=None):
    v = [name]
    if w is None:
        w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin = store, None, None
        w.tk, w.body, w.canvas, w.show_button, w.picker = Mock(), Mock(), Mock(), Mock(), Mock()
        w.body.winfo_children.return_value = []
        w.picker.get.side_effect = lambda: v[0]; w.picker.set.side_effect = lambda x: v.__setitem__(0, x)
        sys.modules.setdefault("tkinter", Mock()); sys.modules.setdefault("tkinter.font", sys.modules["tkinter"].font)
        g = sys.modules["tkinter"].font.Font.return_value; g.metrics.return_value = 18; g.measure.return_value = 35
    w.label = Mock(); getattr(w, action)()
    return w, [str(x.args[1]) for x in w.label.call_args_list]
def spy(obj, attr):            # только запоминаем ошибку и передаём её дальше
    f = getattr(obj, attr)
    def g(*a, **k):
        try: return f(*a, **k)
        except Exception as e:
            errs.append([attr, type(e).__name__, str(e), [f"{pathlib.Path(x.filename).name}:{x.lineno} {x.name}" for x in traceback.extract_tb(e.__traceback__)][1:]]); raise
    setattr(obj, attr, g)
if op != "make":
    H = pathlib.Path(sys.argv[3]); mode = sys.argv[4]; s = d.Episodes(H); n, = s.names(); spy(s, "read"); spy(s, "reveal")
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        if mode == "обрыв": raise OSError("обрыв")
        w = world("gap" if mode == "gap" else name)
        if mode not in ("контроль", "gap", "обрыв после записи"):
            rows = w["messages"][c.A]; x = [r for r in rows if r["kind"] == "trade"][-1]
            assert (x["seq"], x["event_ms"]-c.D, x["received_ms"]-c.D, x["price"]) == (6, 59999, 60000, 68)
            rows.append(dict(x, price=69, received_ms=CUT+int(mode)))
        return w
    c._world = fake
    if mode == "обрыв после записи":      # честная лента, сбой перед выгрузкой экрана
        def stop(*a): raise OSError("обрыв")
        s._commit = stop
    t = tree(H); w, L = window(s, n, "open")
    if op == "reveal": w, L = window(s, n, "reveal", w)
    if op == "again":
        errs.clear()
        try: s.reveal(n)
        except Exception: pass
    j = s.sessions/n/"outcome"; o = j/"journal"/"trial"/"outcome.json"; out = dict(window=L, errs=errs, calls=calls, same=tree(H) == t,
        status=d._episode_status(d.Episodes(H), n), receipts=sorted(p.name for p in (H/"receipts"/n).iterdir()),
        claim=sorted(p.name for p in (H/"disclosures"/n).iterdir()), stage=sorted(p.name for p in j.iterdir()),
        released=(j/"journal"/"released").exists(), outcome=o.exists(), button=[str(k) for k in w.show_button.configure.call_args_list][-1:])
    if o.exists():
        m = json.loads(o.read_bytes())["future"]["messages"]
        k = c.trial._plan(j/"journal"/"trial", json.loads((j/"journal"/"frozen").read_bytes())[2])["tape"]; assert k["cut_ms"] == CUT
        out["bound"] = json.loads((j/"journal"/"released").read_bytes())[1]["outcome_sha256"] == d.digest(o.read_bytes())
        out["tape"] = m; out["saved"] = [(r["seq"], r["price"], r["received_ms"]-c.D) for r in m[c.A] if r["kind"] == "trade" and r["seq"] == 6]
        out["reasons"] = {q: c.tape._read(c.Q, CUT, k["streams"][q], m[q]) for q in m}
    out["files"] = {p.name: p.read_text(encoding="utf-8") for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg")}
    if w.active and op != "again":
        _, _, b, r = s.read(n); out.update(single=r["single_case"], checks=r["credit_checks"], rstatus=r["status"])
    print(json.dumps(out, default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
base = None
for mode in ("контроль", "-1", "0", "1", "gap", "обрыв", "обрыв после записи"):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); window(s, "", "new")
    run = lambda op: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, op, str(H), mode], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b, z = run("reveal"), run("read"), run("again")
    print(f"\n## {mode}")
    for nm, x in (("раскрытие", a), ("чтение", b), ("ещё раз", z)):
        print(" ", nm, {k: x.get(k) for k in ("calls", "same", "status", "receipts", "claim", "stage", "released", "outcome", "saved", "bound", "reasons", "button")})
        for e in x["errs"]: print("    ошибка", e)
    if "single" not in a: print("  окно раскрытия", a["window"], "\n  окно чтения", b["window"]); continue
    if a["single"]:
        for role, v in a["single"]["values"].items(): print("  ", role, v["key"], v["state"], v["net"], v["fees"], v["valuation"]["drawdown"])
        print("  сравнения", {k: v for k, v in a["single"].items() if k != "values"})
    print("  допуск", a["checks"])
    if base is None: base = a; print(*a["window"], sep="\n     ")
    for k in ("window", "single", "checks", "rstatus", "files"): print("  ", k, "как в контроле", strip(a[k]) == strip(base[k]), "| чтение то же", strip(a[k]) == strip(b[k]))
    if mode == "gap": print(*[x for x in a["window"] if x not in base["window"]], sep="\n     ")
```

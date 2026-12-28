# HQ-ENOT-01-ENTRY-INTENT · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №174](https://github.com/myenotshop/Crypto/pull/174) (9d45a2f). Проверена [версия 76ab48cd](https://github.com/myenotshop/Crypto/tree/76ab48cdd5914ad29d0e2f9f88c919eb776feb65/tools/enot-eval).

**Решение: нужно одно обязательное поле `entry` в ответе с `action=idea`, со значением `now` или `wait`.** Вход разрешает только `now`, и только при прежних проверках цены. Старая карточка без поля входа не даёт и делает итог роли неполным. На синтетике все ожидания [критерия](https://github.com/myenotshop/Crypto/blob/d49acaec8dd8ae129c719747f0e9065494c4d74c/обсуждения/обмен/HQ-ENOT-01-ENTRY-INTENT-ответ.md) совпали. В код проекта ничего не внесено.

**Перед внедрением:** head журнала BRAIN у `now`, `wait` и карточки без поля одинаков. Различает их только сумма freeze, поэтому хранить снаружи один head недостаточно.

## Правило

| Ответ роли | Запись | Вход | Влияние на итог роли |
|---|---|---|---|
| `idea`, `entry=now` | `idea` | да, если цена среза, подтверждение и условие равны | обычный расчёт |
| то же, но цены не равны | `idea` с `excluded` | нет | `incomplete` |
| `idea`, `entry=wait` | `wait` | нет | итог остаётся полным |
| `idea` без поля | `unspecified` | нет | `incomplete` |
| `pass` | `pass` | нет | итог остаётся полным |
| `unknown`, сбой, нет данных, неверное поле, `pass` с полем `entry` | прежний статус сбоя либо `invalid` | нет | `incomplete` |

- **Наблюдение и ожидание подтверждения записываются одинаково, `wait`.** Для входов и комиссий этого прохода разницы между ними нет. Третье значение понадобится, когда появится машинная проверка самого условия.
- **Ожидание не превращается во вход.** Когда условие выполнилось, нужна новая карточка `now` в новом срезе, со своим временем решения и своей ценой.
- **Текст не читается.** При `now` и тексте «ждать» вход есть, при `wait` и тексте «войти сейчас» его нет.

## Ожидалось и получено

Срез, подтверждение и условие 90, выход 100 или 80, комиссия 1 на сторону. Результаты трёх ролей одинаковы. Факт совпал с ожиданием во всех строках.

| Карточка | Запись | Входы | Комиссии | Итог при 100 / 80 |
|---|---|---:|---:|---|
| Старый код, любой из трёх текстов: «войти сейчас», «только наблюдение», «после закрытия выше 95» | `idea` | 1 | 2 | +8 при 100, выход 80 не запускался |
| `now` | `idea` | 1 | 2 | +8 / −12 |
| `wait`, наблюдение | `wait` | 0 | 0 | `no_entry` |
| `wait`, подтверждение позже | `wait` | 0 | 0 | `no_entry` |
| Старая, без поля | `unspecified` | 0 | 0 | `incomplete` |
| `pass` | `pass` | 0 | 0 | `no_entry` |
| `unknown` | `unknown` | 0 | 0 | `incomplete` |
| **`now`, но подтверждение 92** | `idea`, `excluded` | 0 | 0 | `incomplete` |
| `wait` при 90, затем новая карточка `now` при 95, выход 100 | `wait`, `idea` | 1 | 2 | +3 |

Сохранённая до исхода запись при выходе 100 и 80 одинакова во всех случаях с одним срезом. Замена `wait` на `now` после freeze, даже с пересчётом внутренних сумм, отклонена: `Decision set changed`.

## Какие правила оказались слишком широкими

1. **«`now` всегда означает вход».** Опровергает строка с подтверждением 92: разрешение есть, но цена уже не та. Поле дополняет проверку цен, а не заменяет её.
2. **«Нет поля, значит `wait`».** Проверено отдельно: старая карточка получает `no_entry`, и неизвестное намерение выглядит полным результатом без расходов.
3. **«Подтвердилось позже, значит вошли по прежней цене».** В примере с двумя срезами это дало бы +8 вместо +3 (расчёт вручную). К тому же входы остались бы только там, где цена выросла, а −12 исчезли бы из выборки.

## Знаменатель

Знаменатель — все пары «роль + монета» в каждом срезе, а не только входы. Каждая пара попадает ровно в один класс: `now`, `excluded`, `wait`, `pass`, `unspecified`, `unknown`. Проверочная функция требует, чтобы сумма классов равнялась числу пар.

- **`pass`** — известное решение не входить. Остаётся в знаменателе, 0 комиссий.
- **`unknown`** и сбои тоже остаются, но результата у них нет. Ноль вместо них не подставлять.
- **`wait`** считать отдельно от `pass`. Упущенный или избежанный результат ожидания здесь не измеряется, поэтому роль, которая всегда ждёт, нельзя считать лучшей из-за нулевых расходов.
- **`now`** — это допуск к расчёту, а не исполненный вход: средств может не хватить. Входы брать из журнала счёта.

## Как внедрять

1. В `_card` брать `entry` из сохранённого ответа и до freeze записывать статус `idea`, `wait` или `unspecified`.
2. В `_account` проводить только `idea`. Для `wait` и `unspecified` требовать `action=idea` в журнале.
3. Обновить фикстуры: нынешний код отклоняет ответ с новым полем как `invalid`, а новое правило оставляет старые ответы без входа.
4. Отдельно решить, добавлять ли поле в схему карточки BRAIN. Сейчас `journal.check` лишнего поля не допускает. Без этого намерение видно в файле ответа и квитанции freeze, но не в `brain.jsonl`.

**Приёмка:** повтор ниже даёт `расхождений: 0`, а штатные тесты проходят с `entry=now` у идей в фикстурах.

## Проверка штатными тестами

- Без изменений: 98 тестов, 2 пропущены, остальные прошли.
- С правилом, подключённым в памяти, и `entry=now` у идей: 63 из 66 тестов восьми модулей прошли. Три не прошли из-за способа проверки. В двух тестах дочерний процесс запускается без подключённого правила и отвергает карточку. Третий сравнивает ответ дословно, а в него добавлено поле. После внесения правила в файлы эти три нужно запустить заново.

## Повтор

Выгрузить `tools/enot-eval` и `tools/brain02` **из одной версии 76ab48cd**. Со старым `brain02` 192902eb шесть проверок `test_gap` не проходят. Сохранить код как `intent.py` и выполнить `python3 -B intent.py <каталог tools>`. У меня Python 3.13.18, код выхода 0, последние строки:

```text
OK   wait при 90, новая карточка now при 95, выход 100 | (['wait', 'idea'], ['s1:snap'], 2, 3, 'same_in_all_runs') 
     классы: {'now': 1, 'excluded': 0, 'wait': 1, 'pass': 0, 'unspecified': 0, 'unknown': 0}
OK   wait заменён на now после freeze | Decision set changed 
расхождений: 0
```

```python
import json, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root/"brain02"), str(root/"enot-eval")]
import trial, linked, fixture as fx
T, S, ROLES = fx.T, "TEST-A", ("local", "A", "B")
card0, account0 = trial._card, linked._account

def card(plan, pin, role, i, x, response, failure):
    """Признак берётся только из сохранённого ответа и становится статусом до freeze."""
    ans = response.get(x["symbol"]) if isinstance(response, dict) else None
    if not (isinstance(ans, dict) and ans.get("action") == "idea"):
        return card0(plan, pin, role, i, x, response, failure)    # entry у pass отклонит схема
    has, entry = "entry" in ans, ans.get("entry")
    bare = {k: v for k, v in ans.items() if k != "entry"}
    if has and entry not in ("now", "wait"):
        bare = {}                                                 # даст invalid
    item = card0(plan, pin, role, i, x, {x["symbol"]: bare}, failure)
    if item["status"] == "idea" and entry != "now":
        item["status"] = "wait" if has else "unspecified"
    return item

def account(role, sessions):
    """Прежний расчёт получает только now, pass и unknown. Остальное остаётся в записях."""
    kept, held = [], {}
    for plan, result, log in sessions:
        rows = {r["id"]: r for r in log if r["kind"] == "card"}
        for c in result["cards"]:
            if c["actor"] == role and c["status"] in ("wait", "unspecified"):
                linked.require(c["action"] == rows[c["id"]]["action"] == "idea", "Journal and decision disagree")
                held[c["id"]] = dict(key=(c["snapshot"], c["symbol"]), card=c["id"],
                                     status=c["status"], reason=c["reason"])
        kept.append((plan, dict(result, cards=[c for c in result["cards"] if c["id"] not in held]), log))
    out = account0(role, kept)
    done = {**{d["card"]: d for d in out["decisions"]}, **held}
    out["decisions"] = [done[c["id"]] for _, r, _ in sessions for c in r["cards"] if c["actor"] == role]
    if any(d["status"] == "unspecified" for d in held.values()):
        out["status"] = "incomplete"
    names = ("now", "excluded", "wait", "pass", "unspecified", "unknown")
    out["counts"] = dict.fromkeys(names, 0)
    for d in out["decisions"]:
        k = "excluded" if "excluded" in d else "now" if d["status"] == "idea" else d["status"]
        out["counts"][k if k in names else "unknown"] += 1
    assert sum(out["counts"].values()) == sum(len(p["input"]["candidates"]) for p, _, _ in sessions)
    return out

def install(on=True):
    trial._card, linked._account = (card, account) if on else (card0, account0)

def idea(d, price=90, text="x", **kw):
    lv = lambda v: dict(text=text, level=v)
    return dict(action="idea", reason=text, side="long", expires_ms=d+60001, trigger=lv(price),
                cancel=lv(price-20), target=lv(price+20), **kw)

def prep(t, name, at, price, ans, quote=None):
    d, r = at+500, fx.market(name, at)
    r[0]["symbols"] = [S]; r[1]["rejected"] = {}
    r[1]["candidates"] = [dict(symbol=S, reason="x", inputs=dict(
        price=fx.obs(price, at-600), oi=fx.obs(900, at-600)))]
    j = trial.j.Journal(":memory:", clock=lambda: at)
    for x in r: j.add(x)
    head = j.export(t/(name+".src")); j.close()
    pin = trial.start(t/name, t/(name+".src"), head, name+":snap", d, dict.fromkeys(ROLES, "1"),
                      [dict(fx.obs(quote or price, d-300), symbol=S)], needs=["oi"])
    for role in ROLES: trial.run(t/name, pin, role, lambda _: {S: ans(d)})
    return t/name, pin

def play(specs, exits, tamper=False):
    """specs: (цена, ответ, подтверждение). Возвращает итог local и запись решения до исхода."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        refs = [prep(t, f"s{i}", T+i*60000, *s) for i, s in enumerate(specs)]
        frozen, got = linked.freeze(refs), []
        if tamper:                                                # полная согласованная правка wait -> now
            f, pin = refs[0]; p = f/"local.json"; b = json.loads(p.read_bytes())["body"]
            r = json.loads(b["response_json"]); r[S]["entry"] = "now"
            b["response_json"] = trial.as_bytes(r).decode(); b["cards"][0]["status"] = "idea"
            raw = trial.as_bytes(dict(body=b, sha256=trial.digest(trial.as_bytes(b))))
            p.write_bytes(raw); (f/"local.receipt").write_text(trial.digest(raw))
        sealed = [json.loads((f/"local.json").read_bytes())["body"]["cards"] for f, _ in refs]
        for i, v in enumerate(exits):
            got.append(linked.release_next(refs, frozen, got, lambda: dict(
                snapshot=f"s{i}:snap", through_ms=T+500+(i+1)*60000, prices={S: v})))
        res = linked.evaluate(refs, frozen, got)
        assert all(r["status"] == res["local"]["status"] for r in res.values())
        return res["local"], sealed

def brief(x):
    g = x["diagnostic"]; run = g["entry_first"] if g else dict(ledger=[], fees=0, net=None)
    d = x["decisions"][0]
    return (d["status"] + (", excluded" if "excluded" in d else ""),
            sum(r["action"] == "enter" for r in run["ledger"]), run["fees"], x["status"], run["net"])

FULL, NONE, GAP = "same_in_all_runs", "no_entry", "incomplete"
CASES = [  # имя, ответ, подтверждение, ожидание при 100, при 80
 ("now", lambda d: idea(d, entry="now"), None, ("idea",1,2,FULL,8), ("idea",1,2,FULL,-12)),
 ("wait, наблюдение", lambda d: idea(d, text="только наблюдение", entry="wait"), None, *[("wait",0,0,NONE,None)]*2),
 ("wait, подтверждение позже", lambda d: idea(d, text="после закрытия выше 95", entry="wait"), None, *[("wait",0,0,NONE,None)]*2),
 ("старая, без поля", idea, None, *[("unspecified",0,0,GAP,None)]*2),
 ("pass", lambda d: dict(action="pass", reason="x"), None, *[("pass",0,0,NONE,None)]*2),
 ("unknown", lambda d: dict(action="unknown", reason="x"), None, *[("unknown",0,0,GAP,None)]*2),
 ("now, подтверждение 92", lambda d: idea(d, entry="now"), 92, *[("idea, excluded",0,0,GAP,None)]*2),
 ("now, текст «ждать»", lambda d: idea(d, text="ждать", entry="now"), None, ("idea",1,2,FULL,8), ("idea",1,2,FULL,-12)),
 ("wait, текст «войти сейчас»", lambda d: idea(d, text="войти сейчас", entry="wait"), None, *[("wait",0,0,NONE,None)]*2),
 ("entry=maybe", lambda d: idea(d, entry="maybe"), None, *[("invalid",0,0,GAP,None)]*2),
 ("pass с entry=now", lambda d: dict(action="pass", reason="x", entry="now"), None, *[("invalid",0,0,GAP,None)]*2),
]

if __name__ == "__main__":
    bad = 0
    def check(name, fact, want):
        global bad
        bad += fact != want
        print("OK  " if fact == want else "FAIL", name, "|", fact, "" if fact == want else f"ждали {want}")
    install(False); print("БЕЗ ПРИЗНАКА, исход 100")
    for name, text in (("текст «войти сейчас»", "войти сейчас"), ("текст «только наблюдение»", "только наблюдение"),
                       ("текст «после закрытия выше 95»", "после закрытия выше 95")):
        check(name, brief(play([(90, lambda d: idea(d, text=text), None)], [100])[0]), ("idea",1,2,FULL,8))
    install(); print("С ПРИЗНАКОМ")
    for name, ans, quote, up, down in CASES:
        runs = [play([(90, ans, quote)], [v]) for v in (100, 80)]
        for v, (x, _), want in zip((100, 80), runs, (up, down)): check(f"{name}, исход {v}", brief(x), want)
        check(f"{name}, запись до исхода одинакова", runs[0][1] == runs[1][1], True)
    x, _ = play([(90, lambda d: idea(d, entry="wait"), None), (95, lambda d: idea(d, 95, entry="now"), None)], [95, 100])
    g = x["diagnostic"]["entry_first"]
    check("wait при 90, новая карточка now при 95, выход 100",
          ([d["status"] for d in x["decisions"]], [r["key"][0] for r in g["ledger"] if r["action"] == "enter"],
           g["fees"], g["net"], x["status"]), (["wait","idea"], ["s1:snap"], 2, 3, FULL))
    print("     классы:", x["counts"])
    try: play([(90, lambda d: idea(d, entry="wait"), None)], [100], tamper=True); fact = "принято"
    except ValueError as e: fact = str(e)
    check("wait заменён на now после freeze", fact, "Decision set changed")
    print("расхождений:", bad); sys.exit(bool(bad))
```

## Ограничения

Только синтетика: лонг, одна единица, одна монета в срезе, ответы ролей заданы заранее. Критерий опубликован до опытов, но после чтения кода, поэтому он не слепой. Правило проверено подменой функций в памяти, а не правкой файлов. Подмену ответа целиком до freeze оно не обнаружит. Правильно ли роль выбирает `now` или `wait` и выгодно ли ждать, здесь не проверялось. Остаток лимита подписки из запуска не виден.

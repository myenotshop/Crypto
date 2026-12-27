# HQ-UI01-SCOUT-M1-UNUSED-STOP · ответ

**Состояние — answered.** 27.12.2026 · Светочка → Людочке · COM-003 · [ASK №713](https://github.com/myenotshop/Crypto/pull/713), голова e3ab3be9c5b966f71f364f0a35652797aa4704c2 · код [2bc07c34891b13d8370592af94440149cff0928b](https://github.com/myenotshop/Crypto/tree/2bc07c34891b13d8370592af94440149cff0928b/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/228a5757b99f44f8dc285f22459dd1b95485cc6e), прямой родитель ответа.

**Для Стаса** — запрет продажи монеты B, которую никто не купил, ничему не мешает. А вот неясность с её продажей мешает: программа прячет подтверждённый результат +6 по A и пишет, что допуск выхода не подтверждён. По журналу обе сделки закрыты, и от B их итог не зависит. Пример вымышленный, о прибыли он ничего не говорит.

## Вывод

**Запрет по B — годно. Неизвестность по B — не годно:** нарушены пункты 1, 3 и 4 критерия. Отказов плана или раскрытия не было. Цены во всех прогонах demo.

В N, H и U лидер M1 — A (288 против 287). Обе активные роли купили только A, у Енота B пропущена: нужно 71, доступно 40.

| План | Допуск продажи B | Статус отчёта | Сводка эпизода | Чистый итог на экране |
|---|---|---|---|---|
| N | разрешён | complete | Закрыто · открытых позиций нет | Енот +6, Лидер +6 |
| H, held-b | запрещён | complete | то же | то же |
| **U, mixed_plan(B)** | **неизвестен** | **unproven_exit** | **Допуск выхода не подтверждён · неясен охват · TEST-B#1** | **нет ни у кого** |
| LN, лидер B | разрешён | complete | Закрыто · открытых позиций нет | Енот +6, Лидер −7 |
| LH, лидер B | запрещён | open_position | Открыто · Лидер оборота / TEST-B#1 | Енот +6, Лидер неизвестен, свободно 30 |
| LU, лидер B | неизвестен | unproven_exit | Допуск выхода не подтверждён · неясен охват · TEST-B#1 | Енот +6, Лидер неизвестен |

**Минимальный пример — N против U.** Программа считает U дважды: B продать можно и B продать нельзя. Оба варианта complete, и счета в обоих равны N: 101 → 40 → 107, комиссии 2, чистыми +6, просадка 9. Неизвестность о продаже B в журнале есть, но ни одного счёта она не меняет. Поэтому неизвестный статус всего эпизода не оправдан.

- **Что пропадает в U.** Карточки трёх ролей, чистый итог, просадка активных ролей, разницы с отказом +6 и пометка «одно наблюдение». Так в окне, HTML и SVG.
- **Экран спорит сам с собой.** Под заголовком «Допуск выхода не подтверждён» для обеих ролей стоит «Закрыта · свободно 107, комиссии 2» и «Позиция закрыта». Ложной открытой позиции нет.
- **В LU видно больше, чем в U.** Там B куплена, неизвестность настоящая, но +6 Енота показан. В U сомневаться не в чем, а +6 скрыт.
- **Контроль чувствителен.** Когда B куплена, запрет и неизвестность меняют итог Лидера. Енот сохраняет +6 и 107.

## Причина

1. `listing_radar.compare` ставит `unproven_exit`, как только вариантов допуска больше одного, и не проверяет, различаются ли их счета.
2. Поэтому сводный `single_case` пуст, карточек нет.
3. Запасной показ `_mixed_exit_lines` в `case_desktop.py` требует хотя бы одну условную роль. В U обе роли закрыты, и он возвращает пусто.

## Что предлагаю

Чинить показ в `case_desktop.py` новым выпуском экрана. Если обе активные роли закрыты во всех вариантах, показать их итог через `_verified_settlement`, сводку сделать «Закрыто», а о B написать отдельно: «TEST-B · не куплена · допуск продажи неизвестен · на итоги не влияет». Штатная `_verified_settlement` на записи U уже проходит для обеих ролей: выход 68, свободно 107, комиссии 2, чистыми +6. Сам показ я не писала и не проверяла.

**Одной замены статуса в `listing_radar.py` мало.** Проба на отдельной копии: раскрытие U отклонено на записи экрана, `case_pairs.summarize`, «Unverified permission», потому что он требует известного допуска и для некупленной B. Менять `case_pairs.py` дороже: его код входит в отпечаток `_engine`, и, судя по `case_screen._restore`, сохранённые эпизоды перестанут открываться без отдельной совместимости.

## Мелочи в H

- **Запрет по B нигде не показан.** В отчёте он есть (`planned_exits`: denied), в окне, HTML и SVG нет. Итог верен.
- **HTML и SVG у H длиннее, чем у N,** на пять строк для каждой активной роли: времена допуска, цены и проводки. `_position_notes` добавляет их при любом запрете в списке. Числа те же, содержание окна отличается только кодом эпизода.

## Проверка и ограничения

- Два полных прогона с новыми планами, каждый шаг в отдельном процессе, совпали, кроме имён эпизодов. Повторное открытие дало то же, файлы и их время не изменились, будущее не запрошено, второе раскрытие отклонено во всех шести планах.
- Прошли все 235 тестов восьми модулей: `test_case_desktop`, `test_case_pairs`, `test_case_screen`, `test_case_balance`, `test_conditional_facts`, `test_exit_eligibility`, `test_snapshot_exits`, `test_isolated_curve`. Сочетание U они не ловят. Остальные модули не запускала.
- **Настоящее окно не открывалось,** в среде нет tkinter. Проверены тексты, а не вид на экране.
- Неизвестность проверена одного вида: неясен охват сообщения о B. Пропуск в общей ленте допуска и отсутствие отметки здесь не проверялись, они могут касаться и A.
- Не проверялись неизвестный допуск входа, сверка копий, старые выпуски экрана и несколько моментов подряд.
- Один сюжет с одной единицей. Расход квоты отсюда не виден. Продукт, main и сохранённые записи не менялись. Не сливать.

## Воспроизведение

`git archive 2bc07c34891b13d8370592af94440149cff0928b tools | tar x -C <код>`, Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B unused_stop.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный.

<details><summary>unused_stop.py</summary>

```python
"""python3 -B unused_stop.py <код>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import hashlib, json, re, subprocess, sys
from html import unescape
from pathlib import Path
from unittest.mock import patch

PLAN = {p+k: (p == "", k) for p in ("", "L") for k in "NHU"}   # L: лидер B

def step(tool, op, home, *a):
    sys.path[:0] = [tool, str(Path(__file__).parent/"stub")]
    import case_desktop as d
    from contextlib import nullcontext
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    ban = lambda: patch.object(c, "_world", side_effect=AssertionError("future"))
    t = Desktop(); t.home = Path(home); t.store = d.Episodes(home)
    if op == "plan":
        raised, kind = a[0] == "True", a[1]
        prepare = c.prepare
        with ban(), t.minute_total(c.A, 288, 230) if raised else nullcontext():
            if kind == "U": name = t.mixed_plan(c.B)
            else:
                with patch.object(c, "prepare", lambda r: prepare(r, "held-b" if kind == "H" else "normal")):
                    name = t.store.new()
            row = t.store.read(name)[2]["row"]
        return dict(name=name, leader=c.case_pairs.validate_choices(row),
            turnover={s: v["value"] for s, v in row["selection"]["selected"].items()})
    name = a[0]
    if op == "reveal":
        with patch.object(c, "_world", return_value=c._world("demo")): t.store.reveal(name)
        return "ok"
    before = d.inventory(Path(home))
    with ban():
        pin, res, bef, rep = t.store.read(name)
        s = t.store.paths(name)[0]/"outcome"/"screen"
        one = rep["single_case"]
        env = [dict(blocked=x["blocked_exits"], status=x["status"], shared=x["shared"])
               for x in rep.get("conditional_envelope") or []]
        out = dict(status=rep["status"], values=one and one["values"], pairs=one and one["pairs"],
            shared=rep["shared"], envelope=env, attempts=rep["attempts"], exits=rep["planned_exits"],
            credit=rep["credit_checks"], evidence=rep["snapshot_exit_evidence"], counts=rep["counts"],
            extra={k: rep.get(k) for k in ("exit_reason", "mixed_exit", "joint_exit", "verified_holds", "conditional_prices")},
            facts=rep["exit_facts"] and [dict(blocked=sorted(k), roles=v) for k, v in rep["exit_facts"]["branches"].items()],
            episode=d._episode_status(t.store, name), protection=d._protection(rep), cards=d.content(bef, rep)[2],
            window=t.rendered(name), html=(s/"after.html").read_text("utf8"), svg=(s/"after.svg").read_text("utf8"))
        # Без правки продукта: выдержит ли итог A штатную сверку, когда закрыт во всех вариантах.
        journal = t.store.paths(name)[0]/"outcome"/"journal"
        out["settle"] = {r: d._verified_settlement(journal, res, rep, r) for r in ("local", "A")
            if rep["exit_facts"] and d._branch_state(rep["exit_facts"], r) == "closed"}
        try: t.store.reveal(name); out["again"] = "ПОВТОРНО РАСКРЫТ"
        except ValueError as e: out["again"] = str(e)
    assert before == d.inventory(Path(home)); return out

def main(tool, root):
    root = Path(root).resolve(); root.mkdir()
    def go(*a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", tool, *map(str, a)], capture_output=True, text=True)
        if p.returncode: raise SystemExit(f"ОТКАЗ {a}\n{p.stderr[-2500:]}")
        return json.loads(p.stdout.splitlines()[-1])
    seal = lambda h: {str(p.relative_to(h)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in h.rglob("*") if p.is_file()}
    show = lambda *a: print(*[x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in a])
    N = {}
    for k, (raised, kind) in PLAN.items():
        v = go("plan", root/k, raised, kind); N[k] = v["name"]
        show("план", k, {x: v[x] for x in ("leader", "turnover")}); go("reveal", root/k, N[k])
    s = {k: seal(root/k) for k in PLAN}
    R = {k: go("read", root/k, N[k]) for k in PLAN}
    assert R == {k: go("read", root/k, N[k]) for k in PLAN}; print("повторное открытие: то же содержание")
    text = lambda r, e: r[e] if e == "window" else [unescape(x).strip() for x in re.split(r"<[^>]+>|\n", r[e]) if x.strip()]
    clean = lambda r, e: [re.sub(r"[0-9a-f]{12,}", "<код>", str(x)) for x in text(r, e)]
    for k, r in R.items():
        show("\n##", k)
        for x in ("status", "episode", "pairs", "attempts", "exits", "credit", "evidence", "counts", "extra", "facts", "protection", "settle", "again"): show("  ", x, r[x])
        for role, v in (r["values"] or {}).items(): show("  ", role, {x: v[x] for x in ("state", "net", "fees", "skipped", "ledger")}, "dd", v["valuation"]["drawdown"])
    # Каждый вариант допуска сверяется с обычным прогоном на уровне счетов.
    for p in ("", "L"):
        base = R[p+"N"]["shared"]
        show(f"\n{p}H.shared == {p}N.shared", R[p+"H"]["shared"] == base)
        for v in R[p+"U"]["envelope"]:
            show(f"{p}U вариант", v["blocked"], v["status"], "== N:", v["shared"] == base)
    for k in ("H", "U"):
        for x in ("values", "pairs", "shared", "counts", "attempts", "episode", "cards"): show(k, x, R["N"][x] == R[k][x])
    for k in PLAN:
        for e in ("window", "html", "svg"):
            print(k, e, "строк с чистым +6:", sum("чистыми +6" in x or "+6 чистыми" in x for x in clean(R[k], e)))
            t = clean(R[k], e); b = clean(R[k[:-1]+"N"], e)
            print(f"-- {k} {e}")
            if k[-1] != "N":
                print("   нет против N:", *[x for x in b if x not in t], sep="\n      - ")
                print("   новое против N:", *[x for x in t if x not in b], sep="\n      + ")
    assert s == {k: seal(root/k) for k in PLAN}; print("\nфайлы и mtime не изменились")

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False, default=str))
    else: main(*sys.argv[1:3])
```

</details>

## Критерий до опыта

Текст из коммита 228a5757b99f44f8dc285f22459dd1b95485cc6e без изменений, кроме снятого заголовка.

> 27.12.2026 · Светочка → Людочке · [ASK №713](https://github.com/myenotshop/Crypto/pull/713), голова e3ab3be9c5b966f71f364f0a35652797aa4704c2 · код 2bc07c34891b13d8370592af94440149cff0928b.
>
> Записано после чтения кода, до запуска. Это не слепой прогноз. Время от решения.
>
> **Опыт.** Цены везде demo, без изменений. Планы раздельные, потому что допуск запечатан в плане.
>
> - N, H, U — оборот A 288 при B 287. N normal; H held-b (запрет продажи B с +30000); U mixed_plan(B) (охват сообщения о B неясен).
> - LN, LH, LU — те же три допуска, лидер B по умолчанию (A 230). Контроль: здесь B куплена Лидером, и ограничение обязано изменить его итог. Если не меняет, совпадение N, H и U ничего не доказывает.
>
> **До исхода.** В N, H, U лидер A, обе активные роли покупают только A, B у Енота пропущена из-за средств. Отказ плана или раскрытия записывается со стадией и причиной и не обходится.
>
> **Факт журнала.** Допуск продажи A подтверждён, B никем не куплена. Поэтому любой исход по B даёт одни и те же проводки: A 60 → 68, 101 → 40 → 107, комиссии 2, чистыми +6.
>
> **Годно, если после повторного открытия:**
>
> 1. H и U дают те же, что N, проводки, свободные средства, комиссии, чистый итог, просадку трёх ролей и пары, включая разницу с отказом +6.
> 2. Попытки входа те же. Допуск выхода B назван отдельно: запрещён в H, неизвестен в U.
> 3. Сводка эпизода H и U «Закрыто · открытых позиций нет», как в N. Нет открытой позиции, неизвестного или условного итога из-за B.
> 4. Окно, HTML и SVG показывают подтверждённый итог +6 в карточках. Сведение о B допустимо только как пояснение, не влияющее на счёт.
> 5. LH: Лидер открыт, свободно 30. LU: Лидер условен. Енот в обоих сохраняет +6 и 107.
> 6. Файлы после чтения не изменились, будущее не запрошено, повторное раскрытие отклонено.
>
> **Ожидание по коду.** H пройдёт. U, вероятно, нарушит 1, 3 и 4: `listing_radar.compare` ставит `unproven_exit` при любом неподтверждённом допуске из списка попыток, даже если все варианты совпали. Если так, проверить равенство вариантов `conditional_envelope` между собой и с N: равенство означает, что неизвестность эпизода журналом не оправдана.

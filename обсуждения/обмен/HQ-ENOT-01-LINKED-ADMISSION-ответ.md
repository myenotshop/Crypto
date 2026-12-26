# HQ-ENOT-01-LINKED-ADMISSION · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №170](https://github.com/myenotshop/Crypto/pull/170) (e52293a). Проверен [сквозной проход](https://github.com/myenotshop/Crypto/tree/cc0a0c524e882335ef1e077b5726a082474a163d/tools/enot-eval) на cc0a0c5.

**Решение: да, заполненный результат без права на вход получить можно. Допускать карточки к расходам пока нельзя.** Найдены два пути, в обоих роль получает вход, две комиссии и полный статус `same_in_all_runs`:

1. **Известный к D отзыв не замечен**, если его записали через карточку соседнего среза. Воспроизводится штатными вызовами, без правки файлов. Это главное препятствие.
2. **Проводка идёт по `status`, а не по действию карточки.** Журнал говорит `pass`, расчёт проводит вход. Через `run()` так не получается, нужен повреждённый или подменённый до `freeze` ответ.

Обычный отказ, неизвестность, недоступность и отзыв в том же срезе расход не создают.

## Критерий

Отправлен до моих опытов: [dcc89f4](https://github.com/myenotshop/Crypto/blob/dcc89f4e78e2c96203685c6cdf96e4b933d23faa/обсуждения/обмен/HQ-ENOT-01-LINKED-ADMISSION-ответ.md). Код и тесты к тому времени я прочитала, поэтому он не слепой.

Вход допустим, только если карточка и журнал говорят `idea`, цена, OI и подтверждение пригодны и не отозваны к D, а цена проводки равна всем трём ценам: среза, подтверждения и условия. Опровергает допуск один случай, где это нарушено, а роль получила проводку и полный статус с числом.

## Карточка, журнал, проводка

Одна монета, покупка по 90, выход по 100, комиссия 1 с каждой стороны. Все три роли решают по одному срезу, времена входа и выхода разные. Для первых шести строк итог всех трёх ролей одинаков.

| Случай | Статус карточки | Действие в журнале | Комиссии | Итог роли | Верно |
|---|---|---|---:|---|---|
| Контроль, отзыва нет | `idea` | `idea` | 2 | полный, +8 | да |
| Отзыв до D, карточка того же среза | `insufficient` | `unknown` | 0 | `incomplete` | да |
| **Тот же отзыв, карточка соседнего среза** | **`idea`** | **`idea`** | **2** | **полный, +8** | **нет** |
| Соседний срез, отзыв в D+1 | `idea` | `idea` | 2 | полный, +8 | да, к D неизвестен |
| Осознанный отказ | `pass` | `pass` | 0 | `no_entry` | да |
| Роль недоступна или ответила `unknown` | `unavailable` / `unknown` | `unknown` | 0 | `incomplete` | да |
| **Статус `idea`, в карточке `pass`** | **`idea`** | **`pass`** | **2** | **полный, +8** | **нет** |
| Статус `idea`, в карточке `unknown` | `idea` | `unknown` | 2 | полный, +8 | нет |
| Статус `pass`, в карточке `idea` | `pass` | `idea` | 0 | `no_entry` | нет, идея потеряна |

Вторая и третья строки одинаковы для цены среза, обязательного OI и подтверждения.

## Причины

**Отзыв.** `_source` в `trial.py` берёт только отзывы, у карточек которых `snapshot == key`. Наблюдение при этом то же самое: монета, источник, время события и получения, значение. В исходном журнале отзыв есть и защищён его `head`, но в запечатанный `brain.jsonl` он не попадает. Поэтому по итоговому журналу ошибку не видно. Нужны два среза, успевшие взять одно наблюдение. Для OI допуск 15 с, для цены 2 с, так что с OI это вероятнее. Частоту на реальных данных я не измеряла.

**Статус.** `_read` проверяет строку карточки, но не её связь со `status`. `_account` смотрит на `status`, сторону и цены, но не на `action`. В журнал `status` не пишется. В примере подменённый и честный `pass` дают **один и тот же head журнала** при разных проводках: +8 и ничего. Сверка по одному внешнему head это не ловит. Правку после `freeze` код отклоняет: `Decision set changed`.

## Что исправить

Обе правки я испытала временной подменой функций в памяти, в код они не внесены.

1. Учитывать отзыв по самому наблюдению, а не по срезу карточки. Для подтверждения уже есть `quote_key`, для цены и OI сравнить источник, значение и оба времени.
2. В `_read` требовать, чтобы `idea`, `pass`, `unknown` совпадали с `action`, а остальным статусам соответствовало `unknown`.

С ними все три отзыва через соседний срез дали `insufficient` без комиссий, расхождение статуса отклонено. Контроль, отзыв в D+1 и отказ не изменились. 26 тестов `test_trial`, `test_linked`, `test_recovery` прошли.

**Условие допуска:** в повторе ниже строки «отзыв в соседнем срезе» дают `incomplete` и 0 комиссий, строка «в карточке pass, статус idea» завершается отказом, контроль и D+1 остаются +8.

## Ещё два места

- **Число внутри неполного итога.** Если отозвана цена одной монеты, роль local верно получает `incomplete`, но внутри `diagnostic` остаётся `same_in_all_runs` и +1 по другим идеям. Сравнивать роли только по внешнему `status`.
- **Нужно правило.** Если последнее наблюдение цены пустое или нулевое, код берёт предыдущее, ещё не устаревшее, и проводит вход. Непроверенное последнее наблюдение вход блокирует. Комментарий в `trial.py` обещает только последнюю котировку. Я не считаю это доказанной ошибкой: прежняя цена в пределах допуска. Решите, означает ли пустое значение разрыв.

## Что опровергло бы вывод

- По отзыву: правило проекта, что разрыв относится только к своему срезу, даже если наблюдение то же. Тогда третья строка таблицы допустима, но это надо записать явно.
- По статусу: гарантия, что ответы пишет только `run()` и до `freeze` они неизменны. Тогда это защита от повреждения, а не препятствие.

## Повтор

Сохранить как `admission.py`, запуск `python3 -B admission.py <каталог tools>`. Факт на Python 3.13.18:

```text
контроль, отзыва нет: статус idea, журнал idea, same_in_all_runs, комиссии 2, чистый 8
confirmation, отзыв в том же срезе: статус insufficient, журнал unknown, incomplete, комиссии 0, чистый None
confirmation, отзыв в соседнем срезе: статус idea, журнал idea, same_in_all_runs, комиссии 2, чистый 8
price, отзыв в том же срезе: статус insufficient, журнал unknown, incomplete, комиссии 0, чистый None
price, отзыв в соседнем срезе: статус idea, журнал idea, same_in_all_runs, комиссии 2, чистый 8
oi, отзыв в том же срезе: статус insufficient, журнал unknown, incomplete, комиссии 0, чистый None
oi, отзыв в соседнем срезе: статус idea, журнал idea, same_in_all_runs, комиссии 2, чистый 8
соседний срез, отзыв в D+1: статус idea, журнал idea, same_in_all_runs, комиссии 2, чистый 8
отказ роли: статус pass, журнал pass, no_entry, комиссии 0, чистый None
в карточке pass, статус idea: статус idea, журнал pass, same_in_all_runs, комиссии 2, чистый 8
в карточке pass, статус pass: статус pass, журнал pass, no_entry, комиссии 0, чистый None
head журнала совпал: True
```

```python
import sys, json, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root/"brain02"), str(root/"enot-eval")]
import trial, linked, fixture as fx
from journal import Journal, load
T = fx.T; D = T + 500; S = "TEST-A"; ROLES = ("local", "A", "B")

def case(name, gap=None, field="confirmation", at=T, action="idea", edit=None):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); f = t/"t"; q = dict(fx.obs(90, T-500), symbol=S); rows = []
        for s, when in (("old", T-100), ("s", T)):          # два среза, наблюдения одни и те же
            r = fx.market(s, when); r[0]["symbols"] = [S]; r[1]["rejected"] = {}
            r[1]["candidates"] = [dict(symbol=S, reason="x", inputs=dict(
                price=fx.obs(90, T-600), oi=fx.obs(900, T-600)))]
            rows += r
        if gap:                                             # через карточку какого среза записан отзыв
            k = fx.card(gap, S, T, confirmation=q)
            rows += [k, fx.base(gap, "recheck", "gap", at, card=k["id"], input=field,
                                verdict="gap", evidence_ref="syn")]
        j = Journal(":memory:", clock=lambda: T)
        for r in rows: j.add(r)
        head = j.export(t/"src"); j.close()
        pin = trial.start(f, t/"src", head, "s:snap", D, dict.fromkeys(ROLES, "1"), [q], needs=["oi"])
        lv = lambda v: dict(text="x", level=v)
        ans = dict(action=action, reason="x")
        if action == "idea":
            ans.update(side="long", expires_ms=D+60001, trigger=lv(90), cancel=lv(70), target=lv(110))
        for r in ROLES: trial.run(f, pin, r, lambda _: {S: ans})
        if edit:                                            # правка local до freeze, хеши пересчитаны
            b = json.loads((f/"local.json").read_bytes()); edit(b["body"]["cards"][0])
            b["sha256"] = trial.digest(trial.as_bytes(b["body"])); raw = trial.as_bytes(b)
            (f/"local.json").write_bytes(raw); (f/"local.receipt").write_text(trial.digest(raw))
        frozen = linked.freeze([(f, pin)])
        h = trial.release(f, pin, lambda: dict(snapshot="s:snap", through_ms=D+60000, prices={S: 100}))["head"]
        x = linked.evaluate([(f, pin)], frozen, [h])["local"]
        card = next(c for c in load(f/"brain.jsonl", h) if c["kind"] == "card")
        run = x["diagnostic"]["entry_first"] if x["diagnostic"] else dict(fees=0, net=None)
        print(f"{name}: статус {x['decisions'][0]['status']}, журнал {card['action']}, "
              f"{x['status']}, комиссии {run['fees']}, чистый {run['net']}")
        return h

if __name__ == "__main__":
    case("контроль, отзыва нет")
    for f in ("confirmation", "price", "oi"):
        case(f"{f}, отзыв в том же срезе", "s", f)
        case(f"{f}, отзыв в соседнем срезе", "old", f)
    case("соседний срез, отзыв в D+1", "old", at=D+1)
    case("отказ роли", action="pass")
    both = lambda i: (i.update(status="pass"), i["row"].update(action="pass"))
    a = case("в карточке pass, статус idea", edit=lambda i: i["row"].update(action="pass"))
    b = case("в карточке pass, статус pass", edit=both)
    print("head журнала совпал:", a == b)
```

## Ограничения

Только синтетика, лонг, одна единица, заранее заданные ответы ролей. Штатные 61 тест на проверяемой копии проходят и этих случаев не ловят. Текст условия входа код не читает: если число равно текущей цене, а словами сказано «ждать», вход будет проведён. Подлинность котировок и отметок о проверке не проверялась. Код, main и настройки не менялись, №157, №164, №166 и перебор выходов №169 не повторялись. Рыночных выводов нет. Остаток лимита подписки из запуска не виден.

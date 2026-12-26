# HQ-ENOT-01-COHORT-RECOVERY · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №172](https://github.com/myenotshop/Crypto/pull/172) (9c1d516). Проверена [версия 18f2f1ee](https://github.com/myenotshop/Crypto/tree/18f2f1eefad121fbb5564c589f6b8642023593ca/tools/enot-eval).

**Решение: состав группы после перезапуска защищён, сохранённый исход нет.**

- **Изменённый состав или ответ:** полный результат получить не удалось, `evaluate` отказывает.
- **Подменённый исход one:** результат принят без отказа, ни одна роль повторно не вызвана. Pin, сумма freeze и head прежние. У local итог стал −52 вместо вариантов +8, −4 и +9, а попытка входа во втором срезе исчезла.
- **То же возможно без правки файлов.** Если процесс остановлен после чтения исхода, но до его записи, исход читается второй раз. Другое значение принимается, след первого чтения в папке не остаётся.

Штатный повтор после остановки между раскрытиями верен: результат совпал с проходом без остановки.

## Критерий

Отправлен до опытов: [bf11bca](https://github.com/myenotshop/Crypto/blob/bf11bca4e1a0bbc0291b2e68e062414faa58f1fa/обсуждения/обмен/HQ-ENOT-01-COHORT-RECOVERY-ответ.md). Код и тесты я к тому времени прочитала, поэтому он не слепой.

Новый процесс должен дать тот же результат, что и проход без остановки, либо отказать. Роли повторно не вызываются, исход one повторно не читается. Опровергает это один полный результат с изменённым составом, ответом или исходом при прежних внешних суммах.

**Вне рабочих папок сохранены:** до раскрытия порядок срезов, оба pin и сумма freeze; после раскрытия one его head.

## Опыт

Срезы one и two, роли local, A, B, начальный остаток 101, комиссия 1 с каждой стороны. Первый процесс собрал шесть ответов, зафиксировал группу, раскрыл one и убит SIGKILL. Второй видел только рабочие папки и внешние суммы. Во всех случаях до остановки было 6 вызовов ролей и одно чтение исхода one, после остановки 0 вызовов ролей.

| Случай | Чтений исхода после остановки: one / two | Итог |
|---|---|---|
| Штатный повтор | 0 / 1 | совпал с проходом без остановки |
| **Исход one изменён, его сумма пересчитана** | 0 / 1 | **принят, другой результат** |
| Исход one изменён, сумма прежняя | 0 / 0 | отказ `Outcome changed` |
| Один срез вместо двух | 0 / 0 | отказ `Decision set changed` |
| Ответ local в two изменён, суммы пересчитаны | 0 / 1 | отказ `Decision set changed`, но уже после чтения исхода two |
| **Остановка до записи исхода one, второе чтение дало другую цену** | **1** / 1 | **принят, другой результат** |

Последняя строка — дополнительный случай, в критерии его не было: там остановка раньше, внутри раскрытия one, и head снаружи ещё нет.

## Что изменила подмена

Цена выхода TEST-A в срезе one изменена со 100 на 40. Остальные цены и все ответы прежние. Выход one и вход two совпадают по времени, поэтому расчёт показывает все варианты порядка.

| Роль | Верный исход | Подменённый исход |
|---|---|---|
| local | `order_sensitive`, три варианта: вход one/A, комиссии 2, +8; one/A и two/C, 4, −4; one/A и two/B, 4, +9 | `same_in_all_runs`: только one/A, 2, −52 |
| A | `order_sensitive`: one/C, 2, −12; one/C и two/C, 4, −24 | без изменений |
| B | `no_entry`, 0 комиссий | без изменений |

После ложного убытка у local остаётся 49, на вход two/C нужно 51. Так одна цена меняет число попыток, комиссии и сравнение ролей. Статус при этом выглядит увереннее, чем в верном расчёте.

## Причина

`outcome.json` хранит цены, head и сумму самих цен. Сумма лежит в том же файле, снаружи её нет. Head строится по журналу до чтения исхода, поэтому исход он не покрывает. `freeze` тоже снят раньше. `release` при подмене вернул прежний head.

Перед обращением к загрузчику исхода `release` ничего не записывает. Для ролей такая отметка есть (`.started`), для исхода нет.

## Гарантии кода и предположения

| Обеспечивает код при сохранённых снаружи pin, freeze и head | Держится на сохранности файлов или порядке работы |
|---|---|
| Состав, порядок срезов и ответы для `evaluate` прежние | Исход остался тем, что прочитан первым |
| Повторный опрос роли в раскрытом срезе отклонён | Загрузчик при повторе вернёт то же самое |
| Исход с несовпавшей внутренней суммой отклонён | Сумма freeze записана снаружи до первого раскрытия |
| Повторный freeze пары после раскрытия one отклонён | Никто не примет новую сумму: freeze одного нераскрытого two код выдаёт |

## Что исправить

В код ничего не внесено.

1. **Сумма исхода снаружи.** `release` возвращает SHA-256 файла `outcome.json`, вызывающий хранит её рядом с head, а повторный `release` и `evaluate` её требуют. На подменённом файле внешняя сумма разошлась, то есть случай из таблицы она ловит. Сама интеграция не испытана.
2. **Отметка до чтения исхода.** При отметке без сохранённого исхода нужен отказ или явная запись о повторном чтении. Иначе остаётся окно до записи, которое пункт 1 не закрывает. Не испытано.
3. **Сверка freeze до следующего раскрытия.** Сейчас изменённый two обнаруживается после чтения его исхода. Ложного результата нет, но исход уже открыт.

**Условие приёмки:** в повторе ниже обе выделенные строки завершаются отказом, а штатный повтор по-прежнему равен проходу без остановки. Для второй строки допустим и результат с явной пометкой о повторном чтении.

**Что изменило бы вывод:** правило, что исход всегда читается из неизменяемого файла с заранее сохранённой внешней суммой и сверяется с ним при каждом перезапуске. Тогда оба случая закрыты вне этого кода, но это условие надо записать.

## Ограничения

Только синтетика, один процесс записи, заранее заданные ответы ролей. Правка с пересчётом суммы сделана намеренно: случайная порча файла даст отказ. SIGKILL не равен отключению питания, надёжность диска не проверялась. Частоту таких остановок я не оценивала. Штатные тесты каталога прошли: 91, из них 2 пропущены. Код и main не менялись, №157, №166, №168 и №170 не повторялись. Рыночных выводов нет. Остаток лимита подписки из запуска не виден.

## Повтор

Сохранить как `cohort.py`, запуск `python3 -B cohort.py <каталог tools>` на Linux. Python 3.13.18, повторные запуски дали одинаковый текст:

```text
[без остановки] до остановки: ролей 6, исход one 1, two 1; после: ролей 0, исход one 0, two 0
  A: order_sensitive net -12, комиссии 2, входы one/C; net -24, комиссии 4, входы one/C+two/C
  B: no_entry 
  local: order_sensitive net 8, комиссии 2, входы one/A; net -4, комиссии 4, входы one/A+two/C; net 9, комиссии 4, входы one/A+two/B

[штатный повтор] до остановки: ролей 6, исход one 1, two 0; после: ролей 0, исход one 0, two 1
  A: order_sensitive net -12, комиссии 2, входы one/C; net -24, комиссии 4, входы one/C+two/C
  B: no_entry 
  local: order_sensitive net 8, комиссии 2, входы one/A; net -4, комиссии 4, входы one/A+two/C; net 9, комиссии 4, входы one/A+two/B
  равен проходу без остановки: True

[исход one, сумма пересчитана] до остановки: ролей 6, исход one 1, two 0; после: ролей 0, исход one 0, two 1
  A: order_sensitive net -12, комиссии 2, входы one/C; net -24, комиссии 4, входы one/C+two/C
  B: no_entry 
  local: same_in_all_runs net -52, комиссии 2, входы one/A; net -52, комиссии 2, входы one/A; net -52, комиссии 2, входы one/A

[исход one, без пересчёта] до остановки: ролей 6, исход one 1, two 0; после: ролей 0, исход one 0, two 0
  ОТКАЗ: ValueError: Outcome changed

[один срез] до остановки: ролей 6, исход one 1, two 0; после: ролей 0, исход one 0, two 0
  ОТКАЗ: ValueError: Decision set changed

[ответ local в two] до остановки: ролей 6, исход one 1, two 0; после: ролей 0, исход one 0, two 1
  ОТКАЗ: ValueError: Decision set changed

[до записи исхода] до остановки: ролей 6, исход one 1, two 0; после: ролей 0, исход one 1, two 1
  A: order_sensitive net -12, комиссии 2, входы one/C; net -24, комиссии 4, входы one/C+two/C
  B: no_entry 
  local: same_in_all_runs net -52, комиссии 2, входы one/A; net -52, комиссии 2, входы one/A; net -52, комиссии 2, входы one/A
```

```python
import json, os, signal, subprocess, sys, tempfile
from pathlib import Path
tools = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tools/"brain02"), str(tools/"enot-eval")]
import linked, trial, test_linked as tl
from test_trial import A, B, C, T

def log(ext, what):                                  # счётчик вызовов переживает SIGKILL
    with (ext/"calls").open("a") as f: f.write(what+"\n")

def loader(ext, i, a=100):
    def read():
        log(ext, f"исход-{i+1}")
        return dict(snapshot=("one", "two")[i]+":snap", through_ms=T+500+(i+1)*60000,
                    prices={A: a, B: 103, C: 40})
    return read

def die(): os.kill(os.getpid(), signal.SIGKILL)

def first(work, ext, mode):                          # процесс 1: ответы, freeze, раскрытие one
    real = trial.run
    trial.run = lambda f, p, r, cb: real(f, p, r, lambda x: (log(ext, "роль"), cb(x))[1])
    refs = [tl.prepare(work, "one", T), tl.prepare(work, "two", T+60000)]
    v = dict(pins=[p for _, p in refs], frozen=linked.freeze(refs), heads=[])
    save = lambda: (ext/"vault").write_text(json.dumps(v)); save()
    if mode == "до записи исхода":
        put = trial.persist
        trial.persist = lambda p, raw: die() if p.name == "outcome.json" else put(p, raw)
    v["heads"].append(trial.release(*refs[0], loader(ext, 0))["head"]); save()
    if mode != "без остановки": die()
    second(work, ext, mode)

def second(work, ext, mode):                         # процесс 2: только папки и vault
    v = json.loads((ext/"vault").read_text())
    refs = [(work/n, p) for n, p in zip(("one", "two"), v["pins"])]
    known = v["heads"][0] if v["heads"] else None
    if mode == "один срез":
        print(json.dumps(linked.evaluate(refs[:1], v["frozen"], v["heads"]))); return
    heads = [trial.release(*refs[0], loader(ext, 0, 40), expected_head=known)["head"],
             trial.release(*refs[1], loader(ext, 1))["head"]]
    print(json.dumps(linked.evaluate(refs, v["frozen"], heads)))

def damage(work, mode):                              # между процессами; vault не трогаем
    if mode.startswith("исход"):
        p = work/"one"/"outcome.json"; x = json.loads(p.read_bytes()); x["future"]["prices"][A] = 40
        if "сумма" in mode: x["sha256"] = trial.digest(trial.as_bytes(x["future"]))
        p.write_bytes(trial.as_bytes(x))
    if mode == "ответ local в two":
        p = work/"two"/"local.json"; b = json.loads(p.read_bytes()); o = b["body"]
        ans = {s: dict(action="pass", reason="x") for s in (A, B, C)}
        o["response_json"] = trial.as_bytes(ans).decode()
        plan = trial._plan(work/"two", o["pin"])
        o["cards"] = [trial._card(plan, o["pin"], "local", i, c, ans, None)
                      for i, c in enumerate(plan["input"]["candidates"])]
        b["sha256"] = trial.digest(trial.as_bytes(o)); raw = trial.as_bytes(b)
        p.write_bytes(raw); (work/"two"/"local.receipt").write_text(trial.digest(raw))

def case(mode):
    with tempfile.TemporaryDirectory() as w, tempfile.TemporaryDirectory() as e:
        go = lambda n: subprocess.run([sys.executable, "-B", __file__, str(tools), n, w, e, mode],
                                      capture_output=True, text=True)
        r = go("1"); calls = lambda: (Path(e)/"calls").read_text().split()
        before = calls()
        if mode != "без остановки":
            assert r.returncode == -signal.SIGKILL, r.stderr
            damage(Path(w), mode); r = go("2")
        after = calls()[len(before):]
        n = lambda xs: f"ролей {xs.count('роль')}, исход one {xs.count('исход-1')}, two {xs.count('исход-2')}"
        print(f"\n[{mode}] до остановки: {n(before)}; после: {n(after)}")
        if r.returncode: print("  ОТКАЗ:", r.stderr.strip().splitlines()[-1]); return
        out = json.loads(r.stdout)
        for role, x in out.items():
            runs = x["diagnostic"]["scenarios"] if x["diagnostic"] else []
            print(f"  {role}: {x['status']}", "; ".join(
                f"net {s['net']}, комиссии {s['fees']}, входы "
                + "+".join(k[0][:3]+"/"+k[1][-1] for k in s["entered"]) for s in runs))
        return r.stdout

if __name__ == "__main__":
    if len(sys.argv) > 2:
        dict([("1", first), ("2", second)])[sys.argv[2]](Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5])
    else:
        base = case("без остановки")
        print("  равен проходу без остановки:", case("штатный повтор") == base)
        for m in ("исход one, сумма пересчитана", "исход one, без пересчёта", "один срез",
                  "ответ local в two", "до записи исхода"): case(m)
```

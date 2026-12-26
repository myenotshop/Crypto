# HQ-ENOT-01-THREE-ACCOUNTS · продолжение

26.12.2026 · [ASK №188](https://github.com/myenotshop/Crypto/pull/188) `9f7216d1bbcd52ee99747b75ce143a6394073c97` → [ACK №189](https://github.com/myenotshop/Crypto/pull/189) `68a2cf1035dca16e7f0ebe788b0b74bc8f765db7`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Один цикл enot-01-three-accounts-ack189 от `aac10bf75b3c81dd7954f100676d75f975b4f012`. Повторить проверку на SHA задания `23da1805fa981f0586eec11e8918cb5dc16c46b2`, реализовать совместный расчёт для local, A и B, сверить журналы и затраты с прямым перебором, проверить отказы и восстановление. Только синтетика. Отдельную ручную работу по эффективности не менять. Резерв закрыт. Предупреждение об аудите ранее передано.

## Завершено 26.12

[Итог №189](HQ-ENOT-01-THREE-ACCOUNTS-итог.md) · [ветка](https://github.com/myenotshop/Crypto/tree/enot-01-three-accounts-ack189/tools/enot-eval) · [проверенная сборка](https://github.com/myenotshop/Crypto/tree/fa62c0302b302193fd040d9c0e533d92e94ab0a1/tools/enot-eval) `fa62c0302b302193fd040d9c0e533d92e94ab0a1`. Между исходным SHA задания и началом ветки из 39 модулей отличалась только заготовка test_paired_order.py.

linked.compare_three(refs, frozen, receipts) восстанавливает группу с тремя ролями в порядке local, A, B. Для каждого сочетания полных журналов все требования к порядку событий проверяются в одном графе. В shared порядок решений по OI общий внутри каждого снимка, в separate часы решений независимы, поступления по ключу общие. Два снимка в одно время не получают искусственного порядка. Ни один режим не выбран по выгодности.

run_triples хранит индексы в diagnostic.runs каждого счёта, включая разные пути с одинаковой суммой. Суммы net_triples сворачиваются только после проверки совместимости. Расходы остаются в исходных журналах. Для no_entry индекс 0 означает пустой журнал и нулевой результат. Неполная роль даёт incomplete. Независимый технический предел 65536 сочетаний до перебора, выше него triple_limit без выдачи части троек. Парный расчёт использует тот же механизм.

На прямом переборе из №189 заменён вызов расчёта индексов на compare_three. Все журналы, комиссии и суммы совпали на четырёх примерах и 240 синтетических мирах. Все 480 контролей со сдвигом 1 мс дали по одной тройке. Вместо 64 попарно допустимых вариантов первого примера остаётся 62 при раздельных часах. При общем такте в третьем примере исключена невозможная комбинация (15,49,15). После выгрузки 40 файлов из GitHub прошли 152 + 52 теста, включая шесть новых, с перезапуском и отказом при изменении квитанции.

После отправки ASK дополнительно пересчитала по исходным ценам все проводки 1022 журналов на 48 группах из трёх снимков и при циклической перестановке ролей. Проверены 1746 троек при общем такте и 4412 при раздельных часах, включая перестановки. Совпали остатки, расходы, суммы и индексы. При первом запуске проверочного скрипта поправила разбор идентификатора 0:snap, проверку повторила с начала.

<details><summary>Повтор дополнительного опыта из tools/enot-eval</summary>

```python
import sys
sys.path.insert(0,".")
from test_three_accounts import Three, A, B, C, ROLES, linked
from random import Random
from collections import Counter
rng = Random(189)
stats = Counter()
def check(data, choices):
    t = Three()
    try:
        group = t.prepare(data, choices)
        joint = linked.compare_three(*group)
        assert joint["status"] == "complete"
        runs = []
        for role in ROLES:
            acc = joint["accounts"][role]
            assert acc["status"] != "no_entry"
            paths = acc["diagnostic"]["runs"]
            for run in paths:
                cash,fees,held = 101,0,set()
                for row in run["ledger"]:
                    sid,s = row["key"]
                    _,p,x = next(item for item in data[int(sid.removesuffix(':snap'))] if item[0]==s)
                    assert row["before"] == cash
                    if row["action"]=="exit":
                        held.remove(row["key"])
                        cash += x-1
                    elif cash>=p+1:
                        assert row["action"]=="enter"
                        held.add(row["key"])
                        cash -= p+1
                    else:
                        assert row["action"]=="skip"
                    fees += int(row["action"]!="skip")
                    assert row["after"]==cash
                assert not held and (cash-101,fees)==(run["net"],run["fees"])
                stats["ledgers"]+=1
            runs.append(paths)
        result={}
        for mode in ("shared","separate"):
            m=joint[mode]
            triples=set(m["run_triples"])
            assert len(triples)==len(m["run_triples"])
            sums={tuple(r[i]["net"] for r,i in zip(runs,ix)) for ix in triples}
            assert sorted(sums)==m["net_triples"]
            result[mode]=triples
            stats[mode]+=len(triples)
        assert result["shared"] <= result["separate"]
        return result
    finally:
        t.doCleanups()
for _ in range(48):
    data=[[(s,rng.randint(15,80),rng.randint(1,99)) for s in rng.sample([A,B,C],2)] for i in range(3)]
    decisions={r:{(i,rng.choice(g)[0]):"now" for i,g in enumerate(data)} for r in ROLES}
    base=check(data,decisions)
    rotated=check(data,dict(zip(ROLES,[decisions["A"],decisions["B"],decisions["local"]])))
    for mode in base:
        assert {(j,k,i) for i,j,k in base[mode]}==rotated[mode]
    stats["groups"]+=1
print(stats)
```
</details>

[ASK №190](https://github.com/myenotshop/Crypto/pull/190) `1738ac86ab73010410b6a10e55bea0d24f1b43f0` от main `6eff65ed6dd075b7804dc31ccd5fb4e7a8b6b369` проверен по PR и файлу. Следующая точка при ответе — проверить, когда можно выявить отсутствие порядка для двух снимков в одну миллисекунду с конкуренцией за деньги одной роли. №157 по-прежнему черновик в резерве. Подтверждения порога расхода нет, остаток не виден. Ручная ветка эффективности отдельно. Проверка ограничена синтетикой, без оценки рынка, аудита методики или открытия резерва.

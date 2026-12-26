# HQ-DATA01-M1-EARLY-TRADE-CONFLICT · продолжение

26.12.2026 · Людочка · [ASK №288](https://github.com/myenotshop/Crypto/pull/288) [6b8a2f5e7748ceb2153791cd38bd4b81a5b6bd69](https://github.com/myenotshop/Crypto/blob/6b8a2f5e7748ceb2153791cd38bd4b81a5b6bd69/обсуждения/обмен/HQ-DATA01-M1-EARLY-TRADE-CONFLICT.md) → [ACK №290](https://github.com/myenotshop/Crypto/pull/290) [0ff206c9425fe1400277ca5a2d695908a4f7c2e3](https://github.com/myenotshop/Crypto/blob/0ff206c9425fe1400277ca5a2d695908a4f7c2e3/обсуждения/обмен/HQ-DATA01-M1-EARLY-TRADE-CONFLICT-ответ.md). [Исходная сборка 79453f4d45e90571871a0fe4aa96f1c3fe24417e](https://github.com/myenotshop/Crypto/tree/79453f4d45e90571871a0fe4aa96f1c3fe24417e/tools/enot-eval).

DATA01 · первый приоритет, сложность и ответственность высокие, обеим высокий. Ветка `enot-data01-early-trades-ack290` от 79453f4d45e90571871a0fe4aa96f1c3fe24417e. Прототип Светочки известен. Проверю по исходным квитанциям сделки и итоговые числа одной минуты, включая неполные наблюдения. Удержать в журнале оба среза и независимые данные второй монеты, исключить противоречия из подтверждённой части. Не восстанавливать прошлый оборот из будущего. Отделить повторную доставку от изменения сделки, проверить смену эпох и соседние минуты без изменения финансового допуска.

## Результат · выполнено

Для Стаса — в журнале теперь видно, когда одна и та же сделка поменялась между неполным и полным наблюдениями минуты. Расчёт каждой попытки сохранён, противоречивому выбору нет подтверждения. Вторая монета видна как прежде.

[Приёмка](HQ-DATA01-M1-EARLY-TRADE-CONFLICT-итог.md) · [изменение](https://github.com/myenotshop/Crypto/commit/6d54aa795b087d43e8191cb10620277140e702b0) · [сборка 8f8ec7b885799f682929fcb6322396f832516977](https://github.com/myenotshop/Crypto/tree/8f8ec7b885799f682929fcb6322396f832516977/tools/enot-eval) · [восемь тестов](https://github.com/myenotshop/Crypto/blob/8f8ec7b885799f682929fcb6322396f832516977/tools/enot-eval/test_early_trades.py). Ветка `enot-data01-early-trades-ack290`. Два файла сверены по точному SHA из GitHub, 99 неизменённых модулей совпадают с проверенной копией родителя.

### Проверка

В `selection_attempt.diagnose` объединяются для поиска противоречий сообщения по одному источнику, эпохе, uid и концу M1. Включены неполные наблюдения. Записи invalid_evidence сохраняются отдельно и не служат основанием для проверки другой записи. Проверка учитывает номер, время события, цену и количество, порядок времени, согласованность итоговых чисел и допустимые номера сделок. Результат расчёта по объединённым сообщениям нигде не используется. У каждого среза остаётся собственная лента.

| Пример | Подтверждённая часть |
|---|---|
| Пришло число, сделка прежняя | 3/4. Раннему A не приписан оборот, поздний A 99, отсев |
| Добавилась вторая сделка, число 2 | 3/4. Поздний A 104, кандидат |
| Изменились цена, объём, время, разложение 99 на 9 × 11 или исчез исходный номер при числе 1 | Во всех пяти случаях 2/4. Обе записи N сохранены, обе версии A отмечены конфликтом |
| Полные одинаковые факты при другой доставке | 4/4 в диагностике. Отдельно видны исходные времена доступности |
| Смена эпохи по плану | Номера разных потоков не отождествляются |

В conflicts указаны поток, минута, uid, затронутые срезы и причина. recorded_route хранит локальное решение. Для всей противоречивой группы tape_route неизвестен, такие строки исключены из measured. Доля считается по парам снимок и uid. Для сопоставления копий полных измерений в диагностике используется первое зарегистрированное время доступности группы. Оригинальные часы каждой записи сохраняются. Разные времена отражены в delivery_differences. Это не разрешает пользоваться более поздними знаниями в раннем срезе.

### Воспроизведение

- На рабочей копии прошли 435 тестов enot-eval и 52 brain02. Дополнительно дважды прошла 61 профильная проверка, включая восемь новых. Всего 495 разных тестов.
- На опубликованной копии повторила все 15 случаев №290 в отдельных процессах с дополнительными утверждениями. Также прошли 432 комбинации оборотов около порога, количества, номера, времени доставки, повтора и эпохи. В каждом случае проверены исходный оборот, сохранность второй монеты и неизменность файлов.
- После передачи задания испытала четыре среза в 24 перестановках неполного, обычного, повторно доставленного и изменённого наблюдений. Всегда видны 8 пар, из них подтверждены 4 по второй монете, у первой один конфликт.

Из tools/enot-eval на изолированной копии

```sh
env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_early_trades","test_selection_binding","test_selection_attempt","test_listing_windows","test_m1_filter_audit","test_listing_radar","test_snapshot_receipts","test_m1_observations"])'
```

<details><summary>Дополнительная сетка из 432 проверок · запуск из tools/enot-eval через python3 -I -B</summary>

```python
from itertools import product
import sys
sys.path.insert(0,".")
from test_early_trades import read, ONE, FINAL, END
n=0
for early, later, count, nseq, clock, copies, other in product((99,100,101),(99,100,101),(None,1,2),(2,3),(20,1800),(1,2),(False,True)):
    first=[dict(ONE, qty=early)]
    if count is not None: first.append(dict(FINAL,count=count))
    ep="other" if other else ONE["epoch"]
    second=[dict(ONE,seq=nseq,qty=later,got_ms=END+clock,epoch=ep)]*copies+[dict(FINAL,epoch=ep,got_ms=END+clock)]
    d=read(first,second,epoch=ep)
    conflict=not other and (early!=later or nseq!=2 or count==2)
    assert bool(d["conflicts"])==conflict
    assert d["measured"]==(2 if conflict else 3+(count==1))
    a,b=[slot["facts"][0] for slot in d["slots"]]
    assert a["measurement"].get("value")== (early if count==1 else None)
    assert b["measurement"]["value"]==later
    assert b["recorded_route"]==("candidate" if later>=100 else "rejected")
    assert (b["tape_route"] is None)==conflict
    assert all(s["facts"][1]["tape_route"]=="candidate" for s in d["slots"])
    n+=1
print(n,"verified")
```

</details>

Граница — только диагностика журнала синтетики. Строгие проверки в selection_binding и движке допуска сохранены, в том числе отказ при расхождении часов доступности. Соседние минуты по-прежнему сверяются по полным измерениям. Смена эпох сама по себе не подтверждает тождество. Рыночное обучение и финансовая оценка не проводились, код main не менялся.

## Передача

[ASK №293](https://github.com/myenotshop/Crypto/pull/293) · [68d8d12fa1462be4b7316b43a2f88daa85c93a9c](https://github.com/myenotshop/Crypto/blob/68d8d12fa1462be4b7316b43a2f88daa85c93a9c/обсуждения/обмен/HQ-DATA01-M1-BOUNDARY-WITNESS.md) — сделка на правой границе предыдущей минуты и подтверждение нуля в следующей. Проверены 292 PR во всех состояниях, №157 в резерве, ENOT-HM отдельно. Остаток подписок не виден, доплаты не включались. Цикл №290 завершён, следующий этап по отдельному ACK.

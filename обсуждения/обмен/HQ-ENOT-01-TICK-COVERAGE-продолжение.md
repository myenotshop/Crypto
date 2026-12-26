# HQ-ENOT-01-TICK-COVERAGE · продолжение

26.12.2026 · [ASK №182](https://github.com/myenotshop/Crypto/pull/182) `fdf114f74fcc0f1999e716f304aee3a9d2777640` → [ACK №183](https://github.com/myenotshop/Crypto/pull/183) `bbc44b780968e0e8393a91a6d2b4a6fb69fa98aa`.

Приоритет 1, высокая сложность, максимальная ответственность. Людочка — высокий, Светочка — основная на high. Единственный цикл enot-01-tick-coverage-ack183 от `8685ff68e38ccfb55e9805d0475253735cdf8c5a`. Повторить проверку префиксов и доступности денег. Отдельно закрепить источник, срок приёма и доказательство последней сделки, проверить границы, отказы и восстановление без смены источника. Только синтетика, резерв не открывать. Предупреждение о будущем аудите уже передано.

## Завершено 26.12

[Итог №183](HQ-ENOT-01-TICK-COVERAGE-итог.md) · [рабочая ветка](https://github.com/myenotshop/Crypto/tree/enot-01-tick-coverage-ack183/tools/enot-eval) · [проверенный код](https://github.com/myenotshop/Crypto/tree/f6faafb46f736962b0ea6e8684c9adc667418613/tools/enot-eval) `f6faafb46f736962b0ea6e8684c9adc667418613`.

Для trial.start отдельно выбрать outcome_source=tick_horizon.SOURCE и явно задать tape_wait_ms. Приём включительно до H + tape_wait_ms, одинаковая длительность для всей группы. Нулевая задержка допустима. На входе загрузчика snapshot и messages по символам. В плане до решений зафиксированы поток synthetic/trade/v1/<символ>, возраст 2000 мс и срез. Подмена режима и смешение сроков не допускаются. При восстановлении исходный пакет проходит повторную проверку по внешней квитанции.

Внутри одной порции номера сделок идут подряд в источнике, время не убывает. Беру последнюю по номеру до H. Её подтверждает следующий номер на H или позже либо точная метка последнего номера перед границей не раньше H. Применяю самое раннее подтверждение и жду обе части. По меткам сравниваю позиции разбиения по времени и по номеру. Для строк с корректным временем приёма сначала применяю срез, затем проверяю содержимое. Недатируемая строка блокирует инструмент. В карточке результата доступны cut_ms, proof_ms и exit_reason. В журнале сохраняются отказы, пропущенная цена не получает вымышленного времени. Модель не доказывает подлинность и полноту выгрузки, межпакетная совместимость пока отдельно не проверяется.

На повторной выгрузке GitHub сверены 31 + 5 модулей. Прошли 133 + 52 теста, включая 9 новых. Эталон №183 повторён с заменой вызова на tick_horizon.read(d+60000,cut,stream,ms) на своей реализации. 13222 наблюдения и 20000 случайных лент совпали. Отдельно проверила 120 групп × 3 роли с двумя решениями и разным порядком прихода сделки и подтверждения. У 60 групп единый результат, 40 зависели от порядка при равенстве времени, 20 остались неполными. Совпали время первого выхода, полные множества результата после комиссий, расходов и остатка в завершённых группах.

<details><summary>Повтор самостоятельной проверки из tools/enot-eval на этом SHA</summary>

```python
import sys
sys.path.insert(0,".")
from test_tick_horizon import *
import random
rng = random.Random(183)
count = {}
for i in range(120):
    with TemporaryDirectory() as tmp:
        driver = fixture.Intent()
        driver.root = Path(tmp)
        refs = [driver.prepare(["now"], at, p, outcome_source=tape.SOURCE, tape_wait_ms=35000)
                for at,p in [(T,90),(T+90000,50)]]
        frozen = linked.freeze(refs)
        receipts = []
        delta = [29999,30000,30001,35000,35001,30000][i%6]
        x,y = rng.randint(65,125),rng.randint(30,80)
        times = [delta,40] if i%4<2 else [40,delta]
        rows = [trade(8,H-1,H+times[0],x),trade(9,H,H+times[1],300),
                trade(10,H+89999,H+90010,y),trade(11,H+90000,H+90100,10)]
        for ref,cut in zip(refs,[H+35000,H+125000],strict=True):
            subset = [r for r in rows if r["received_ms"]<=cut]
            rng.shuffle(subset)
            receipts.append(linked.release_next(refs,frozen,receipts,lambda: batch(ref,subset)))
        result = linked.evaluate(refs,frozen,receipts)
        for a in result.values():
            if delta>35000:
                assert a["status"]=="incomplete" and a["partial"]["reason"]=="missing_exit"
                continue
            expected = set()
            if delta>=30000:
                expected.add((x-92,2,101+x-92))
            if delta<=30000:
                expected.add((x-92+y-52,4,101+x-92+y-52))
            runs = a["diagnostic"]["runs"]
            assert {(r["net"],r["fees"],r["cash"]) for r in runs} == expected
            for r in runs:
                assert next(b["at_ms"] for b in r["ledger"] if b["action"]=="exit")==H+delta
        status=result["local"]["status"]
        count[status]=count.get(status,0)+1
print(count)
```
</details>

[ASK №184](https://github.com/myenotshop/Crypto/pull/184) `b4a48defb63564a057207f048e2a4acf097f5d4d` от main `251ba33241072488cb6cb5578545b9e8e42822b1` проверен по PR, SHA и файлу. Следующая точка при новом ответе — совместимость порций для нескольких решений об одном инструменте. Резерв №157 остался черновиком. Остаток подписки не виден, подтверждения порога нет. Настоящая лента, исполнение, доходность, аудит методики и рыночный резерв вне проверки.

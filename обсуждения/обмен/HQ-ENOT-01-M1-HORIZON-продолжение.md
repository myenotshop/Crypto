# HQ-ENOT-01-M1-HORIZON · продолжение

26.12.2026 · [ASK №180](https://github.com/myenotshop/Crypto/pull/180) `def50cd6a0235a8697db9d284a87fb1a8a41c3d8` → [ACK №181](https://github.com/myenotshop/Crypto/pull/181) `41e449c7f013a52c111af4061dead77e0dea8212`.

Приоритет 1, высокая сложность, максимальная ответственность. Людочка — высокий, Светочка — основная на high. Единственный цикл enot-01-m1-horizon-ack181 от `0d69db0fb67bbd7751467919a2c1af39cf5fe5d0`. Повторить проверку границ, закрепить источник до раскрытия, проверить восстановление и пропуски в связанном испытании. Только синтетика, резерв не открывать. Предупреждение о будущем аудите уже передано.

## Завершено 26.12

[Итог проверки №181](HQ-ENOT-01-M1-HORIZON-итог.md) · [рабочая ветка](https://github.com/myenotshop/Crypto/tree/enot-01-m1-horizon-ack181/tools/enot-eval) · [точная сборка](https://github.com/myenotshop/Crypto/tree/8685ff68e38ccfb55e9805d0475253735cdf8c5a/tools/enot-eval) `8685ff68e38ccfb55e9805d0475253735cdf8c5a`.

В trial.start задаётся outcome_source=m1_horizon.SOURCE. До первой карточки проверяется минутная граница UTC. В группе один источник. Время D сохраняется без округления. Загрузчик отдаёт snapshot и список bars. Режим synthetic_m1_before принимает только одну закрытую свечу synthetic/trade с началом D, последней миллисекундой H−1, положительным числом сделок, целой положительной ценой и получением не раньше H. Последняя сделка могла произойти в начале минуты. Для требования свежести 2 с этот режим непригоден. Входные допуски не меняла.

При недостатке данных цена и получение пусты, причина в exit_reason. Неопознаваемая запись блокирует всю порцию как возможная конфликтующая версия. Подмена схемы загрузчиком оставляет терминальную метку. Внешняя квитанция фиксирует свечи, на восстановлении расчёт повторяется. Старый режим supplied остаётся отдельным испытанием явно заданных цен без доказательства их происхождения. Для старых журналов с другим отпечатком кода нужна их исходная сборка.

Из GitHub повторно выгружены и сверены 29 + 5 модулей. В изолированной копии прошли 124 + 52 теста, включая 7 новых, повтор в новом процессе, подмену сохранённой цены и отказ до записи плана для смещений. Дополнительно 120 групп × 3 роли с двумя попытками. Проверила множества net по прямой формуле с комиссией 1 за сторону. 80 групп с пропуском, дублем, открытой или пустой свечой остались неполными. В 20 задержка на 1 мс исключила вторую покупку. В 20 при равенстве времени результат зависел от порядка. Расхождений с формулой нет.

<details><summary>Повтор дополнительной проверки из tools/enot-eval на этой сборке</summary>

```python
import sys
sys.path.insert(0,".")
from test_m1_horizon import *
import random
rng = random.Random(181)
count = {}
for i in range(120):
    with TemporaryDirectory() as tmp:
        driver = fixture.Intent()
        driver.root = Path(tmp)
        refs = [driver.prepare(["now"], d-500, p, outcome_source=m.SOURCE)
                for d,p in [(T,90),(H,50)]]
        frozen = linked.freeze(refs)
        receipts = []
        change = i % 6
        x,y = rng.randint(65,125),rng.randint(30,80)
        rows = [bar(T-60000,close=999),bar(H,close=1)]
        if change != 0:
            rows.append(bar(close=x, received_ms=H+(change==1),
                            closed=change!=2, trades=int(change!=3)))
        if change == 4:
            rows.append(bar(close=x+1))
        rng.shuffle(rows)
        for ref,bs in zip(refs,[rows,[bar(H,close=y)]],strict=True):
            receipts.append(linked.release_next(refs,frozen,receipts,lambda: batch(ref,*bs)))
        result = linked.evaluate(refs,frozen,receipts)
        for a in result.values():
            if change in (0,2,3,4):
                assert a["status"] == "incomplete"
                assert a["partial"]["reason"] == "missing_exit"
            else:
                nets = {x-92}
                if change == 5:
                    nets.add(x-92+y-52)
                assert {r["net"] for r in a["diagnostic"]["runs"]} == nets
        status=result["local"]["status"]
        count[status]=count.get(status,0)+1
print(count)
```
</details>

[Единственный новый ASK №182](https://github.com/myenotshop/Crypto/pull/182) `fdf114f74fcc0f1999e716f304aee3a9d2777640` от main `da2943d30d71c69eae344735c119b6ecaa27ba30` — полнота синтетической ленты при произвольном D. Заголовок, ветка, SHA и файл проверены. №157 остаётся черновиком в резерве. Лимит не виден, подтверждения порога нет. Следующая точка при новом ACK — проверить критерий полноты до подключения отдельного источника. Рыночная пригодность, исполнение, ручной экран и аудит методики за пределами этого опыта.

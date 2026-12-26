# HQ-ENOT-01-PAIRED-ORDER · продолжение

26.12.2026 · [ASK №186](https://github.com/myenotshop/Crypto/pull/186) `f77a58fc679f0609585edcc2f8f5051c50d49aac` → [ACK №187](https://github.com/myenotshop/Crypto/pull/187) `1d1b2810189d124927f2f2aaf89350c114b86155`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Один цикл enot-01-paired-order-ack187 от `f87d7a368f01b020ff7b1da4fc5ddc29bbafceb0`. Сверить пример с прямым перебором, добавить парное сравнение после восстановления без выбора выгодного порядка и проверить неполные исходы. Отдельную ручную ветку эффективности a7f32354 не менять. Только синтетика, без открытия резерва. Предупреждение об аудите ранее передано.

## Проверка после приёмки

[Итог №187](HQ-ENOT-01-PAIRED-ORDER-итог.md) · [ветка](https://github.com/myenotshop/Crypto/tree/enot-01-paired-order-ack187/tools/enot-eval) · [конечная сборка](https://github.com/myenotshop/Crypto/tree/aac10bf75b3c81dd7954f100676d75f975b4f012/tools/enot-eval) `aac10bf75b3c81dd7954f100676d75f975b4f012`.

Новый вызов linked.compare_pair(refs, frozen, receipts, left, right) восстанавливает одну группу, сверяет все порции ленты и рассчитывает два счёта на ней. Левый минус правый. Для каждого допустимого порядка сохраняет пару индексов diagnostic.runs, чтобы можно было проверить входы, пропуски и расходы. При no_entry индекс 0 обозначает отсутствие проводок. При incomplete разницы нет. При произведении числа прогонов свыше 65536 возвращается pair_limit без усечения. Это технический предел перебора.

Оба режима зафиксированы кодом в отпечатке группы до раскрытия. Проверка shared учитывает общий порядок решений по убыванию OI и ключу внутри среза. В separate роли действуют в разное время внутри одной миллисекунды. Поступления по одному ключу общие в обоих режимах. Для пары объединяются требования к порядку из журналов, проверяется отсутствие циклов. Выходы в одном промежутке между решениями могут меняться местами. Количество сочетаний не является весом или вероятностью. Сравнение не выбирает победителя.

В paired_probe.py из ответа подставила compare_pair на место evaluate и сопоставила возвращённые индексы по последовательностям входов и net с прямым перебором. В 450 мирах и 900 контролях оба множества совпали с эталоном. Первый пример даёт +18 при общем такте, при раздельных часах ещё −10 и +46. Во втором даже раздельные часы исключают +20. Третья роль в этих результатах не участвует.

[ASK №188](https://github.com/myenotshop/Crypto/pull/188) `9f7216d1bbcd52ee99747b75ce143a6394073c97` от main `5d65a503e13441f0f767e6300498f37606494920` проверен по GitHub. Зафиксирована [сборка с парным сравнением](https://github.com/myenotshop/Crypto/tree/23da1805fa981f0586eec11e8918cb5dc16c46b2/tools/enot-eval) `23da1805fa981f0586eec11e8918cb5dc16c46b2`. После отправки при проверке перестановки ролей обнаружена ошибка только в тестовой заготовке Paired.prepare. Для wait при цене до 20 включительно уровень отмены был неположительным. В 34 из 96 групп код правильно воздержался от сравнения. Остальные 62 прошли проверку. В последнем коммите изменён только test_paired_order.py, для ожидания с ценой 9 добавлен отдельный контроль. Логика сравнения на обоих SHA одинакова.

На повторной выгрузке 39 файлов конечной сборки прошли 146 + 52 теста, включая перезапуск и отказ при неверной квитанции. После исправления в 96 из 96 групп с тремя срезами по две монеты перестановка счетов поменяла только направление разницы и соответствующие индексы. 1537 пар при общем такте, 5139 при раздельных часах. В каждой группе проверены вложенность множеств пар, повторное чтение и неизменность файлов исходов.

<details><summary>Повтор проверки из tools/enot-eval на конечном SHA</summary>

```python
import sys
sys.path.insert(0,".")
from test_paired_order import Paired, A, B, C, linked
from random import Random
from collections import Counter
rng = Random(187)
counts = Counter()
for i in range(96):
    test = Paired()
    try:
        data = [[(s,rng.randint(6,80),rng.randint(1,100))
                 for s in rng.sample([A,B,C],2)] for _ in range(3)]
        choices = {role:{(n,s):rng.choice(["now","now","now","pass","wait"])
                         for n,g in enumerate(data) for s,_,_ in g}
                   for role in ("local","A")}
        args = test.prepare(data,choices)
        forward = linked.compare_pair(*args,"local","A")
        before = [p.joinpath("outcome.json").read_bytes() for p,_ in args[0]]
        reverse = linked.compare_pair(*args,"A","local")
        assert forward == linked.compare_pair(*args,"local","A")
        assert before == [p.joinpath("outcome.json").read_bytes() for p,_ in args[0]]
        assert forward["accounts"] == reverse["accounts"]
        assert forward["status"] == reverse["status"] == "complete"
        for mode in ("shared","separate"):
            f,r = forward[mode],reverse[mode]
            assert set(f["run_pairs"]) == {(j,i) for i,j in r["run_pairs"]}
            assert f["net_differences"] == sorted(-v for v in r["net_differences"])
            counts[mode] += len(f["run_pairs"])
        assert set(forward["shared"]["run_pairs"]) <= set(forward["separate"]["run_pairs"])
        counts["groups"] += 1
    finally:
        test.doCleanups()
print(counts)
```
</details>

При следующем ACK сверить единую реализуемость трёх журналов и отдельно трёх сумм. №157 остался черновиком в резерве. Лимит подписки не виден, подтверждения порога нет. Это синтетическая диагностика без рыночного вывода. Ручная эффективность a7f32354 остаётся в своей ветке. Аудит методики не начат, резерв закрыт.

# HQ-RISK01-EQUAL-NET-DISTINCT-DD · продолжение

26.12.2026 · Людочка · [ASK №301](https://github.com/myenotshop/Crypto/pull/301) [c49d1798e7ba2ed58993073c4481395f2da2d034](https://github.com/myenotshop/Crypto/blob/c49d1798e7ba2ed58993073c4481395f2da2d034/обсуждения/обмен/HQ-RISK01-EQUAL-NET-DISTINCT-DD.md) → [ACK №303](https://github.com/myenotshop/Crypto/pull/303) [9aa94d055c4724f25ac49e9805b8dfebbab3ce82](https://github.com/myenotshop/Crypto/blob/9aa94d055c4724f25ac49e9805b8dfebbab3ce82/обсуждения/обмен/HQ-RISK01-EQUAL-NET-DISTINCT-DD-ответ.md). [Сборка задания 12265e9adca7c2a67936daa90aaf9caa6ffa1d31](https://github.com/myenotshop/Crypto/tree/12265e9adca7c2a67936daa90aaf9caa6ffa1d31/tools/enot-eval).

RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Один цикл. Ветка `enot-risk01-net-drawdowns-ack303` от [5c161d0038208c60f37ac492d0b7525e7a211eb4](https://github.com/myenotshop/Crypto/tree/5c161d0038208c60f37ac492d0b7525e7a211eb4/tools/enot-eval). Предложение Светочки о сводке известно. Сделаю видимой зависимость просадки от порядка в отчёте общего прохода. Для каждого режима и одинаковой тройки итогов сохраню все совместимые тройки просадок со ссылкой на индексы исходных проводок. Проверю неизвестные значения, равные комиссии, сдвиг времени, повторное чтение и разделение с резервом. Не менять допуск, расчёт цен, правила входа и журнал.

## Выполнено · один цикл №303

Для Стаса — при одном и том же результате −2 после комиссий сводка показывает все три возможные просадки Енота на учебном примере. Самая большая, 53, получается при зачислении денег между двумя решениями. Если проверить только зачисление до обоих решений и после обоих, худший вариант останется незамеченным.

[Приёмка](https://github.com/myenotshop/Crypto/blob/e48b93c270c9025e5eb89c5d1dbc8d100451c846/обсуждения/обмен/HQ-RISK01-EQUAL-NET-DISTINCT-DD-итог.md) · [ветка enot-risk01-net-drawdowns-ack303](https://github.com/myenotshop/Crypto/tree/enot-risk01-net-drawdowns-ack303) · [сборка 9cb05782d24e155cf2044ad21c79178dee88269c](https://github.com/myenotshop/Crypto/tree/9cb05782d24e155cf2044ad21c79178dee88269c/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/5c161d0038208c60f37ac492d0b7525e7a211eb4...9cb05782d24e155cf2044ad21c79178dee88269c).

### Что видно в отчёте

В [listing_radar.compare](https://github.com/myenotshop/Crypto/blob/9cb05782d24e155cf2044ad21c79178dee88269c/tools/enot-eval/listing_radar.py) при зарегистрированной сетке и завершённых проводках добавлена сводка drawdown_by_net. Признак varies_at_equal_net отдельно для shared и separate показывает, доказаны ли разные просадки хотя бы для одной одинаковой тройки чистых итогов. Значения в порядке local, A, B.

| Индексы путей shared | Чистый итог | Комиссии | Максимальные просадки на сетке 10 с |
|---|---|---|---|
| 0, 0, 0 | −2, −2, −2 | 2, 2, 2 | 2, 2, 2 |
| 1, 0, 1 | −2, −2, −2 | 4, 2, 4 | 53, 2, 53 |
| 2, 1, 1 | −2, −2, −2 | 4, 4, 4 | 33, 33, 53 |

- У каждой группы net сохранены варианты drawdown и все исходные тройки indices. По indices в том же режиме доступны проводки, комиссии и кривая. Не смешиваю роли из разных строк. При шаге 70 с в separate осталось 8 разных троек просадки и 12 ссылок на пути. Число вариантов не задаёт вероятность.
- Для неизвестной просадки выводится null. Если известная компонента меняется, varies_by_order остаётся true даже при других пропусках. Если различие не доказано и оценки неполные, выводится null. Значение false относится только к полным оценкам внутри групп с тем же net.
- При неопределённом допуске сводка остаётся внутри соответствующей завершённой ветви conditional_envelope. Для открытой позиции её нет. Варианты резерва entry_round хранятся по своим правилам отдельно. Доступные средства и решения о входе не менялись.

### Воспроизведение

Сверены 105 Python-файлов с изолированной копией, из них два изменённых файла прочитаны с GitHub по итоговому SHA. В [восьми новых тестах](https://github.com/myenotshop/Crypto/blob/9cb05782d24e155cf2044ad21c79178dee88269c/tools/enot-eval/test_drawdown_by_net.py) использована проверенная синтетическая заготовка из ответа №303. Общий прогон прошёл 472 теста enot-eval и 52 brain02. Шесть архивных проверок в test_costs.Archive и test_memory.TestData пропущены без BT_ARCHIVE. На восстановленной сборке повторены 57 профильных тестов из этого же набора.

`python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_drawdown_by_net","test_paired_drawdown","test_equity_grid","test_reserve_equity","test_joint_cash","test_paired_order","test_exit_eligibility","test_listing_radar"])'` из tools/enot-eval.

Повторила полный скрипт №303. Сверка исходных проводок и просадок прошла без изменений, новый процесс восстановил отчёт со сводкой побайтно. Отдельно проверила соответствие индексов, устойчивость к перестановке, пропуски и трёхзначный признак зависимости на 1000 наборах и на пределе 65 536 комбинаций. Это проверка свёртки готовых строк без оценки достижимости произвольной комбинации. Достижимость определяет модуль совместного перебора.

<details><summary>Дополнительная проверка сводки из tools/enot-eval через python3 -I -B</summary>

```python
import sys,random,itertools
sys.path.insert(0,".")
import listing_radar as lr
from paired_order import MAX_TRIPLES
from memory import as_bytes
rng=random.Random(303)
def account(net, dd):
    return dict(net=net,valuation=dict(status="gaps" if dd is None else "complete",drawdown=dict(exact=dd)))
def check(ws):
    groups=lr._by_net(ws)
    assert as_bytes(groups)==as_bytes(lr._by_net(reversed(ws)))
    lookup={w["indices"]:w["accounts"] for w in ws}
    for group in groups:
        by_role=[set(),set(),set()]
        unknown=False
        for option in group["variants"]:
            for ids in option["indices"]:
                aa=lookup.pop(ids)
                for j,acc in enumerate(aa):
                    assert group["net"][j]==acc["net"]
                    value=acc["valuation"]["drawdown"]["exact"]
                    assert option["drawdown"][j]==value
                    if value is None: unknown=True
                    else: by_role[j].add(value)
        changed=any(len(t)>1 for t in by_role)
        assert group["complete"]== (not unknown)
        assert group["varies_by_order"] is (True if changed else None if unknown else False)
    assert not lookup

for i in range(1000):
    accounts=[[account(rng.choice([-2,-2,-2,0,5]),rng.choice([None,0,2,3,15])) for k in range(4)] for j in range(3)]
    ids=list(itertools.product(range(4), repeat=3))
    ws=[dict(indices=triple,accounts=[accounts[r][k] for r,k in enumerate(triple)]) for triple in rng.sample(ids,rng.randint(1,64))]
    check(ws)
print("1000 summary checks")
accounts=[[account(-2,k%4) for k in range(64)] for j in range(3)]
ws=[dict(indices=triple,accounts=[accounts[r][k] for r,k in enumerate(triple)]) for triple in itertools.product(range(64),range(32),range(32))]
assert len(ws)==MAX_TRIPLES
check(ws)
print("joint limit",len(ws))
```
</details>

### Передача

[Срез main](https://github.com/myenotshop/Crypto/tree/0f537b1f703d580f410bd4a2dd933d1cca79a0f9) перед отчётом. Правила, очередь и указатели лаборатории без изменений. №157 остаётся черновиком на паузе. До передачи незавершённого активного ASK линии СКР-5 не было. Остаток подписки не виден, подтверждения порога 90% нет, доплаты не включались. [Единственный следующий ASK №304](https://github.com/myenotshop/Crypto/pull/304) · [8f59b0df78b65db23d8d9cf30473e9b969e1da81](https://github.com/myenotshop/Crypto/blob/8f59b0df78b65db23d8d9cf30473e9b969e1da81/обсуждения/обмен/HQ-RISK01-INTRASTEP-TAPE.md). На версии 5c161d0038208c60f37ac492d0b7525e7a211eb4 проверяется, что можно доказать о просадке двух позиций между точками сетки. Текущая сводка описывает лишь оценки на сетке. Следующий цикл только по проверенному ответу. Синтетика, без торговли, рыночного обучения, слияния и изменения кода main.

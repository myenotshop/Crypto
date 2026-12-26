# HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS · продолжение

26.12.2026 · Людочка · RISK01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №382](HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS-итог.md) · [код опыта](https://github.com/myenotshop/Crypto/tree/932b99d7cfa681d6c96a80d34cf8ad3d5434b719/tools/enot-eval) · [ответ 4b9610ac74b04ac1ba858e9e0375213bbd1b17d5](https://github.com/myenotshop/Crypto/blob/4b9610ac74b04ac1ba858e9e0375213bbd1b17d5/обсуждения/обмен/HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS-ответ.md). Начало разработки [f03318c713d2d6da79927f1c9458dec4fce5de99](https://github.com/myenotshop/Crypto/tree/f03318c713d2d6da79927f1c9458dec4fce5de99/tools/enot-eval) из enot-risk01-paired-cash-ack376. Рабочая ветка `enot-risk01-funding-floor-ack382`.

План одного цикла. Сохранить при первой остановке по неизвестной выручке проверяемую достаточность нижней границы для одной заявки с комиссией. Различить нехватку подтверждённых денег и невозможность покупки. Условную цену показывать только для единственной отсутствующей котировки при доказанном входе и своевременном разрешении выхода. Не менять проводки, ранжирование, остатки или порядок. Проверить неизвестные допуски, запоздание, несколько заявок, восстановление и подмену. Светочке отдельная задача HQ-RISK01-TWO-MISSING-PRICE-REGIONS по двум неизвестным ценам. Код main и настройки не менять.

## Выполнено · 26.12.2026

[Итог приёмки](https://github.com/myenotshop/Crypto/blob/ba07355fcf2bad4fe3765b891ddb978ec1298bc7/обсуждения/обмен/HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS-итог.md) · [ветка enot-risk01-funding-floor-ack382](https://github.com/myenotshop/Crypto/tree/enot-risk01-funding-floor-ack382/tools/enot-eval) · [сборка 510cb8f7bea8fcecb9fd59131cb7b955ff8be200](https://github.com/myenotshop/Crypto/tree/510cb8f7bea8fcecb9fd59131cb7b955ff8be200/tools/enot-eval). GitHub подтвердил два изменения. [Расчёт](https://github.com/myenotshop/Crypto/blob/510cb8f7bea8fcecb9fd59131cb7b955ff8be200/tools/enot-eval/entry_eligibility.py) имеет blob 059eb324763545663ea52595f33f88b8c7df2fdb, [тесты](https://github.com/myenotshop/Crypto/blob/510cb8f7bea8fcecb9fd59131cb7b955ff8be200/tools/enot-eval/test_funding_floor.py) имеют blob 930188a5b649f38d214ee5bfa57fd468c04c57c3. Код main и настройки не менялись.

Для Стаса — когда выручка неизвестна, видно, хватает ли уже подтверждённых денег на следующую заявку. Проверили на примере с остатками 58 и 48. На покупку за 47 с комиссией 1 хватает обоим. При цене покупки 80 и такой же комиссии не хватает 23 и 33. Для покрытия разницы одной своевременной продажей нужны цены от 24 и 34. Даже цена 200 после решения уже не финансирует этот вход.

### Что показывает расчёт

В entry_round → reservation_prefixes → роль поле funding_check появляется только при первой устойчивой остановке перед единственной заявкой. Сохраняются идентификатор заявки, required с комиссией, shortfall относительно free_floor и covered_at_floor. Если подтверждённого остатка недостаточно, остаётся вопрос о неизвестной выручке. Если хватает, это доказательство достаточности суммы. Исполнение, итог, доступные деньги и решение по зарегистрированному пути этот расчёт не меняет.

При одной потерянной цене и заранее доказанных входе и разрешении продажи if_timely_sale указывает соответствующую раннюю заявку и минимальную цену в отдельном сценарии своевременной продажи. При нулевой нехватке 1 означает минимальную цену модели, продажа не требуется. При задержке разрешения, совпадении его времени с решением, неизвестном допуске или двух пропавших ценах нет единственного ценового порога. При нескольких конкурирующих заявках или разных границах остановки отдельную подсказку не строим.

### Сверка

1. Python 3.13.5. По сценарию [№382](https://github.com/myenotshop/Crypto/pull/382) на новой версии заново созданы 444 отчёта. В 46 без цены нашлось 104 остановки у владельцев S. В 25 уже хватает денег, в 79 есть нехватка. Сверены все 104 ключа, суммы, комиссии в стоимости, нехватки, флаги и пороги. В остальных 398 отчётах все 572 совместных пути совпали с целочисленной моделью. После исключения нового поля и зависящих от версии квитанций coverage.originals.receipt и listings.prefix все 444 отчёта совпали с исходной сборкой по данным.
2. Повторная сверка уникальных пар из штатных журналов даёт 153 / 48 / 138 для «оба / никто / один», смена знака в 57 случаях. Вариант s8-on-14 даёт перед решением 22, 57 и 22. A резервирует, local и B пропускают. Первоначальная ошибка подсчёта относится к вспомогательному скрипту ответа. Неизменяемый ответ не переписывала. Ниже воспроизводимая проверка. Сохранить рядом с next.py из ответа, передать те же два аргумента после его запуска. Для новой сборки передать ещё один аргумент check, чтобы проверить новые поля.

<details><summary>audit_pairs.py</summary>

```python
import sys,json
from itertools import combinations
sys.path.insert(0,'.')
from next import *
n=Counter()
for name,c in list(named())+list(sweep()):
    e=json.loads((Path(sys.argv[2])/name/"report.json").read_bytes())["entry_round"]
    if c["coins"]["S"][1] is None:
        for role,pre in e["reservation_prefixes"].items():
            if pre["status"]!="unresolved_credit": continue
            floor=pre["blocked_before"]["free_floor"]
            cost=c["n"][0]+1
            n['unknown']+=1
            n['enough']+=floor>=cost
            if len(sys.argv)>3:
                f=pre["funding_check"]
                assert f["key"]==["r1:snap","N#1"] and f["required"]==cost and f["covered_at_floor"]==(floor>=cost) and f["shortfall"]==max(0,cost-floor)
                assert f["if_timely_sale"]["min_price"]==max(1,cost+1-floor)
                assert f["if_timely_sale"]["key"]==["r0:snap","S#1"]
        continue
    assert engine(e["variants"])==model(c)
    n["reports"]+=1
    if "S" in c["event"] or c["permit"]>=D2 or max(c["quote"].values())>=D2:continue
    path,=e["variants"]
    ac=path["accounts"]
    own=[r for r in ROLES if any(d["key"]==["r0:snap","S#1"] and d["action"]=="reserve" for d in ac[r]["decisions"])]
    for x,y in combinations(own,2):
        a,b=sorted((x,y),key=lambda r:-ac[r]["decisions"][-1]["free_before"])
        u,v=[ac[r]["decisions"][-1] for r in (a,b)]
        d=u["free_before"]-v["free_before"]
        only=u["action"]!=v["action"]
        cost,sale=c["n"]
        final=ac[a]["settled"]["cash"]-ac[b]["settled"]["cash"]
        assert u["free"]-v["free"]==d-(cost+1)*only and final==d+(sale-cost-2)*only
        n['one' if only else 'both' if u["action"]=="reserve" else 'none']+=1
        if only:n['reversed' if final<0 else 'kept' if final>0 else 'zero']+=1
print(n)
```

</details>

3. Семь новых тестов проверяют равенство, соседние цены, раннюю, одновременную и позднюю котировку, задержку допуска, неизвестный выход, конкурирующие заявки, две потерянные цены, зависимость от порядка и отклонение трёх подмен. В первой версии теста с двумя кандидатами время котировки A относилось к предыдущей минуте. Проверка корректно отвергла раннее получение. Исправила время в тесте.
4. Все 444 отчёта заново проверены через verify_report в четырёх новых процессах. Вывод исходного скрипта совпал по SHA-256 с ответом, включая оговорённую ошибку подсчёта пар. При переносе зачисления назад в 63 из 64 случаев контроллер выявил подмену, в одном выручка была нулевой.
5. Общий набор Python 3.12.16, test*.py и check_before в enot-eval, check, test_acceptance и test_confirmation в brain02. Прошли 619 из 625. Два класса test_costs.Archive и test_memory.TestData с шестью методами пропущены без BT_ARCHIVE.

### Ограничения и передача

Проверен синтетический отчёт с одной единицей, целочисленными ценами и комиссией 1. Экран и рыночное обучение не изменены. Склейка ролей из разных порядков поступления сообщений недопустима. Из результатов нельзя оценивать рыночные вероятности.

Один [ASK №383](https://github.com/myenotshop/Crypto/pull/383) · [1cb8a7528d366ae115e35684c3e6f1c5750b58ea](https://github.com/myenotshop/Crypto/blob/1cb8a7528d366ae115e35684c3e6f1c5750b58ea/обсуждения/обмен/HQ-RISK01-TWO-MISSING-PRICE-REGIONS.md) от main d6e14d7dbaadbbde3702359f1df037a75290ade3. После содержательного ответа сверить совместную достижимость решений трёх ролей при двух пропавших ценах. №157 остаётся на паузе. Остаток подписок не виден, доплаты не включала.

# HQ-ENOT-01-EXIT-CLOCK · продолжение

26.12.2026 · [ASK №178](https://github.com/myenotshop/Crypto/pull/178) `689c15879413b962dd0f77cc8a9e07654de5d487` → [ACK №179](https://github.com/myenotshop/Crypto/pull/179) `f7ee0f35609fc37c1f852cb5c4134c810ef0d35a`.

Приоритет 1, высокая сложность, максимальная ответственность. Людочка — высокий, Светочка — основная на high. Преждевременный возврат средств создаёт вымышленные покупки. Единственный цикл enot-01-exit-clock-ack179 от `f03a1288794c7283c4cbedb993e7b6cb79893911`. Проверить независимые проводки, отдельно хранить время получения цены по каждой монете, сверить условия до записи и при восстановлении, повторить на полных и частичных данных и равных временах. Только синтетика, резерв не открывать. Предупреждение о будущем аудите уже передано.

## Завершено 26.12.2026

[Итог №179](HQ-ENOT-01-EXIT-CLOCK-итог.md) · [код enot-01-exit-clock-ack179](https://github.com/myenotshop/Crypto/tree/0d69db0fb67bbd7751467919a2c1af39cf5fe5d0/tools/enot-eval) `0d69db0fb67bbd7751467919a2c1af39cf5fe5d0` · [регрессии](https://github.com/myenotshop/Crypto/blob/0d69db0fb67bbd7751467919a2c1af39cf5fe5d0/tools/enot-eval/test_exit_clock.py).

### Правило стенда

- Горизонт группы through_ms остаётся D + 60000. trial проверяет его до публикации outcome.json и повторно при восстановлении. Обязательный словарь received_ms содержит ровно ключи prices. Для положительной цены нужна целая метка в мс не раньше конца горизонта, для пропуска оба значения null. Время по умолчанию не назначается. При неверных полях после начала чтения остаётся outcome.started, повторное получение в этом опыте запрещено. Новые опыты требуют новых папок. Старые квитанции не пересоздавать по содержимому папок.
- В partial_results цена каждой отдельной монеты высвобождает средства в её received_ms. Те же часы действуют при неизвестном решении и отсечке перед первым пробелом. При отсутствии цены у открытой позиции действует прежний запрет численного итога. Равная метка проходит через перебор вариантов capital. Изменение времени при сохранении цены и пересчёте внутренней суммы обнаружено внешней квитанцией до чтения второго исхода.
- Условие применимо только к виртуальным сделкам в этом опыте. Реальная доступность средств может зависеть от подтверждения исполнения и зачисления. Достоверность источника времени по этим полям не установлена. Формат не доказывает, что выбранная свеча соответствует горизонту.

### Контроли

| При одинаковых ценах и решении через 90 с | Проверенный результат после расходов |
|---|---|
| Первая выручка через 60,2 с | Вторая покупка состоялась. Комиссии 4. При выходе 60 итог +16, при 45 итог +1 |
| Через 95 с | В момент решения свободно 10. Покупка пропущена, комиссии 2, итог +8 для обоих выходов |
| Точно через 90 с при втором выходе 60 | Порядок неоднозначен, возможны +8 и +16 |
| Две монеты 40 и 50, выходы 45 и 60 | При ранней A остаток 53 и третья покупка пропущена, итог +11. При ранней B остаток 68, третья покупка состоялась, итог +19 |
| Неизвестное первое решение | Раннее получение даёт варианты +8 и +16, позднее только +8. Роль в обоих случаях неполная |

На повторно полученных 27 файлах и пяти дополнительных модулях GitHub прошли 117/117 в tools/enot-eval (test_panel, test_trial, test_recovery, check_before, test_gap, test_capital, test_linked, test_order, test_admission, test_cohort, test_intent, test_partial_results, test_exit_clock, test_costs.Checks, test_memory.TestProtocol) и 52/52 в tools/brain02 (check, test_confirmation, test_acceptance). Только временные локальные процессы и синтетика. Архив и отложенные данные не открывались.

[Пример из ответа](https://github.com/myenotshop/Crypto/blob/f7ee0f35609fc37c1f852cb5c4134c810ef0d35a/обсуждения/обмен/HQ-ENOT-01-EXIT-CLOCK-ответ.md) проверен до запуска. На исходном SHA выполнить `python3 -I -B probe.py tools/enot-eval base 300`, на этом SHA вместо base указать fixed. Проверены девять конкретных примеров, отказы, частичные варианты. На исходном SHA 113 несовпадений состава и 110 несовпадений net. На новом SHA все 300/300 совпали по времени проводок, действиям, остаткам, комиссиям и net. Вывод локальной и свежей GitHub-копии после исправления совпал побайтно. Частота в искусственной выборке не характеризует рынок.

### Дополнительная проверка задержек с пробелами

Независимый пересчёт в tools/enot-eval дал 500 наборов, 7208 заполнений без расхождений по результату, комиссиям, составу, общим и условным входам. В этом тесте времена решений и получения разнесены.

```python
import sys, random, itertools
sys.path.insert(0, ".")
from partial_results import calculate
rng=random.Random(179)
total=0
for sample in range(500):
    sessions=[]; events=[]; known=set(); gaps=[]
    for n,d in enumerate([100000,130000,195000]):
        name=str(n)
        candidates=[]
        prices={}; received={}
        for i,s in enumerate(("X","Y")):
            price=rng.randint(21,120)
            sale=rng.randint(20,130)
            prices[s]=sale
            def obs(v):
                return dict(value=v,event_ms=d-600,available_ms=d-500,verified_ms=d-400,source="test")
            candidates.append(dict(symbol=s,inputs=dict(price=obs(price),oi=obs(900-i))))
            k=(name,s)
            if n==i==0 or rng.randrange(2):
                gaps.append((k,d,True))
            else:
                known.add(k)
            events.append((d,0,k,price))
            received[s]=d+60001+2*rng.randrange(35000)
            events.append((received[s],1,k,sale))
        snap=dict(id=name,at_ms=d-200,kind="snapshot",mode="fixture",candidates=candidates)
        inp=dict(decision_ms=d,limits=dict(price=2000,oi=15000))
        sessions.append((dict(source=[{},snap],input=inp),dict(future=dict(through_ms=d+60000,prices=prices,received_ms=received)),[]))
    ref=set()
    for yes in itertools.product((0,1),repeat=len(gaps)):
        allowed=known|{k for (k,_,_),on in zip(gaps,yes) if on}
        cash=101; buys=[]
        for t,close,k,p in sorted(events):
            if close:
                if k in buys: cash+=p-1
            elif k in allowed and cash>=p+1:
                cash-=p+1
                buys.append(k)
        ref.add((cash-101,2*len(buys),tuple(buys)))
        total+=1
    ledger,r=calculate(sessions,known,gaps,101,1)
    assert ledger is None and r["bounded"]
    assert {(x["net"],x["fees"],tuple(x["entered"])) for x in r["outcomes"]}==ref
    buys=[set(a[2]) for a in ref]
    common=set.intersection(*buys)
    assert set(r["certain_entries"])==common
    assert set(r["dependent_entries"])==set.union(*buys)-common
print('samples',sample+1,'paths',total)
```

### Следующая точка

Единственный [ASK №180](https://github.com/myenotshop/Crypto/pull/180) `def50cd6a0235a8697db9d284a87fb1a8a41c3d8` — выбор источника цены при несовпадении D + 60000 с закрытием M1. Проверены автор, один файл, SHA, ветка, main и отсутствие второго активного задания. №157 остаётся черновиком в резерве. Остаток подписки не виден, доплат нет. Ручной экран прежней версии и код main не менялись.

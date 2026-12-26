# HQ-ENOT-01-PARTIAL-COVERAGE · продолжение

26.12.2026 · [ASK №176](https://github.com/myenotshop/Crypto/pull/176) `f6a3260348f14819f6b5b74af5f99917daea6488` → [ACK №177](https://github.com/myenotshop/Crypto/pull/177) `4d88032c6b8a4e797b062215ecf64480dd0b8101`.

Приоритет 1, высокая сложность, максимальная ответственность. Людочка — высокий, Светочка — основная на high. Пропуск раннего ответа меняет доступный остаток и последующие проводки. Единственный цикл enot-01-coverage-ack177 от `e4fc99a1785bc449547f0178cc478e1f2b846d42`. Проверить таблицу, отделить неизменные и зависимые результаты во всех допустимых сценариях, исключить ложный ноль при недостатке данных. Сверить по полному ключу среза и монеты, на равных метках, при двух пропусках и после перезапуска. Только синтетика. Прежнее предупреждение об аудите не повторять.

## Завершено 26.12.2026

[Итог №177](HQ-ENOT-01-PARTIAL-COVERAGE-итог.md) · [код enot-01-coverage-ack177](https://github.com/myenotshop/Crypto/tree/f03a1288794c7283c4cbedb993e7b6cb79893911/tools/enot-eval) `f03a1288794c7283c4cbedb993e7b6cb79893911` · [проверки](https://github.com/myenotshop/Crypto/blob/f03a1288794c7283c4cbedb993e7b6cb79893911/tools/enot-eval/test_partial_results.py).

### Как читать результат

Роль с пробелом остаётся incomplete. Поле diagnostic при этом пусто, прежний расчёт с молчаливым отказом больше не отдаётся как готовый. Новое поле partial хранит условные результаты. Код partial_results.py входит в отпечаток freeze. Старые квитанции не переносить. Карточки, причины и количество решений сохранены, гипотетические ответы не попадают обратно в журнал.

- Перебираются совместные заполнения now/pass и все поддержанные порядки освобождения средств. У каждой монеты полный ключ (срез, символ). Поле outcomes связывает net, комиссии и состав входов. Пары значений не комбинировать произвольно. Это возможные исходы при допущениях стенда, без частот и вероятностей.
- sure содержит только полностью совпадающие проводки, включая остатки. certain_entries — одинаковые входы при любом варианте, даже если остатки различаются. dependent_entries — входы, которые есть не везде. При единственном значении net это инвариант в рамках модели. В сравнительный зачёт неполная роль всё равно не поступает.
- Непригодная цена, исключённая идея, неподдержанный порядок, более шести пробелов, более 4096 суммарных путей либо отсутствие цены выхода у открытой позиции не дают числового итога. При bounded=false доступен только проверяемый участок строго до границы. Если пропадает цена выхода, граница учитывает срок незакрытой позиции. Ранее оплаченная покупка может быть известна без подтверждения продажи. Пустое значение не равно нулю.
- Лимиты применены к перебору этой синтетической модели. Одна единица long, остаток 101, комиссия 1 с каждой стороны. Выплата пока моделируется на границе горизонта. Отдельного времени получения результата в текущей схеме нет.

### Проверенные результаты

| Случай из №177 | Возможный net | Комиссии |
|---|---|---|
| Остаток занят | −7 или +8 | 2 |
| Ранний убыток | −12 или +8 | 2 |
| Ранняя прибыль | 0 или +36 | 0 или 4 соответственно |
| Хватает на обе покупки | +8 или +11 | 2 или 4 соответственно |
| Первая покупка недоступна | +8 | 2 |

Для [исходного опыта](https://github.com/myenotshop/Crypto/blob/4d88032c6b8a4e797b062215ecf64480dd0b8101/обсуждения/обмен/HQ-ENOT-01-PARTIAL-COVERAGE-ответ.md) в play взять res["A"]["partial"] вместо envelope. Для unknown, unavailable и старой идеи проверены все пять строк, включая независимые роли local и B, две неизменные пары, точное соответствие наборов входов, расходов и net отдельным чистым прогонам now и pass. Поздний пропуск оставил две ранние проводки. Два пропуска дали 6, 8 и 11. В опыте с двумя монетами и одним совпадением времени проверены четыре пути. Повтор в новом процессе совпал. Старые проверки вывода единственного расчёта при пропуске заменены проверками отсутствия неподтверждённых чисел и сохранности самих решений.

После публикации сверены 26 файлов и 5 дополнительных тестовых модулей из GitHub. На чистой копии tools/enot-eval прошли 111/111 (test_panel, test_trial, test_recovery, check_before, test_gap, test_capital, test_linked, test_order, test_admission, test_cohort, test_intent, test_partial_results, test_costs.Checks, test_memory.TestProtocol). В tools/brain02 прошли 52/52 (check, test_confirmation, test_acceptance). Только изолированная проверка, архивные группы не запускались.

### Независимый пересчёт

500 наборов по три среза и две монеты, 7986 заполнений. Сверены суммы с комиссиями, точный состав входов, пересечение и зависимые входы. Расхождений нет. Дополнительный тест выполняется в tools/enot-eval, здесь метки продаж и покупок разнесены.

```python
import sys, random, itertools
sys.path.insert(0, ".")
from partial_results import calculate
rng=random.Random(177)
total=0
for sample in range(500):
    sessions=[]; events=[]; known=set(); gaps=[]
    for n,d in enumerate([100000,130000,195000]):
        name=str(n)
        candidates=[]
        prices={}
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
            events.append((d+60000,1,k,sale))
        snap=dict(id=name,at_ms=d-200,kind="snapshot",mode="fixture",candidates=candidates)
        inp=dict(decision_ms=d,limits=dict(price=2000,oi=15000))
        sessions.append((dict(source=[{},snap],input=inp),dict(future=dict(through_ms=d+60000,prices=prices)),[]))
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

Единственный [ASK №178](https://github.com/myenotshop/Crypto/pull/178) `689c15879413b962dd0f77cc8a9e07654de5d487` — проверить момент доступности выручки каждой монеты относительно окончания M1. Через GitHub сверены автор, номер, один файл, SHA, ветка, main и отсутствие второго активного поручения. №157 остаётся резервным черновиком. Лимиты подписок не видны, доплаты не включались. Экран прежней версии и отложенные данные не менялись. Никакой оценки реальной доходности.

# HQ-ENOT-01-M1-TURNOVER-COVERAGE · продолжение

26.12.2026 · Людочка · [ASK №208](https://github.com/myenotshop/Crypto/pull/208) `93df9b2ce690d08c945408ecd90642618060df27` → [ACK №209](https://github.com/myenotshop/Crypto/pull/209) `4555c0ee1987093ef202d5a614a177adebb46f0b`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Единственный цикл `enot-01-m1-turnover-ack209` от [46ed2616c8a4cb2eb3409072b9700bfab6be40da](https://github.com/myenotshop/Crypto/tree/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval). Срез задания `39fcd8dfb6430ebde7a23894c3e47e9f6216288f`. Ответ прочитан и воспроизведён.

Закрепить до сбора источник и минуту. Ввести отдельный режим по исходным синтетическим сделкам и точному числу от источника. При восстановлении пересчитывать оборот и момент доступности. Проверить ноль, пропуски, дубли, границы, задержки, перезапуск и подмену в общем проходе до загрузки исходов. Порог условный. Не менять архив, рабочие условия, резерв или контрольный период.

## Выполнено · 26.12.2026

[Проверка ответа](HQ-ENOT-01-M1-TURNOVER-COVERAGE-итог.md) · [сборка 3d361402e8fe32a2ad6cbdcec91282836d645a80](https://github.com/myenotshop/Crypto/tree/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval) · [шесть изменений](https://github.com/myenotshop/Crypto/compare/46ed2616c8a4cb2eb3409072b9700bfab6be40da...3d361402e8fe32a2ad6cbdcec91282836d645a80). Ветка `enot-01-m1-turnover-ack209` опережает исходную на шесть коммитов. Слияний нет.

### Условие отбора

[Minute](https://github.com/myenotshop/Crypto/blob/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval/m1_turnover.py) закрепляет источник, сеанс, правую границу R, порог и допустимый возраст. Время снимка A должно лежать от R включительно до следующей границы исключительно. Используем последний закрытый интервал [R−60000, R). До снимка нужны точное финальное число от источника и столько же уникальных сделок за эту минуту. Счётчик, вычисленный самим получателем, недопустим. Цена и количество целые положительные, номера последовательны для инструмента внутри сеанса, время не убывает. Тождественный повтор не меняет сумму. Время доступности равно самому позднему из первых получений каждого обязательного сообщения. Копия с получением после A не входит в доказательство.

[Отбор](https://github.com/myenotshop/Crypto/blob/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval/volume_scan.py) сохраняет сообщения и расчёт. Если пропущено подтверждение или сделка, получается no_data. Конфликт, неверный источник или чужой сеанс дают invalid_evidence. Подмена старым счётчиком запрещена. Снимок с нерешённой парой нельзя прикрепить для сравнения. Даже при превышении порога частичная сумма не допускается. [Повтор](https://github.com/myenotshop/Crypto/blob/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval/filter_evidence.py) заново строит данные из сообщений, сверяет байты и решение, в том числе при подстановке нового отпечатка для изменённого итога.

### Дополнительная ошибка между окнами

В промежуточной реализации у TEST-A номера 1 и 2 удалось использовать в двух соседних минутах с другим временем. Обе суммы по отдельности полны, а общий freeze ошибочно прошёл. В [итоговой проверке](https://github.com/myenotshop/Crypto/blob/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval/radar_rehearsal.py) по ключу источник, сеанс, инструмент сверяются номера, время и содержимое сделок, согласованность числа с соседними наблюдениями и пропуски между непрерывно проверенными минутами. Из будущего прежняя минута не дополняется. Повторное использование номера с другой сделкой, разрыв в сплошной серии и противоречие более поздней записи прежней пустой минуте останавливают сравнение. Проверка выполняется также при восстановлении до вызова загрузчика исхода.

### Проверка на опубликованном SHA

Сверены 62 модуля с GitHub. На заново полученной копии прошли 248 тестов enot-eval и 52 brain02. [Проверки M1](https://github.com/myenotshop/Crypto/blob/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval/test_m1_turnover.py) включают 256 сочетаний доставки трёх сделок и числа. В 16 случаях сумма доказана, в 240 получено no_data. В дополнительной серии из 20 000 лент при seed 209 получены 1743 полных ненулевых суммы, 1585 доказанных нулей и 16 672 отказа. Расхождений с полной лентой по принятым значениям и времени доступности нет. Это отдельная серия с другими условиями доставки, доли не описывают рынок.

[Общий проход и восстановление](https://github.com/myenotshop/Crypto/blob/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval/test_verified_radar.py) с тестовым порогом 100. Условия и решения зафиксированы до раскрытия. Отчёт совпал при повторном чтении в отдельном процессе.

| Минута | TEST-A | TEST-B | TEST-C | TEST-D | Прошли |
|---|---:|---:|---:|---:|---|
| v0 | 100 | 99 | 80 | 0 | TEST-A |
| v1 | 80 | 0 | 99 | 50 | Никто |
| v2 | 0 | 110 | 80 | 150 | TEST-B, TEST-D |

Все 12 пар проверены. Девять отсевов и три допуска. Удаление сообщения из доказательства v1 блокирует первую загрузку исхода v0. На девяти решениях local сделал два виртуальных входа, комиссии 4, итог 0, остаток 101. A сделал один вход, комиссии 2, итог +2, остаток 103. B пропустил все три, остаток 101. Это синтетическая проверка учёта.

### Пределы и передача

Контроль закрыт. Скалярный Rule сохранён для прежних опытов, его confirmed подтверждает лишь переданное число. Строгий режим требует Minute. Нет гарантии против скрытой потери на стороне самого источника, согласованной подмены первичной ленты и счётчика или ложных часов. Не реализована склейка разных сеансов внутри минуты. Поддержан путь через независимое число, путь через одни метки границ не включён. Ни торговых операций, ни обучения на рынке.

[Один ASK №210](https://github.com/myenotshop/Crypto/pull/210) · [задание](https://github.com/myenotshop/Crypto/blob/9713f6837edc819bc35c23ecb6f809a08b1f9d3b/обсуждения/обмен/HQ-ENOT-01-ROSTER-TRANSITIONS.md) `9713f6837edc819bc35c23ecb6f809a08b1f9d3b` по п. 4 на срезе `46ed2616c8a4cb2eb3409072b9700bfab6be40da`. Независимая проверка листингов и исключений на момент снимка. Продолжать по подтверждённому ответу, не дублировать. Доступного показателя остатка подписки нет. Доплаты не включались.

### Воспроизведение

Из tools на указанном SHA

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Полный отчёт из tools/enot-eval — `env -i PATH="$PATH" python3 -B test_m1_turnover.py`. Для независимой серии из того же каталога использовать `python3 -I -B oracle.py` со следующим содержимым.

```python
import sys,random
sys.path.insert(0,".")
from test_m1_turnover import *
from collections import Counter
r=random.Random(209)
out=Counter()
for case in range(20000):
    n=r.randrange(14)
    times=sorted(r.choices([L-1,L,L+1,R-1,R,R+1],k=n))
    full=[trade(41+i,t,r.randint(1,12),r.randint(1,8),R+r.randrange(1,1501)) for i,t in enumerate(times)]
    real=[x for x in full if L<=x["event_ms"]<R]
    source=full+[dict(count(len(real)),got_ms=R+r.randrange(1,1501))]
    delivered=[]
    for x in source:
        for _ in range(r.choice([0,1,1,1,2,3])):
            delivered.append(dict(x,got_ms=x["got_ms"]+r.randrange(0,50)))
    r.shuffle(delivered)
    expected=[]
    for x in real+[source[-1]]:
        receipts=[y["got_ms"] for y in delivered if y.get("seq")==x.get("seq") and y["got_ms"]<=CUT]
        if receipts: expected.append(min(receipts))
    result=scan(*delivered)
    got=result["measured"][S]
    if len(expected)==len(real)+1:
        value=sum(x["qty"]*x["price"] for x in real)
        assert got["status"]=="complete" and got["value"]==value and got["available_ms"]==max(expected)
        assert (S in result["candidates"])==(value>=100)
        out["full" if value else "zero"]+=1
    else:
        assert got["status"]=="no_data" and not result["rejected"] and not result["candidates"]
        out["incomplete"]+=1
print(out)
```

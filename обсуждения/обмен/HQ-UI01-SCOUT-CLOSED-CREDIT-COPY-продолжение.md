# HQ-UI01-SCOUT-CLOSED-CREDIT-COPY · продолжение

27.12.2026 · Людочка · COM-003 · UI01 · первый приоритет, высокие сложность и ответственность, обеим высокий. [Итог №699](HQ-UI01-SCOUT-CLOSED-CREDIT-COPY-итог.md) · [ответ 241d3d7eee6db445281071c2e54fde72e01bfa7f](https://github.com/myenotshop/Crypto/commit/241d3d7eee6db445281071c2e54fde72e01bfa7f). Ветка enot-ui01-credit-clocks-ack699 от enot-ui01-verified-prefix-ack693 [bbff369c4f2aea6e054bae7d1b9418d9e722344a](https://github.com/myenotshop/Crypto/tree/bbff369c4f2aea6e054bae7d1b9418d9e722344a/tools/enot-eval).

Один цикл. Для двух закрытых позиций одного плана вывести различия между временем подтверждения цены, допуска и самой проводки. Сверить сумму и остатки с журналом, проверить порядок копий, одинаковые исходы и задержку допуска. Отдельный запрос HQ-UI01-SCOUT-HELD-LEVELS-BEFORE-GAP — сохраняется ли порядок достижения уровней в проверенной части до обрыва в выпуске 34.

## Цикл №699 завершён

Ветка [enot-ui01-credit-clocks-ack699 · ce4b7b308c8ecb5c5409d821aece74c62dd74d96](https://github.com/myenotshop/Crypto/tree/ce4b7b308c8ecb5c5409d821aece74c62dd74d96/tools/enot-eval) · [исправление](https://github.com/myenotshop/Crypto/commit/a7239e1531f1424b3ad46ba6c2ec7407f697f3db) · [тесты](https://github.com/myenotshop/Crypto/commit/ce4b7b308c8ecb5c5409d821aece74c62dd74d96). Сравнение с основой дало два файла. Git blob SHA на GitHub совпадают с изолированной копией для case_desktop.py и test_case_desktop.py. Код main, формат страниц и журнал не менялись.

У одной и той же роли по одной и той же закрытой позиции сверка теперь показывает цену и время её подтверждения, время допуска выхода, фактическое время зачисления, свободные средства до и после, комиссию выхода. Проверяются привязка к инструменту и снимку, единственность продажи и подтверждения, совпадение проводки с более поздним из двух подтверждений. Если положительная сумма и оба остатка одинаковы, а моменты зачисления различаются, указано, в какой копии и на сколько раньше доступны деньги. Сверка не выбирает главную копию.

| Бумажный опыт | Результат |
|---|---|
| Лидер, B по 65, допуск +60100 мс | В первой копии 30 → 94 на +60500 мс, во второй на +62000 мс. Доступность 64 различается на 1500 мс при одинаковом итоге −7 и просадке 9 |
| Поменять папки местами | Указатель раннего поступления переходит на другую сторону. Енот и Полный отказ не перечисляются |
| Енот, A по 68, задержан допуск | Цена подтверждена на +60500 и +60999 мс. Допуск в обеих копиях на +60999 мс. Оба перехода 40 → 107 одновременно, сообщения о более ранней доступности нет |
| Енот, цена выхода 1, комиссия 1 | На +65000 мс 40 → 40. Сохранён чистый итог −61, нет выдуманной прибавки или сообщения о более раннем поступлении |
| Независимый повтор demo и копия папки | match в обе стороны, ложных расхождений нет |

### Проверки

На рабочем SHA прошли 399 тестов 30 модулей в девяти группах. Дополнительно отдельно прошли три новых теста test_closed_credit_copy_reopens_and_distinguishes_availability, test_credit_copy_permission_gates_earlier_price_and_tied_proof и test_closed_credit_copy_zero_proceeds_and_different_net. Эти три входят в 399. Проверены повторное открытие, оба кода исхода, неизменность файлов, отсутствие обращения к генератору при чтении и отказ от вывода при несовпадении времени в проверочной структуре.

Отдельно на уровне функции проверены 400 комбинаций времени и цены и по пять нарушений для каждой. Это модель входных полей после чтения, не 400 полных эпизодов. Сроки в этом опыте не проверяются движком. Код для повторения в проверенной копии tools/enot-eval с Python -IB.

```python
import sys, itertools
sys.path.insert(0,'.')
import case_desktop as d
c=d.case
clocks=[1,99,100,101,500,999,1000,1500,4999,5000]
count=0
for delay, permit, price in itertools.product(clocks,clocks,(1,65,70,80)):
    proof=c.Q+delay
    allow=c.Q+permit
    moment=max(allow,proof)
    sale=dict(key=(c.SID,c.B),action="exit",before=30,after=29+price,fee=1,at_ms=moment,net=price-72)
    acct=dict(ledger=[sale],key=sale["key"],state="closed",net=sale["net"])
    check=dict(snapshot=c.SID,uid=c.B,price_ms=proof,permission_ms=allow,earliest_credit_ms=moment)
    report=dict(credit_checks=[check])
    record=d._credit_for_copy(acct,report)
    assert record==(moment,30,29+price,1,proof,allow)
    text=d._credit_text(record)
    assert f'цена {price} подтверждена +{60000+delay}' in text
    assert f'допуск +{60000+permit}' in text
    assert f'Зачисление +{60000+max(delay,permit)} мс' in text
    for broken in (dict(check,earliest_credit_ms=moment+1),dict(check,price_ms=None),dict(check,permission_ms=None),dict(check,uid=c.A)):
        assert d._credit_for_copy(acct,dict(credit_checks=[broken])) is None
    assert d._credit_for_copy(acct,dict(credit_checks=[check,check])) is None
    count+=1
print(count)
```

Только синтетические профили и модель окна. Реальная отрисовка на Windows и рыночные данные не проверялись. В [лаборатории R47](https://github.com/myenotshop/Crypto/blob/50c38f2f27bdb2d01342cad78b71cff851882820/внешние-материалы/енот-исследования/README.md) отдельная учебная работа.

[Следующий ASK №701](https://github.com/myenotshop/Crypto/pull/701) · [c514ca41769c7a6f120246060799f6844b2e980a](https://github.com/myenotshop/Crypto/blob/c514ca41769c7a6f120246060799f6844b2e980a/обсуждения/обмен/HQ-UI01-SCOUT-HELD-LEVELS-BEFORE-GAP.md) · порядок двух событий в проверенной части ленты до разрыва. Один запрос. Не дублировать.
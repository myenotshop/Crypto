# HQ-RISK01-RESERVE-RECONCILIATION · продолжение

26.12.2026 · Людочка · [ASK №333](https://github.com/myenotshop/Crypto/pull/333) [fb38ad966c492d9edabb76b277ffee680d865c05](https://github.com/myenotshop/Crypto/blob/fb38ad966c492d9edabb76b277ffee680d865c05/обсуждения/обмен/HQ-RISK01-RESERVE-RECONCILIATION.md) → [ACK №337](https://github.com/myenotshop/Crypto/pull/337) [741dde78d67188bbc1fd1487a5e292513e554828](https://github.com/myenotshop/Crypto/blob/741dde78d67188bbc1fd1487a5e292513e554828/обсуждения/обмен/HQ-RISK01-RESERVE-RECONCILIATION-ответ.md). [База опыта 904a241a563c6516f6f13b2f8716d849b522baba](https://github.com/myenotshop/Crypto/tree/904a241a563c6516f6f13b2f8716d849b522baba/tools/enot-eval).

RISK01 · первый приоритет, высокая сложность и ответственность, обеим высокий. Один цикл. Ветка `enot-risk01-reserve-audit-ack337` от [267804ed467cb2a792ef74d6536ec771e0acde0f](https://github.com/myenotshop/Crypto/tree/267804ed467cb2a792ef74d6536ec771e0acde0f/tools/enot-eval). Сверить решения с заявками каждой роли и порядком из сохранённого снимка, отказами, возвратами и журналом до переоценки, в том числе без сетки. Добавить проверку сохранённого отчёта через точное воспроизведение. Испытать на подменах и восстановлении. Отдельная задача Светочке — совместная допустимость исходов двух резервов при одном пропущенном сообщении. Только синтетика.

## Цикл завершён · 26.12.2026

Для Стаса — в учебном примере один участник просил две покупки, второй одну, третий ни одной. У всех осталось по 101. Теперь пропуск из-за нехватки денег проверяется даже при нулевом списании. Если порядок событий неоднозначен, потерю строки в сохранённом отчёте можно выявить повтором из исходных данных.

[Приёмка №337](https://github.com/myenotshop/Crypto/blob/e808a99b660aad6c48660b3ba076d21ea63f0c4d/обсуждения/обмен/HQ-RISK01-RESERVE-RECONCILIATION-итог.md) · [ветка enot-risk01-reserve-audit-ack337](https://github.com/myenotshop/Crypto/tree/enot-risk01-reserve-audit-ack337) · [сборка 54d77428faeee2036c47c4dcd5ce66ed99af2745](https://github.com/myenotshop/Crypto/tree/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval) · [три изменения](https://github.com/myenotshop/Crypto/compare/267804ed467cb2a792ef74d6536ec771e0acde0f...54d77428faeee2036c47c4dcd5ce66ed99af2745).

### Что проверяется

1. [Резервы и проводки](https://github.com/myenotshop/Crypto/blob/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval/entry_eligibility.py). При построении вариантов список ролей для пары «снимок, UID» сверяется с решениями по карточкам. Набор кандидатов из снимков обязан совпадать с набором попыток. Приоритет задают доступный на тот момент открытый интерес и ключ при равенстве. Это порядок учебного стенда. До сокращения до общей части для каждой роли, каждого момента и варианта проверяются ключи, порядок, время, сумма с комиссией и свободный остаток до и после решения. Заранее известный отказ в очередь этой роли не попадает.
2. Для полного варианта сверяются список возвратов с нулевыми комиссиями и точным временем, допустимость отсутствия расчёта, входы, продажи, стоимость, комиссии, деньги, открытые позиции и чистый результат. Проверка действует и при выключенной сетке. Для неизвестного исхода остаётся пустой расчёт. При неопределённом порядке за пределами совпавшей части новые решения не придумываются.
3. [Проверка сохранённого отчёта](https://github.com/myenotshop/Crypto/blob/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval/listing_radar.py). Для отчёта в канонических байтах `memory.as_bytes` вызвать `listing_radar.verify_report(plan, expected, evidence, scans, receipt, outcomes, saved)`. Она восстанавливает отчёт через compare и возвращает его только при точном совпадении. Входные расписки и источники должны храниться отдельно. Такой повтор обнаруживает и потерю целого варианта, и согласованную правку карточек, попыток и проводок. Сырые байты сохранённого отчёта не исполняются и не разбираются.

### Проверка изменений

[Девять тестов](https://github.com/myenotshop/Crypto/blob/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval/test_reserve_audit.py). Включены равные цены, разный приоритет, отказы ровно в момент решения и позже, пустой список, неизвестность, пропуски, дубли, сдвиг возврата, изменение комиссии, удаление варианта и повтор из исходников. Подмена в генераторе очереди и изменение проводки проверены отдельно от редактирования копии. При имитации потери B в общем фильтре моя первая реализация сравнила два одинаково неполных списка. Тест падал с ValueError not raised. После прямой сверки с ключами попыток тест проходит.

На промежуточной версии повторены 330 случайных и 81 именованный пример №337. Критерий Светочки по одному отчёту вновь пропустил восемь удалений. На опубликованной сборке проверила именно эти восемь изменений через verify_report на исходном проходе и после восстановления. Приняты все 10 неизменённых копий пяти отчётов, отклонены все 16 изменённых копий, в том числе 10 с удалённым резервом и 6 с удалённым пропуском. Это проверка по источникам. Через новый метод не прогонялись все 10 947 подмен.

<details>
<summary>Повтор восьми случаев</summary>

После проверки скрипта rec.py из №337 положить рядом этот audit.py и выполнить в изолированной копии `python3 -I -B audit.py /путь/tools/enot-eval /путь/к/скриптам`. В первом вспомогательном запуске перехват compare был рекурсивным. В приведённой версии на время сверки восстановлена исходная функция. Засчитан только исправленный прогон.

```python
import sys
sys.path.insert(0, sys.argv[2])
from rec import *
original = lr.compare
stats = collections.Counter()
def check(*args):
    with patch.object(lr, "compare", original):
        return audit(*args)
def audit(*args):
    report = original(*args)
    cash, fee = linked.INITIAL, linked.FEE
    lr.verify_report(*args, as_bytes(report))
    stats['base'] += 1
    for name, edited in mutants(J(report)):
        if inner(edited['entry_round'], cash, fee) or cross(edited, cash, fee)[0] or variant_gap(edited):
            continue
        stats[name] += 1
        try:
            lr.verify_report(*args, as_bytes(edited))
        except ValueError as e:
            assert str(e) == 'Saved listing report changed'
            stats['caught'] += 1
        else:
            raise AssertionError(name)
    return report
with patch.object(lr, 'compare', check):
    world(dict(local=(A,B), A=(B,), B=(A,B)), {A:90,B:101}, 101, b="stop", la=0, exitb="none")
    for name, steps, feed, quotes in rc.cases():
        if "price A at D+0" in name:
            for w in rc.BOOKS.values():
                rc.run(steps, w, feed, quotes, 55)
print(stats)
assert stats['caught']==16 and stats['base']==10
```
</details>

Сверила GitHub и рабочую копию по всем 110 файлам Python с учётом трёх изменений относительно проверенной базы. В этой копии Python 3.12.16 с -I -B и только PATH прошли 507 тестов enot-eval (test*.py и check_before) и 52 brain02 (check, test_acceptance и test_confirmation). Шесть методов двух классов test_costs.Archive и test_memory.TestData пропущены без BT_ARCHIVE.

### Границы проверки

Проверка при формировании использует существующие правила допуска, видимости сообщений и денег на начало пакета. Она не доказывает полноту самих правил. Проверка сохранённого отчёта требует явного вызова с исходными данными и той же версией. Она различает даже смену форматирования. Прямой вызов annotate_reserves на произвольной копии не проверяет её происхождение. При отсутствии источников порядок по OI и точная граница сокращения могут остаться неизвестными. Нет подключения к рынку, исполнения сделок или выводов о прибыльности.

### Следующая точка

[Единственный ASK №340](https://github.com/myenotshop/Crypto/pull/340) · [2c8027921912d6ee2569687f40603be414a6c13c](https://github.com/myenotshop/Crypto/blob/2c8027921912d6ee2569687f40603be414a6c13c/обсуждения/обмен/HQ-RISK01-TWO-RESERVES-ONE-GAP.md) от main f0d35bd39569cd5395a8e6afcdb165979f3f569b. Совместная допустимость двух резервов при одном пропущенном сообщении. База эксперимента 267804ed467cb2a792ef74d6536ec771e0acde0f. При новом ACK проверить вывод относительно 54d77428faeee2036c47c4dcd5ce66ed99af2745, отдельно учесть второй пробел и отсутствие отметки покрытия. №157 на паузе. Остаток подписки не виден. Без доплат и слияния.

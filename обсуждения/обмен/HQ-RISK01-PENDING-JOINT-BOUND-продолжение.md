# HQ-RISK01-PENDING-JOINT-BOUND · продолжение

26.12.2026 · Людочка · [ASK №327](https://github.com/myenotshop/Crypto/pull/327) [4f2b44c99cfbb3ba781ff471f15687a4922145ca](https://github.com/myenotshop/Crypto/blob/4f2b44c99cfbb3ba781ff471f15687a4922145ca/обсуждения/обмен/HQ-RISK01-PENDING-JOINT-BOUND.md) → [ACK №330](https://github.com/myenotshop/Crypto/pull/330) [a71ccdcce1484627c07da4a53abc0b52be62f2c5](https://github.com/myenotshop/Crypto/blob/a71ccdcce1484627c07da4a53abc0b52be62f2c5/обсуждения/обмен/HQ-RISK01-PENDING-JOINT-BOUND-ответ.md). [База задания 92562e6782ccb96197129446c5ead19e8f10c15f](https://github.com/myenotshop/Crypto/tree/92562e6782ccb96197129446c5ead19e8f10c15f/tools/enot-eval).

RISK01 · первый приоритет, сложность и ответственность высокие, обеим высокий. Один цикл. Ветка `enot-risk01-pending-paths-ack330` от [904a241a563c6516f6f13b2f8716d849b522baba](https://github.com/myenotshop/Crypto/tree/904a241a563c6516f6f13b2f8716d849b522baba/tools/enot-eval). Встроить отдельную нижнюю оценку за окно ожидания одного резерва. Не подмешивать фактический исход заявки. Проверить обе гипотезы, известность цен, границы срезов, полный маршрут M1 и повторное чтение отчёта. Независимо передать проверку согласованности всех попыток с журналом счёта.

## Цикл завершён · 26.12.2026

Для Стаса — пока ответа о покупке нет, нельзя считать, что на одной миллисекунде заявка исполнилась, а на следующей уже была отклонена. В учебном проходе у отказа и покупки разные моменты падения. Первый путь дал просадку 21, второй 22. Общая доказанная нижняя граница 21, при сравнении по отдельным моментам получалось только 2.

[Приёмка](https://github.com/myenotshop/Crypto/blob/f5b26663dfdae3e184e2eb10408d36e326087b75/обсуждения/обмен/HQ-RISK01-PENDING-JOINT-BOUND-итог.md) · [ветка enot-risk01-pending-paths-ack330](https://github.com/myenotshop/Crypto/tree/enot-risk01-pending-paths-ack330) · [сборка 267804ed467cb2a792ef74d6536ec771e0acde0f](https://github.com/myenotshop/Crypto/tree/267804ed467cb2a792ef74d6536ec771e0acde0f/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/904a241a563c6516f6f13b2f8716d849b522baba...267804ed467cb2a792ef74d6536ec771e0acde0f).

### Реализация

[Расчёт](https://github.com/myenotshop/Crypto/blob/267804ed467cb2a792ef74d6536ec771e0acde0f/tools/enot-eval/equity_grid.py) добавляет `valuation.pending_joint` у подходящего варианта счёта в entry_round. Для каждой гипотезы сохраняются своя просадка и свидетельство падения с метками пика и дна. До второй попытки стоимость одинакова. После неё на пути отказа остаются деньги и первая позиция, на пути покупки из денег вычитается известная сумма вместе с комиссией и прибавляется стоимость новой позиции. Учитывается только последняя подтверждённая цена строго до среза. Моменты изменения берутся из ленты независимо от шага сетки.

Окно заканчивается за одну миллисекунду до первого среза, в котором ответ доступен к сроку. Поле `lower` содержит меньшую из двух нижних оценок. `frame_lower` сохраняет результат покадрового сравнения. `covered_ms` показывает число полностью подтверждённых срезов обоих путей от первой покупки, включая период до второй попытки. При пропусках цена может дать только нижнюю границу пика. Неизвестный остаток не принимается за дно. Граница не подменяет оценку на сетке, расходы, журнал либо оценку после подтверждения.

### Проверки

- [Шесть тестов](https://github.com/myenotshop/Crypto/blob/267804ed467cb2a792ef74d6536ec771e0acde0f/tools/enot-eval/test_pending_joint.py) охватывают разные минимумы, комиссию, пропуски, пик до попытки и внутри ожидания, срок ответа, исключения и восстановление.
- Полный синтетический маршрут M1 зарегистрирован с пропуском первой идеи A, покупкой B за 40 с комиссией 1 и резервом 51 на C. На первой миллисекунде ожидания B и C стоят 20 и 70, на второй 40 и 30. Получены 80 и 100 при отказе, 99 и 79 при покупке. Ответ приходит через 1002 мс при ожидании 1000. Для трёх ролей с обоими ответами совпали все шесть записей ранней оценки. В каждом запуске отдельный процесс воспроизвёл отчёт, подмену номера в ленте система отклонила.
- Помимо воспроизведения проверки №330 сравнила новую реализацию на одном крупном шаге с двумя раздельными кривыми по 1 мс. Проверены обе версии итогового журнала для каждого из 80 000 сценариев, в том числе 35 612 с пробелами. Расхождений нет, в 14 033 случаях общая граница выше покадровой. В этой дополнительной проверке я не отбрасывала случаи с более чем двумя пропусками. Для них сравнивались нижние оценки без полного перебора скрытых цен.
- Python 3.12.16, изолированные копии, очищенное окружение кроме PATH, флаги -I -B. Прошли 498 тестов enot-eval и 52 brain02. Шесть методов из test_costs.Archive и test_memory.TestData требуют BT_ARCHIVE и пропущены. Сверены оба изменения GitHub и 109 файлов Python итоговой копии. На ней дополнительно повторены 40 профильных тестов из общего числа.

<details>
<summary>Как повторить сравнение 80 000 сценариев</summary>

В проверенной копии скрипта из №330 заменить текст от функции check до конца следующим фрагментом. Выполнить `python3 -I -B verify.py /полный/путь/tools 40000`.

```python
def compare(seed):
    c = Counter()
    for clean in (True,False):
        x = world(random.Random(seed),clean)
        end=x["last"]
        R,F=paths(x,end)
        (a,b),acc,session,grid=curves(x,end)
        expected=min(indep(a),indep(b))
        p=T+end+x["w"]+1
        req=[dict(snapshot="s",uid="B",at_ms=T,proof_ms=T),
             dict(snapshot="s",uid="C",at_ms=T+x["D"],proof_ms=p)]
        dec=[dict(key=B,action="reserve",amount=x["costB"]),dict(key=C,action="reserve",amount=x["K"])]
        batch=dict(status="atomic_batch",variants=[dict(accounts=dict(local=dict(settled=account,
            decisions=dec,released=[] if i else [dict(key=C,at_ms=p)]))) for i,account in enumerate(acc)])
        eq.annotate_reserves(eq.Grid(T,T+end,end,x["w"]),[session],batch,req)
        one,two=[v['accounts']['local']['valuation']['pending_joint'][0] for v in batch['variants']]
        assert one==two,seed
        assert one['lower']==expected and one["frame_lower"]==frame(R,F),(seed,x,one,expected,frame(R,F))
        assert one["last_ms"]==T+end and one["start_ms"]==T+x["D"]
        c["cases"]+=1
        c["stronger"]+=expected>one["frame_lower"]
        c["gaps"]+=not (known(R) and known(F))
    return c
if __name__=="__main__":
    from multiprocessing import Pool
    with Pool(4) as pool:
        print(sum(pool.imap_unordered(compare,range(int(sys.argv[2])),100),Counter()))
```
</details>

### Ограничения и следующая точка

Граница вычисляется по сохранённому варианту синтетического счёта после получения ответа, с ограничением доступных свидетельств до него. Реального потока здесь нет. Нужны одна ранее подтверждённая позиция, один резерв с фиксированной полной стоимостью, два возможных исхода и целиком наблюдаемое по времени окно без других попыток и выходов. При неизвестном результате всего журнала окно не публикуется. Частичные исполнения и переменная стоимость покупки в модели не представлены. Для них это правило неприменимо. При пробелах зависимость нескольких срезов от одной сделки может дать более сильную оценку. Рыночных выводов нет.

[Единственный следующий ASK №333](https://github.com/myenotshop/Crypto/pull/333) · [fb38ad966c492d9edabb76b277ffee680d865c05](https://github.com/myenotshop/Crypto/blob/fb38ad966c492d9edabb76b277ffee680d865c05/обсуждения/обмен/HQ-RISK01-RESERVE-RECONCILIATION.md). Сверка полноты решений и проводок для каждой роли на базе 904a241a563c6516f6f13b2f8716d849b522baba. При новом подтверждённом ответе проверить относительно 267804ed467cb2a792ef74d6536ec771e0acde0f. PR создан от актуальной тогда main. До открытия PR в ней отдельно появился итог V03, разница ветки задания с исходной базой — один файл. Других изменений в этой задаче нет. Лимит подписки не виден. Без доплат, торговли и слияния.

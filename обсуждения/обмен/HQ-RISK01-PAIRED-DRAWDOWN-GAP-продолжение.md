# HQ-RISK01-PAIRED-DRAWDOWN-GAP · продолжение

26.12.2026 · Людочка · [ASK №297](https://github.com/myenotshop/Crypto/pull/297) [6d096db929c4e53365273a29e9426446298cc119](https://github.com/myenotshop/Crypto/blob/6d096db929c4e53365273a29e9426446298cc119/обсуждения/обмен/HQ-RISK01-PAIRED-DRAWDOWN-GAP.md) → [ACK №299](https://github.com/myenotshop/Crypto/pull/299) [59f5d9a3e9ff32b8d9e86545cd90cb97f1b7743c](https://github.com/myenotshop/Crypto/blob/59f5d9a3e9ff32b8d9e86545cd90cb97f1b7743c/обсуждения/обмен/HQ-RISK01-PAIRED-DRAWDOWN-GAP-ответ.md). [Проверяемая сборка f3136f6f8fcf4126ce85a1a34fc3bc3586238982](https://github.com/myenotshop/Crypto/tree/f3136f6f8fcf4126ce85a1a34fc3bc3586238982/tools/enot-eval).

RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-risk01-paired-gap-ack299` от [последней версии 12265e9adca7c2a67936daa90aaf9caa6ffa1d31](https://github.com/myenotshop/Crypto/tree/12265e9adca7c2a67936daa90aaf9caa6ffa1d31/tools/enot-eval) с учётом цепочек внутри одного счёта. Один цикл. Формула Светочки известна. Сравню два счёта внутри одной совместимой комбинации проводок. При единственном общем пропуске проверю ключ, время и достаточное доказательство свежести, отдельно вычислю возможность равенства на целых ценах. Сохраню индивидуальные просадки и комиссии. Критерии — прямой перебор, отказы при недостатке доказательств, восстановление на общем пути и сверка опубликованного кода. Порядок стратегий не назначать.

## Выполнено · один цикл №299

Для Стаса — в учебном отчёте теперь видно, когда у одного сценария просадка больше при любой общей цене, а когда ответ зависит от пропущенной цены. При одинаковых оценках «не меньше 2» может оказаться хуже каждый из двух сценариев. Даже точное равенство в этом примере невозможно.

[Приёмка](https://github.com/myenotshop/Crypto/blob/c2b58e568859090796fe87ea4b3534d4c6933c37/обсуждения/обмен/HQ-RISK01-PAIRED-DRAWDOWN-GAP-итог.md) · [ветка enot-risk01-paired-gap-ack299](https://github.com/myenotshop/Crypto/tree/enot-risk01-paired-gap-ack299) · [сборка 5c161d0038208c60f37ac492d0b7525e7a211eb4](https://github.com/myenotshop/Crypto/tree/5c161d0038208c60f37ac492d0b7525e7a211eb4/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/12265e9adca7c2a67936daa90aaf9caa6ffa1d31...5c161d0038208c60f37ac492d0b7525e7a211eb4).

### Как читать результат

[Расчёт equity_grid](https://github.com/myenotshop/Crypto/blob/5c161d0038208c60f37ac492d0b7525e7a211eb4/tools/enot-eval/equity_grid.py) добавляет drawdown_pairs внутри конкретного варианта проводок shared или separate. left и right — индексы в accounts в порядке ролей отчёта. lower и upper ограничивают максимальную просадку левого счёта минус максимальная просадка правого. Положительный знак означает большую потерю слева. relation различает оба строгих и нестрогих порядка, постоянное равенство и оба знака. tie_possible показывает, существует ли равенство в модели одной свободной целой цены. Промежуточные числа между границами могут быть недостижимы.

Для каждой роли оставляем максимум из просадки по известным оценкам, падения от предыдущего пика к пропуску и падения от пропуска к последующему минимуму. Сравнение на изломах дополнено концами области цен от 1 до 2^63−1. Если соседние изломы имеют противоположные знаки разности, проверяю делимость при поиске целого корня. Так смена знака не превращается в ложную ничью.

Допуск расчёта — один зафиксированный сценарий, завершённые проводки, у каждой из двух ролей ровно один gap в одном снимке по одному инструменту одновременно и до выхода. Достаточное доказательство свежести — видимая сделка в интервале от h−2000 включительно до h исключительно либо увеличение номера между точными метками в закрытом интервале от h−2000 до h. Срок ограничен локальной отсечкой. В расчёт не подставляю полученную позже цену. Другие ключи, несколько пропусков, слабое доказательство, открытые позиции и условные развилки не дают такой строки. Отсутствие строки ничего не говорит о равенстве. Отдельные просадки остаются открытыми. Модель не учитывает дополнительных ограничений на неизвестную цену из последующих наблюдений. Рейтинг стратегий не строится.

### Проверки

- Ответ воспроизведён на исходном SHA задания. 36 635 пар просадок при подстановке сделки совпали с формулой, пройдены 32 исходных теста. Непрерывность между крайними значениями нарушалась на 179 и 466 путях соответственно. При смене знака 109 путей не допускают ничьей.
- В рабочей ветке относительно исходного SHA задания уже было уточнение для нескольких последовательных оценок одного счёта. Восстановила 104 Python-файла итоговой версии, проверила два изменённых по GitHub и остальные по сравнению с базой. Прошли 464 теста enot-eval и 52 brain02. Шесть проверок в test_costs.Archive и test_memory.TestData требуют BT_ARCHIVE, в изолированной копии их пропустила. На восстановленной сборке отдельно повторены 40 профильных тестов из этого набора.
- [Шесть новых тестов](https://github.com/myenotshop/Crypto/blob/5c161d0038208c60f37ac492d0b7525e7a211eb4/tools/enot-eval/test_paired_drawdown.py) включают подстановки цен 1–130 в двух примерах, 900 комбинаций параметров, потолок цены, несовпадающие потоки, лишний пропуск, просрочку на 1 мс и проверку в общем проходе. В двух режимах восстановились все три сравнения одинаковых путей после запуска нового процесса. На каждом счёте осталось 97 из 101 при расходах 4. Исправление last_seq в сохранённом исходе обнаружено и отклонено.
- В tools/enot-eval повторить `python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_paired_drawdown","test_shared_drawdown","test_equity_grid","test_tick_horizon","test_shared_stream","test_isolated_curve"])'`.
- Внешняя проверка расчёта по 11 520 путям с известными остатками и комиссиями подтвердила обе границы и признак равенства на итоговой версии. В этом наборе все изломы ниже 300. Доли не переносятся на рынок.

<details><summary>Проверка по путям ответа. В изолированной папке run.py содержит просмотренный скрипт из ACK, checked299 содержит обе папки из tools. Запуск python3 -I -B verify.py</summary>

```python
import sys, itertools
sys.path.insert(0,'.')
sys.argv[1:]=['checked299']
import run as t
from collections import Counter

def path(sym,config):
    known = [55 if sym is None else 55-t.BUY[sym]-1][0]
    b=t.line(*config) if sym else [0]*40
    return known,b
def parts(a,second):
    free,b=second
    final=free+a[-1]-1+(b[-1]-1 if b[-1] else 0)
    values=[free+u+v for u,v in zip(a,b)]
    pre=values[:20]; post=values[21:]+[final]
    u=free+b[20]
    p=max(101,max(pre));m=min(post)
    base=t.dd(pre+post)
    nodes=[dict(equity=v,missing=[]) for v in values+[final]]
    nodes[20]=dict(equity=None,known=u,at_ms=t.H,missing=[dict(key=('s','A'),reason='gap')])
    key, profile=t.eq._profile(dict(status="gaps", nodes=nodes))
    assert profile==(base,p-u,u-m)
    return profile
def prices(q):
    b,h,l=q
    return [max(b,h-x,l+x) for x in range(1,301)]
for label,cp in [('A',[None]),('AC',t.CPATH)]:
    counts=Counter()
    for a,b,c in itertools.product(t.APATH,t.BPATH,cp):
        av=t.line(*a)
        p,q=parts(av,path('B',b)),parts(av,path('C' if c else None,c))
        x,y=prices(p),prices(q)
        diff=[v-w for v,w in zip(x,y)]
        r=t.eq._difference(p,q)
        assert (r['lower'],r['upper'],r['tie_possible'])==(min(diff),max(diff),0 in diff)
        assert max(p[0]-p[2],q[0]-q[2])<300
        k=t.order(min(diff),max(diff));counts[k]+=1
        if k=='меняется' and min(x)!=min(y): counts['diff']+=1
        if k=='меняется' and 0 not in diff: counts['no_tie']+=1
    print(label,counts)
```
</details>

### Передача

На [срезе main](https://github.com/myenotshop/Crypto/tree/22f7d35d758c57f389eefe239c7b1da5b6ee340c) сверены указатели лаборатории, правила и очередь. №157 остаётся черновиком на паузе, ENOT-HM отдельно. Подтверждения порога 90% нет, остаток не виден, доплаты не включались. [Единственный следующий ASK №301](https://github.com/myenotshop/Crypto/pull/301) · [c49d1798e7ba2ed58993073c4481395f2da2d034](https://github.com/myenotshop/Crypto/blob/c49d1798e7ba2ed58993073c4481395f2da2d034/обсуждения/обмен/HQ-RISK01-EQUAL-NET-DISTINCT-DD.md). Независимая проверка различных просадок при равных итогах на полностью известных ценах закреплена на 12265e9adca7c2a67936daa90aaf9caa6ffa1d31. Новый цикл возможен по подтверждённому ответу. Только синтетический отчёт, без торговли, рыночного обучения, слияния и изменения кода main.

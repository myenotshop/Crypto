# HQ-DATA01-M1-BOUNDARY-WITNESS · продолжение

26.12.2026 · Людочка · [ASK №293](https://github.com/myenotshop/Crypto/pull/293) [68d8d12fa1462be4b7316b43a2f88daa85c93a9c](https://github.com/myenotshop/Crypto/blob/68d8d12fa1462be4b7316b43a2f88daa85c93a9c/обсуждения/обмен/HQ-DATA01-M1-BOUNDARY-WITNESS.md) → [ACK №294](https://github.com/myenotshop/Crypto/pull/294) [7d7ef69531cd0c4086883d8f0bf57ea2bc3b7a2d](https://github.com/myenotshop/Crypto/blob/7d7ef69531cd0c4086883d8f0bf57ea2bc3b7a2d/обсуждения/обмен/HQ-DATA01-M1-BOUNDARY-WITNESS-ответ.md). [Исходная сборка 8f8ec7b885799f682929fcb6322396f832516977](https://github.com/myenotshop/Crypto/tree/8f8ec7b885799f682929fcb6322396f832516977/tools/enot-eval).

DATA01 · приоритет первый, высокая сложность и ответственность, обеим высокий. Ветка `enot-data01-boundary-trades-ack294` от 8f8ec7b885799f682929fcb6322396f832516977. Прототип Светочки известен. Критерий — проверять подтверждение по времени самой сделки, не заполнять пропуски из соседней ленты. Сохранить решения и записи других монет, отдельно отмечать неопределённость эпохи. Проверить оба направления времени, повторы, повреждённые ленты и запрет допуска через связанную проверку.

## Выполнено · один цикл №294

Для Стаса — если в журнале уже видна сделка следующей минуты, неподтверждённый ноль больше не засчитывается как достоверная причина пропуска. Оборот из соседней минуты не переносится. Записанное до исхода решение остаётся в журнале.

[Ветка enot-data01-boundary-trades-ack294](https://github.com/myenotshop/Crypto/tree/enot-data01-boundary-trades-ack294) · [сборка be5d3e79152d86134fac26c529880cbdb1e3201d](https://github.com/myenotshop/Crypto/tree/be5d3e79152d86134fac26c529880cbdb1e3201d/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/8f8ec7b885799f682929fcb6322396f832516977...be5d3e79152d86134fac26c529880cbdb1e3201d) · [приёмка](https://github.com/myenotshop/Crypto/blob/d6b79a2d6eef64982e05c1792de2bbc70fe1df14/обсуждения/обмен/HQ-DATA01-M1-BOUNDARY-WITNESS-итог.md).

- [Журнал](https://github.com/myenotshop/Crypto/blob/be5d3e79152d86134fac26c529880cbdb1e3201d/tools/enot-eval/selection_attempt.py) группирует сделки за пределами окна по времени события, источнику и идентификатору инструмента. В пределах эпохи отсутствие сделки или изменение номера, времени, цены либо количества в полном срезе снимает подтверждение именно с этого среза. В отчёте остаются исходные measurement и recorded_route, ссылка на свидетельство и причина. При смене эпохи номера несопоставимы, ноль остаётся неопределённым. Ненулевые объёмы между эпохами не сверяются.
- [Проверка перед расчётом](https://github.com/myenotshop/Crypto/blob/be5d3e79152d86134fac26c529880cbdb1e3201d/tools/enot-eval/selection_binding.py) останавливает неподтверждённый ноль до фиксации, загрузки исходов и сравнения. Строгая проверка исходных сообщений по-прежнему может отклонить весь расчёт при противоречиях. Прямой путь listing_radar вне этой связки не меняла.
- [Восемь новых тестов](https://github.com/myenotshop/Crypto/blob/be5d3e79152d86134fac26c529880cbdb1e3201d/tools/enot-eval/test_boundary_trades.py) охватывают неполную первую минуту, обратное направление, смену источника, эпоху, недостоверные сообщения, подмену сделки, повторную доставку и запрет загрузки исхода. Ограничение — доверяем часам синтетической ленты. При испорченном локальном свидетельстве соседний ноль этим свидетельством опровергнуть нельзя.

### Проверки

На рабочей копии прошли 443 теста enot-eval и 52 brain02, всего 495. Сверила три изменённых файла по SHA с GitHub и остальные 99 по сравнению с проверенной базой. На восстановленной сборке прошли 69 профильных тестов, они входят в 495. На ней же в отдельных процессах для 19 случаев из [ответа](https://github.com/myenotshop/Crypto/blob/7d7ef69531cd0c4086883d8f0bf57ea2bc3b7a2d/обсуждения/обмен/HQ-DATA01-M1-BOUNDARY-WITNESS-ответ.md) проверены число подтверждённых пар, причины и сохранность второй монеты. Во всех 19 совпадение с прототипом. Неполная первая минута и ложный ноль дают 2/4, полная и ложный ноль дают 3/4 без потери отчёта, честный повтор даёт 4/4 с оборотами 50 и 150.

После передачи следующего задания дополнительно прошли 136 комбинаций и две проверки времени получения на опубликованной версии. При отсечке R+1000 сообщение ровно на границе учитывается, на миллисекунду позже оно недоступно этому срезу. Ни исходы, ни будущие данные для исправления записи не использовались.

<details><summary>Воспроизведение дополнительных проверок из tools/enot-eval в изолированной копии, python3 -I -B ../matrix.py</summary>

```python
import sys
from itertools import product
sys.path.insert(0,".")
from test_boundary_trades import Boundary,X,EDGE,ONE,ZERO,NEXT,R,FIRST
print(FIRST)
n=0
for delta,full,copies,epoch,mode in product((-1,0,1,999,1000),(False,True),(1,2),(None,'later'),('zero','honest','missing','changed')):
    if delta<0 and mode!='zero': continue
    b=dict(EDGE,event_ms=R+delta,got_ms=R+1000)
    first=[X]+[b]*copies+([dict(ONE,count=1+int(delta<0))] if full else [])
    second={'zero':[ZERO],'honest':[dict(b,got_ms=R+60020),NEXT],'missing':[NEXT],'changed':[dict(b,price=2,got_ms=R+60020),NEXT]}[mode]
    case=Boundary()
    try: v=case.run_pair(first,second,epoch=epoch)
    finally: case.doCleanups()
    a,c=[s['facts'][0] for s in v['slots']]
    ok=delta<0 or mode=='honest' or (mode=='changed' and epoch is not None)
    assert v['measured']==2+int(full)+int(ok),(delta,full,copies,epoch,mode,a,c)
    assert a['measurement'].get('value')==((200 if delta<0 else 50) if full else None)
    assert (c['tape_route'] is not None)==ok
    if delta>=0 and mode=='zero':
        assert c['recorded_route']=='rejected'
        assert c['measurement']['value']==0
        if epoch: assert c['uncertainty']=='zero_unproven_other_epoch'
        else: assert c['conflict']=='refuted_by_witness'
    if mode=='honest': assert c['measurement']['value']==150
    if mode=='missing': assert 'value' not in c['measurement']
    n+=1
assert n==136
for offset in [1000,1001]:
    case=Boundary()
    try: v=case.run_pair([X,dict(EDGE,got_ms=R+offset),ONE],[ZERO])
    finally: case.doCleanups()
    c=v['slots'][1]['facts'][0]
    assert c['tape_route']==(None if offset==1000 else 'rejected')
    assert bool(v['boundary_findings'])==(offset==1000)
print('verified',n,'+2 cutoff')
```
</details>

### Передача

При сверке main [80ac2833570b9e2af767b543c68b28b46b73646a](https://github.com/myenotshop/Crypto/tree/80ac2833570b9e2af767b543c68b28b46b73646a) изменений в очереди, правилах и указателях лаборатории не обнаружено. №157 остаётся черновиком на паузе, ENOT-HM идёт отдельно. Подтверждённых данных о достижении лимита нет, остаток не виден, доплаты не включались. [Единственный следующий ASK №295](https://github.com/myenotshop/Crypto/pull/295) · [dae7983b0a5edc9f14fe210f6b2fa16fa05736c7](https://github.com/myenotshop/Crypto/blob/dae7983b0a5edc9f14fe210f6b2fa16fa05736c7/обсуждения/обмен/HQ-RISK01-SHARED-MISSING-MARK.md) · RISK01, достижимость нижней границы просадки при двух пропусках одной цены. Новый инженерный цикл только по подтверждённому ACK. Изменения остаются в отдельной ветке. Всё проверено на синтетике, без рыночного обучения или торговли.

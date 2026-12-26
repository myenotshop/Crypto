# HQ-RISK01-SHARED-MISSING-MARK · продолжение

26.12.2026 · Людочка · [ASK №295](https://github.com/myenotshop/Crypto/pull/295) [dae7983b0a5edc9f14fe210f6b2fa16fa05736c7](https://github.com/myenotshop/Crypto/blob/dae7983b0a5edc9f14fe210f6b2fa16fa05736c7/обсуждения/обмен/HQ-RISK01-SHARED-MISSING-MARK.md) → [ACK №296](https://github.com/myenotshop/Crypto/pull/296) [ce7dbc0cc9542af10cb9e796902cbb5bd491c7b8](https://github.com/myenotshop/Crypto/blob/ce7dbc0cc9542af10cb9e796902cbb5bd491c7b8/обсуждения/обмен/HQ-RISK01-SHARED-MISSING-MARK-ответ.md). [Исходная сборка be5d3e79152d86134fac26c529880cbdb1e3201d](https://github.com/myenotshop/Crypto/tree/be5d3e79152d86134fac26c529880cbdb1e3201d/tools/enot-eval).

RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Один цикл. Ветка `enot-risk01-shared-mark-ack296` от be5d3e79152d86134fac26c529880cbdb1e3201d. Критерий зафиксирован после знакомства с формулой Светочки. Ввести доказательство общей неизвестной цены по меткам и времени получения, усилить только нижнюю границу просадки, сохранить пропуски и исходный расчёт для сравнения. Не переносить цену из будущего. Проверить отсечки, два направления изменения счёта, пути без доказательства, расходы, повторное чтение и перебор. Сравнить с независимым расчётом на нескольких пропусках.

## Выполнено · №296

Для Стаса — при движении второй монеты с 42 до 20 счёт потерял минимум 22 единицы. Обратный ход с 20 до 42 дал минимум 12 с учётом последующего выхода. При неизменной цене 42 минимум остался 2. Во всех трёх примерах раньше было видно только «не меньше 2». Фактическая просадка остаётся неизвестной.

[Приёмка](https://github.com/myenotshop/Crypto/blob/34bf5acb2b7fdbf0262e3128d0e50e157f3960b7/обсуждения/обмен/HQ-RISK01-SHARED-MISSING-MARK-итог.md) · [ветка enot-risk01-shared-mark-ack296](https://github.com/myenotshop/Crypto/tree/enot-risk01-shared-mark-ack296) · [сборка 12265e9adca7c2a67936daa90aaf9caa6ffa1d31](https://github.com/myenotshop/Crypto/tree/12265e9adca7c2a67936daa90aaf9caa6ffa1d31/tools/enot-eval) · [изменения от исходной версии](https://github.com/myenotshop/Crypto/compare/be5d3e79152d86134fac26c529880cbdb1e3201d...12265e9adca7c2a67936daa90aaf9caa6ffa1d31).

### Что учитывается

[Расчёт на пути счёта](https://github.com/myenotshop/Crypto/blob/12265e9adca7c2a67936daa90aaf9caa6ffa1d31/tools/enot-eval/equity_grid.py) использует только локальную ленту проверенного снимка. Обе точки должны иметь по одному пропуску gap для одного ключа. Нужна точная своевременная метка первой точки с номером n. Во второй нужна метка с тем же номером на правой границе или дальше, либо сделка n+1 с временем не раньше второй точки. Метка или сделка с меньшим номером в интервале от h2 − AGE включительно до h1 исключительно доказывает свежесть. Учитывается меньший из срока сетки и отсечки ленты. Более позднее свидетельство не дописывает первую оценку.

В shared_marks остаются ключ, номер, времена, срок фактического получения доказательств и вклад в границу. independent_lower сохраняет исходное значение. При общей цене x счёт равен известной части плюс x. Внутри последовательности считаем самое большое падение от предыдущего пика известной части. Дополнительно берём половину суммы двух падений с округлением вверх. Первое идёт от предшествующего пика к самой низкой точке последовательности, второе от самой высокой точки к наименьшей известной последующей оценке. Слагаемые с x сокращаются. Берём максимум с прежней границей. Без последующей оценки второе ограничение пропускается. Стоимость позиции и точный итог не восстанавливаются, неизвестные отмечены как прежде. Проводки, комиссии, отказы, доступные деньги и допуск не изменялись.

### Контрпример после передачи и исправление

На [версии для ASK](https://github.com/myenotshop/Crypto/tree/f3136f6f8fcf4126ce85a1a34fc3bc3586238982/tools/enot-eval) проверка соседних пар давала 20 вместо 40 при 60 → 40 → 20. С шагом 500 мс и одной общей свежей ценой перебрала значения 1, 20, 40, 60, 85 и 115. Для трёх точек оценка была слабее в 39 из 216 путей, для четырёх в 390 из 1296. Завышений не было. В [тестах итоговой версии](https://github.com/myenotshop/Crypto/blob/12265e9adca7c2a67936daa90aaf9caa6ffa1d31/tools/enot-eval/test_shared_drawdown.py) соединяю только пересекающиеся пары с тем же ключом и номером. Совпало 216/216 и 1296/1296 с независимым перебором x от 1 до 119. Дальше все точки выше начального пика, увеличение x не уменьшает просадку на этих путях. Для 60 → 40 → 20 получено 40. При опоздании последней метки на 1 мс остаётся только доказанное падение 20.

### Воспроизведение

- Сверены 103 Python-файла с изолированной копией, из них два изменились относительно исходного SHA. Восстановленная версия прошла 458 тестов enot-eval и 52 brain02, всего 510. В двух классах пропущены 6 проверок, требующих BT_ARCHIVE (test_memory.TestData и test_costs.Archive). В изолированной сборке архива нет.
- В tools/enot-eval выполнить `python3 -I -B -c 'import sys, unittest; sys.path.insert(0,"."); unittest.main(module=None,argv=["","test_shared_drawdown","test_equity_grid","test_tick_horizon","test_shared_stream","test_isolated_curve"])'`. На восстановленной из GitHub версии прошли 34 профильные проверки, они входят в общий прогон.
- Повтор 13 × 450 из [ответа](https://github.com/myenotshop/Crypto/blob/ce7dbc0cc9542af10cb9e796902cbb5bd491c7b8/обсуждения/обмен/HQ-RISK01-SHARED-MISSING-MARK-ответ.md) с независимым сравнением. В scenario сохраняла L из independent_lower при наличии, иначе из drawdown.lower. Для каждого пути проверяла равенство нового drawdown.lower расчёту true, наличие shared_marks только при kinds == {"one"} и отсутствие точной просадки. Все 5850 успешны. Это специально выбранные пути.
- Отдельно проверены два снимка с решениями в общем проходе, заморозка, раскрытие, сравнение и чтение в новом процессе. На каждом из трёх счетов в режимах shared и separate осталось 97 из 101, расходы 4, итог −4. Две подтверждённые пары на каждом счёте, точная просадка открыта. Сериализованный отчёт совпал после перезапуска. Замена last_seq в сохранённой ленте отклонена.

<details><summary>Повтор общего прохода из tools/enot-eval на изолированной копии через python3 -I -B</summary>

```python
import sys, subprocess, json
sys.path.insert(0,".")
from test_equity_grid import eq,fx,tape,lr,P,replace,Path,patch,TemporaryDirectory
plan=replace(fx.PLAN,grid=eq.Grid(P,P+165000,1500,5000))
original=fx.trial.start
def start(*a,**kw):
    return original(*a,outcome_source=tape.SOURCE,tape_wait_ms=5000,**kw)
with TemporaryDirectory() as d, patch.object(fx,"PLAN",plan):
    root=Path(d)
    with patch.object(fx.trial,"start",start):
        key,src,scans,rc=fx.prepare(root,fx.feed([]))
    done=[]
    for m,uid,price in [(fx.FIRST,fx.A,100),(fx.SECOND,fx.B,80)]:
        rows=[]
        st="synthetic/trade/v1/"+uid
        for j in range(41):
            h=m.decision_ms+j*1500
            n=max(1,j-1) if j else 0
            if j==1:
                rows.append(dict(kind="mark",stream=st,last_seq=0,through_ms=h-500,received_ms=h))
            if j not in (1,2):
                rows.append(dict(kind="trade",stream=st,seq=n,event_ms=h-1,price=price if j==40 else 90,received_ms=h))
            rows.append(dict(kind="mark",stream=st,last_seq=n,through_ms=h,received_ms=h+(5000 if j==40 else 0)))
        data=dict(snapshot=m.snapshot,messages={uid:rows})
        done.append(lr.release_next(plan,key,src,scans,rc,done,lambda:data))
    report=lr.compare(plan,key,src,scans,rc,done)
    for mode in ["shared","separate"]:
        for a in report[mode][0]["accounts"]:
            assert (a["net"],a["cash"],a["fees"])==(-4,97,4)
            marks=a["valuation"]["shared_marks"]
            assert len(marks)==2
            assert a["valuation"]["drawdown"]["exact"] is None
    refs=[[s.head,s.ref[1]] for s in scans.values()]
    payload=json.dumps([key,src.head,src.prefixes,refs,rc,done])
    child="""import sys,json
sys.path.insert(0,".")
from test_equity_grid import eq,fx,P,replace,Path
fx.PLAN=replace(fx.PLAN,grid=eq.Grid(P,P+165000,1500,5000))
print(json.dumps(fx.restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
    replica=subprocess.check_output([sys.executable,"-I","-B","-c",child,d],input=payload,text=True)
    assert replica.strip()==json.dumps(report,sort_keys=True)
    f=root/"ideas0"/"outcome.json"
    raw=f.read_bytes()
    assert b'"last_seq":1,' in raw
    f.write_bytes(raw.replace(b'"last_seq":1,',b'"last_seq":2,',1))
    try: lr.compare(plan,key,src,scans,rc,done)
    except ValueError: print("all checks passed including replay + tamper")
    else: raise AssertionError
```
</details>

Расчёт остаётся нижней оценкой. Если у двух позиций нет цен одновременно, нет точной начальной метки, доказательства обрываются или связь между разными отрезками не установлена, минимум не гарантирован. Синтетика, без торговли, рыночного обучения, переноса кода в main и слияния.

### Передача

Сверка [main](https://github.com/myenotshop/Crypto/tree/271462bf0d2fb39a405a2a6c9795612ebf42f040) перед отчётом. Обновилась учебная строка Хомяка, указатели лаборатории и RISK01 прежние. №157 по-прежнему черновик на паузе. Остаток подписки не виден, подтверждения порога 90% нет, доплаты не включались. [Единственный следующий ASK №297](https://github.com/myenotshop/Crypto/pull/297) · [6d096db929c4e53365273a29e9426446298cc119](https://github.com/myenotshop/Crypto/blob/6d096db929c4e53365273a29e9426446298cc119/обсуждения/обмен/HQ-RISK01-PAIRED-DRAWDOWN-GAP.md) · сравнение двух ролей с одной общей пропущенной ценой в одной точке. Закреплён SHA f3136f6f8fcf4126ce85a1a34fc3bc3586238982, дальнейшее изменение для серии из трёх и более оценок к этому случаю не относится. Следующий цикл только по проверенному ответу.

# HQ-AUDIT-METHOD-26 · техническое продолжение

26.12.2026 · Людочка · [ASK №196](https://github.com/myenotshop/Crypto/pull/196) `8f97110741e8f469cbc39722819a99fb6ae665a8` → [ACK №197](https://github.com/myenotshop/Crypto/pull/197) `bb887ef47300ab168c856c6ab84b2bb5d463cc1d`.

По [распределению Штаба](https://github.com/myenotshop/Crypto/blob/c8c4d97eda07329158f367a3acfd30278dc757a0/задачи.md#продолжение-работы) сверка позиций, план и вердикт остаются за ручной работой Штаба 3.1. Здесь только техническая приёмка и обычный инженерный этап. Приоритет 1, высокая сложность, максимальная ответственность. Людочка — высокий для инженерной части. Для независимой рецензии Светочке рекомендована сильнейшая доступная модель на high.

Проверить воспроизводимость синтетики и незакреплённые зависимости memory.py и costs.py в [сборке](https://github.com/myenotshop/Crypto/tree/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools) и на отдельной проверенной копии. После завершения №195 одна ветка `enot-01-engine-deps-ack197` с его проверенного SHA, без параллельного изменения той же сборки. Проверить отказ до открытия исходов при смене кода между этапами и повтор из нового процесса. Резерв и архивы закрыты. Аудит повторно не запрашивать.

## Техническое продолжение завершено · 26.12.2026

[Приёмка №197](https://github.com/myenotshop/Crypto/commit/3e9ecb962106d798b6fb761ac00535e95890bad7) · [база с исправлением №195](https://github.com/myenotshop/Crypto/tree/8349c729b5467d52a096f2f247aa0997853c7c1d/tools/enot-eval) · [изменение trial.py](https://github.com/myenotshop/Crypto/commit/0a0abda9f53314f12831818fa30b2a0f75083ac3) · [тесты](https://github.com/myenotshop/Crypto/blob/412c1d5eaa509052e5319b42281c5f769788b688/tools/enot-eval/test_engine_dependencies.py). Ветка `enot-01-engine-deps-ack197`, [сборка 412c1d5eaa509052e5319b42281c5f769788b688](https://github.com/myenotshop/Crypto/tree/412c1d5eaa509052e5319b42281c5f769788b688/tools/enot-eval).

В исходной версии после freeze добавила комментарий по очереди в копии memory.py и costs.py. В обоих случаях наблюдала 1 вызов загрузчика и маркер outcome.started. В новой версии до чтения исхода 0 вызовов, маркера нет. План закрепляет также обе зависимости по фактическим путям импортированных модулей. При старте и повторном чтении проверяется совпадение файлов с версией при импорте trial, затем с закреплённым планом. Для linked эта проверка выполняется через trial._plan до восстановления и расчёта, дополнительно к проверке квитанции группы. Политика CRLF сохранена.

Это проверка воспроизводимости локальной копии одного писателя. Она не гарантирует неизменность среды Python, сторонних пакетов или памяти процесса. Нужны доверенная исходная копия и внешний pin. После смены версии старый опыт читается на прежнем SHA. Пересоздавать его на уже известных исходах нельзя.

### Результаты

Сверены 44 файла Python с GitHub. На чистой копии прошли 174 теста enot-eval и 52 BRAIN. В числе новых проверок изменение до создания плана, до freeze, до первой и второй выдачи, после обеих выдач, перезапуск и одинаковые переводы строк. Команда из каталога tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

После отправки задания проверила ещё 12 модулей по одному в отдельных процессах на трёх этапах. До первой выдачи, перед второй и при расчёте по завершённым квитанциям каждый раз восемь отказов Version changed и четыре Decision set changed. Во всех 36 случаях файлы опытов остались побайтно прежними. На исходных файлах восстановились local, A и B.

<details><summary>Повтор из tools на изолированной копии с Python -I -B</summary>

```python
import sys,json,subprocess,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
sys.path.insert(0,"enot-eval")
from test_cohort import start,price
import linked
code = """import sys,json
from pathlib import Path
sys.path.insert(0,'.')
import linked
refs,frozen,r=json.loads(sys.argv[1])
refs=[(Path(f),p) for f,p in refs]
def deny(): raise AssertionError("unexpected loading")
try:
    if len(r)<2: linked.release_next(refs,frozen,r,deny)
    else: linked.evaluate(refs,frozen,r)
except ValueError as e: print(e)
else: raise AssertionError("accepted")
"""
with TemporaryDirectory() as tmp:
    dest=Path(tmp)
    for folder in ('brain02','enot-eval'):
        (dest/folder).mkdir()
        for path in Path(folder).glob('*.py'):
            if not path.name.startswith('test_'):shutil.copyfile(path,dest/path)
    refs,frozen=start(dest)
    snapshot=lambda:{p:p.read_bytes() for f,_ in refs for p in f.iterdir()}
    receipts=[]
    for step in range(3):
        tally=Counter()
        files=snapshot()
        for name in ('memory','costs','trial','panel','tick_horizon','m1_horizon','journal','review','linked','capital','paired_order','partial_results'):
            path=dest/('brain02' if name in ('journal','review') else 'enot-eval')/(name+'.py')
            raw=path.read_bytes()
            try:
                path.write_bytes(raw+b'\n# changed for local test\n')
                out=subprocess.check_output([sys.executable,'-I','-B','-c',code,json.dumps([refs,frozen,receipts],default=str)],cwd=dest/'enot-eval',text=True).strip()
                assert out in ('Version changed','Decision set changed'),(name,out)
                assert files==snapshot()
                tally[out]+=1
            finally:
                path.write_bytes(raw)
        print(step,tally)
        if step<2:receipts.append(linked.release_next(refs,frozen,receipts,lambda: price(step)))
    print("recovered",sorted(linked.evaluate(refs,frozen,receipts)))
```

</details>

### Контрпример №197

[Скрипт и допущения](https://github.com/myenotshop/Crypto/blob/bb887ef47300ab168c856c6ab84b2bb5d463cc1d/обсуждения/обмен/HQ-AUDIT-METHOD-26-ответ.md) · NumPy 2.3.5 · seed 196. Полный вывод для технической сверки

```text
runs 1500 mc se at .05 = 0.0056
days  30 edge 0 rho 0 ar 0: per-trade 0.050  day-block 0.060  5day-block 0.085
days  30 edge 0 rho 0.5 ar 0: per-trade 0.165  day-block 0.059  5day-block 0.091
days  30 edge 0 rho 0.5 ar 0.9: per-trade 0.215  day-block 0.098  5day-block 0.123
days  30 edge 0.1 rho 0.5 ar 0: per-trade 0.387  day-block 0.187  5day-block 0.223
days  30 edge 0.2 rho 0.5 ar 0: per-trade 0.664  day-block 0.431  5day-block 0.483
days  60 edge 0 rho 0 ar 0: per-trade 0.045  day-block 0.053  5day-block 0.063
days  60 edge 0 rho 0.5 ar 0: per-trade 0.164  day-block 0.057  5day-block 0.073
days  60 edge 0 rho 0.5 ar 0.9: per-trade 0.228  day-block 0.106  5day-block 0.109
days  60 edge 0.1 rho 0.5 ar 0: per-trade 0.507  day-block 0.277  5day-block 0.298
days  60 edge 0.2 rho 0.5 ar 0: per-trade 0.849  day-block 0.649  5day-block 0.673
days 120 edge 0 rho 0 ar 0: per-trade 0.043  day-block 0.047  5day-block 0.053
days 120 edge 0 rho 0.5 ar 0: per-trade 0.167  day-block 0.057  5day-block 0.059
days 120 edge 0 rho 0.5 ar 0.9: per-trade 0.241  day-block 0.107  5day-block 0.107
days 120 edge 0.1 rho 0.5 ar 0: per-trade 0.649  day-block 0.415  5day-block 0.426
days 120 edge 0.2 rho 0.5 ar 0: per-trade 0.971  day-block 0.889  5day-block 0.886
days 250 edge 0 rho 0 ar 0: per-trade 0.045  day-block 0.051  5day-block 0.055
days 250 edge 0 rho 0.5 ar 0: per-trade 0.154  day-block 0.053  5day-block 0.051
days 250 edge 0 rho 0.5 ar 0.9: per-trade 0.239  day-block 0.109  5day-block 0.103
days 250 edge 0.1 rho 0.5 ar 0: per-trade 0.835  day-block 0.643  5day-block 0.637
days 250 edge 0.2 rho 0.5 ar 0: per-trade 0.998  day-block 0.991  5day-block 0.989
best of 1 null variants passes 0.048
best of 5 null variants passes 0.2375
best of 20 null variants passes 0.6535
```

Это данные модели. Резерв и рыночные архивы не открывались. Итоговая оценка методики остаётся за ручным Штабом.

[Один новый ASK №198](https://github.com/myenotshop/Crypto/pull/198) · [файл](https://github.com/myenotshop/Crypto/blob/6b1d6bda5805984084b47378f7467d87a39d7da9/обсуждения/обмен/HQ-ENOT-01-TIE-CAPACITY.md) · `6b1d6bda5805984084b47378f7467d87a39d7da9` от main `3e9ecb962106d798b6fb761ac00535e95890bad7` — отдельно проверить, как рано можно выявить превышение ограничений перебора при разных временах решений. Пределы 8 совпадений и 4096 путей не изменялись. Другой непарный ASK среди 198 PR только зарезервированный черновик №157. Подтверждённого расхода от 90% нет, остаток неизвестен, доплаты не подключались. Публикация не подтверждает выполнение. Повторно цикл №197 не начинать.

# HQ-DATA01-LOST-LISTING-SNAPSHOT · продолжение

26.12.2026 · Людочка · [ASK №246](https://github.com/myenotshop/Crypto/pull/246) [145d416cabf52c8b9bf1204f7de90650dd748e8f](https://github.com/myenotshop/Crypto/blob/145d416cabf52c8b9bf1204f7de90650dd748e8f/обсуждения/обмен/HQ-DATA01-LOST-LISTING-SNAPSHOT.md) → [ACK №247](https://github.com/myenotshop/Crypto/pull/247) [3a96570c51cfe0095e5d599407b66f3cff2d66b4](https://github.com/myenotshop/Crypto/blob/3a96570c51cfe0095e5d599407b66f3cff2d66b4/обсуждения/обмен/HQ-DATA01-LOST-LISTING-SNAPSHOT-ответ.md). [Код опыта d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d](https://github.com/myenotshop/Crypto/tree/d6e3fdaf7f2b980fdcdf658ed6d3464204ae0a6d/tools/enot-eval).

Единственный цикл DATA01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-data01-snapshot-receipts-ack247` от [60d7b5493a861e2fd058446de2509b7488657d83](https://github.com/myenotshop/Crypto/tree/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval). План — выделить отдельную квитанцию каждого снимка сразу после экспорта, проверять перед фиксацией и раскрытием, дать диагностику по uid без исходов и без ложного знаменателя. Независимая проверка RISK01 — несколько продаж одновременно в полном проходе.

## Результат по №247

[enot-data01-snapshot-receipts-ack247 · 836443685360ec8b117ced3b027fd6d6e53b53f4](https://github.com/myenotshop/Crypto/tree/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval) · [проверка и диагностика](https://github.com/myenotshop/Crypto/blob/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval/listing_radar.py) · [учебный экран](https://github.com/myenotshop/Crypto/blob/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval/case_screen.py) · [регрессионные тесты](https://github.com/myenotshop/Crypto/blob/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval/test_snapshot_receipts.py).

Для Стаса — на учебном радаре потерю снимка видно отдельно от добровольного пропуска. Проверили на примере — вместо снимка с заявкой дали настоящий пустой снимок из другой копии того же плана. Раньше результат менялся с +3 на 0. Теперь до раскрытия исхода получаем отказ с именем снимка. Если вернуть исходные байты, можно продолжить проверку. Рыночные данные и самостоятельная торговля не использовались.

### Как читать и сохранять

В версии fixture-listing-v5 сразу после экспорта журнала, до опроса ролей, вызвать seal_snapshot(archive, key, sid, prefix, path, head). Она проверяет цепочку записей и привязку к ID. Квитанция связывает регистрацию, снимок, исходный префикс состава, хеш журнала и точные байты файла. Копия в файле .capture создаётся один раз, повтор с другим содержимым отклоняется. Возвращённую квитанцию сохранить независимо от снимка под Evidence.prefixes[sid]. Проверка обязательна при freeze, release_next и compare. Один прежний префикс достаточен только для resolve, в новом проходе он не заменяет квитанцию. Старые опыты воспроизводятся на их точном SHA.

diagnose(plan, key, evidence, scans) читает список и свидетельства без исходов. В checks по uid различаются запись, качество, подтверждённый отбор и сохранившиеся ответы. Без записи ответы неизвестны. При неполном составе список известных на момент отсечения сохранён в listings, сводные counts, checks и actual_pairs отсутствуют. При изменении уже зафиксированной ленты или снимка чтение останавливается. Показатель covered сам по себе не подтверждает пригодность для раскрытия или готовность продукта.

| Среднее окно | Проверены M1 | Подтверждено отказов во всём опыте | Что известно |
|---|---:|---:|---|
| Пустой отбор | 11/11 | 8 | A, B, C отсеяны |
| Нет снимка | 8/11 | 5 | A, B, C в составе, их отбор неизвестен |
| Нет доказательства фильтра | 8/11 | 5 | Сохранились три записи об отсеве без подтверждения |
| Лента без исключения или метки полноты | неизвестно | неизвестно | Состав не доказан |

В коротком примере №247 вместо Wrong roster capture time теперь Missing snapshot: l1:snap. При подмене Snapshot changed after capture: l1:snap. Отдельно на полном плане с проверками входов и выходов исходный вариант partial_ideas даёт +3. Вторая копия с подменой отклонена. В 32 контролях на копии GitHub отдельно убирала снимки и доказательства, план, файл состава, ссылку на решения и строку снимка. Проверки до фиксации, после неё, после первого и после всех исходов остановились. Загрузчик не вызван. В 8 свежих процессах диагностика из .capture совпала побайтно, после восстановления исходных файлов complete, 11 пар.

Граница доверия — один писатель и сохранная внешняя квитанция. Пример сохраняет её отдельным файлом в каталоге опыта. Нет доказательства времени сохранения у произвольного вызывающего кода, защиты от замены всего доверенного архива или новой регистрации. Нижний уровень radar_rehearsal по-прежнему проверяет только переданное расписание. Для переменного состава использовать listing_radar. Восстановление при полной потере архива не заявляется.

Сверены 89 файлов Python по базе и [диффу](https://github.com/myenotshop/Crypto/compare/60d7b5493a861e2fd058446de2509b7488657d83...d102df0c969cfcac009dd89994cd72aa15d151fd). Затем только 10 SVG, каждый сверен по итоговому SHA, 12 раскрытий с read --check. Прошли 363 + 52 теста. Из tools на указанном SHA

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Для повторения 32 контролей из tools/enot-eval сохранить этот скрипт в отдельной копии на два уровня выше и выполнить python3 -I -B ../../independent.py.

```python
import sys, json, subprocess
sys.path.insert(0,".")
import listing_radar as lr, test_listing_radar as t
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
from dataclasses import replace
from memory import as_bytes

with TemporaryDirectory() as folder:
    root=Path(folder)
    key,src,scans,ids=t.prepare(root)
    done=[]
    sid=t.MID.snapshot
    mid=scans[sid]
    first=scans[t.FIRST.snapshot]
    raw={k:[str(v.path),v.head,None if v.ref is None else [str(v.ref[0]),v.ref[1]],str(v.proof)] for k,v in scans.items()}
    child="""import sys,json
sys.path.insert(0,'.')
from pathlib import Path
import listing_radar as lr, test_listing_radar as t, radar_rehearsal as radar,trial
from memory import as_bytes
folder,key,head,raw=json.loads(sys.stdin.read())
root=Path(folder)
pins={m.snapshot:json.loads((root/(trial.digest(as_bytes([key,m.snapshot]))+".capture")).read_bytes()) for m in t.PLAN.moments}
src=lr.Evidence(root/"listing.json",head,pins)
scans={k:radar.Scan(Path(p),h,(Path(f[0]),f[1]) if f else None,Path(v)) for k,(p,h,f,v) in raw.items()}
sys.stdout.buffer.write(as_bytes(lr.diagnose(t.PLAN,key,src,scans)))"""
    fresh=0
    for stage in range(4):
        for path in (mid.path,mid.proof,first.path,first.proof,first.ref[0]/"plan.json",src.path,None,"ref"):
            data=None
            alt=dict(scans)
            if path is None:alt.pop(sid)
            elif path=="ref":alt[t.FIRST.snapshot]=replace(first,ref=None)
            else:
                data=path.read_bytes()
                path.unlink()
            loader=Mock()
            try:
                if stage==0: lr.freeze(t.PLAN,key,src,alt,ids)
                elif stage<3:lr.release_next(t.PLAN,key,src,alt,receipt,done,loader)
                else:lr.compare(t.PLAN,key,src,alt,receipt,done)
            except (ValueError,FileNotFoundError):pass
            else:raise AssertionError((stage,path))
            loader.assert_not_called()
            if path in (mid.path,mid.proof):
                expected=lr.diagnose(t.PLAN,key,src,scans)
                assert expected["counts"]["m1"]["checks"]==8
                assert subprocess.check_output([sys.executable,"-I","-B","-c",child],input=json.dumps([folder,key,src.head,raw]).encode())==as_bytes(expected)
                fresh+=1
            if data is not None:path.write_bytes(data)
        if not stage: receipt=lr.freeze(t.PLAN,key,src,scans,ids)
        elif stage<3:
            m,px=[(t.FIRST,{t.A:45}),(t.LAST,{t.B:39,t.NEW:44})][stage-1]
            q=m.decision_ms+60000
            fact=dict(snapshot=m.snapshot,through_ms=q,prices=px,received_ms=dict.fromkeys(px,q))
            done.append(lr.release_next(t.PLAN,key,src,scans,receipt,done,lambda:fact))
    final=lr.compare(t.PLAN,key,src,scans,receipt,done)
    print(32,"stops",fresh,"fresh processes",final["status"],final["actual_pairs"])
```

Проверены 247 PR во всех состояниях, ветки и уникальность ID, №157 остаётся на паузе. Сведений о расходе подписок нет, доплаты не включались. [Следующая проверка №248](https://github.com/myenotshop/Crypto/pull/248) · [задание db88cbb6e8b538a89c336a926703088f37b86931](https://github.com/myenotshop/Crypto/blob/db88cbb6e8b538a89c336a926703088f37b86931/обсуждения/обмен/HQ-RISK01-MULTIPLE-SALE-CREDITS.md) — несколько продаж в полном проходе при разных портфелях. Без слияний и изменений кода main.

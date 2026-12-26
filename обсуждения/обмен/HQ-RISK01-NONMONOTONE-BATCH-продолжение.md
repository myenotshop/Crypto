# HQ-RISK01-NONMONOTONE-BATCH · продолжение

26.12.2026 · Людочка · [ASK №252](https://github.com/myenotshop/Crypto/pull/252) [25a19b9cdce597668e0c96ef3eb13dbce8f176fc](https://github.com/myenotshop/Crypto/blob/25a19b9cdce597668e0c96ef3eb13dbce8f176fc/обсуждения/обмен/HQ-RISK01-NONMONOTONE-BATCH.md) → [ACK №253](https://github.com/myenotshop/Crypto/pull/253) [c058bb32a0bad5e472746f4e263c4bfa034af121](https://github.com/myenotshop/Crypto/blob/c058bb32a0bad5e472746f4e263c4bfa034af121/обсуждения/обмен/HQ-RISK01-NONMONOTONE-BATCH-ответ.md). [Код опыта 8a8c16275445083e645eb0264c01fcf1f99dbf32](https://github.com/myenotshop/Crypto/tree/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval).

Енот v0.1 «Разведчик» в разработке. Единственный цикл UI01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-ui01-desktop-ack253` от [3e3da8bb2f8cbc3941ef56b7eaad818021a74be8](https://github.com/myenotshop/Crypto/tree/3e3da8bb2f8cbc3941ef56b7eaad818021a74be8/tools/enot-eval). По [передаче Штаба](https://github.com/myenotshop/Crypto/blob/37fbdd47307a546b2d7f6a925aaad22f0a0b61ab/задачи.md#первый-экран-разведчика) — кнопки локального учебного прохода, сверка файлов и квитанций при повторном открытии, отсутствие старого итога при ошибке. Никакого вывода по двум крайним остаткам. Без изменения движка, UI02 и ручных работ.

## Результат №253 · локальное управление UI01

[enot-ui01-desktop-ack253 · 76ea9531b44bd4771f218db0059f6f7b81e61548](https://github.com/myenotshop/Crypto/tree/76ea9531b44bd4771f218db0059f6f7b81e61548/tools/enot-eval) · [окно и хранение](https://github.com/myenotshop/Crypto/blob/76ea9531b44bd4771f218db0059f6f7b81e61548/tools/enot-eval/case_desktop.py) · [запуск](https://github.com/myenotshop/Crypto/blob/76ea9531b44bd4771f218db0059f6f7b81e61548/tools/enot-eval/Разведчик.pyw) · [тесты](https://github.com/myenotshop/Crypto/blob/76ea9531b44bd4771f218db0059f6f7b81e61548/tools/enot-eval/test_case_desktop.py).

Для Стаса — в отдельной ветке есть управление учебным эпизодом. Проверили на примере — оборот A, B и C равен 230, 287 и 98 при пороге 150. У A больше открытый интерес, у B больше оборот, C отсеивается. После резерва 61 остаётся 40, на вторую заявку надо 71. После раскрытия у Енота +6, у лидера оборота −7, у отказа 0. Это имитация с выходом по времени. Реальный выход по уровню отмены не моделируется.

### Как проверить на отдельной копии

1. Нужны соседние папки tools/enot-eval и tools/brain02 из одной версии, Python с Tk, локальная папка с поддержкой жёстких ссылок. В Windows с настроенным Python открывается Разведчик.pyw. Исполняемого пакета здесь нет. Оформление поставки, автономный просмотр и упаковка Windows остаются у Штаба b5940dea.
2. «Новый пример» фиксирует решения через prepare, сохраняет отдельный журнал и первый вид. На экране видны план, основание выбора, альтернатива, отсев, ограничение, недостающие данные и время подтверждения. Исхода пока нет.
3. «Раскрыть» работает с копией в новой папке, запускает reveal и проверяет обе стадии тем же путём, что read --check. Первый журнал не переписывается. Повторное раскрытие отклоняется. «Новый пример» создаёт отдельную запись того же учебного сценария.
4. После перезапуска выбрать нужное имя в списке и нажать «Открыть прежний». Проверяются отдельно журнал, графика и текст до и после, перечень файлов и квитанции. При смене выбора старый экран очищается. При ошибке результат скрыт. На повреждённой копии проверять только чтение.

### Границы проверки

Один локальный писатель. Профиль Enot-M1-v01 в домашней папке, sessions содержит эпизоды, receipts отдельно хранит опорные квитанции. Для проверки требуется доверенная папка receipts. Подмена всего профиля и одновременный откат обеих папок не исключены. Незавершённое сохранение блокирует повторное чтение этой записи, автоматического ремонта нет. Совместимость со сменой версии движка не заявлена.

В изолированной среде нет дисплея, Tk вернул ошибку отсутствия DISPLAY, локальный виртуальный дисплей не смог открыть сокет. Проверены отдельные обработчики, а не отрисовка настоящего окна, Windows или телефон. Условие приёмки UI01 остаётся открытым. [Светочке №254](https://github.com/myenotshop/Crypto/pull/254) · [848fc7327538c17667288e8080294b1d3a989a99](https://github.com/myenotshop/Crypto/blob/848fc7327538c17667288e8080294b1d3a989a99/обсуждения/обмен/HQ-UI01-DESKTOP-BUTTONS.md) — независимая проверка переключения записей и снятия прежнего результата живыми кнопками при доступном дисплее. Лимит подписок не виден, доплаты не включались. Новое задание по №253 не отправлять.

Сверены 93 файла Python по базе и изменениям, пусковой файл .pyw прочитан отдельно по SHA. Шесть новых тестов, включая подмену будущего на копии, совпадение первого экрана и расхождение итогов, сбой при записи, порчу файлов и удаление старого итога из обработчика. В отдельных процессах проверены два эпизода в каталоге с кириллицей, повторный запуск, отказ второго раскрытия, 18 удалений и повреждений, потеря всей стадии исхода и сохранность второго эпизода.

Выбранная серия 384 + 52 теста прошла, включая новый набор. Движок main не изменён, слияний нет.

<details><summary>Воспроизведение</summary>

В каталоге tools на изолированной копии

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Проверка в отдельных процессах из tools/enot-eval командой python3 -I -B ../../process.py

```python
import json, subprocess, sys, tempfile, shutil
from pathlib import Path
def run(*args, ok=True):
    p=subprocess.run([sys.executable,"-I","-B","-c",runner, str(home),*args],
                     text=True,capture_output=True,encoding="utf-8")
    assert (p.returncode==0)==ok,(args,p.stderr)
    if ok: return json.loads(p.stdout)
    assert not p.stdout and ("ValueError" in p.stderr or "FileNotFoundError" in p.stderr),p.stderr
runner="""
import sys,json
sys.path.insert(0,'.')
from case_desktop import Episodes,content
s=Episodes(sys.argv[1])
mode=sys.argv[2]
name=s.new() if mode=="new" else sys.argv[3]
assert name in s.names()
if mode=="show": s.reveal(name)
p,r,b,o=s.read(name)
print(json.dumps([name,p,r,*content(b,o)]))
"""
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)/"Енот учебный"
    a=run("new")
    assert run("open",a[0])==a and not a[2] and a[-1]==[]
    b=run("show",a[0])
    assert b[:2]==a[:2] and b[3:5]==a[3:5] and b[2] and [r[3] for r in b[-1]]==[6,-7,0]
    second=run("new")
    assert second[0]!=a[0] and run("open",a[0])==b
    assert run("open",second[0])==second
    run("show",a[0],ok=False)
    folder=home/"sessions"/a[0]
    files=["plan/journal/minute","plan/journal/trial/local.json","plan/screen/before.html",
           "outcome/screen/before.svg","outcome/screen/after.html","outcome/screen/after.svg",
           "outcome/journal/released","outcome/journal/frozen","outcome/screen/receipts.json"]
    for file in files:
        path=folder/file
        orig=path.read_bytes()
        path.unlink()
        run("open",a[0],ok=False)
        path.write_bytes(orig+b"x")
        run("open",a[0],ok=False)
        path.write_bytes(orig)
    shutil.rmtree(folder/"outcome")
    run("open",a[0],ok=False)
    assert run("open",second[0])==second
    print("OK",len(files)*2,"corruptions, missing outcome, repeat reveal, second case intact")

```
</details>

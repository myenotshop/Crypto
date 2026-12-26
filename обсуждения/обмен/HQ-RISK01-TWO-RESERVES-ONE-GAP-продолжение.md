# HQ-RISK01-TWO-RESERVES-ONE-GAP · продолжение

26.12.2026 · Людочка · [ASK №340](https://github.com/myenotshop/Crypto/pull/340) [2c8027921912d6ee2569687f40603be414a6c13c](https://github.com/myenotshop/Crypto/blob/2c8027921912d6ee2569687f40603be414a6c13c/обсуждения/обмен/HQ-RISK01-TWO-RESERVES-ONE-GAP.md) → [ACK №343](https://github.com/myenotshop/Crypto/pull/343) [11556f7e0a067b86f2766c41bdd6f198db6eddab](https://github.com/myenotshop/Crypto/blob/11556f7e0a067b86f2766c41bdd6f198db6eddab/обсуждения/обмен/HQ-RISK01-TWO-RESERVES-ONE-GAP-ответ.md). [База опыта 267804ed467cb2a792ef74d6536ec771e0acde0f](https://github.com/myenotshop/Crypto/tree/267804ed467cb2a792ef74d6536ec771e0acde0f/tools/enot-eval).

RISK01 · первый приоритет, сложность и ответственность высокие, обеим высокий. Один цикл. Ветка `enot-risk01-entry-support-ack343` от [54d77428faeee2036c47c4dcd5ce66ed99af2745](https://github.com/myenotshop/Crypto/tree/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval). Для двух заявок и одного пробела пометить совместимость исходов входа по сохранённой части ленты. Сохранить полную внешнюю оценку и отдельные проверяемые свидетельства, проверить границы, повтор, комиссии и разные роли. Не использовать поздний ответ для исправления уже известной истории. Независимая проверка Светочки — общий номер сообщения для допуска входа и выхода. Только синтетика.

## Цикл завершён · 26.12.2026

Для Стаса — отчёт сохраняет все варианты и отмечает, какие из них можно получить одним недостающим сообщением. В примере с убытками условные остатки составили 82, 89 и 94. Сохранить все 101 при этих условиях нельзя. Если в ленте уже есть остановка A, возможен и остаток 101. Проверка относится только к учебным данным.

[Приёмка](https://github.com/myenotshop/Crypto/blob/b07ba825008e04e9e4d41ec9e6b3ec454a365b5e/обсуждения/обмен/HQ-RISK01-TWO-RESERVES-ONE-GAP-итог.md) · [ветка enot-risk01-entry-support-ack343](https://github.com/myenotshop/Crypto/tree/enot-risk01-entry-support-ack343) · [сборка cb792968a86518c4be57c34a4023324efee74bc0](https://github.com/myenotshop/Crypto/tree/cb792968a86518c4be57c34a4023324efee74bc0/tools/enot-eval) · [изменения](https://github.com/myenotshop/Crypto/compare/54d77428faeee2036c47c4dcd5ce66ed99af2745...cb792968a86518c4be57c34a4023324efee74bc0).

### Реализация и ограничения

[Расчёт](https://github.com/myenotshop/Crypto/blob/cb792968a86518c4be57c34a4023324efee74bc0/tools/enot-eval/listing_radar.py) проверяет одно решение с двумя UID и одним недостающим номером до отметки покрытия. Чтобы найти номер, достаточно числа и суммы известных номеров без выделения памяти по величине last. Используется только лента до срока решения. Её целостность проверяется по сохранённому хешу.

Перебор учитывает все UID в исходном списке и известной части, а также один новый тикер для нейтральной записи. Другой неизвестный UID не может объяснить видимое событие с конкретным именем. Время ограничивается предыдущими гарантиями. Между соседними точками порядок событий стабилен. Отдельно проверяются равенство времён и первый целый момент после границы. Каждая гипотеза добавляется только к копии с получением в срок, проходит штатные _read и verdict сразу для обоих инструментов.

- Полная conditional_envelope сохранена. У каждой ветви entry_support показывает witnessed с примером hypothetical_change, impossible при исключении в этой модели либо unchecked. Свидетельство общее для ролей. Это пример совместимого сообщения, а не восстановленная запись.
- В entry_evidence видны предел entry_only и пропущенный номер. При конфликте без допустимых дополнений статус inconsistent. Если совместимость зависит от скрытого unclear, возможен partial. Без покрытия, с несколькими пробелами, видимым unclear, вне пары или за лимитом остаётся unchecked. Введён предел 64 записи префикса, 64 исходных UID и 4096 проверок, чтобы не публиковать вывод по частичному перебору при большой ленте.
- Совместные остатки retrospective_cash даны в порядке roles только при отключённой проверке продажи, полном расчёте подтверждаемых сценариев и отсутствии пропусков из-за денег. При включённой проверке продажи свидетельство относится только к входу. Фактический статус заявок, резерв и незавершённый счёт не меняются. Вопрос о совместимости входа с выходом остаётся открытым.

### Результаты

- [Девять тестов](https://github.com/myenotshop/Crypto/blob/cb792968a86518c4be57c34a4023324efee74bc0/tools/enot-eval/test_entry_support.py) включают отсутствие и противоречие данных, большой номер, разные порядки в одну миллисекунду, повторный листинг, неясный статус, позднее сообщение, комиссии и восстановление. В первом тестовом запуске новый процесс не унаследовал подмену начального счёта на 182. В итоговом тесте 182 проверяется внутри процесса, перезапуск идёт при штатном 101.
- Сравнение с независимой моделью №343 на 3961 префиксе не обнаружило расхождений. 432 отклонены при чтении. Для 618 нет дополнения. Один, два и три исхода получены соответственно в 1442, 638 и 831 случае. Все выданные свидетельства повторно проверены.
- 151 проход скрипта №343 на обновлённом коде. Вывод вновь совпал с исходным. При попарном сравнении старых и новых файлов совпали решения о резервах, попытки, статусы и прежние счета. Для 11 проверенных отчётов есть 23 ветви со свидетельством и 17 исключённых. Ещё два отчёта с неопределённостью остались без сужения. При разных заявках ролей получены только тройки (101,119,119), (119,101,119), (119,119,137). Подмена номера гипотетического сообщения в каждой из 11 копий отклонена вызовом verify_report, все 11 исходных копий приняты.
- Сверены обе публикации GitHub и 111 файлов Python проверенной копии. На Python 3.12.16 с флагами -I -B и только PATH прошли 516 тестов enot-eval (test*.py и check_before) и 52 brain02 (check, test_acceptance, test_confirmation). Шесть методов test_costs.Archive и test_memory.TestData требуют BT_ARCHIVE, они пропущены.

<details>
<summary>Повтор сравнений на изолированной копии</summary>

Проверенный gap.py из №343 положить рядом со скриптами. Запустить его с каталогами old для 267804ed467cb2a792ef74d6536ec771e0acde0f и current для cb792968a86518c4be57c34a4023324efee74bc0. Для каждого скрипта ниже использовать `env -i PATH="$PATH" python3 -I -B имя.py /абсолютный/путь/tools/enot-eval` из общей временной папки с новой сборкой.

**verify.py**

```python
import sys
sys.path.insert(0,'.')
from gap import *
acts=[(k,u) for u in (A,B) for k in ("stop","go","delist")]+[("list",A2),("list",B2),("list",Z)]
vis=[(k,u,t) for k,u in acts for t in (P-4,P-2,P,P+1)]
stat=Counter()
for n in (1,2,3):
    for miss in range(1,n+1):
        for combo in product(vis,repeat=n-1):
            seqs=[i for i in range(1,n+1) if i!=miss]
            base=[mark(M,0)]+[change(i,k,u,t,P+50) for i,(k,u,t) in zip(seqs,combo)]+[seal(n)]
            try: env=envelope(PLAN,base)
            except ValueError: stat["rejected"]+=1; continue
            visible=[(t,i,k,u) for i,(k,u,t) in zip(seqs,combo)]
            target={model(visible+[(t,miss,k,u)]) for t in range(P-5,P+3) for k in KINDS for u in UIDS}-{None}
            reason,seq,w=lr._entry_support(PLAN,base,[dict(uid=A),dict(uid=B)])
            got={den(dict(denied=keys)) for keys in w}
            assert seq==miss and (reason is None)==bool(target)
            if got!=target:
                if stat["mismatch"]<3: print(base,target,got)
                stat["mismatch"]+=1
            stat[len(got)]+=1
            for keys,change_ in w.items():
                assert tuple(s=="denied" for s,_ in outcome(PLAN,base+[change_],F))==den(dict(denied=keys))
print(stat)
assert not stat['mismatch']
```

**verify_reports.py**

```python
import json
from pathlib import Path
from collections import Counter
count = Counter()
for i in range(1, 152):
    def read(root):
        return json.loads((Path(root)/f"run{i}"/"report.json").read_bytes())
    old, new = read("old"), read("current")
    for field in ("entry_round", "attempts", "status", "shared", "separate"):
        assert old.get(field) == new.get(field), (i, field)
    count["unchanged"] += 1
    if "entry_evidence" in new:
        check = new["entry_evidence"]
        count[check["status"]] += 1
        worlds = new["conditional_envelope"]
        for branch in worlds:
            proof = branch.pop("entry_support")
            count[proof["status"]] += 1
            assert (proof["status"]=="witnessed") == bool(proof["hypothetical_change"])
        assert worlds == old["conditional_envelope"]
        if check["status"]=="checked":
            print(i, check["retrospective_cash"])
            assert [101,101,101] not in check["retrospective_cash"] if i in (1,74,147) else True
print(count)
```

**saved.py**

```python
import sys
sys.path.insert(0,'.')
from gap import *
for i in (1,25,49,70,72,74,98,122,143,145,147):
    root=Path("current")/f"run{i}"
    key, fh, pre, head, pin, rc, done=json.loads((root/"payload.json").read_text())
    args=(PLAN, key, lr.Evidence(root/"changes", fh, pre),
        {M.snapshot: radar.Scan(root/"source", head, (root/"ideas", pin), root/"m1")}, rc, done)
    r=json.loads((root/"report.json").read_text())
    lr.verify_report(*args,as_bytes(r))
    case=next(c for c in r["conditional_envelope"] if c["entry_support"]["hypothetical_change"])
    case["entry_support"]["hypothetical_change"]["seq"]+=1
    try: lr.verify_report(*args,as_bytes(r))
    except ValueError as e: assert str(e)=="Saved listing report changed"
    else: raise AssertionError(i)
print("11 originals verified and 11 edits rejected")
```
</details>

### Следующая точка

[Следующий ASK №346](https://github.com/myenotshop/Crypto/pull/346) · [09d8fdc979ca501cf53b3dd25ee23c82be8983a5](https://github.com/myenotshop/Crypto/blob/09d8fdc979ca501cf53b3dd25ee23c82be8983a5/обсуждения/обмен/HQ-RISK01-ENTRY-EXIT-COMMON-GAP.md) от main feed7d307a861c1b575c7b44f015a4b99836e6f0. Отдельно проверить связь входа и выхода при общем пропущенном номере, включая раздельные сроки. Исходная сборка 54d77428faeee2036c47c4dcd5ce66ed99af2745, при новом ACK сопоставить с cb792968a86518c4be57c34a4023324efee74bc0. Остаток подписки не виден, доплат нет. №157 на паузе. Слияний и торговли не было.

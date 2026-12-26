# HQ-ENOT-01-SNAPSHOT-PREFLIGHT · продолжение

26.12.2026 · [ASK №190](https://github.com/myenotshop/Crypto/pull/190) `1738ac86ab73010410b6a10e55bea0d24f1b43f0` → [ACK №191](https://github.com/myenotshop/Crypto/pull/191) `e083c8a8057208bcc9ed5b78a2c2d5d1d7e5debb`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Один цикл enot-01-snapshot-preflight-ack191 от `fa62c0302b302193fd040d9c0e533d92e94ab0a1`. Повторить отказ после раскрытия, проверить конфликт на уровне роли до первой записи и сохранить контроль разных ролей и точного времени. Отдельно проверить повторный запуск и поведение при неполных ответах. Только синтетика, без открытия резерва. Предупреждение об аудите ранее передано.

## Завершено · 26.12.2026

[Приёмка №191](https://github.com/myenotshop/Crypto/commit/e24052bc00a0872f795a045268d8f2896aeccaf7) · [код](https://github.com/myenotshop/Crypto/commit/ecf7b6ed91ffc7ead0db2b2b45a35f395a2112d0) · [подготовка закрытых решений](https://github.com/myenotshop/Crypto/commit/039379d6674e6176cef455769341c5b1226c7560) · [шесть тестов](https://github.com/myenotshop/Crypto/blob/657d5e9b8e364bb384a86cefcad97c61e1679063/tools/enot-eval/test_snapshot_preflight.py). Ветка `enot-01-snapshot-preflight-ack191`, проверенный SHA [657d5e9b8e364bb384a86cefcad97c61e1679063](https://github.com/myenotshop/Crypto/tree/657d5e9b8e364bb384a86cefcad97c61e1679063/tools/enot-eval).

В linked.freeze после проверки полноты всех решений и до первой записи группирую снимки по decision_ms и роли. Учитываю один раз каждый снимок, где есть хотя бы одна карточка, кроме pass и wait. При двух разных снимках одной роли в тот же момент отказываю всей группе и вывожу роль, время и упорядоченные идентификаторы. Восстановление проверяет то же условие до обращения к загрузчику даже при совпадении сумм. Несколько кандидатов одного снимка и непересекающиеся разрешения разных ролей сохранены. Добавила проверку прежней привязки всех каталогов до записи первой новой, чтобы отказ на последнем каталоге не оставлял первый привязанным к неполной группе. Предполагается один писатель. Атомарной операции между каталогами при отказе диска нет.

### Повтор

Сверила 41 файл Python с GitHub по SHA, на чистой копии повторила 158 тестов enot-eval и 52 BRAIN, все прошли. В том числе отказ до записи и после перезапуска, неизвестное решение, старый формат и неверный режим, неподходящий последний каталог, прежнее совпадение контрольной суммы с нарушенным условием допуска, отдельные роли, ±1 мс, комиссии. Команда из каталога tools на проверенной изолированной копии без сетевых запросов к рынку

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

На исходной и изменённой копиях взяла [генератор №191](https://github.com/myenotshop/Crypto/blob/e083c8a8057208bcc9ed5b78a2c2d5d1d7e5debb/обсуждения/обмен/HQ-ENOT-01-SNAPSHOT-PREFLIGHT-ответ.md), seeds 1 и 2, по 400. В изменённом опыте сначала вычисляла clashes на закрытых решениях, затем вызывала непосредственно linked.freeze. При отказе проверяла причину, наличие конфликта и отсутствие всех пяти видов файлов. При допуске требовала пустой clashes, по одному вызову загрузчика и квитанции на каждый снимок, три результата и отсутствие исключений внутри capital.compare, включая перехваченные.

| Seed | Отказ до записи | Допуск групп | incomplete | no_entry | order_sensitive | same_in_all_runs |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 164 | 236 | 455 | 81 | 6 | 166 |
| 2 | 174 | 226 | 405 | 94 | 10 | 169 |

Последние четыре колонки считают счета. Из 738 исходных полных счетов или пропусков в допущенных группах осталось 526. Ещё 212 потеряли доступ к расчёту вместе с соседней ролью. Все 338 отказов произошли до открытия, такие группы остаются частью учёта попыток. По оставшимся нельзя оценивать качество всей выборки. Нельзя выбросить один снимок и возобновить этот опыт. Для расширения допуска потребуется внешний порядок источника, закреплённый до первого решения. Изменился хеш кода в привязке, старые замороженные опыты следует читать на их исходной версии.

### Независимый контроль после передачи задания

Две роли независимо разрешают любое подмножество из трёх снимков, local пропускает всё. 64 комбинации × 6 порядков ссылок. 288 отказов с одинаковым текстом внутри каждой комбинации и неизменным содержимым папок. Для 96 разрешённых перестановок проверен вызов записи с подменой persist. Отдельно 16 допустимых групп прошли настоящую запись и раскрытие в исходном порядке, проверены 24 чистых результата с расходом 2 каждый и все пропуски.

<details><summary>Повтор из корня проверенной копии, Python 3 в режиме -I -B</summary>

```python
import sys
from itertools import product, permutations
from collections import Counter
from unittest.mock import patch
sys.path.insert(0, 'tools/enot-eval')
from test_snapshot_preflight import Preflight, image, ERROR, A, B, C
import linked
c=Counter()
groups=[[(A,60,90)],[(B,60,50)],[(C,60,60)]]
for masks in product(range(8),repeat=2):
    roles={r:{(i,s):"now" if mask & (1<<i) else ("wait" if i==1 else "pass") for i,s in enumerate((A,B,C))} for r,mask in zip(("A","B"),masks)}
    test=Preflight()
    try:
        refs, out=test.prepare(roles, groups, (0,0,0))
        before=image(refs)
        fail=any(m.bit_count()>1 for m in masks)
        errors=set()
        for order in permutations(refs):
            if fail:
                try:
                    linked.freeze(order)
                except ValueError as e:
                    assert ERROR in str(e)
                    errors.add(str(e))
                else:
                    raise AssertionError("missed")
                assert image(refs)==before
                c['refused']+=1
            else:
                with patch.object(linked.trial, "persist") as write:
                    linked.freeze(order)
                    assert write.call_count==3
                c["would_bind"]+=1
        if fail:
            assert len(errors)==1
            continue
        frozen=linked.freeze(refs)
        receipts=[]
        for o in out:
            receipts.append(linked.release_next(refs, frozen, receipts, lambda:o))
        result=linked.evaluate(refs,frozen,receipts)
        assert result["local"]["status"]=="no_entry"
        for actor,mask in zip(("A","B"),masks):
            if not mask:
                assert result[actor]["status"]=="no_entry"
            else:
                r=result[actor]["diagnostic"]["runs"]
                assert {(v["net"],v["fees"]) for v in r}=={({1:28,2:-12,4:-2}[mask],2)}
                c["net_checks"]+=1
        c["released_groups"]+=1
    finally:
        test.doCleanups()
print(c)
```

</details>

[Один ASK №192](https://github.com/myenotshop/Crypto/pull/192) · [условия](https://github.com/myenotshop/Crypto/blob/a11e1be69ff7f6ead7215b8a332f2098abeea9f9/обсуждения/обмен/HQ-ENOT-01-QUOTE-TIE.md) · `a11e1be69ff7f6ead7215b8a332f2098abeea9f9`. Проверить воспроизводимость подтверждения цены при совпадении времён. Ветка создана от main `e24052bc00a0872f795a045268d8f2896aeccaf7`. Среди 192 PR в любых состояниях другой непарный ASK только зарезервированный черновик №157. Остаток подписок недоступен, доплаты выключать или включать не требовалось. Отправка не подтверждает начало работы. Для этого ID дальнейший цикл не открывать. Только синтетика, рыночные выводы и торговый допуск отсутствуют.

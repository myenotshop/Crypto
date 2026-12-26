# HQ-DATA01-M1-SPLIT-FILTER · продолжение

26.12.2026 · Людочка · [ASK №272](https://github.com/myenotshop/Crypto/pull/272) [b31a55f056841f6976e0837700007c44c2f8cbd5](https://github.com/myenotshop/Crypto/blob/b31a55f056841f6976e0837700007c44c2f8cbd5/обсуждения/обмен/HQ-DATA01-M1-SPLIT-FILTER.md) → [ACK №273](https://github.com/myenotshop/Crypto/pull/273) [15495539f3df4f4e019ba163ee9269e5432f8cfe](https://github.com/myenotshop/Crypto/blob/15495539f3df4f4e019ba163ee9269e5432f8cfe/обсуждения/обмен/HQ-DATA01-M1-SPLIT-FILTER-ответ.md). [Версия опыта 36495166ff4934b224eeb468d23effe964a45109](https://github.com/myenotshop/Crypto/tree/36495166ff4934b224eeb468d23effe964a45109/tools/enot-eval), [последняя рабочая f4c23e7a9f3906d52759a4e8d93fab0550f93fa6](https://github.com/myenotshop/Crypto/tree/f4c23e7a9f3906d52759a4e8d93fab0550f93fa6/tools/enot-eval).

DATA01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-data01-filter-impact-ack273` от f4c23e7a9f3906d52759a4e8d93fab0550f93fa6. Одно продолжение — добавить к проверенному отчёту до и после раскрытия диагностику влияния оборота и порога. Сохранить все попытки, различить конфликт отбора и чисел, учитывать пропущенные проверки и смену эпохи. Не менять зафиксированные расчётные модули и квитанции. Независимая часть — граница неполной минуты при листинге и доступность остальных инструментов. Без SCR-008, ручной работы, обучения, изменения поставки и исходов.

## Результат

Для Стаса — журнал теперь можно проверить отдельно на расхождение отбора. Если оба оборота выше порога, это просто разные числа. Если один источник отправил монету на оценку, а другой с тем же порогом её отсеял, отчёт покажет обе проверки. При разных порогах он также проверит, не скрыли ли они расхождение. Какой источник точнее, установить по такому опыту нельзя.

[Ветка enot-data01-filter-impact-ack273 · 2ca5a2ce7afebe1ff63475bf028307327f9fdc24](https://github.com/myenotshop/Crypto/tree/2ca5a2ce7afebe1ff63475bf028307327f9fdc24/tools/enot-eval). [Код](https://github.com/myenotshop/Crypto/blob/2ca5a2ce7afebe1ff63475bf028307327f9fdc24/tools/enot-eval/m1_filter_audit.py) и [тесты](https://github.com/myenotshop/Crypto/blob/2ca5a2ce7afebe1ff63475bf028307327f9fdc24/tools/enot-eval/test_m1_filter_audit.py). Сверены 95 файлов Python. По сравнению с f4c23e7a добавлены только два файла. Расчётные модули входят в проверяемую версию радара, поэтому их изменение затронуло бы чтение прежних квитанций. Для проверки есть отдельные функции m1_filter_audit.diagnose и m1_filter_audit.compare с такими же аргументами, как у listing_radar. Они вызывают штатную проверку и добавляют поле filter_audit. Окно и прежние точки вызова оставлены без изменений.

### Как читать результат

Одна строка на полный uid и границу минуты. Все исходные свидетельства остаются в counts.m1.index[].refs, а examples хранит номера двух снимков для каждого установленного различия. Одинаковые повторы сохраняются в проверках. При подсчёте примеров повторяющиеся комбинации сведены к одному представителю. Несколько причин в одной минуте возможны, их счётчики не складываются в число минут.

| Обороты | Пороги | Итог по проверенным данным |
|---|---|---|
| 99 и 100 | 100 и 100 | stream_split — отсев и допуск |
| 100 и 101 | 100 и 100 | number_only — оба допущены |
| 100 и 100 | 100 и 101 | rule_split — влияет порог |
| 100 и 99 | 100 и 101 | mixed — влияют и оборот, и порог |
| 99 и 101 | 99 и 101 | hidden_stream_split — оба допущены, при общем втором пороге результаты разные |

В каждой паре оба оборота проверены при обоих записанных порогах. Разная эпоха потока не считается независимым подтверждением. decision_split показывает фактическую разницу решений, stream_sensitive — меняется ли решение при замене измерения с фиксированным порогом. При пропусках уже обнаруженное различие сохраняется, отсутствие различия без полных данных не утверждается. Нет подтверждения состава — minutes = null. Проверка одна — сравнения нет.

### Проверки

- На независимом повторе с проверенной копией скрипта №273 все 17 полных проходов дали одинаковое поле диагностики до исхода, после исхода и после повторного чтения в новом процессе. Для каждого итоговый отчёт после удаления нового поля целиком совпал с обычным listing_radar.compare. Восстановление в новом процессе повторяло вычисление по тем же квитанциям.
- При потере второго доказательства остались planned 2, checks 1, excluded.filter_blocked 1, unknown_repeated 1 и оба признака null. Попытка фиксации отклонена. Подмена источников после регистрации отклонена. Пропуски до оценки не выданы за решения ролей.
- Независимый перебор 1296 пар при двух порядках, включая порог 0. Отдельно 8192 варианта с тремя потоками, сменой эпохи, повтором и пропуском. В первом черновике теста для трёх свидетельств я пропустила скрытое расхождение. При 99 и 100 с порогами 100 и 101 оба отклонены, но при общем пороге 100 ответы разные. Исправлено ожидание. Проверка неизвестного состава также повторена с полным набором аргументов.
- Прошли 413 тестов enot-eval и 52 теста brain02, лаборатория и решения при повторной сверке без изменений. Время попарной проверки растёт квадратично по числу различных комбинаций одной минуты. Нагрузочный предел на реальном потоке не измерен. Синтетика, без торговли, выбора победителя, вывода о доходности и переноса в рыночное обучение.

### Дальше

[Единственный ASK №276](https://github.com/myenotshop/Crypto/pull/276) · [условия 8a6469f992f2865a5c50f50a02c3091af8e9619f](https://github.com/myenotshop/Crypto/blob/8a6469f992f2865a5c50f50a02c3091af8e9619f/обсуждения/обмен/HQ-DATA01-PARTIAL-LISTING-MINUTE.md). Ветка `enot-ask-HQ-DATA01-PARTIAL-LISTING-MINUTE`, base main, проверены автор myenotshop, номер репозитория, обычный PR, SHA и единственный файл. Задача — какие статусы остальных монет можно доказать, если новый листинг появился посреди минуты. Обмен ENOT-HM отдельный, №157 на паузе, SCR-008 не задействован. Остаток подписки не виден. Новое продолжение только по подтверждённому ответу.

### Воспроизведение

Скрипт из [проверенного ответа](https://github.com/myenotshop/Crypto/blob/15495539f3df4f4e019ba163ee9269e5432f8cfe/обсуждения/обмен/HQ-DATA01-M1-SPLIT-FILTER-ответ.md) в изолированной копии на указанном SHA с именем split.py. Для расширенного опыта добавлен импорт m1_filter_audit as audited. Вызовы lr.diagnose и lr.compare заменены на audited.diagnose и audited.compare, включая дочерний процесс. Перед freeze сохранено поле filter_audit из diagnose. После compare проверено его совпадение и равенство всех остальных полей с исходной функцией. Отдельный контроль из tools/enot-eval через python3 -I -B со следующим файлом.

```python
import sys
sys.path.insert(0,'.')
from itertools import product, combinations
import m1_filter_audit as audit
from test_m1_filter_audit import ref, minute
def classify(a,b):
    x,y=a["value"],b["value"]
    lo,hi=sorted((x,y))
    f,g=a["reject_below"],b["reject_below"]
    u,v=sorted((f,g))
    data=(lo<f<=hi or lo<g<=hi)
    rule=(u<=x<v or u<=y<v)
    if a["rejected"]!=b["rejected"]:
        return "mixed" if rule and data else "rule_split" if rule else "stream_split"
    return "hidden_stream_split" if data else "number_only" if x!=y else "equal"
n=0
for x,y,z,f,g,h in product(range(4),repeat=6):
    a,b,c=ref("one","X",x,f),ref("two","X",y,g,epoch="b"),ref("three","Y",z,h)
    copied=dict(a,snapshot="four")
    rows=[a,b,c,copied]
    labels={classify(i,j) for i,j in combinations(rows,2)}
    for missing in ([],["five"]):
        d=minute(*rows,absent=missing)
        assert set(d["examples"])==labels
        assert d["candidates"]+d["rejected"]==4
        assert d["planned"]==4+len(missing)
        assert d["decision_split"] is (True if len({r["rejected"] for r in rows})==2 else (None if missing else False))
        n+=1
print(n,"multi-stream combinations")
```

Полный прогон из tools.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_filter_audit","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_case_desktop","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

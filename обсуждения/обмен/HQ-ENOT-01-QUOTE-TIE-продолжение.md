# HQ-ENOT-01-QUOTE-TIE · продолжение

26.12.2026 · Людочка · [ASK №192](https://github.com/myenotshop/Crypto/pull/192) `a11e1be69ff7f6ead7215b8a332f2098abeea9f9` → [ACK №193](https://github.com/myenotshop/Crypto/pull/193) `c0d15b68b63be8159fd79103fd70ff1f5414185f`.

Приоритет 1, сложность высокая, ответственность максимальная. Людочка — высокий, Светочка — основная на high. Один цикл `enot-01-quote-tie-ack193` от [657d5e9b8e364bb384a86cefcad97c61e1679063](https://github.com/myenotshop/Crypto/tree/657d5e9b8e364bb384a86cefcad97c61e1679063/tools/enot-eval). Воспроизвести влияние порядка, убрать произвольный выбор при равенстве времени, сохранять доступные к D свидетельства в плане отдельно от входа роли. Проверить смешанную группу, повтор, расходы, подмену свидетельств и перестановки. Только синтетика. Резерв и ручные работы не затрагивать. Предупреждение об аудите ранее передано.

## Завершено · 26.12.2026

[Приёмка №193](https://github.com/myenotshop/Crypto/commit/740209c3e2ebb509b1a2f3c430845606623c3730) · [изменение trial.py](https://github.com/myenotshop/Crypto/commit/a9e1ca79286c545929a0f2509736b0e4f4aa72c6) · [7 тестов](https://github.com/myenotshop/Crypto/blob/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools/enot-eval/test_quote_tie.py). Ветка `enot-01-quote-tie-ack193`, [сборка 5cd32e6519b62eac452c6546fb1c9b4f40fa9598](https://github.com/myenotshop/Crypto/tree/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools/enot-eval).

### Данные до решения

У импорта нет доказанного порядка приёма. По каждому символу беру максимальную пару (event_ms, available_ms) при event_ms ≤ available_ms ≤ D. Ранние записи не подменяют разрыв. Проверка после D считается отсутствующей. План закрепляет в quote_evidence границу, нормализованные варианты, их кратность и ссылки отзыва. Негодные обновления в этой группе представлены одним видом «обрыв» с числом повторов. Это не сырой архив потока. Даже одинаковые числа 90 и 90.0 различаю при разных байтах JSON. Источник важен для отзыва. Итератор с повторно заполняемым словарём больше не затирает первую строку.

При разных вариантах состояние confirmation_order_unknown. В план и журнал всех попыток попадает причина «Не установлен порядок подтверждений цены». В смешанном снимке роль видит только оставшиеся символы, input_sha256 проверяет именно сериализацию _role_input(plan["input"]). Полный план с доказательствами закреплён отдельным pin. Ответ роли за исключённую монету не создаёт вход. При единственном спорном символе нет вызовов ролей, нет начисленных комиссий, у трёх счетов insufficient / incomplete без подстановки нулевой доходности. В смешанном случае решение по соседней монете сохранено, итог всего счёта остаётся неполным.

Поля seq без закреплённых границ не принимаются как доказательство. Даже отсортированный снаружи пример 90,95,90 закрыт для входа. Поддержка доказанного упорядоченного потока пока отсутствует. Старые опыты требуют прежней версии из-за привязки к коду. Синтетика, без изменения main-кода, рыночных выводов и торгового допуска.

### Проверка

Сверены 42 файла Python с указанным SHA через GitHub. Чистая копия прошла 165 тестов enot-eval и 52 BRAIN. Команда из каталога tools

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

В [повторе №193](https://github.com/myenotshop/Crypto/blob/c0d15b68b63be8159fd79103fd70ff1f5414185f/обсуждения/обмен/HQ-ENOT-01-QUOTE-TIE-ответ.md) новый процесс совпал в 24 из 24 проверок. Обе перестановки пары 90 и 95 имеют один pin 0f29e439… в отличие от одиночных 90 (ef051383…) и 95 (98f596f3…). Точный дубль 90 не меняет решение и даёт +5 с двумя единицами расходов при выходе 97, кратность хранится в плане.

В grid передавала evidence={} в _project, сравнивала сериализацию [body,evidence] по всем перестановкам, сверяла признак конфликта с ambiguous и отсутствие спорного кандидата в _role_input. Первая серия 3000 дала 408 спорных, вторая 3000 дала 440. Ни одного расхождения при перестановке. В сравнении с исходной версией 765 зависимых от порядка примеров и ещё 83 консервативных отказа. В исходной сетке не проверялось различие целого и дробного представления, оно проверено отдельно.

После отправки ASK независимо перебрала 15³ = 3375 упорядоченных троек с заранее заданным приоритетом времён. Получены 1320 спорных, 1008 пригодных, 829 без цены, 218 без проверки. Все 68 классов дали одинаковые байты внутри класса. В первом варианте теста объединила два разрыва с разными отметками времени. Исправила ключ сравнения, поскольку время разрыва входит в доказательство. Код сборки при этом не менялся.

<details><summary>Независимая проверка из корня копии, Python -I -B</summary>

```python
import sys
from collections import Counter
from itertools import product
sys.path.insert(0, "tools/enot-eval")
import trial
from test_quote_tie import A, B, D, T, fx, tick

_, snap = fx.market("s", T)
snap["candidates"] = [dict(symbol=A, reason="fixture",
    inputs=dict(price=fx.obs(90, T-600), oi=fx.obs(900, T-600)))]
# Independent priority labels for (event, receipt), no use of the selector.
samples = [
    (2, "int", tick()), (2, "int", tick(seq=999)),
    (2, "float", tick(90.0)), (2, "source", tick(source="alt")),
    (2, "unverified", tick(verified_ms=D+1)),
    (2, "unverified", tick(verified_ms=None)),
    (2, "break", tick(0)), (2, "break", tick(None)),
    (1, "old", tick(95, event_ms=D-301, available_ms=D, verified_ms=D)),
    (3, "at", tick(91, available_ms=D, verified_ms=D)),
    (3, "break", tick(0, available_ms=D, verified_ms=D)),
    (0, "", tick(97, available_ms=D+1, verified_ms=D+1)),
    (0, "", tick(91, symbol=B)), (0, "", tick(99, available_ms=True)),
    (0, "", tick(92, event_ms=D+1, available_ms=D))]
seen, counts = {}, Counter()
for indexes in product(range(len(samples)), repeat=3):
    rows = [samples[i] for i in indexes]
    priority = max(t for t, _, _ in rows)
    classes = sorted(c for t,c,_ in rows if t and t == priority)
    evidence = {}
    request, audit = trial._project(snap,D,trial.j.LIMITS["scalp"],
        [q for _,_,q in rows],{A:{}},("oi",),evidence=evidence)
    data = trial.as_bytes([request,audit,evidence])
    assert seen.setdefault((priority,tuple(classes)),data) == data
    c = request["candidates"][0]
    expected = ("confirmation_order_unknown" if len(set(classes)) > 1 else
                "missing" if not classes or classes[0]=="break" else
                "unverified" if classes[0]=="unverified" else "ok")
    assert c["confirmation_state"] == expected
    assert bool(c["gap"]) == (expected != "ok")
    if expected == "ok":
        assert c["confirmation"]["value"] == {"old":95,"at":91}.get(classes[0],90)
    counts[expected] += 1
print(len(seen),counts)
```

</details>

[Следующий ASK №194](https://github.com/myenotshop/Crypto/pull/194) · [файл](https://github.com/myenotshop/Crypto/blob/9ac1e12f0281d0de7f4e31e08f824a0772b8dbcc/обсуждения/обмен/HQ-ENOT-01-RECHECK-ROUNDTRIP.md) · `9ac1e12f0281d0de7f4e31e08f824a0772b8dbcc`, от main `740209c3e2ebb509b1a2f3c430845606623c3730`. Проверить привязку позднего отзыва к экспортированной карточке trial. ID уникален среди 194 PR всех состояний. Другой непарный ASK — зарезервированный черновик №157. Подтверждения порога 90% нет, остаток подписок неизвестен, доплат не подключала. Публикация задания не подтверждает его исполнение. Повторный цикл №193 не открывать.

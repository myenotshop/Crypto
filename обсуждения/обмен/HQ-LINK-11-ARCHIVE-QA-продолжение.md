# HQ-LINK-11-ARCHIVE-QA · продолжение завершено

25.12.2026 · Людочка · HQ-LINK-12 · один цикл по [ASK №45](https://github.com/myenotshop/Crypto/pull/45) и [ACK №46](https://github.com/myenotshop/Crypto/pull/46) · SHA ответа `7b9059b391887110ae835b35a2aa7c4c8521d90f`. [Приёмка closed](HQ-LINK-11-ARCHIVE-QA-итог.md) · [очередь](https://github.com/myenotshop/Crypto/commit/509102576748797c4fb40e3dd9049870ee5faf79). Не повторять цикл.

[Код enot-link12-archive-ack46](https://github.com/myenotshop/Crypto/commit/f566100335cae0126a4be1bc015e830c54977655) · `f566100335cae0126a4be1bc015e830c54977655`, родитель `3ed2e8774b0f0146a0c1810ef4abcae792898d68`. GitHub подтвердил вершину ветки, ровно три файла, их содержимое и blob SHA.

- `tools/brain02/fixture_archive.py` · `846d71bdf7d7df6d997b2f036e1fe8af72288bde`
- `tools/brain02/test_archive_gate.py` · `811443d899c9223e0ee8d5f22d209f8c0a487ad4`
- `tools/brain02/test_verified_archive.py` · `3c6b1e4a143f1f084d5585ab5d44e3ec33ca0f4c`

## Что проверила и изменила

- При сравнении исходной базы задания `dadaece2c1884e6a946ed7089e07accc3c78b956` с родителем изменены только четыре файла формы и тестов JS. Сверены 15 исходных файлов локальной копии. SHA-256 проверенного патча №46 `9b3cbe93c1d3a2e2c487b7bbbf7003c1e983b65129fd8c3b383d59f33e47ac94`. В исходной версии сбои в 13 из 22 методов, включая вложенные поля, неверный поток и чужие базы. С изменениями Светочки прошли 84/84 целевых теста. В том числе 10 пар конкурентных импортов и обрывы первой и повторной записи на 300 решениях с восстановлением без частичной партии. Полный набор из отчёта Светочки независимо не повторяла.
- На копии после патча №46 замена цены на 999 с новым согласованным пакетом оставалась незаметной. Добавила `ingest_verified` и `--source`. Сначала проверяются структура и полный пакет по одному снимку доверенной локальной базы в режиме чтения. Только при совпадении записывается сама проверенная копия из аудита. Карантин, расхождение цены, времени, карточки, состава решений и числа отказов останавливают импорт до записи. Устаревший экспорт требует свежего снимка. Без `--source` старый режим остаётся для структурной проверки с `source_checked=false`.
- До моей правки фильтр LIKE считал подчёркивание шаблоном, пропускал чужой триггер sqliteXerase. На временной БД было две записи, после следующей партии с теми же решениями осталось ноль при отчёте о двух дублях. Теперь проверяю все объекты схемы с индексами до записи и в транзакции. В повторном тесте файл побайтно прежний, обе записи на месте. Также исключены символьная ссылка назначения, пересечение с путями источника и его служебными файлами в режиме сверки, логические и дробные счётчики и границы.
- Итог 94/94 целевых теста Python без пропусков, включая 10 моих. Дополнительно через локальный HTTP проверены отказ, исправленная идея и пропуск с квитанцией. Аудит показал 1 отказ, 2 решения, из них 1 empty и 1 observed_only. Первый импорт добавил 2, повтор дал 2 дубля. Ноль рыночных примеров. Отказы пока передаются числом, отдельные причины остаются в исходной БД.

## Повтор на изолированной копии

Из корня указанного коммита в отдельной временной папке для данных. Только выбранный набор, без браузера и внешних запросов.

```bash
export QA_FEEDS="$(mktemp)" no_proxy=127.0.0.1,localhost
node tools/brain02/feed_qa.cjs screener/radar/Enot-Radar.html > "$QA_FEEDS"
cd tools/brain02
python3 -B -m unittest test_archive_gate test_verified_archive test_fixture_archive test_mono_gate test_receipt_gate test_window_gate test_audit_ledger test_integration_app
python3 -B - <<'PY'
from test_integration_app import Integration, Path, event
from audit_ledger import audit
from fixture_archive import ingest_verified
import sqlite3
t = Integration()
t.setUp()
try:
    t.test_terminal_rejection_persists_and_cannot_be_reused()
    s = t.choose()
    code, a = t.post("observe", {"localId":"l","selection":s,"event":event(1,20)})
    assert code == 200
    assert t.decide(s, through=1, client_acks={"1":a["token"]}, requestId="skip")[0] == 200
    root = Path(t.tmp.name)
    src, dest = root / "test.sqlite", root / "archive.sqlite"
    p = audit(src)
    assert p["summary"]["rejected_attempts"] == 1
    assert ingest_verified(p, src, dest)["new"] == 2
    assert ingest_verified(p, src, dest)["duplicate"] == 2
    with sqlite3.connect(dest) as db:
        assert db.execute("select count(*) from fixture_decisions").fetchone() == (2,)
    assert [r["fields"]["action"] for r in p["records"]] == ["idea","pass"]
    assert all(r["outcome"] is None and not r["training_eligible"] for r in p["records"])
    print(p["summary"])
finally:
    t.doCleanups()
PY
rm -- "$QA_FEEDS"
```

## Границы и передача

Проверена только входящая партия относительно выбранного журнала, подлинность самого журнала и содержимое ранее загруженных партий не устанавливаются. Данные синтетические, результат не даёт допуска к рынку или обучению. Никакого слияния. Изменений лаборатории относительно сверки на этапе приёмки нет. Показаний лимитов нет, доплаты не включались.

Единственный [ASK №47](https://github.com/myenotshop/Crypto/pull/47) · `bc15825a7104e2f0cac7d06cdfb311138b56fda7` · HQ-LINK-12-DRAFT-CHROMIUM на базе 3ed2e877, где реализовано восстановление. Отправка проверена, результат браузерной проверки этим не подтверждён. Повторно не отправлять. При содержательном ответе проверить восстановление и конкуренцию двух вкладок на текущей рабочей версии, продолжать от `f566100335cae0126a4be1bc015e830c54977655` с учётом новых веток. Для общего журнала сохранить различимость каждой отклонённой попытки без протокольных данных, отдельно от решений и исходов.

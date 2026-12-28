# HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES · итог

**closed · 28.12.2026 · только синтетика Linux.** [ASK №873](https://github.com/myenotshop/Crypto/pull/873) `ab356bb3a7f6cc8f813b0c51cc0f7e17d1a93256`, [ACK №876](https://github.com/myenotshop/Crypto/pull/876) `0ae511a696fe85acb6118354cb4ce06f4cb11b60`; SHA blob ответа 237a9bf7a49bd44e9594832d197c127990ba52da. Репозиторий 1448269839, проверены автор 353347556, base main, ветка и единственный файл ASK и ACK. База кода 1751d7f637f2ca1aed554c9e845876df09365af2. [Продолжение](HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES-продолжение.md).

Проверила 52 локальных файла по Git blob, наложила точный diff SHA-256 66d7d4225c097626f5bfaac7a8b49988f4102c13b72b61762e668fdec05e3197, дерево совпало dcca0a71ce80e5f6da698d2cac2b25c6f2dbb8cd (scout-ui e048f4f7c547f3548f465ac2d9eb203d65875ec6). probe.py SHA-256 55819843a9f31176cce050d5da5ef998a2c5820f329a2089752404ce1bbbe405. На проверенном распакованном комплекте old/new воспроизведены 19 профилей до/после: 19/19 совпали по ID (семантические метки), состояниям и наличию fit. Все прежние проверки 39 unit + 5 отдельного каталога, семь этапов реального ZIP. В новых unit 10 исходных проверок. 10 заявленных мутаций не воспроизводила отдельно. Полнота истории не доказывается; полная утрата эпизода или раскрытия может быть незаметна; отказ при коде 2 без accounting. Windows/NTFS/Tk/реальный профиль не проверены. Никаких денег/ордера/слияния.

**Собственный контрпример после приёмки:** один учебный план: no kit, unknown kit, единственный правильный и два одинаковых движка под разными SHA — все четыре имеют «расхождений не видно», но fit соответственно null/null/единственный SHA/null. Это не дефект структурного статуса как такового, но опасное смешение структуры и подтверждения попыток при чтении сводки. Разделяю два измерения в продолжении. Имена чужих объектов не выводятся, но снимок их байты читает для проверки неизменности; формулировку руководства исправляю.

## Лог независимой проверки исходного ACK

```text
normal            rc=0 {"result": "целая+", "plan": "целая+", "quote": "проверенный отказ+"}
    расхождений не видно |  | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
empty_dirs        rc=0 {}
    учёт под вопросом | разделы есть, записей в них нет; раздел disclosures без записей: раскрытие начиналось, его след не найден | {"sessions": {"state": "есть", "ids": 0, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 0, "other": 0, "system": 0}} root 0
no_sections       rc=0 {}
    записей нет | разделов нет: новая папка, не та папка или история не восстановлена | {"sessions": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "receipts": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "нет", "ids": 0, "other": 0, "system": 0}} root 0
no_sessions       rc=0 {"result": "неполная-", "plan": "неполная-", "quote": "неполная-"}
    учёт под вопросом | нет раздела sessions или receipts; часть записей неполна, повреждена или не распознана | {"sessions": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
no_receipts       rc=0 {"result": "неполная-", "plan": "неполная-", "quote": "неполная-"}
    учёт под вопросом | нет раздела sessions или receipts; часть записей неполна, повреждена или не распознана | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
no_disclosures    rc=0 {"result": "неполная-", "plan": "целая+", "quote": "проверенный отказ+"}
    учёт под вопросом | часть записей неполна, повреждена или не распознана | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "нет", "ids": 0, "other": 0, "system": 0}} root 0
only_disclosures  rc=0 {"result": "неполная-"}
    учёт под вопросом | нет раздела sessions или receipts; часть записей неполна, повреждена или не распознана | {"sessions": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "receipts": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
all_files         rc=0 {}
    учёт под вопросом | вместо раздела лежит файл | {"sessions": {"state": "не папка", "ids": 0, "other": 0, "system": 0}, "receipts": {"state": "не папка", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "не папка", "ids": 0, "other": 0, "system": 0}} root 0
receipts_file     rc=0 {"result": "неполная-", "plan": "неполная-", "quote": "неполная-"}
    учёт под вопросом | вместо раздела лежит файл; часть записей неполна, повреждена или не распознана | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "не папка", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
disclosures_file  rc=0 {"result": "неполная-", "plan": "целая-", "quote": "неизвестно-"}
    учёт под вопросом | вместо раздела лежит файл; часть записей неполна, повреждена или не распознана | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "не папка", "ids": 0, "other": 0, "system": 0}} root 0
single_leftover   rc=0 {"result": "целая+", "plan": "неполная-", "quote": "проверенный отказ+"}
    учёт под вопросом | часть записей неполна, повреждена или не распознана | {"sessions": {"state": "есть", "ids": 2, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
copy_name         rc=0 {"result": "целая+", "quote": "проверенный отказ+"}
    учёт под вопросом | есть посторонние объекты, они не проверялись и не считаются записями | {"sessions": {"state": "есть", "ids": 2, "other": 1, "system": 0}, "receipts": {"state": "есть", "ids": 2, "other": 1, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
only_foreign      rc=0 {}
    учёт под вопросом | разделы есть, записей в них нет; раздел disclosures без записей: раскрытие начиналось, его след не найден; есть посторонние объекты, они не проверялись и не считаются записями | {"sessions": {"state": "есть", "ids": 0, "other": 1, "system": 0}, "receipts": {"state": "есть", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 0, "other": 0, "system": 0}} root 0
foreign           rc=0 {"result": "целая+", "plan": "целая+", "quote": "проверенный отказ+"}
    учёт под вопросом | есть посторонние объекты, они не проверялись и не считаются записями | {"sessions": {"state": "есть", "ids": 3, "other": 1, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
temp_receipt      rc=0 {"result": "целая+", "plan": "целая+", "quote": "проверенный отказ+"}
    учёт под вопросом | есть посторонние объекты, они не проверялись и не считаются записями | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 1, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
renamed_section   rc=0 {}
    учёт под вопросом | есть посторонние объекты, они не проверялись и не считаются записями | {"sessions": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "receipts": {"state": "нет", "ids": 0, "other": 0, "system": 0}, "disclosures": {"state": "нет", "ids": 0, "other": 0, "system": 0}} root 2
desktop_ini       rc=0 {"result": "целая+", "plan": "целая+", "quote": "проверенный отказ+"}
    расхождений не видно |  | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 1}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 1, "other": 0, "system": 0}} root 0
whole_id_gone     rc=0 {"plan": "целая+", "quote": "проверенный отказ+"}
    учёт под вопросом | раздел disclosures без записей: раскрытие начиналось, его след не найден | {"sessions": {"state": "есть", "ids": 2, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 2, "other": 0, "system": 0}, "disclosures": {"state": "есть", "ids": 0, "other": 0, "system": 0}} root 0
reveal_lost       rc=0 {"result": "целая+", "plan": "целая+", "quote": "проверенный отказ+"}
    расхождений не видно |  | {"sessions": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "receipts": {"state": "есть", "ids": 3, "other": 0, "system": 0}, "disclosures": {"state": "нет", "ids": 0, "other": 0, "system": 0}} root 0
OK
OK 45 219632
OK 45 219681
OK 45 219681
OK 45 219681
OK 45 219681
OK 45 219681
OK 45 219681
test_legacy_and_refusals (__main__.Catalog.test_legacy_and_refusals) ... ok
test_no_kit_no_fit (__main__.Catalog.test_no_kit_no_fit) ... ok
test_tampered_kit_never_executed (__main__.Catalog.test_tampered_kit_never_executed) ... ok

----------------------------------------------------------------------
Ran 5 tests in 43.060s

OK
new OK
reopen OK
result OK
failure OK
loss OK
restart OK
catalog OK
OK 45 228980

```

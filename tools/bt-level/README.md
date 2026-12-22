# BT-LEVEL-01 · как повторить пилот

Правила — [PROTOCOL.md](PROTOCOL.md), итог — [отчёт](../../отчёты/2026-12-22-bt-level-01-пилот.md). Python 3.10+, только стандартная библиотека. Ключей, аккаунтов и ордеров нет, сеть нужна только для скачивания.

| Файл | Что делает |
|---|---|
| `level.py` | Проверка свечей, M15, ATR, уровни, пробои, входы, выходы, контроль |
| `run.py` | Читает zip Binance, считает пилот, пишет таблицы |
| `test_level.py` | 28 тестов на искусственных свечах и `sample/` |
| `verify.py` | Повторный расчёт сделок и контроля отдельным кодом, без `level.py` |
| `sample/` | Публичные архивы Binance M5 BTCUSDT и ETHUSDT за январь 2025 и контрольные суммы |
| `results/` | Результат пилота |

[Независимая приёмка и исправленная медиана](review/ACCEPTANCE.md). В этой версии results/ воспроизведены из sample/ на M5. [Исходный манифест со сверкой M1](https://github.com/myenotshop/Crypto/blob/5fb55a31d2c0abb3f2b253b241daf05b23e4ad4c/tools/bt-level/results/manifest.json).

## Команды, из этой папки

Без сети, обе пары. Без M1 спорные свечи считались бы стопом с флагом `m1_нет`, но в пилоте таких нет, поэтому строки обеих пар совпадают с `results/`.

```text
python -B -X utf8 test_level.py
python -B -X utf8 run.py sample out-both
python -B review/oracle.py
python -B review/accept.py
```

Полный пилот. Скачать в папку `data` четыре файла и сверить SHA-256 с исходным манифестом по ссылке выше:

```text
https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/5m/BTCUSDT-5m-2025-01.zip
https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip
https://data.binance.vision/data/futures/um/monthly/klines/ETHUSDT/5m/ETHUSDT-5m-2025-01.zip
https://data.binance.vision/data/futures/um/monthly/klines/ETHUSDT/1m/ETHUSDT-1m-2025-01.zip
```

```text
python -B -X utf8 run.py data out
python -B -X utf8 verify.py data out
```

## Таблицы в `results/`

Разделитель — точка с запятой, время UTC. Цены в обычном виде для обоих направлений.

- `signals.csv` — все пробои пилота, независимые и связанные: вершины, зона, ATR, объём, контрольная свеча.
- `outcomes.csv` — по 4 варианта на сигнал и на его контроль. `role` signal/control, `entry` A/B, `exit` 3pct/2R. Без входа `traded=0`, результат 0. Для M5 `exit_t` — открытие свечи, где случился выход; для срока — момент закрытия.
- `summary.csv` — среднее на сигнал и на сделку, разница с контролем, А минус Б. `_se` — ошибка среднего с группировкой по дням сразу по всем монетам.
- `daily.csv` — суммы и количества по дням. `all_breaks.csv` — все пробои января, нужны для проверки контроля.
- `manifest.json` — источники, SHA-256, счётчики, версия кода.

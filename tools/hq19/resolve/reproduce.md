# Как воспроизвести преподавательскую проверку

Код живёт в tools/hq19/resolve. Запуск из рабочей области на копиях. Данные урока и модели не входят в отчёт. В переменной vault подразумевается локальная копия доступных материалов, repeat19 соответствует [предыдущей ведомости](../recheck/README.md). Предварительно сверить версии и не перезаписывать существующие результаты. Для ledger.py нужна отдельная рабочая копия каталога, он записывает status65.tsv рядом с собой.

- Текст, map.tsv и рабочие титры из [Г72](https://github.com/myenotshop/Crypto/tree/524a99c789a14aad0a9a861add4b330494a5f479/tools/hq15/speech68). Оригинальные audio.flac, index.json и frames находятся в локальной frameset. Журналы по фактическому показу в учебная-база/видео-разборы/v2/parts. Роли A и B — Claude Code и Codex.
- Расчёты используют открытые примеры, screener/core/lesson1.js, screener/core/lesson1.b3.json и [версию Светочки](https://github.com/myenotshop/Crypto/tree/c5b621e88abd84c0db81cffb88cbc0e24cc52518/tools/hq19/l1_4) с source/variants.js, source/points.json и gate/screen65.tsv. Файл points.json также положить в vault. Свечи для prices.json по названиям из points.json. Кэш Binance UM по [описанию прежней проверки](../recheck/archives.py). Масштаб BTC 2023 ×10, на перевёрнутых рисунках меняются местами максимум и минимум, цена равна 1 000 000 минус цена в тиках. В cache/extra.json ключи SUI4h (с ноября 2024, ×100000) и BTC (с января 2021, ×100000). Масштаб не меняет индексы.
- Для геометрии pix.json из source/digitize.py, рисунок 02.3 в учебная-база/img. В chartcache два мартовских архива Binance для BTCUSDT 30m, [UM](https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/30m/BTCUSDT-30m-2023-03.zip) под именем um30.zip и [спот](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/30m/BTCUSDT-30m-2023-03.zip) как spot30.zip. Архивы 1m с исходными именами. Контрольные суммы в impulse.log. findchart.py при отсутствии файлов скачивает только публичные исторические котировки.
- В таблице machine.tsv сокращённые фрагменты машинного чтения. [Отпечатки](asr.sha256) относятся к локальным моделям faster-whisper small и large-v3-turbo, затем к двум их полным выводам. listen.py требует именно локальных моделей и проверяет хеш аудио. Повторять расшифровку не требуется.

```bash
python3 -IB resolve19/revise.py vault/tools/hq15/speech68 vault/new-copy
python3 -IB resolve19/links.py vault/new-copy repeat19
python3 -B resolve19/screen.py
python3 -B resolve19/locate.py
python3 -B resolve19/ledger.py vault
python3 -B resolve19/structure.py vault
python3 -B resolve19/cases.py vault | node resolve19/testpaths.js vault
python3 -B resolve19/cases.py vault | node resolve19/testall.js vault
python3 -B resolve19/joint.py vault | node resolve19/joint.js vault
node resolve19/b3.js vault
python3 -B resolve19/findchart.py BTC,ETH 2022 2024
python3 -B resolve19/impulse.py
```

При поступлении архива с ноутбука запустить receive.py с аргументами vault и путём к ZIP. Затем повторить locate.py и ledger.py. Доступность оригинала, его просмотр и согласие преподавателей записываются раздельно.

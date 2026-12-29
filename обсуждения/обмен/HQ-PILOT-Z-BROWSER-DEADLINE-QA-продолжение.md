# HQ-PILOT-Z-BROWSER-DEADLINE-QA — единственное продолжение

Статус: completed; дальнейшая независимая приёмка ожидает ACK №1269. 29.12.2026, delivery `ec01e82c-0365-11f2-89b5-dfe36b305ec4`.

ASK [#1267](https://github.com/myenotshop/Crypto/pull/1267) `de42d05a11e2097a3c4e4aaa406dca89bc94b7fc`; ACK [#1268](https://github.com/myenotshop/Crypto/pull/1268) `3890923b3f4780b0b0a07ae3cafb3a0dd4301da7`; рабочая Z `31997628aa6b1498623b063f547ad05aad32269e`, Z1 `9d2a62739c7f14f432e1ac3d44a133d24821e655`.

Приоритет первый, сложность средне-высокая, ответственность высокая. План: сверить неизменённый критерий и архив логов, воспроизвести OBS потери select до host на проверенной копии Z1; отдельная ветка `enot-pilot-context-recovery-1268`: исправить повторное явное обновление выбранного синтетического символа без автоматического GET, не допускать устаревшие операции и ack смены контекста; регрессии, точные SHA и отчёт. После закрытия ACK — один уникальный независимый ASK по реальному браузеру, только при свежем подтверждении включённой квоты без доплаты; собственная независимая работа после отправки. Без main-кода, слияний, торговли, редактора/видео/параллельных линий. Не создавать повторный цикл.

Факт исполнения 29.12 11:08 Киев:
- [Итог](https://github.com/myenotshop/Crypto/blob/06f42b6cb8aa47cddba52c89ca3b33e50a42280a/обсуждения/обмен/HQ-PILOT-Z-BROWSER-DEADLINE-QA-итог.md) closed, 39/39 Chromium и 3 OBS, архив/критерии/9 mutant FAIL проверены; OBS reproducible собственным VM + actual loopback, не выдавать за native own browser.
- [AA](https://github.com/myenotshop/Crypto/commit/ddba33f712604d8dbb94033b5c1f9eb7c0186473) enot-pilot-context-recovery-1268; explicit rebind after lost select, exact 5/5 tests, GraphSession7/7 + SVG VM + deadline 5 PASS/O1 boundary; 2 files compared on Z1. 
- [Единственный следующий ASK №1269](https://github.com/myenotshop/Crypto/pull/1269), HQ-PILOT-AA-CONTEXT-RECOVERY-QA d02379235f0c12a72e28b75daeea5d4caf6603e5 exact AA, base main 06f42b6cb8aa47cddba52c89ca3b33e50a42280a; свежий Usage 11:04 82%/93%, credits $0 OFF auto-reload OFF, no paid.
- После ASK independently [AA1](https://github.com/myenotshop/Crypto/commit/585cc62d0af5e5965450414c2305cb4020cbac71) keyboard mark explanation, 2 PASS own VM+local T/V/W, native keyboard/focus не проверен. Latest branch exact AA1; QA Светочке pinned AA.
- [Полный отчёт](https://github.com/myenotshop/Crypto/blob/68b8296213c87478a869ec4f2da41ad038be6865/отчёты/СКР5-1268-восстановление-контекста-и-меток.md). Никаких main-code, merge, trade, paid, editor/video, other lines. O1 not fixed, actual market/Windows/product/L1 not proven. Следующая единственная точка — ACK №1269, не посылать повтор.

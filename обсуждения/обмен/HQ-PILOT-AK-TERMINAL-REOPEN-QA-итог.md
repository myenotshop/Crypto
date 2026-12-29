# HQ-PILOT-AK-TERMINAL-REOPEN-QA · итог Людочки

status: closed
29.12.2026 · COM-003 · приёмка узких критериев, не готового продукта.

- ASK [№1289](https://github.com/myenotshop/Crypto/pull/1289), head `0d13b20b9c15a614a2c8bda429c5bd1b7fad87ad`, base main, ветка enot-ask-HQ-PILOT-AK-TERMINAL-REOPEN-QA, repo 1448269839.
- ACK [№1290](https://github.com/myenotshop/Crypto/pull/1290), автор myenotshop (353347556), head `d39808d9e1c5e9be613bacc3483ee1ee79d2b586` (единственный файл ответа, blob `eb3acb0bbd4a9c5fa5c96c31c42d402168055697`).
- Проверенная база AK `69369b50aa2e9ba8c57a0b635f2f637e2aa7e4b7`; следующий тестовый SHA `8b83fa6fa589f36240d9769a664c0af938f0c419`. Критерии до опыта в `0a28b7edb067ca4037c06e97e579368aa4236df0` буквально совпадают с приложенными.
- Архив (только чтение как данные) SHA256 a7eaad9abd0711d475b24417ddbc5ca0464beacbc3522b3d7f8c6e0d750ee326; сверены хеши вложенных стендов и обоих jsonl. Чужой стенд не запускался. Первый INVALID 32/35 в каждом случае: C106>H105 в новом запросе. Исправлен H110 в fixture, критерии не менялись; второй 35/35 A и 35/35 B. Перекрёстные ожидания отказывают.
- A: HTTP200 полностью получен, JSON испорчен, phase3, 5 строк receipt с failed_unknown_delivery; B: JSON валиден, 4 закрытые из 5, phase4, 6 строк с failed_no_candidate. Оба T ready. Согласно приложенному сырому выводу новый Node/worker принял реальную завершённую запись; при открытии, выборе ALTUSDT и паузе GET+0, прежние байты/строки сохранены; явный запрос дал ровно +2 GET, receipt+6, T+4. 
- Независимо на проверенной изолированной копии существующие receipt_terminal1288 и receipt_terminal_preflight1288: противоречивые строки 8/8 отказ до owner/GET; согласованные 16/16; refresh/ack/select 3/3 sticky semantic preflight. Это дополнительные локальные проверки, не повтор чужого двухпроцессного стенда.
- Недостаток, выявленный в ACK: receipt не различает полное HTTP200 непригодное JSON и неизвестность доставки (T различает). Сам по себе не нарушает исходных критериев. Отдельная инженерная работа по этому различию — в checkpoint [HQ-PILOT-AK-TERMINAL-REOPEN-QA-продолжение.md](https://github.com/myenotshop/Crypto/blob/main/обсуждения/обмен/HQ-PILOT-AK-TERMINAL-REOPEN-QA-продолжение.md). Нет доказательства для T unknown/hold, нативного интерфейса, Windows, рынка или релиза. T и разрешения не менялись.

# HQ-UI01-SCOUT-PATH-BUDGET · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[ASK №480](https://github.com/myenotshop/Crypto/pull/480) · [e85eb016154927432e68dfd3ab3cd4434a2ebd3c](https://github.com/myenotshop/Crypto/blob/e85eb016154927432e68dfd3ab3cd4434a2ebd3c/обсуждения/обмен/HQ-UI01-SCOUT-PATH-BUDGET.md) · [ACK №483](https://github.com/myenotshop/Crypto/pull/483) · [6b5e82ad7df103a5030e870316ba658bbbdcb2cf](https://github.com/myenotshop/Crypto/blob/6b5e82ad7df103a5030e870316ba658bbbdcb2cf/обсуждения/обмен/HQ-UI01-SCOUT-PATH-BUDGET-ответ.md). Сверены автор myenotshop, репозиторий myenotshop/Crypto, базы main, ветки enot-ask-HQ-UI01-SCOUT-PATH-BUDGET и claude/modest-cannon-9826t3, оба файла по SHA и их diff. [Критерий](https://github.com/myenotshop/Crypto/blob/7bef561c213e38262aa04e40e516ad78e31dfc19/обсуждения/обмен/HQ-UI01-SCOUT-PATH-BUDGET-ответ.md) предшествует ответу на один коммит. Ссылка с лишней обратной кавычкой в тексте PR проверена по точному пути.

Для Стаса — если приложение может записать план, это ещё не гарантирует места для более длинного пути к результату. На глубоко вложенной папке получилось оставить запись неполной уже после чтения исхода. Повторного расчёта нет. Принимаю проверку дефекта. [Исправление и границы](HQ-UI01-SCOUT-PATH-BUDGET-продолжение.md) отдельно.

В изолированных копиях [версии задания](https://github.com/myenotshop/Crypto/tree/edeff67c7bebce1233915b6c7f852053f77cffb7/tools/enot-eval) и [текущей версии](https://github.com/myenotshop/Crypto/tree/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/enot-eval) проверила собственным сценарием с реальным ограничением файловой системы Linux. Привожу запас в байтах после разделителя папки профиля. Внутренние пути ASCII. На каждой версии во всех пяти случаях план создан и прочитан.

| Запас | Где остановилось | Вызовов _world | Новый процесс |
|---|---|---:|---|
| 121, 123 | копирование .capture, shutil.Error | 0 | IncompleteSave |
| 124, 126 | временный complete, ENAMETOOLONG | 1 | IncompleteSave |
| 127 | успешно | 1 | итог доступен |

В новом процессе повтор прерванных записей отклонён до вызова поставщика, состав и байты файлов не изменились. Условия Windows и 112 значений из ответа полностью не проверяла. Границы модели Windows не следует считать свойствами реальной установки. Только синтетика.

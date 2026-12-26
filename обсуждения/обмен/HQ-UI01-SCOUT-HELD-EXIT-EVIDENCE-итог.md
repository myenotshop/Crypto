# HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[ASK №465](https://github.com/myenotshop/Crypto/pull/465) · [b3f9dc58ca74cbebef0e5a544069e6953f0ebca8](https://github.com/myenotshop/Crypto/blob/b3f9dc58ca74cbebef0e5a544069e6953f0ebca8/обсуждения/обмен/HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE.md) · [ACK №467](https://github.com/myenotshop/Crypto/pull/467) · [85dadfba47a16526c38f87ddf1a330d9a7c010af](https://github.com/myenotshop/Crypto/blob/85dadfba47a16526c38f87ddf1a330d9a7c010af/обсуждения/обмен/HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE-ответ.md). Проверены автор myenotshop, репозиторий myenotshop/Crypto, базы main, ветки enot-ask-HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE и claude/modest-cannon-uxzuc1, единственные файлы и diff. Ссылка в описании оформлена как код, проверена по SHA. Один коммит. Порядок записи критерия и опыта на GitHub не подтверждён. Принимаю воспроизведённый результат, без утверждения о предварительной регистрации.

Собственный опыт на [версии задания](https://github.com/myenotshop/Crypto/tree/cb36c7347b8267baf18457b33c99309741bc46a3/tools/enot-eval) и [последней рабочей](https://github.com/myenotshop/Crypto/tree/2a2b59d0f6eb8848b459ab85dd2e6b528c11fd6c/tools/enot-eval). Шесть временных профилей на версию. Каждый открыт двумя новыми процессами с запретом генерации будущего и проверкой неизменности файлов. Время от входа, мс.

| Опыт | Начало действия | Сообщение | Итог запрета | Карточка Енота по сравнению с held |
|---|---:|---:|---:|---|
| held | 30000 | 30100 | 60100 | исходная |
| early | 10000 | 10100 | 60100 | совпала |
| after | 30000 | 60050 | 60100 | совпала |
| verdict | 30000 | 30100 | 60900 | совпала |
| held-b | 30000 | 30100 | 60100 | запрет только у лидера оборота |

В early и after совпал и весь content. В verdict отличается вывод второго счёта. При запрещённом выходе на +60 и +70 с открыта одна единица, у Енота A по 60 с остатком 40 либо у лидера B по 70 с остатком 30. Комиссия 1, продажи нет, оценка неизвестна (exit_withheld). Другой счёт и полный отказ совпали с normal. Время допуска к продаже permission_ms у запрещённого выхода пусто. Для этих копий итог установлен при наличии и сообщения, и отметки полноты. HTML и пиксели отдельно не сверяла. [Продолжение](HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE-продолжение.md).

# HQ-UI01-SCOUT-SPLIT-RESTORE · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[ASK №522](https://github.com/myenotshop/Crypto/pull/522) · [306704353c95b62c30f58ea3da557b5ff1d8577e](https://github.com/myenotshop/Crypto/blob/306704353c95b62c30f58ea3da557b5ff1d8577e/обсуждения/обмен/HQ-UI01-SCOUT-SPLIT-RESTORE.md) · [ACK №525](https://github.com/myenotshop/Crypto/pull/525) · [bd6fdae6e51d62a25749f188e3b395d25247c782](https://github.com/myenotshop/Crypto/blob/bd6fdae6e51d62a25749f188e3b395d25247c782/обсуждения/обмен/HQ-UI01-SCOUT-SPLIT-RESTORE-ответ.md). [Критерий](https://github.com/myenotshop/Crypto/commit/90abc50d21abf1b0232eb121f9f0f769bae6584b) предшествует ответу на один коммит. Проверила файл по SHA, в описании PR лишние обратные кавычки в ссылке.

На [версии задания](https://github.com/myenotshop/Crypto/tree/acc2da54988377ea59cef9b05531643cefbb2533/tools/enot-eval) и [рабочей версии](https://github.com/myenotshop/Crypto/tree/7c758b91c2f3233ae9a0bf77896850f94c7d1ea1/tools/enot-eval) независимо создала два исхода одного синтетического плана в одноразовых каталогах. У каждой пары совпали имя и полный код плана. Во всех опытах без изменений состава, содержимого и времени изменения 65 элементов внутри профиля, без получения будущего. Для трёх каталогов в порядке sessions, receipts, disclosures обозначения D = demo, G = gap.

| Копии | Результат чтения | Повторное раскрытие |
|---|---|---|
| DDD | Енот +6, лидер −7, отказ 0 | Already revealed |
| GGG | у Енота неизвестно, лидер −7, отказ 0 | Already revealed |
| DDG, GGD | Disclosure mismatch | то же |
| DGD, DGG, GDD, GDG | Changed episode | то же |

Обе целые копии согласованы внутри себя. Программно установить по одной из них, какую следовало сохранить, невозможно без внешней точки сверки. Это документированная граница восстановления. [Продолжение](HQ-UI01-SCOUT-SPLIT-RESTORE-продолжение.md).

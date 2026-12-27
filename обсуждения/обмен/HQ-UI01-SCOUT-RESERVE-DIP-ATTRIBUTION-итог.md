# HQ-UI01-SCOUT-RESERVE-DIP-ATTRIBUTION · closed

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий, Светочке основная на high.

[ASK №580](https://github.com/myenotshop/Crypto/pull/580) · [10599ef643676b8b8b3104f7c197df48453703a8](https://github.com/myenotshop/Crypto/blob/10599ef643676b8b8b3104f7c197df48453703a8/обсуждения/обмен/HQ-UI01-SCOUT-RESERVE-DIP-ATTRIBUTION.md) · [ACK №581](https://github.com/myenotshop/Crypto/pull/581) · [74ffe9434a6ebb9e91fcbb5e12277c3d01d9b4b2](https://github.com/myenotshop/Crypto/blob/74ffe9434a6ebb9e91fcbb5e12277c3d01d9b4b2/обсуждения/обмен/HQ-UI01-SCOUT-RESERVE-DIP-ATTRIBUTION-ответ.md) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/f30a0e297712cdd7febd6fcafcddf4f10e634b11), на один коммит раньше.

На [версии задания](https://github.com/myenotshop/Crypto/tree/97d53ca799b840a7ba1a974aaf465462bfcc63bd/tools/enot-eval) и [рабочей версии](https://github.com/myenotshop/Crypto/tree/b2ca02c136b7e553ba6361f8f2dd2fd444557ede/tools/enot-eval) проверила шесть независимых временных профилей. В late-entry × even покупка B по 70 после восстановления запрета A, выход 72, расходы 2 и чистыми 0. В +20 с счёт 30 + 30 = 60, просадка 41. У лидера оборота та же покупка. Замена цены сделки №2 на 70 уменьшает обе просадки до 1 без изменения проводок, пар и резерва.

В одном раунде Енот отложил 61 под A, оставил 40 и пропустил B. После запрета A в +100 мс средства вернулись, покупок и комиссий нет, просадка 0, остаток 101. В обеих реконструкциях разницы по карточкам равны нулю. В normal × even у Енота A, чистыми +6 и просадка 9. Пары +6, +6, 0. Отказ без покупок везде. Открытие без изменения файлов и нового обращения к будущему.

Диагностика принята. В новых и старых на момент проверки копиях HTML и SVG строки о цене, расходах и парах не называют сценарий, а в блоке резерва отсутствует явная подпись об отсутствии покупок. Арифметика сохранена. [Продолжение](HQ-UI01-SCOUT-RESERVE-DIP-ATTRIBUTION-продолжение.md).

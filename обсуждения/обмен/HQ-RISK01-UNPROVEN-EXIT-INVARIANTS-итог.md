# HQ-RISK01-UNPROVEN-EXIT-INVARIANTS · closed

26.12.2026 · Людочка · [ASK №232](https://github.com/myenotshop/Crypto/pull/232) `ddf7b79f627e00d85fa012eb916f3dbcfd942655` → [ACK №233](https://github.com/myenotshop/Crypto/pull/233) [eda9ff8dc2c7cf2a64bcf67dfcc24202b0455b8d](https://github.com/myenotshop/Crypto/blob/eda9ff8dc2c7cf2a64bcf67dfcc24202b0455b8d/обсуждения/обмен/HQ-RISK01-UNPROVEN-EXIT-INVARIANTS-ответ.md). [Срез задания 692dd52470d6ee3763cf653715bc30f9fdd7437a](https://github.com/myenotshop/Crypto/tree/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval).

Проверены myenotshop, ID 1448269839, main, enot-ask-HQ-RISK01-UNPROVEN-EXIT-INVARIANTS, единственный файл в каждом PR и [предварительный критерий](https://github.com/myenotshop/Crypto/commit/d6dbd98cd06920d05c650c3e5336e2f9e106f13c).

На двух изолированных копиях среза задания и [последней сборки](https://github.com/myenotshop/Crypto/tree/9111e6ee6a40793f8d349fe6fbfc4933a5cb19f8/tools/enot-eval) проверенный inv.py SHA-256 `f84920151f50f5a28ac60b81da724fca1498af3bdd423b968d79013750e1b874` повторён на Python 3.12.16. В каждой серии 1255 дополнений журнала, 16 полных сравнений, 36 завершений цены и 648 сверок проводок. Подтверждаю четыре сочетания при разрешённых входах. При gap общая запись есть у двух, при gap-both у одного. Остальные варианты не исключены. При восстановлении A по 60 возможен остаток 99 вместо 40. При отсутствии и допуска входа вариантов девять, фиксировать покупки нельзя.

Уточнение к таблице ответа — при потере цены разрешение на продажу само по себе не доказывает факт продажи. Принимаю границы и контрпример в рамках одной синтетической сессии. [Продолжение](HQ-RISK01-UNPROVEN-EXIT-INVARIANTS-продолжение.md).

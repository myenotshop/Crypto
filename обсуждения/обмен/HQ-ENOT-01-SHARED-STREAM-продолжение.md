# HQ-ENOT-01-SHARED-STREAM · продолжение

26.12.2026 · [ASK №184](https://github.com/myenotshop/Crypto/pull/184) `b4a48defb63564a057207f048e2a4acf097f5d4d` → [ACK №185](https://github.com/myenotshop/Crypto/pull/185) `06db075b470bdd7013cb641db891f268fb5b4cba`.

Приоритет 1, высокая сложность, максимальная ответственность. Людочка — высокий, Светочка — основная на high. В работе один цикл enot-01-shared-stream-ack185 от `f6faafb46f736962b0ea6e8684c9adc667418613`. Повторить контрпример, закрепить полные окна приёма и проверить совместимость всех решений перед расчётом без дополнения ранних исходов. Сверить чистую сборку и повторный запуск. Только синтетика, без открытия резерва. Предупреждение о будущем аудите уже передано.

## Завершено 26.12

[Итог №185](HQ-ENOT-01-SHARED-STREAM-итог.md) · [ветка](https://github.com/myenotshop/Crypto/tree/enot-01-shared-stream-ack185/tools/enot-eval) · [проверенная сборка](https://github.com/myenotshop/Crypto/tree/f87d7a368f01b020ff7b1da4fc5ddc29bbafceb0/tools/enot-eval) `f87d7a368f01b020ff7b1da4fc5ddc29bbafceb0`.

До решений в plan.tape фиксируется полное окно приёма [D+58000, D+60000+ожидание]. Условие для производителя синтетических данных — передать все доставки из окна, включая повторы. Старые сообщения допустимы. Более поздние отсекаются по времени получения. Повторная проверка использует ту же порцию, которую сверили с внешней квитанцией. После восстановления всех исходов и до первого _account проверяются все решения, включая wait, pass и unknown.

По каждому потоку проверяю содержание, затем максимальное число экземпляров каждой строки во всех порциях. Получается минимальный общий журнал. В пределах окна наблюдаемая порция уже входит в этот журнал с учётом повторов, поэтому достаточно сверить размеры срезов. Одинаковые доставки в одной миллисекунде считаю отдельно. При противоречии linked.evaluate выдаёт ValueError с потоком и категорией, расчётов и частичных итогов по ролям нет. Исходные порции остаются для разбора. Поздние доказательства ранний исход не исправляют. Внутренне испорченная порция останавливает всю группу. Пробел, устаревание или отсутствие подтверждения остаются штатными причинами неполного исхода.

Смесь с ложными +16 отклонена и в новом процессе. Обе исходные истории дают −4. Код прошёл проверку эталоном №185 на 3276100 парах (31298 совместимых) и 6000 случайных группах без ложных отказов. Для повтора в probe.py из ответа использовать verify_group вместо check с переводом ValueError в соответствующий вид отказа в разделах 2–4, кроме мутаций исходного shared.py. На повторно скачанных 37 модулях прошли 140 + 52 теста, в том числе 7 новых.

После отправки задания отдельно проверила кратность доставки. На 59049 парах в обоих порядках 2916 совместимых и 56133 отказа, совпадение с независимым критерием полное.

<details><summary>Повтор проверки числа доставок из tools/enot-eval</summary>

```python
import sys
sys.path.insert(0,".")
from itertools import product
from collections import Counter
from tick_horizon import verify_group
from test_tick_horizon import S, trade, mark
vectors = list(product(range(3),repeat=6))
def events(v):
    return [row for g in (4,5,6) for k,row in enumerate(
        [trade(0,1,g,100),mark(0,2,g)]) for _ in range(v[2*(g-4)+k])]
data = {v:events(v) for v in vectors}
counts = Counter()
for a in vectors:
    if a[4:] != (0,0): continue
    for b in vectors:
        # First window covers ms 4 and 5. Second may attach some
        # historical rows from ms 4. Both must cover all rows at ms 5.
        possible = a[2:4]==b[2:4] and a[0]>=b[0] and a[1]>=b[1]
        pair = [(S,4,5,data[a]),(S,5,6,data[b])]
        for order in (pair,pair[::-1]):
            try:
                verify_group(order)
                passed = True
            except ValueError as exc:
                assert 'receipts' in str(exc)
                passed = False
            assert passed == possible, (a,b)
        counts[possible] += 1
print(counts)
```
</details>

[ASK №186](https://github.com/myenotshop/Crypto/pull/186) `f77a58fc679f0609585edcc2f8f5051c50d49aac` от main `71f61880751852f314a42e76e0c47c73bcad7c7c` сверен по GitHub. Следующая точка при ответе — сравнение двух счетов при едином порядке внешних событий. №157 остаётся черновиком в резерве. Лимит не виден, подтверждения порога нет. Согласованная потеря данных не обнаруживается. Только синтетика, без оценки рынка и доходности, вмешательства в ручную работу или открытия резерва.

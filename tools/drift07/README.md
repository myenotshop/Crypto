# DRIFT07

Независимый вариант по HQ-BRAIN-07-DRIFT-CONTROL. План и критерии: [PLAN.md](PLAN.md), результат: [RESULTS.md](RESULTS.md). Стандартная библиотека Python 3.11+, без сети. Контроль берёт `vote` и `assess` из `../hyp01`.

```
python3 -B test_drift07.py ПУТЬ/path6h.py     # ядро SCR-005, blob 302ab2a4; без пути один тест пропускается
python3 -B lab07.py tune                      # выбор порогов, seed 1000-1039
python3 -B lab07.py check > results.json      # проверка, seed 7000-7199
python3 -B explore07.py fail                  # примеры, где метод ошибается
python3 -B explore07.py after                 # разбор после проверки
```

## Слепая сверка на общем потоке
```
python3 -B drift07.py < поток.jsonl > карточки.jsonl
python3 -B lab07.py score истина.jsonl карточки.jsonl
```
Поток, строки по времени (мс): `{"op":"decide","id":"e1","context":"high","at":0,"due":900000}` и `{"op":"outcome","id":"e1","received":900000,"y":1}`. Потерянный исход просто не приходит. Истина отдельно: `{"id":"e1","y":1}`, движок её не видит.
Карточка: `answer` 1/0/null (отказ), `confidence` в тысячных, `why`, `segment` — эпизод последней тревоги. Подсчёту нужны только `id`, `answer`, `confidence`, поэтому он принимает карточки любого метода.
Готовый поток: `python3 -B lab07.py stream flip 7000 > поток.jsonl 2> истина.jsonl`.

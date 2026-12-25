# Приёмка копии журнала enot-paper 1.0

Схема взята из `524e8fc991a2d1fdf8ef41ced52120bb9d75a7b4`, `tools/paper-vps/paper.py`. Другую схему скрипт не принимает (код 2).

`python3 -I audit.py COPY.sqlite --now <мс UTC снятия копии> --previous <прошлая копия>`

Код 0: нарушений нет. 1: есть нарушения. 2: копия не читается.
При любом нарушении, а также при `WAL_ABSENT` и `WAL_TORN`, поля `closed_valid`, `net_mean`, `groups`, `timing` равны null, причины в `withheld`. При сомнении только в WAL код остаётся 0, поэтому смотреть и на `withheld`.
Копию снимать через SQLite backup API.

`timing.on_boundary`: задержка съёма после границы свечи. `timing.after_pause`: догрузка, длина паузы в минутах отдельно.

Тесты: `python3 -B test_audit.py`. С настоящим кодом записи: `PAPER_PY=/путь/paper.py python3 -B test_audit.py`. Python 3.11+, только stdlib, без сети.

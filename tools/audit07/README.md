# AUDIT07 — случайная сверка пропавших исходов
Только синтетика, без сети. План — `PLAN.md`, правило — `audit07.py`, стенд — `lab07a.py`, генератор Людочки — `compare.py`.

Из корня репозитория, коммиты получить заранее через `git fetch origin <SHA>`:
```
mkdir -p /tmp/pins
git archive 76fb9d3708cd2c2c099bdb39934f6635fc76df18 tools/slow07 | tar -x -C /tmp/pins
git archive 83367e25e571afa2aea23638668312c5728dd6c1 tools/frozen07 | tar -x -C /tmp/pins
git archive 213e081124259f464fe5fd9f5257b8e6dd94545a tools/brain07_budget | tar -x -C /tmp/pins
cd tools/audit07
python3 -B test_audit07.py /tmp/pins
python3 -B mutate.py /tmp/pins
python3 -B lab07a.py /tmp/pins | cmp - results.json
python3 -B compare.py /tmp/pins | cmp - compare.json
```
Полный `lab07a.py` идёт около 13 минут на 4 ядрах, `compare.py` — 2 минуты. Быстрая сверка части строк (около 2 минут):
```
python3 -B repeat.py /tmp/pins results.json .
```

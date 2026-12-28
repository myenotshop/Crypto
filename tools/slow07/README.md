# SLOW07 — замороженное утверждение при скрытых ошибках
Только синтетика, без сети. План — `PLAN.md`, правило — `slow07.py`, пороги — `calibration.json`, проверка — `results.json`, генератор Людочки — `compare.json`, вывод — `RESULTS.md`.

Воспроизведение из корня репозитория (оба коммита получить заранее через `git fetch origin <SHA>`):
```
mkdir -p /tmp/pins
git archive 83367e25e571afa2aea23638668312c5728dd6c1 tools/frozen07 | tar -x -C /tmp/pins
git archive 213e081124259f464fe5fd9f5257b8e6dd94545a tools/brain07_budget | tar -x -C /tmp/pins
cd tools/slow07
python3 -B test_slow07.py /tmp/pins                            # 2 с
python3 -B mutate.py /tmp/pins                                 # 15 с
python3 -B calibrate.py | cmp - calibration.json               # 10 с
python3 -B compare.py /tmp/pins | cmp - compare.json           # около 2 мин на 4 ядрах
python3 -B lab07s.py /tmp/pins | cmp - results.json            # около 5 мин на 4 ядрах
```

# FROZEN07 — проверка ранее записанного утверждения
Только синтетика. План и критерии — `PLAN.md`, выбор порогов — `tuning.json`, проверка — `results.json`, вывод — `RESULTS.md`.

Воспроизведение без сети, из корня репозитория (нужны три коммита, полученные заранее через `git fetch origin <SHA>`):
```
mkdir -p /tmp/pins
git archive 57fcabc7321404bb05492ea030a7fb60210ec561 tools/hyp01 | tar -x -C /tmp/pins
git archive ba588c88ae2bc07b9832f408fe3773ad3c0d0236 tools/drift07 | tar -x -C /tmp/pins
git archive e59cfeaa4dfad5a794b4547e30eaa5356122be32 tools/brain07_common | tar -x -C /tmp/pins
cd tools/frozen07
python3 -B test_frozen07.py /tmp/pins
python3 -B lab07f.py /tmp/pins check | cmp - results.json
python3 -B lab07f.py /tmp/pins tune | cmp - tuning.json
```
V2 и DRIFT07 берутся из этих архивов без правок. V2 работает через адаптер `Prefix` из общего протокола.

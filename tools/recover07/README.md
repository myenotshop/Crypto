# RECOVER07
Опыт для [ASK №1147](https://github.com/myenotshop/Crypto/pull/1147): когда после сигнала AUDIT07 можно вернуть уверенность. Только синтетика, без допуска к продукту и торговле. Правило и критерии — [PLAN.md](PLAN.md).

- `recover07.py` — gate и журнал сигналов. `lab07r.py` — стенд. `test_recover07.py` — 27 тестов. `mutate.py` — 20 намеренных поломок.
- Нужны закреплённые `tools/slow07` из `76fb9d3708cd2c2c099bdb39934f6635fc76df18` и `tools/audit07` из `38d2af4b7ec81cc73c565d9f8c4cd49d7a480893`, без правок.

Результат: R4 и R6а провалены, правило после прогона не менялось. `results.json` SHA-256 `5b1f8fc0f42bfdb207ffaf17e4ed46338501cb76752b2a7a226af678301c04ac`. `check.py` и `fair.py` написаны после прогона, только для сверки.

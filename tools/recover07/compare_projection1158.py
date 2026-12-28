"""Regression of old/new projection using deterministic, new synthetic journals."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from durable1150 import DurableJournal
from recover07 import TICKS
from old_claim import historical_claim as original
from claim1153 import historical_claim as modified
from card1157 import issue_card, read_history

rng = Random(1158)
total = 0
with TemporaryDirectory() as tmp:
    for n in range(24):
        j = DurableJournal.create(Path(tmp) / f"{n}.sqlite")
        times = tuple((5*i, 5*i+2) for i in range(1, TICKS+1))
        guess = n % 2
        g = j.register(dict(why="weakened", at=0, claim=f"fixture-{n}"), 600 + 10*n,
                       guess, times)
        for i in range(TICKS):
            if i and rng.random() < .85:
                j.observe(g, *times[i-1], guess if rng.random() < (n%5)/4 else 1-guess)
            if j.advance(g, i)["receipt"]["card"]["state"] != "waiting":
                break
        for tick in [0, 1, 5, 6, 50, 125, 250, 377, 550, 600]:
            old, new = original(j, g, tick), modified(j, g, tick)
            b, pin = issue_card(j.path, g, tick)
            assert old == new == read_history(j.path, b, gate=g, revision=pin, as_of=tick).claim
            total += 1
print(f"{total} equal historical projections and read-back cards across 24 journals")

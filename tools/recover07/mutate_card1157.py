"""python3 -B mutate_card1157.py   Each deliberate defect must be caught by test_card1157.py."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
MUTANTS = {
    "accept any card": ("    if card != expected:\n", "    if False:\n"),
    "compare parsed, not bytes": ("    if card != expected:\n", "    if json.loads(card) != json.loads(expected):\n"),
    "revision defaults to card": ('        raise Refused("no_trusted_revision")',
                                  '        revision = Revision(*[json.loads(card)["source"][k] for k in ("events", "tip")])'),
    "ignore tip": ('rows[revision.events - 1][3] != revision.tip', 'False'),
    "ignore newer journal": ("    if newer and not superseded_ok:", "    if False:"),
    "ignore filled slice": ("    if any(card.at <= as_of for card in gate_object.cards[kept:]):", "    if False:"),
    "slice edge": ("if any(card.at <= as_of", "if any(card.at < as_of"),
    "hide newer events": ("return History(claim, revision, newer)", "return History(claim, revision, 0)"),
    "skip replay tail": ("_, gates, _, _, _ = journal._replay(db)",
                         "gates = {}; from recover07 import Journal; k = Journal(); c = {}\n"
                         "            for o, d in db.execute('SELECT op,data FROM events ORDER BY seq').fetchall():\n"
                         "                journal._execute(k, gates, c, o, json.loads(d))"),
    "skip journal version": ('!= [(VERSION,)]:', '== []:'),
    "gate absent in revision": ('    if not any(op == "register"', '    if False and not any(op == "register"'),
    "return the card": ("return History(claim,", 'return History(json.loads(card)["claim"] | {"admission": True},'),
    "truthy history": ('        raise TypeError("history is not a permission")', "        return True"),
    "bool as tick": ("type(as_of) is not int", "not isinstance(as_of, int)"),
    "before signal": ('    if as_of < json.loads(gate_object.passport)[0]["at"]:', "    if False:"),
    "locked is corrupt": ("sqlite3.SQLITE_BUSY, ", ""),
}
source = (HERE / "card1157.py").read_text(encoding="utf-8")


def survives(item):
    name, (old, new) = item
    assert source.count(old) == 1, name
    with tempfile.TemporaryDirectory() as temp:
        for file in ("claim1153.py", "durable1150.py", "recover07.py", "test_card1157.py"):
            shutil.copy(HERE / file, temp)
        (Path(temp) / "card1157.py").write_text(source.replace(old, new), encoding="utf-8")
        run = subprocess.run([sys.executable, "-B", "test_card1157.py"], cwd=temp, capture_output=True, text=True)
    caught = run.returncode != 0 and "Ran 16 tests" in run.stderr
    print("caught  " if caught else "SURVIVED", name, "|", run.stderr.strip().splitlines()[-1])
    return not caught


with ThreadPoolExecutor(os.cpu_count()) as pool:        # each mutant has its own directory
    survived = [name for name, alive in zip(MUTANTS, pool.map(survives, MUTANTS.items())) if alive]
print(len(MUTANTS) - len(survived), "of", len(MUTANTS))
sys.exit(bool(survived))

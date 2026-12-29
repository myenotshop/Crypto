"""One generated case1. No user paths. Stop before the artificial future."""
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated or len(sys.argv) != 1:
        raise SystemExit("Нужен запуск python -I -B disclosure_demo.py без параметров")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import shutil
from unittest.mock import patch

import disclosure_compare as comparison
import disclosure_history as history
import plan_checkpoint as checkpoint
import test_reply_transition as demo


class StopBeforeFuture(Exception):
    pass


def run():
    x = demo.Transition()
    x.setUp()
    try:
        x.capture()
        root = x.store.home
        early = x.early, x.name, x.token
        code, text = checkpoint.inspect(root, *early)
        receipt = demo.app.digest((x.store.paths(x.name)[1] / "plan").read_bytes())
        demo.app.require(code == 0 and text.endswith(receipt), "No initial checkpoint")
        copy = x.top / "previous"
        shutil.copytree(root, copy)
        with patch.object(demo.app.case, "reveal", side_effect=StopBeforeFuture) as future:
            try:
                x.store.reveal(x.name)
            except StopBeforeFuture:
                pass
            future.assert_called_once()
        before = demo.app.inventory(x.top)
        demo.app.require(checkpoint.inspect(root, *early, receipt)[0] == 2, "Open checkpoint")
        demo.app.require(checkpoint.inspect(copy, *early, receipt)[0] == 0, "Lost checkpoint")
        code, original = history.inspect(root, *early, receipt)
        mismatch, summary = comparison.compare(root, copy, *early, receipt)
        demo.app.require(code == 0 and demo.REASON in original and mismatch == 3
                         and demo.app.inventory(x.top) == before, "Unexpected comparison")
        return summary + "\n\n" + original
    finally:
        x.doCleanups()


if __name__ == "__main__":
    print(run())

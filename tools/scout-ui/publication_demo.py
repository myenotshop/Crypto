"""python -I -B publication_demo.py — one disposable synthetic episode only."""
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated or len(sys.argv) != 1:
        raise SystemExit("Нужен запуск python -I -B publication_demo.py без параметров")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import shutil
from unittest.mock import patch

import plan_checkpoint as checkpoint
import publishing_reply as publishing
import test_reply_transition as demo


def run():
    example = demo.Transition()
    example.setUp()
    try:
        draft = example.top / "draft"
        publish = demo.app._publish_receipt

        def capture(path, raw):
            if path.name == "plan":
                shutil.copytree(example.store.home, draft)
            publish(path, raw)

        with patch.object(demo.app, "_publish_receipt", capture):
            example.capture()
        args = example.early, example.name, example.token
        registered = example.store.home
        seal = example.store.paths(example.name)[1] / "plan"
        early_code, early = publishing.inspect(draft, *args)
        plan_code, plan = checkpoint.inspect(registered, *args)
        demo.app.require(early_code == plan_code == 0, "Unexpected publication")
        receipt = demo.app.digest(seal.read_bytes())
        demo.app.require(plan.endswith(receipt), "Wrong plan")
        # The retained draft has no external receipt and is otherwise identical.
        # Even knowledge of the later receipt must not promote it to a plan.
        code, missing = checkpoint.inspect(draft, *args, prior=receipt)
        demo.app.require(code == 2 and "совпадают" in missing and demo.REASON not in missing,
                         "Unexpected recovery")
        return (f"1. Копия перед публикацией\n{early}\n\n"
                f"2. После записи квитанции\n{plan}\n\n"
                f"3. Проверка первой копии по отпечатку из второй\n{missing}\n"
                "Совпадение не доказывает, что в первой копии когда-либо была квитанция.")
    finally:
        example.doCleanups()


if __name__ == "__main__":
    print(run())

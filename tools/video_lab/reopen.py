"""Verify the whole local pair, then open only the chosen side. No transfer."""
import os

from media import IntakeError, fingerprint
from own import Cancelled, Dialogs, pick, required
from verify import verify


def reopen(ui, launch):
    receipt = pick(ui, "Своя квитанция из папки ready", "receipt.json", (".json",))
    if receipt.name != "receipt.json" or receipt.parent.name != "ready":
        raise IntakeError("Выберите receipt.json из готовой папки ready.")
    movie = pick(ui, "Исходное видео для сверки обеих копий", "*.mp4 *.webm")
    side = required(ui.choice("Открыть после проверки", {"A": "Копия A", "B": "Копия B"}))
    if side not in ("A", "B"):
        raise Cancelled
    ready = receipt.parent
    stamp = fingerprint(receipt)
    count = verify(ready, movie)
    if fingerprint(receipt) != stamp:
        raise IntakeError("Квитанция изменилась.")
    page = ready / side / "index.html"
    ui.info(f"В A и B совпало по {count} файлов. Откроется {side}.\n{page}\n"
            "Сохраните свои отметки отдельно. Ничего не отправлено.")
    launch(str(page))
    return page


if __name__ == "__main__":
    try:
        reopen(Dialogs(), os.startfile)
    except Cancelled:
        print("Отменено.")
    except (Exception, KeyboardInterrupt):
        print("Открытие прервано. Проверьте исходник, обе копии, квитанцию и браузер. "
              "При сомнениях повторите подготовку через Own.cmd.")
        raise SystemExit(2)

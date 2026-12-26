"""Verify a pair or a detached copy before opening. No transfer."""
import os

from media import IntakeError, fingerprint
from own import Cancelled, Dialogs, pick, required
from verify import verify, verify_single


def reopen(ui, launch):
    receipt = pick(ui, "Квитанция из ready или single", "receipt.json", (".json",))
    root = receipt.parent
    if receipt.name != "receipt.json" or root.name not in ("ready","single"):
        raise IntakeError("Выберите receipt.json из папки ready или single.")
    stamp = fingerprint(receipt)
    if root.name == "single":
        trusted = required(ui.stamp()).strip().lower()
        side,count = verify_single(root,trusted)
        message = f"Копия {side} совпала с доверенной квитанцией. Файлов — {count}."
    else:
        movie = pick(ui, "Исходное видео для сверки обеих копий", "*.mp4 *.webm")
        side = required(ui.choice("Открыть после проверки", {"A": "Копия A", "B": "Копия B"}))
        if side not in ("A", "B"):
            raise Cancelled
        if not ui.confirm("SHA256 квитанции\n" + stamp +
                          "\nСовпадает с сохранённым при подготовке? При сомнениях отмените."):
            raise Cancelled
        count = verify(root, movie)
        message = f"В A и B совпало по {count} файлов."
    if fingerprint(receipt) != stamp:
        raise IntakeError("Квитанция изменилась.")
    page = root / side / "index.html"
    launch(str(page))
    ui.info(f"{message} Открытие {side}.\n{page}\n"
            "Сохраните свои отметки отдельно. Ничего не отправлено.")
    return page


if __name__ == "__main__":
    try:
        reopen(Dialogs(), os.startfile)
    except Cancelled:
        print("Отменено.")
    except (Exception, KeyboardInterrupt):
        print("Открытие прервано. Проверьте состав папки, исходник для пары, квитанцию, её SHA256 и браузер. "
              "При сомнениях повторите подготовку через Own.cmd.")
        raise SystemExit(2)

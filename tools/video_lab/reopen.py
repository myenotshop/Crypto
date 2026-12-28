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
        tsv = None
        if (root/"A/speech/source.tsv").is_file() or (root/"B/speech/source.tsv").is_file():
            mode = required(ui.choice("С чем сверить текст?", {
                "external": "С исходным TSV и квитанцией",
                "internal": "Только с копиями и квитанцией (без исходного TSV)"}))
            if mode == "external":
                tsv = pick(ui, "Исходный TSV вне папки копий", "*.tsv", (".tsv",))
                if root in tsv.parents:
                    raise IntakeError("Выберите внешний исходник TSV.")
            elif mode != "internal":
                raise Cancelled
        count = verify(root, movie, tsv)
        message = f"В A и B совпало по {count} файлов."
        if tsv:
            message += " Сверено с внешним TSV."
        elif (root/"A/speech/source.tsv").is_file():
            message += " Без внешнего TSV."
    if (root/side/"speech/source.srt").is_file():
        message += " Сверено внутри пакета. Новый внешний эталон SRT не вводился. Полнота речи не проверена."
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
    except IntakeError as error:
        print("Открытие прервано.", error)
        raise SystemExit(2)
    except (Exception, KeyboardInterrupt):
        print("Открытие прервано. Проверьте состав папки, исходник для пары, квитанцию, её SHA256 и браузер. "
              "При сомнениях повторите подготовку через Own.cmd.")
        raise SystemExit(2)

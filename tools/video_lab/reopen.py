"""Verify a pair or a detached copy before opening. No transfer."""
import os

from media import IntakeError, fingerprint
from own import Cancelled, Dialogs, pick, required, srt_status
from verify import PAIR_NOTE, receipt_status, tsv_status, verify, verify_single


def late_srt(ui, root):
    if not any((root/side/"speech/source.srt").is_file() for side in ("A", "B")):
        return {}, ""
    digest, count = ui.reference("SRT")
    ref = (dict(reference_sha256=digest, expected_count=count)
           if digest is not None or count is not None else None)
    return dict(srt_sha256=digest, srt_count=count), srt_status(ref)


def references(ui, root, original=None):
    options, status = late_srt(ui, root)
    if status:
        status = "При этом открытии SRT проверен внутри пакета. " + status
    if any((root/side/"speech/source.tsv").is_file() for side in ("A", "B")):
        digest, count = ui.reference("TSV")
        options.update(tsv_sha256=digest, tsv_count=count)
        status = (status + " " + tsv_status(digest, count, original)).strip()
    return options, status


def reopen(ui, launch):
    receipt = pick(ui, "Квитанция из ready или single", "receipt.json", (".json",))
    root = receipt.parent
    if receipt.name != "receipt.json" or root.name not in ("ready","single"):
        raise IntakeError("Выберите receipt.json из папки ready или single.")
    stamp = fingerprint(receipt)
    if root.name == "single":
        trusted = required(ui.stamp()).strip().lower()
        if trusted != stamp:
            raise IntakeError("untrusted_receipt")
        options, status = references(ui, root)
        side, count = verify_single(root, trusted, **options)
        message = f"Копия {side} совпала с доверенной квитанцией. Файлов — {count}."
    else:
        movie = pick(ui, "Исходное видео вне папки копий", "*.mp4 *.webm")
        side = required(ui.choice("Открыть после проверки", {"A": "Копия A", "B": "Копия B"}))
        if side not in ("A", "B"):
            raise Cancelled
        trust = required(ui.choice("Есть отдельно сохранённый SHA256 квитанции этой подготовки?", {
            "pin": "Ввести сохранённую сумму из EnotVideoPins или от владельца",
            "legacy": "Эталона нет — только внутренняя проверка и сверка с исходником"}))
        if trust == "pin":
            trusted = required(ui.stamp())
        elif trust == "legacy" and ui.confirm(
                "Квитанция не сверена с эталоном. Другая подготовка того же урока может пройти "
                "проверку. Открывайте только свои материалы. Продолжить без эталона?"):
            trusted = None
        else:
            raise Cancelled
        tsv = None
        if (root/"A/speech/source.tsv").is_file() or (root/"B/speech/source.tsv").is_file():
            mode = required(ui.choice("С чем сверить текст?", {
                "external": "С исходным TSV и квитанцией",
                "internal": "Без исходного TSV (можно задать SHA256 и число строк)"}))
            if mode == "external":
                tsv = pick(ui, "Исходный TSV вне папки копий", "*.tsv", (".tsv",))
            elif mode != "internal":
                raise Cancelled
        options, status = references(ui, root, tsv)
        count = verify(root, movie, tsv, trusted=trusted, **options)
        message = receipt_status(stamp, trusted is not None) + f"\nВ A и B совпало по {count} файлов. {PAIR_NOTE}"
        if not tsv and (root/"A/speech/source.tsv").is_file():
            message += " Без внешнего TSV."
    if status:
        message += " " + status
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
        message = {"untrusted_receipt": "Проверьте сохранённый SHA256 квитанции.",
                   "changed_receipt": "Квитанция изменилась."}.get(str(error), str(error))
        print("Открытие прервано.", message)
        raise SystemExit(2)
    except (Exception, KeyboardInterrupt):
        print("Открытие прервано. Проверьте состав папки, исходник для пары, квитанцию, её SHA256 и браузер. "
              "При сомнениях повторите подготовку через Own.cmd.")
        raise SystemExit(2)

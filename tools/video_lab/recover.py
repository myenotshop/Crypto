"""Use only a separately saved checkpoint fingerprint."""
import argparse
from pathlib import Path
import re
import sys

from media import IntakeError, fingerprint
from own import Cancelled, Dialogs, check_drive, pick, required
from review import resume
from verify import ordinary


def dialog(ui):
    point = pick(ui, "Контрольная точка recover.json", "*.json", (".json",))
    stamp = pick(ui, "Отдельная сумма из EnotVideoPins", "*.sha256", (".sha256",))
    if stamp.is_relative_to(point.parent) or stamp.stat().st_size > 66:
        raise IntakeError("untrusted_checkpoint")
    ordinary(stamp)
    pin = stamp.read_text(encoding="ascii").strip()
    if not re.fullmatch("[a-fA-F0-9]{64}", pin):
        raise IntakeError("untrusted_checkpoint")
    movie = pick(ui, "Исходная запись", "*.mp4 *.webm")
    mode = required(ui.choice("При подготовке выбирали файл текста?",
                              {"none": "Нет", "sub": "Да, выбрать исходный SRT или TSV"}))
    sub = pick(ui, "Исходный текст", "*.srt *.tsv", (".srt", ".tsv")) if mode == "sub" else None
    if not ui.confirm("Первая программа остановлена? Сумма сохранена при подготовке? "
                      "Не вычисляйте её заново. Проверить или восстановить обе копии?"):
        raise Cancelled
    ready = resume(point, pin, movie, sub)
    ui.info(f"Обе копии сверены. Откройте через Verify.cmd.\n{ready}")
    ui.show_stamp(pin)
    return ready


def explain(error):
    reasons = {"untrusted_checkpoint": "Нужна отдельно сохранённая сумма. Не пересчитывайте её.",
               "wrong_source": "Выберите исходное видео.",
               "caption_changed": "Выберите тот же файл текста, что при подготовке.",
               "checkpoint_A_changed": "Копия A повреждена. Начните заново через Own.cmd.",
               "evidence_changed": "Журналы экрана расходятся с отчётом.",
               "unexpected_contents": "Проверьте состав папок.",
               "changed_B": "Копия B повреждена. Оставьте прежние журналы и начните заново."}
    return reasons.get(str(error), "Проверьте исходные файлы, сумму и место на локальном диске.")


if __name__ == "__main__":
    ui = None
    try:
        if len(sys.argv) == 1:
            ui = Dialogs()
            ready = dialog(ui)
        else:
            parser = argparse.ArgumentParser(description="Продолжить подготовку из проверенной копии A")
            parser.add_argument("checkpoint")
            parser.add_argument("original")
            parser.add_argument("--captions")
            parser.add_argument("--sha256", required=True)
            args = parser.parse_args()
            for name in (args.checkpoint, args.original, args.captions):
                if name:
                    check_drive(Path(name).absolute())
            ready = resume(args.checkpoint, args.sha256, args.original, args.captions)
        print("Проверены обе копии", ready)
        print("SHA256 receipt.json", fingerprint(ready / "receipt.json"))
    except Cancelled:
        print("Отменено.")
    except (Exception, KeyboardInterrupt) as error:
        message = "Восстановление не подтверждено. " + explain(error)
        print(message)
        if ui:
            ui.info(message)
        raise SystemExit(2)

"""Local recovery. Trust only a separately saved checkpoint fingerprint."""
import argparse
from pathlib import Path

from media import IntakeError, fingerprint
from own import check_drive
from review import resume


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Продолжить подготовку из проверенной копии A")
    parser.add_argument("checkpoint")
    parser.add_argument("original")
    parser.add_argument("--captions")
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        for name in (args.checkpoint, args.original, args.captions):
            if name:
                check_drive(Path(name).absolute())
        ready = resume(args.checkpoint, args.sha256, args.original, args.captions)
        print("Проверены обе копии", ready)
        print("SHA256 receipt.json", fingerprint(ready / "receipt.json"))
    except (Exception, KeyboardInterrupt) as error:
        print("Восстановление не подтверждено.",
              str(error) if isinstance(error, IntakeError) else "Проверьте файлы и место на диске.")
        raise SystemExit(2)

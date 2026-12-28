"""Offline entry point. No installations or remote services."""
import sys
from pathlib import Path

def start():
    root = Path(__file__).resolve().parent
    if sys.version_info < (3,10):
        raise RuntimeError("Нужен Python 3.10 или новее")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root))
    from manifest_check import verify_manifest
    verify_manifest(root)
    sys.path.insert(0, str(root / 'tools' / 'enot-eval'))
    import case_desktop
    case_desktop.main()

if __name__ == '__main__':
    try:
        start()
    except Exception as exc:
        if sys.platform != "win32":
            raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, "Не удалось открыть учебное окно. Извлеките весь архив в отдельную папку. Нужен Python 3.10 или новее с Tk. Можно открыть файл HTML без Python.\n\n" + type(exc).__name__ + ": " + str(exc), "Енот v0.1 «Разведчик»", 16)
        sys.exit(1)

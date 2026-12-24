"""Build the stand-alone Windows download using Python 3.11+, with no local identity files."""
from pathlib import Path
import io
import zipfile
import sys

START = r'''@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
python -I -B -c "import sys;sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if not errorlevel 1 (
  python -I -B -X utf8 "%~dp0EnotFirst.pyz"
  goto done
)
py -3 -I -B -c "import sys;sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if not errorlevel 1 (
  py -3 -I -B -X utf8 "%~dp0EnotFirst.pyz"
  goto done
)
echo Python 3.11+ required.
:done
pause
'''
NOTE = """Енот · проверка ночной копии
Распакуй ZIP в отдельную папку на настроенном ноутбуке и открой Check.cmd.
Нужны Python 3.11+, прежняя настройка EnotFlow и доступ к диску D.
Проверка через существующий профиль SSH запрашивает только время, статусы служб, отметку файла и его контрольную сумму. Новая копия не скачивается. Службы не перезапускаются.
Архив D:\\Enot-Backups\\flow.sqlite.gz временно распаковывается для сверки на ноутбуке. Нужен запас места на системном диске. Программа не отправляет отчёт автоматически.
В чат можно передать только Enot-status-*.txt. Не пересылай архив базы, служебные файлы, пароли или ключи.
При недоступном сервере отчёт по локальной копии формируется отдельно. При недоступном диске проверка сервера сохраняется. Данные относятся к последнему циклу, предыдущие снимки могут быть перезаписаны.
"""

def build(dest):
    base=Path(__file__).resolve().parent
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as app:
        app.write(base/'first.py','__main__.py')
        app.write(base/'day.py','day.py')
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        z.writestr('Check.cmd',START.replace('\n','\r\n').encode('ascii'))
        z.writestr('EnotFirst.pyz',buf.getvalue())
        z.writestr('README.txt',NOTE.encode('utf-8-sig'))


if __name__=='__main__':
    build(sys.argv[1])

"""Build a portable launcher without bundling private data or GitHub credentials."""
from pathlib import Path
import ast
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parent

HELP="""ЕНОТ   /   НАВИГАТОР ШТАБА   /   ВЕРСИЯ 2

1. Закрой вкладку прежней версии. Извлеки архив в новую папку. Дважды нажми «Енот.pyw». Откроется браузер.
   Если Windows предлагает выбрать приложение, используй «Запуск.cmd».
   Нужен обычный Python 3.9 или новее для Windows. Дополнительные пакеты не нужны.
   Установка Python при необходимости — https://www.python.org/downloads/windows/

2. Дождись зелёной отметки «Получено из GitHub». При первом запуске может потребоваться время.
   Полный режим использует GitHub CLI и учётную запись с доступом к myenotshop/Crypto.
   Если нужно, установи https://cli.github.com/ и открой PowerShell.
   Выполни gh auth login --hostname github.com --web
   Пройди вход в браузере и нажми «Обновить». Ключи в навигатор и в переписку не вводи.
   Уже настроенный Git с доступом по HTTPS подходит для основной очереди и журнала.
   В этом режиме видны совпадения файлов в ветках. Метаданные PR и авторство требуют проверки.

3. Вверху показаны проверенные примеры с датами и состояние самостоятельного обучения.
   В разделе работы команды сверяй текущий вопрос и два последних опубликованных результата.
   Номер вопроса под ответом подскажет, какой именно опыт проверяла Светочка.
   Открой «До запуска», чтобы увидеть шаги до первого учебного экрана.
   Следующие этапы самостоятельного анализа и испытаний можно развернуть под списком.
   Технические детали, журнал и прежний список задач доступны ниже.
   Новые события видны по мере публикации. Запрос сам по себе не подтверждает начало работы.
   Статус «Проверка завершена» относится к конкретному обмену. Приёмка блока указана отдельно.
   Раскрой технические подробности для ссылок на весь журнал и доказательства.
   Чтобы дать задание чату, выбери «Свободно». Проверка занятости и резервирование остаются за чатом.

4. Открывай Енот.pyw каждый раз, когда нужен Штаб. Старый HTML остаётся отдельным снимком.
   При открытии и примерно раз в минуту во время просмотра проверяется GitHub.
   При ошибке интервал может увеличиться до пяти минут. Можно нажать «Обновить».
   Если браузер усыпил вкладку и локальный процесс остановился, открой Енот.pyw заново.
   При повторном запуске во время работы откроется ещё одна вкладка. Адрес с 127.0.0.1 временный.
   Закрой вкладки, чтобы остановить опрос. Локальный процесс завершится примерно через семь минут простоя.

Приватность
   Навигатор читает GitHub и не меняет очередь, ветки проекта, расписания или настройки торговли.
   В папке %LOCALAPPDATA%\\EnotNavigator остаются снимок и служебные данные Git.
   Не пересылай эту папку. Для удаления локальных копий закрой вкладки, дождись остановки
   навигатора и удали только эту папку. Доступ к репозиторию от этого не меняется.
   Обновляются данные проекта. Сам код программы с GitHub не запускается и не заменяется.
"""
LAUNCH="""@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0" || exit /b 1
if not exist "Енот.pyw" (
  echo Извлеки все файлы архива в одну папку.
  pause
  exit /b 1
)
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys; sys.exit(sys.version_info[:2] < (3, 9))" >nul 2>nul
  if not errorlevel 1 (
    where pyw.exe >nul 2>nul
    if not errorlevel 1 (
      start "" pyw.exe -3 "Енот.pyw"
      exit /b 0
    )
    py -3 "Енот.pyw"
    exit /b
  )
)
where python.exe >nul 2>nul
if not errorlevel 1 (
  python -c "import sys; sys.exit(sys.version_info[:2] < (3, 9))" >nul 2>nul
  if not errorlevel 1 (
    where pythonw.exe >nul 2>nul
    if not errorlevel 1 (
      start "" pythonw.exe "Енот.pyw"
      exit /b 0
    )
    python "Енот.pyw"
    exit /b
  )
)
echo Нужен Python 3.9 или новее. Инструкция в файле «Как открыть.txt».
pause
"""
def script():
    content=['# -*- coding: utf-8 -*-', '# Енот · Навигатор Штаба · Python 3.9+', 
        'import sys','if sys.version_info < (3,9):',
        '    import ctypes','    ctypes.windll.user32.MessageBoxW(None,"Нужен Python 3.9 или новее.","Енот",16)',
        '    raise SystemExit(1)']
    for file in ("git_source","model","git_signals","sync","launch"):
        s=(ROOT/"live"/(file+".py")).read_text(encoding="utf-8")
        s=re.sub(r'^from live\..*$',"",s,flags=re.M)
        if file=="launch":
            page=(ROOT/"live/page.html").read_text(encoding="utf-8")
            assert "'''" not in page
            s=s.replace('PAGE = Path(__file__).with_name("page.html").read_text(encoding="utf-8")',"PAGE = r'''"+page+"'''")
        content.extend(["","# "+file,s])
    text="\n".join(content)
    ast.parse(text,feature_version=(3,9))
    assert "from live." not in text and '%%NONCE%%' in text
    return text

if __name__=="__main__":
    dest=Path(sys.argv[1] if len(sys.argv)>1 else "Enot_Live.zip")
    with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as z:
        for name,source,enc in (("Енот.pyw",script(),"utf8"),("Запуск.cmd",LAUNCH,"utf8"),("Как открыть.txt",HELP,"utf-8-sig")):
            z.writestr(name,source.replace("\n","\r\n").encode(enc))
    with zipfile.ZipFile(dest) as z: assert not z.testzip()
    print(dest,dest.stat().st_size)

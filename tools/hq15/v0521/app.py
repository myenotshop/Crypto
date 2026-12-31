def describe(e):
    if isinstance(e,(IntakeError,InterruptedError)):return str(e)
    if isinstance(e,subprocess.TimeoutExpired):return 'Клиент не ответил вовремя. Проверьте состояние запроса.'
    if isinstance(e,zipfile.BadZipFile):return 'Повреждён ZIP. Выберите папку с оригиналами.'
    if isinstance(e,OSError):return 'Ошибка доступа к файлу. Проверьте путь и место. Код '+str(e.errno)
    return 'Проверка остановлена · '+type(e).__name__

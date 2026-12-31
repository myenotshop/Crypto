"""Л1. Обновляет только проверенную пару локальных файлов. Не управляет процессами."""
import os, secrets, hashlib, stat, sys
from pathlib import Path
OLD = 'b9aa6bedddd9448f74b131d13f5946f69647c046140215e07840934fe5940072'
NEW = '82334e10cd1b136efa0fe918cf6797d3540130029db5f58fd73fbd473e16465f'
START = {'a557d1b6232eee1de3bcce2fc443841152270d18956f221c82f9aa48fcf382c1',
         '31c0aacfa034d983cbe1d4e847c87bdc32d148c57ea794176e5a96440319b95e'}
def digest(b):
    return hashlib.sha256(b).hexdigest()
def check(cond,err):
    if not cond: raise ValueError(err)
def regular(path,folder=False):
    s=path.lstat()
    check(not path.is_symlink() and not (getattr(s,'st_file_attributes',0)&1024),'Ссылка вместо файла или папки.')
    check(stat.S_ISDIR(s.st_mode) if folder else stat.S_ISREG(s.st_mode) and s.st_nlink==1,'Неожиданный тип файла.')
def save(path,b):
    with path.open('xb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    check(path.read_bytes()==b,'Ошибка записи.')
def replace(path,b):
    tmp=path.with_name('.'+secrets.token_hex(12)+'.tmp')
    save(tmp,b)
    os.replace(tmp,path)
def update(root,payload,rollback=False):
    regular(root,True)
    page=root/'Enot.html'
    start=root/'EnotStartup.py'
    for file in (page,start,root/'EnotStartup.json'):regular(file)
    old=page.read_bytes()
    launcher=start.read_bytes()
    orig=launcher.replace(NEW.encode(),OLD.encode())
    check(digest(orig.replace(b'\r\n',b'\n')) in START,'Неизвестная версия запуска. Файлы не изменены.')
    check(orig.count(OLD.encode())==1,'Ошибка проверки версии.')
    fresh=orig.replace(OLD.encode(),NEW.encode())
    backup=root/('before-L1-'+NEW[:12])
    if rollback:
        regular(backup,True)
        check(digest(old)==NEW and launcher==fresh,'Нет этой версии для возврата.')
        for f in (backup/page.name,backup/start.name):regular(f)
        dst=(backup/page.name).read_bytes()
        check(digest(dst)==OLD and (backup/start.name).read_bytes()==orig,'Копия не прошла проверку.')
        script=orig
    else:
        if digest(old)==NEW and launcher==fresh:return 'Эта версия уже установлена.'
        check(digest(old)==OLD and launcher==orig,'Другая версия приложения. Изменений нет.')
        dst=payload.read_bytes()
        check(digest(dst)==NEW,'Повреждена новая сборка.')
        script=fresh
        if not backup.exists():
            backup.mkdir()
            save(backup/page.name,old)
            save(backup/start.name,launcher)
        else:
            regular(backup,True)
            check((backup/page.name).read_bytes()==old and (backup/start.name).read_bytes()==launcher,'Проверь предыдущую копию.')
    check(page.read_bytes()==old and start.read_bytes()==launcher,'Файлы изменились во время проверки.')
    replace(page,dst)
    try:
        replace(start,script)
        check(page.read_bytes()==dst and start.read_bytes()==script,'Сохранение не подтверждено.')
    except Exception:
        replace(page,old)
        if start.read_bytes()!=launcher:replace(start,launcher)
        raise
    return 'Файлы проверены. Новая версия загрузится при следующем входе в Windows.' if not rollback else 'Предыдущая версия восстановлена. Вступит в силу при следующем входе в Windows.'
if __name__=='__main__':
    try:
        check(os.name=='nt','Требуется Windows.')
        print(update(Path(os.environ['LOCALAPPDATA'])/'Enot',Path(__file__).with_name('Enot.html'),sys.argv[1:]==['--rollback']))
    except (OSError,ValueError,KeyError) as err:
        print(str(err) if isinstance(err,ValueError) else 'Операция не завершена. Проверь локальную папку Енота и права записи.')
        sys.exit(1)

"""Собирает проверяемый код: пакет 0.5.14 из Git → сверка SHA256 → патч. Ничего не публикует и не запускает.
python apply.py  →  base/ (нетронутая 0.5.14) и build/ (с правкой)."""
import base64,hashlib,io,shutil,subprocess,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
COMMIT='e76e190a1306bbfbdd0cb0f21647b1627bc2a951'
SHA='253cc489fae56bd45d12e0772a189bb9e037d38f0e1d291c7d7607d8caaaabff'
def git(*a,cwd=HERE):return subprocess.run(['git',*a],cwd=cwd,capture_output=True)
got=git('show',COMMIT+':tools/enot-quick/package.b64')
if got.returncode:raise SystemExit('Нет базового коммита. Выполните: git fetch origin enot-quick-v0.5.14')
raw=base64.b64decode(got.stdout)
if hashlib.sha256(raw).hexdigest()!=SHA:raise SystemExit('Пакет 0.5.14 не совпал.')
for name in ('base','build'):
    d=HERE/name
    if d.exists():shutil.rmtree(d)
    d.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:z.extractall(d)
# Отдельный пустой репозиторий, чтобы git apply не искал пути в основном.
if git('init','-q',cwd=HERE/'build').returncode:raise SystemExit('git init не выполнен.')
done=git('apply','--whitespace=nowarn',str(HERE/'quick-speed-01.patch'),cwd=HERE/'build')
if done.returncode:raise SystemExit(done.stderr.decode(errors='replace'))
print('Готово: base и build. Далее: bash run_tests.sh')

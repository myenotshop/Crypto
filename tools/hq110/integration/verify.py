"""Check the exact candidate in an offline scratch directory. No market archive or build."""
import hashlib,json,subprocess,sys,tempfile,os
from pathlib import Path
P=Path(__file__).resolve().parent
ROOT=P.parents[2]
def validate(base=ROOT):
    files=json.loads((P/'files.json').read_text(encoding='utf8'))
    if files['release'] is not False or files['lessonAccepted'] is not False: raise ValueError('Недопустимый статус')
    for rel,digest in files['sha256'].items():
        k=Path(rel)
        if k.is_absolute() or '..' in k.parts or k.parts[:2] not in [('screener','core'),('tools','hq110')]:
            raise ValueError(rel)
        f=base/rel
        if f.is_symlink() or not f.resolve().is_relative_to(base.resolve()):raise ValueError(rel)
        if hashlib.sha256(f.read_bytes()).hexdigest()!=digest:raise ValueError('Изменился файл '+rel)
    return files
def suite():
    manifest=validate()
    print('Подтверждены файлы',len(manifest['sha256']),flush=True)
    with tempfile.TemporaryDirectory(prefix='hq110-test-') as tmp:
        root=Path(tmp)
        core=root/'screener/core'
        hq=root/'tools/hq110'
        for rel in manifest['sha256']:
            f=root/rel
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes((ROOT/rel).read_bytes())
        validate(root)
        environment={k:v for k,v in os.environ.items() if k not in ('NODE_OPTIONS','NODE_PATH','PYTHONPATH','PYTHONHOME')}
        def call(cwd,cmd):
            subprocess.run(cmd,cwd=cwd,env=environment,check=True)
        for name in ['names','truth','cost']:
            call(hq/name,[sys.executable,'-IB','-m','unittest','discover','-s','.'])
        for file in ['chart.js','marks.js','lesson1.js','build.cjs','service.cjs','service.js','trader.js','memory-view.js']:
            call(core,['node','--check',file])
        skip='настоящ|по одной свече, с сохранением|у каждой позиции есть стоп|записанный расчёт'
        tests=sorted(core.glob('*.test.js'))+sorted(hq.glob('*/*.test.cjs'))
        call(root,['node','--test','--test-skip-pattern='+skip,*map(str,tests)])
    print('Офлайн-сверка завершена. Готовая страница, биржа и учебный экзамен не проверялись.')
if __name__=='__main__': suite()

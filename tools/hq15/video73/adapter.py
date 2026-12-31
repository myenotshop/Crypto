"""Source-only adapter, offline. No release or installation."""
from pathlib import Path
import hashlib
def attach(batch,window):
    normalized=lambda s:s.replace('\r\n','\n').rstrip()+'\n'
    for src,fp in [(batch,'2f7fd8f2451bbbafb34f99e692f08b4025aa00eda809fe5def59c427e9c0abd2'),
                   (window,'dad5d2515d5998e5cb5c74512e3e971d7cb6813696f00a4137ee510287a2d3e1')]:
        if hashlib.sha256(normalized(src).encode()).hexdigest()!=fp:
            raise ValueError('Review changed queue before applying 73')
    window=normalized(window).replace('0.5.17','0.5.17 · IN73')
    window=window.replace('            if folder and not any(p.parent==Path(folder) for p in updated.values()):','            if folder and not updated:')
    window=window.replace('            if not output:', '''            if folder and all(completed(p) for p in files.values()):
                output=next(iter(files.values())).parent.parent
            elif folder or not output:''')
    window=window.replace("            bar['value']=v", "            bar['value']=v if set(files)=={0} else (v*len(files)/16 if action=='verify' else len(files)/2+v/2)")
    window=window.replace("            if action=='step':", """            if action=='verify':
                status.config(text=f'Проверка до записи · {i} из 8',fg=ink)
                continue
            if action=='step':""")
    window=window.replace('Папка с архивами Л1','Папка с архивами Л1 или L1-Unpacked')
    window=window.replace("            status.config(text='Нажмите «Распаковать по очереди».", """            if all(completed(p) for p in files.values()):
                status.config(text='Готовые части. Нажмите «Распаковать по очереди» для проверки без повторной записи.',fg=ink)
                return
            status.config(text='Нажмите «Распаковать по очереди».""")
    window=window.replace("            status.config(text=str(e),fg=red)", """            if folder:
                files={}
                output=None
                show()
            status.config(text=str(e),fg=red)""",1)
    code=normalized(batch)+'\n'+Path(__file__).with_name('intake.py').read_text('utf8')+'\n'+window
    compile(code,'pilot73','exec')
    return code

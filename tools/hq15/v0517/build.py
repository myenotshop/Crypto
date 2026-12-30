from pathlib import Path
import hashlib, sys, json, zipfile
HERE=Path(__file__).resolve().parent
OLD=HERE.parent.parent/'hq14'
def build(dest):
    app=(OLD/'mini_app.py').read_text('utf8')
    app=app.replace('PILOT = None','PILOT = '+repr(json.loads((OLD/'pilot_input.json').read_bytes())),1)
    ui,entry=(OLD/'mini_ui.py').read_text('utf8').split("if __name__=='__main__':")
    ui=ui.replace('def gui():','def preview(parent,source_path):').replace('root=tk.Tk()','root=tk.Toplevel(parent)')
    ui=ui.replace('path=origin(base)','path=source_path').replace('root.mainloop()','parent.wait_window(root)')
    ui=ui[:ui.index('    def choose():')]+"""    label(top,source_path.name,10,muted).pack(side='left')
"""+ui[ui.index('    status=label(panel,'):]
    ui=ui.replace('(browse,start)','(start,)').replace(' or (not state[\'path\'] and not choose())','')
    ui=ui.replace("root.after(120,poll)","state['timer']=root.after(120,poll)").replace('root.after(100,poll)',"state['timer']=root.after(100,poll)")
    ui=ui.replace('else:root.destroy()',"""else:
            root.after_cancel(state['timer'])
            root.destroy()""")
    entry=entry.replace('EnotL1Preview0516','EnotL1Batch0517').replace('тест Л1','комплект Л1')
    code='\n'.join([app,ui,(HERE/'batch.py').read_text('utf8'),(HERE/'window.py').read_text('utf8'),
                    "if __name__=='__main__':"+entry]).replace('0.5.16','0.5.17')
    compile(code,'Enot-L1','exec')
    head='@echo off & setlocal DisableDelayedExpansion & chcp 65001 >nul & echo ENOT L1 - 0.5.17 - Keep this console open. & python.exe -I -B -X utf8 -x "%~f0" & if errorlevel 1 (pause & exit /b 1) else (exit /b 0)'
    raw=(head+'\n'+code).replace('\n','\r\n').encode()
    dest.mkdir(parents=True,exist_ok=True)
    filename='Enot-L1-0.5.17.cmd'
    target=dest/'Enot-L1-Pilot-0.5.17.zip'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        info=zipfile.ZipInfo(filename,date_time=(2026,12,30,12,0,0))
        z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert z.namelist()==[filename] and z.testzip() is None and z.read(filename)==raw
    print(target,hashlib.sha256(target.read_bytes()).hexdigest())
    return target
if __name__=='__main__':
    build(Path(sys.argv[1]))

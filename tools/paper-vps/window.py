"""Енот 24. Одноразовая установка виртуального журнала через настроенный EnotFlow."""
import os, subprocess, ipaddress, json, sys, threading, queue
from pathlib import Path
from datetime import datetime

# A self-contained distribution is produced by build.py.
# BUNDLE

def locate():
    roots=[Path.home()/'EnotFlow']
    for var in ('LOCALAPPDATA','APPDATA'):
        raw=os.environ.get(var)
        if raw and Path(raw).is_absolute():
            roots.insert(0,Path(raw)/'EnotFlow')
    key=Path.home()/'.ssh'/'enot-hq'
    ssh=Path(os.environ['SystemRoot'])/'System32/OpenSSH/ssh.exe'
    if not key.is_file() or not ssh.is_file():
        raise RuntimeError('Нужен ноутбук, где уже работает монитор Енота и Windows OpenSSH.')
    choices=[]
    for root in dict.fromkeys(roots):
        pin=root/'enot_known_hosts'
        if not pin.is_file():
            continue
        lines=[l.split() for l in pin.read_text('ascii').splitlines() if l.strip() and not l.startswith('#')]
        if len(lines)==1 and len(lines[0])>=3 and lines[0][1]=='ssh-ed25519':
            choices.append((root,str(ipaddress.IPv4Address(lines[0][0])),lines[0][2]))
    if not choices or len(set(x[1:] for x in choices))!=1:
        raise RuntimeError('Нет однозначной записи enot_known_hosts. Подключение отменено. Ключи не присылай.')
    root,host,_=choices[0]
    return root,[str(ssh),'-T','-F','none','-i',str(key),'-o','BatchMode=yes',
        '-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlgorithms=ssh-ed25519',
        '-o','UserKnownHostsFile=enot_known_hosts','-o','GlobalKnownHostsFile=none','-o','UpdateHostKeys=no',
        '-o','ClearAllForwardings=yes','-o','ConnectTimeout=12','-o','ServerAliveInterval=20',
        '-o','ServerAliveCountMax=3','root@'+host,'/usr/bin/python3 -I -B -']

def payload(mode):
    if mode not in ('start','status','stop'):
        raise ValueError()
    return (REMOTE+'\ngo('+repr(BUNDLE)+','+repr(mode)+')\n').encode('utf-8')

def request(mode):
    root,cmd=locate()
    result=subprocess.run(cmd,cwd=root,input=payload(mode),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          timeout=185,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        if result.returncode==255:
            raise RuntimeError('SSH не подтвердил подключение. Проверь связь с монитором. Не меняй ключи.')
        raise RuntimeError('Сервер вернул код '+str(result.returncode)+'. Проверь статус.')
    return json.loads(result.stdout.decode('utf-8').strip().splitlines()[-1])

errors={'collision':'Обнаружена другая установка. Перезапись запрещена.',
        'wrong_host':'Сервер не опознан как сервер Енота.',
        'platform':'На сервере не найдены штатные компоненты.',
        'collector':'Сборщик enot-flow не активен. Установку не начинали.',
        'space':'На сервере меньше 8 ГиБ свободного места.',
        'first_scan':'Первый проход неполный или устарел. Автозапуск не включён.',
        'timer':'Проверка автозапуска не прошла.',
        'BlockingIOError':'Другая проверка ещё идёт.'}

def describe(s):
    if 'error' in s:
        return errors.get(s['error'],'Не подтверждено. '+s['error']+' '+s.get('step','')+'. Проверь статус.')
    x=s['latest']
    fresh=x and 0<=s['now']-x['last'][1]<150000 and 0<=x['last'][1]-x['last'][0]<60000
    complete=x and 0<x['checked']==x['total']
    ok=(s['timer'] and s['enabled'] and fresh and complete and s['result']=='success'
        and x['last'][2] in ('plan','hold','skip'))
    msg=('Виртуальный режим работает 24/7' if ok else 'Таймер выключен' if not s['timer'] else 'Таймер включён. Свежий полный проход не подтверждён.')
    msg+='\nСборщик enot-flow '+('активен' if s['flow'] else 'не активен')
    if not x:
        return msg+'\nНе удалось получить срез из журнала.'
    if not complete:
        msg+='\nНеполный охват корзины.'
    label={'plan':'план записан','hold':'наблюдение','skip':'пропуск','partial':'неполный проход','stale':'устарело'}
    msg+='\nПоследний срез по часам ноутбука '+datetime.fromtimestamp(x['last'][0]/1000).strftime('%d.%m %H:%M')
    msg+=' · '+label.get(x['last'][2],x['last'][2])+'\nПроверено пар '+str(x['checked'])+' из '+str(x['total'])
    msg+=' · закрыто '+str(x['counts'].get('closed',0))+' · позиций без результата '+str(x['counts'].get('gap',0))
    if x['rows']:
        msg+='\n\nПоследние попытки · только симуляция'
    for t,symbol,d,state,entry,exit_price,net in x['rows']:
        msg+='\n'+datetime.fromtimestamp(t/1000).strftime('%H:%M')+'   '+symbol+'  '+('↑' if d==1 else '↓')+'   '
        msg+=('{:+.3f}%'.format(net) if state=='closed' else {'planned':'план','entered':'в позиции','gap':'пробел'}.get(state,state))
    return msg

def main():
    import tkinter as tk
    from tkinter import ttk,messagebox
    root=tk.Tk()
    root.title('Енот   /   Виртуальные сделки')
    root.geometry('630x480')
    root.minsize(565,430)
    q=queue.Queue()
    box=ttk.Frame(root,padding=22)
    box.pack(fill='both',expand=True)
    ttk.Label(box,text='Енот   ·   Сервер 24/7',font=('Segoe UI',18,'bold')).pack(anchor='w')
    ttk.Label(box,text='Только симуляция. Счёт, Tiger и торговые ключи не используются.\nПри запуске на сервер добавятся отдельные служба и таймер.\nСборщик рынка продолжит работать. Остановка сохраняет журнал.',font=('Segoe UI',10)).pack(anchor='w',pady=10)
    row=ttk.Frame(box)
    row.pack(fill='x',pady=8)
    msg=tk.StringVar(value='Нажми «Запустить 24/7» один раз. Дождись результата.\nДля просмотра последних попыток позже открой этот файл снова.')
    ttk.Label(box,textvariable=msg,justify='left',font=('Segoe UI',11),wraplength=552).pack(anchor='w',pady=10)
    buttons=[]
    def worker(mode):
        try:
            value=describe(request(mode))
        except RuntimeError as exc:
            value=str(exc)
        except Exception as exc:
            value='Состояние не подтверждено ('+type(exc).__name__+'). Нажми «Проверить статус».'
        q.put(value)
    def poll():
        try:
            msg.set(q.get_nowait())
        except queue.Empty:
            root.after(300,poll)
            return
        for b in buttons:
            b.config(state='normal')
    def action(mode):
        if mode=='stop' and not messagebox.askyesno('Енот','Остановить только виртуальные сделки? Журнал останется на сервере.'):
            return
        for b in buttons:
            b.config(state='disabled')
        msg.set('Проверяю сервер. Первый запуск может занять до трёх минут.\nОставь это окно открытым.')
        threading.Thread(target=worker,args=(mode,),daemon=True).start()
        poll()
    for title,mode in [('Запустить 24/7','start'),('Проверить статус','status'),('Остановить','stop')]:
        b=ttk.Button(row,text=title,command=lambda m=mode:action(m))
        b.pack(side='left',padx=5,ipady=6)
        buttons.append(b)
    root.protocol('WM_DELETE_WINDOW',lambda:root.destroy() if str(buttons[0]['state'])=='normal' else messagebox.showinfo('Енот','Дождись окончания проверки.'))
    root.mainloop()

if __name__=='__main__':
    main()

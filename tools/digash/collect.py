"""Digash history. Only normal UI pages. Live use requires written authorization."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, re, sqlite3, time
from pathlib import Path
from datetime import datetime, timedelta, timezone

from zoneinfo import ZoneInfo

import sys
BASE=Path(sys.argv[0]).resolve().parent
URL='https://digash.live/app/formations'
ZONE=ZoneInfo('Europe/Kyiv')
TYPES=['Закол/отскок уровня','Пробой уровня','Ретест уровня','Проторговка','Слом структуры',
       'Структура рынка','Наклонки','Отскок от плотности','Всплеск объёма']
TF=['1m','5m','15m','1h','4h','1d']
CARD='article.formation-card'
NEXT='button[aria-label="Next Page"]'
FILTERS='.formations-container button.app-button-xs'
READ="""els=>els.map(a=>{
 const get=s=>a.querySelector('.formation-card-'+s)?.innerText.trim()||'';
 return ['coin-symbol','exchange','period','tag--type','tag--tf','date','text','tag--outcome'].map(get)
})"""
def identity(r):
    # Outcome changes after evaluation. Never use it as part of identity.
    return hashlib.sha256(json.dumps([' '.join(s.split()) for s in r[:7]],ensure_ascii=False).encode()).hexdigest()[:32]

def utcdate(s):
    for fmt in ('%d.%m.%Y, %H:%M','%d.%m.%Y, %H:%M:%S'):
        try:
            dt=datetime.strptime(s,fmt)
            local=dt.replace(tzinfo=ZONE)
            if local.utcoffset()!=local.replace(fold=1).utcoffset():return ''
            return local.astimezone(timezone.utc).isoformat()
        except ValueError:pass
    return ''

def connect(dest):
    (dest/'cards').mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(dest/'digash.sqlite')
    db.executescript('''
    CREATE TABLE IF NOT EXISTS cards(
      uid TEXT PRIMARY KEY,symbol TEXT,exchange TEXT,period TEXT,kind TEXT,tf TEXT,
      shown TEXT,signal_utc TEXT,description TEXT,outcome TEXT,picture TEXT,first_seen TEXT,last_seen TEXT);
    CREATE TABLE IF NOT EXISTS visits(run TEXT,uid TEXT,page INTEGER,slot INTEGER,outcome TEXT,
      PRIMARY KEY(run,uid));
    CREATE TABLE IF NOT EXISTS runs(run TEXT PRIMARY KEY,started TEXT,cutoff TEXT,reason TEXT,filters TEXT);
    ''')
    return db
def table(path,header,rows):
    def clean(v):
        s=str(v)
        return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(header)
        for row in rows:w.writerow([clean(x) for x in row])
    tmp.replace(path)

def report(db,dest,run,stats):
    rows=db.execute('''SELECT uid,symbol,exchange,period,kind,tf,shown,signal_utc,description,
        v.outcome,picture,page,slot FROM cards JOIN visits v USING(uid) WHERE run=? ORDER BY page,slot''',(run,)).fetchall()
    table(dest/'cards.csv',['ID','Монета','Биржа','Период','Тип','ТФ','Время сайта','UTC','Описание','Исход Digash','Снимок','Страница','Позиция'],rows)
    groups={}
    for r in rows:groups.setdefault((r[4],r[5]),[]).append(r)
    lines=[]
    for k,tf in dict.fromkeys([(k,t) for k in TYPES for t in TF]+list(groups)):
        group=groups.get((k,tf),[])
        dates=sorted(x[7] for x in group if x[7])
        flags=[x[9].strip().lower() for x in group]
        win=sum(x.startswith('отработала') for x in flags)
        loss=sum(x.startswith('не отработала') for x in flags)
        wait=sum('оценки' in x for x in flags)
        lines.append([k,tf,len(group),win,loss,wait,len(group)-win-loss-wait,len(group)-len(dates),
            dates[0] if dates else '',dates[-1] if dates else ''])
    table(dest/'coverage.csv',['Тип','ТФ','Всего','Отработала','Не отработала','Ждёт','Другие','Без даты','Первая UTC','Последняя UTC'],lines)
    # No outcome, chart or descriptive text in the blind list.
    pilot=[(r[0],r[1],r[5],r[7]) for r in rows if r[4]==TYPES[0] and r[5]=='5m'][:10]
    table(dest/'pilot.csv',['ID','Монета','ТФ','UTC'],pilot)
    summary=dict(zip(['run','started','cutoff','stop','filters'],db.execute('SELECT * FROM runs WHERE run=?',(run,)).fetchone()))
    summary.update(stats,unique=len(rows),without_time=sum(not r[7] for r in rows),
                   no_screenshot=sum(not r[10] for r in rows),pilot=len(pilot),history_complete='не подтверждено')
    (dest/'report.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print(f"Сохранено {len(rows)}. Без даты {summary['without_time']}. Без снимка {summary['no_screenshot']}. {summary['stop']}")
    return summary

def labels(page):
    return [' '.join(x.split()).casefold() for x in page.locator(FILTERS).all_inner_texts()]
def permitted(filters):
    return filters==['бинанс фьючерсы','все периоды','все таймфреймы','все типы']
def snapshot(page):
    return page.locator(CARD).evaluate_all(READ)
def image(page,slot,row,path):
    from playwright.sync_api import Error
    a=page.locator(CARD).nth(slot)
    try:
        a.scroll_into_view_if_needed(timeout=4000)
        a.locator('img.formation-card-image').evaluate(
          '''img=>Promise.race([img.decode().then(()=>true),new Promise(r=>setTimeout(()=>r(false),4000))])
          .then(ok=>{if(!ok||!img.naturalWidth) throw Error('image unavailable')})''',timeout=5000)
        raw=a.screenshot(type='png',animations='disabled',timeout=5000)
        if a.evaluate_all(READ)[0][:7]!=row[:7]:return False
        tmp=path.with_suffix('.tmp');tmp.write_bytes(raw);tmp.replace(path)
        return True
    except (Error,IndexError):return False
def stable(page,last,seconds):
    end=time.monotonic()+seconds
    prior=None
    while time.monotonic()<end:
        rows=snapshot(page)
        sign=tuple(identity(r) for r in rows)
        if rows and sign!=last and sign==prior and all(r[0] and r[3] and r[4] and r[5] for r in rows):
            return rows,sign
        prior=sign
        page.wait_for_timeout(300)
    return [],()
def collect(page,dest,now=None,max_pages=600,pictures=True,pause=1400,timeout=20):
    now=(now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    cutoff=(now-timedelta(days=30)).isoformat()
    until=now.isoformat()
    db=connect(dest)
    run=datetime.now(timezone.utc).isoformat()
    filt=labels(page)
    db.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(run,until,cutoff,'прервано',json.dumps(filt,ensure_ascii=False)));db.commit()
    stats=dict(pages=0,duplicates=0,older=0,future=0,date_order_errors=0,pictures_requested=pictures)
    last=None;visited=set();prev='';reason='лимит страниц'
    try:
        for num in range(1,max_pages+1):
            if not permitted(filt) or labels(page)!=filt:
                reason='проверьте фильтры';break
            rows,sign=stable(page,last,timeout)
            if not rows:reason='страница не обновилась или карточки не распознаны';break
            if sign in visited:reason='повтор страницы';break
            visited.add(sign);last=sign
            active=page.locator('.p-paginator-page-selected')
            if active.count() and active.first.inner_text().strip()!=str(num):
                reason='неожиданный номер страницы';break
            if any(r[1].casefold()!='бинанс фьючерсы' for r in rows):
                reason='неожиданная биржа';break
            old=0
            for slot,r in enumerate(rows):
                stamp=utcdate(r[5])
                if stamp and prev and stamp>prev:stats['date_order_errors']+=1
                if stamp:prev=stamp
                if stamp and stamp<cutoff:old+=1;stats['older']+=1;continue
                if stamp and stamp>until:stats['future']+=1;continue
                uid=sign[slot]
                path=dest/'cards'/(uid+'.png')
                prior=db.execute('SELECT outcome FROM cards WHERE uid=?',(uid,)).fetchone()
                valid=path.exists() and prior and prior[0]==r[7]
                if pictures and not valid:valid=image(page,slot,r,path)
                pic=path.relative_to(dest).as_posix() if valid else ''
                with db:
                    db.execute('''INSERT INTO cards VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(uid) DO UPDATE SET last_seen=excluded.last_seen,
                       picture=excluded.picture,outcome=excluded.outcome''',
                      (uid,*r[:6],stamp,r[6],r[7],pic,run,run))
                    cur=db.execute('INSERT OR IGNORE INTO visits VALUES(?,?,?,?,?)',(run,uid,num,slot+1,r[7]))
                    if not cur.rowcount:stats['duplicates']+=1
            stats['pages']=num
            print(f'Страница {num} · карточек {len(rows)} · последняя дата {rows[-1][5]}',flush=True)
            if old==len(rows) and not stats['date_order_errors']:
                reason='целая страница старше 30 дней';break
            if num==max_pages:break
            nxt=page.locator(NEXT)
            if nxt.count()!=1 or not nxt.is_visible():reason='нет кнопки следующей страницы';break
            if not nxt.is_enabled() or 'p-disabled' in (nxt.get_attribute('class') or ''):
                reason='последняя страница';break
            if tuple(identity(x) for x in snapshot(page))!=sign:
                reason='лента изменилась во время чтения, повторите запуск';break
            page.wait_for_timeout(pause)
            nxt.click(timeout=8000)
    except KeyboardInterrupt:reason='Ctrl+C'
    except Exception as error:
        reason='сбор прерван: '+type(error).__name__
        raise
    finally:
        with db:db.execute('UPDATE runs SET reason=? WHERE run=?',(reason,run))
        try:result=report(db,dest,run,stats)
        finally:db.close()
    return result
def main():
    parser=argparse.ArgumentParser(description='Digash · локальная история')
    parser.add_argument('--no-images',action='store_true')
    parser.add_argument('--pages',type=int,default=600)
    args=parser.parse_args()
    if not 1<=args.pages<=600:parser.error('1–600 страниц')
    print('Пункты 3.2 и 8.3.2 https://digash.live/app/user-agreement')
    print('Для запуска нужно письменное разрешение Digash на автоматизацию и копирование данных.')
    if input('Если оно у вас есть, введите YES. Иначе Enter для выхода: ').strip()!='YES':return
    from playwright.sync_api import sync_playwright,Error
    profile=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DigashLocal'/'browser'
    with sync_playwright() as pw:
        for engine in ('chrome','msedge'):
            try:
                ctx=pw.chromium.launch_persistent_context(str(profile),channel=engine,headless=False,
                      viewport={'width':1440,'height':930},timezone_id='Europe/Kyiv',locale='ru-RU')
                break
            except Error:
                if engine=='msedge':raise
        try:
            p=ctx.pages[0] if ctx.pages else ctx.new_page()
            p.goto(URL,wait_until='domcontentloaded',timeout=90000)
            print('Войдите в открывшемся браузере. Формации → Бинанс Фьючерсы, все периоды, все ТФ, все типы. Страница 1.')
            print('Начну автоматически, когда появятся карточки с этими фильтрами. Ctrl+C останавливает сбор.')
            while ctx.pages:
                for tab in ctx.pages:
                    if tab.url.split('?')[0].rstrip('/')!=URL:continue
                    if not permitted(labels(tab)) or not tab.locator(CARD).count():continue
                    active=tab.locator('.p-paginator-page-selected')
                    if active.count() and active.first.inner_text().strip()!='1':continue
                    tab.get_by_role('tab',name='30 дней',exact=True).click(timeout=8000)
                    tab.wait_for_timeout(1800)
                    dest=BASE/'data'
                    collect(tab,dest,max_pages=args.pages,pictures=not args.no_images)
                    print('Папка с результатами:',dest)
                    if os.name=='nt':os.startfile(str(dest))
                    return
                if ctx.pages:ctx.pages[0].wait_for_timeout(800)
        finally:ctx.close()
if __name__=='__main__':main()

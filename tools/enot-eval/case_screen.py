"""One offline synthetic case. Keep both printed digests outside the case.

Only use the fresh view path reported on stderr on successful exit. stdout
remains the receipt. To verify a copied view run read with --check DIRECTORY.
Old views are static snapshots. Opening them cannot detect a later refusal.

Run with Python 3 from tools/enot-eval. No HTTP, JavaScript, market data or
broker. The three deterministic policies are fixtures, not trained agents.
Only a verified, single-path experiment of this shape is supported.
"""
import argparse
import sys
import case_export
from dataclasses import replace
from html import escape
import json
from pathlib import Path

import case_pairs
import equity_grid as eq
import linked
import listing_radar as lr
import radar_rehearsal as radar
import tick_horizon as tape
import trial
import volume_scan
from costs import require
from memory import as_bytes
from test_trial import T, fx, ROLES
from test_intent import decision
from test_m1_turnover import RULE, count, trade
from test_listing_radar import A, B, C, SOURCE

D = T + 1500
Q = D + 60000
SID = "case:snap"
M = lr.Moment(SID,T,T+1000,D,D+500,replace(RULE,end_ms=T,reject_below=150))
PLAN = lr.Plan("one-screen",SOURCE,(A,B,C),(M,),exit_wait_ms=1000,
               grid=eq.Grid(D,Q+10000,10000,5000))
NAMES = {"local":"Енот · выше OI","A":"Лидер оборота","B":"Полный отказ"}


def _engine():
    return trial.digest(as_bytes([trial.digest(Path(p).read_bytes())
                                  for p in (__file__,case_pairs.__file__,case_export.__file__)]))


def _policy(role, candidates, values):
    leader = max(values,key=values.get)
    answers = {}
    for c in candidates:
        sym = c["symbol"]
        if role == "local":
            action, reason = "now", "Обе заявки по убыванию OI, пока хватает средств"
        elif role == "A" and sym == leader:
            action, reason = "now", "Первое место по обороту M1"
        else:
            action = "pass"
            reason = "Вне первого места" if role == "A" else "Без входа по правилу"
        answers[sym] = decision(action,D,c["inputs"]["price"]["value"],reason)
    return answers


def prepare(root):
    root.mkdir()
    pin = lr.pin(PLAN)
    names, prefix = lr.before(PLAN,pin,SID,[])
    roster, snap = fx.market("case",M.at_ms)
    roster.update(at_ms=M.at_ms,source=SOURCE,symbols=list(names))
    feed = []
    for uid,prices in zip(names,[(55,58,57,60),(75,70,72,70),(24,25,25,24)],strict=True):
        for i,price in enumerate(prices):
            at = T-60000 + i*15000
            feed.append(trade(i+1,at,price,1,at+30,rule=M.rule,symbol=uid))
        feed.append(count(4,rule=M.rule,symbol=uid))
    result = volume_scan.select(M.rule,SID,M.at_ms,names,sorted(feed,key=lambda x:x["got_ms"]))
    prices = {r["symbol"]:r["price"] for r in feed if r["kind"]=="trade"}
    candidates = [dict(symbol=s,reason="M1",inputs=dict(
        price=fx.obs(prices[s],T+100),oi=fx.obs(900 if s==A else 700,T+100)))
        for s in result["candidates"]]
    require([c["symbol"] for c in candidates]==[A,B],"Fixture selection changed")
    snap.update(candidates=candidates,rejected=result["rejected"])
    snap = volume_scan.attach(root/"minute",snap,result)
    db = trial.j.Journal(":memory:",clock=lambda:M.at_ms)
    try:
        db.add(roster)
        db.add(snap)
        head = db.export(root/"source")
    finally:
        db.close()
    folder = root/"trial"
    key = trial.start(folder,root/"source",head,SID,D,dict.fromkeys(ROLES,"case1"),
                      [dict(fx.obs(prices[s],T+1100),symbol=s) for s in (A,B)],
                      needs=["oi"],outcome_source=tape.SOURCE,tape_wait_ms=5000)
    values = {s:result["measured"][s]["value"] for s in result["candidates"]}
    for role in ROLES:
        answers = _policy(role,candidates,values)
        trial.run(folder,key,role,lambda _:answers)
    # Fixed synthetic permissions, no outcomes or market paths in the decision.
    raw = as_bytes([dict(kind="mark",source=SOURCE,through_ms=t,last=0,got_ms=t+100)
                    for t in (D,Q)])
    trial.persist(root/"listings",raw)
    evidence = lr.Evidence(root/"listings",trial.digest(raw),{SID:prefix})
    scans = {SID:radar.Scan(root/"source",head,(folder,key),root/"minute")}
    receipt = lr.freeze(PLAN,pin,evidence,scans,[(SID,s,s) for s in (A,B)])
    data = as_bytes([pin,head,key,evidence.head,prefix,receipt,_engine()])
    trial.persist(root/"frozen",data)
    return trial.digest(data)


def _restore(root, digest):
    data = (root/"frozen").read_bytes()
    require(trial.digest(data)==digest,"Wrong external registration")
    pin,head,key,listing,prefix,receipt,code = json.loads(data)
    require(code==_engine(),"Screen changed")
    evidence = lr.Evidence(root/"listings",listing,{SID:prefix})
    ref = root/"trial",key
    scans = {SID:radar.Scan(root/"source",head,ref,root/"minute")}
    schedule,k,binding,_,requests,sales = lr._bind(PLAN,pin,evidence,scans)
    lr._validate(PLAN,receipt,binding,requests,sales)
    rows,_,_ = radar._restore(schedule,k,scans,receipt[1])
    case_pairs.validate_choices(rows[0])
    plan = trial._plan(*ref)
    snap = plan["source"][1]
    raw = (root/"minute").read_bytes()
    require(trial.digest(raw)==snap["filter_head"],"Minute changed")
    return (PLAN,pin,evidence,scans,receipt), rows[0], snap, json.loads(raw)["messages"]


def _world(name):
    paths = {A:[60,54,52,56,63,64,68],B:[70,71,72,65,67,63,65]}
    if name=="reverse":
        paths[A][-1],paths[B][-1] = 53,82
    elif name in ("gap","gap-b","gap-both"):
        for uid in { "gap": [A], "gap-b": [B], "gap-both": [A,B] }[name]:
            paths[uid].pop()
    else:
        require(name=="demo","Unknown fixture")
    messages = {}
    for s,prices in paths.items():
        rows = messages[s] = []
        stream = "synthetic/trade/v1/"+s
        for i,p in enumerate(prices):
            h = D+10000*i
            rows.append(dict(kind="trade",stream=stream,seq=i,event_ms=h-1,
                             received_ms=h,price=p))
            rows.append(dict(kind="mark",stream=stream,through_ms=h,
                             received_ms=h+500,last_seq=i))
    return dict(snapshot=SID,messages=messages)


def reveal(root,digest,name):
    args,_,_,_ = _restore(root,digest)
    result = lr.release_next(*args,[],lambda:_world(name))
    raw = as_bytes([digest,result])
    trial.persist(root/"released",raw)
    return trial.digest(raw)


def view(root,digest,disclosure=None):
    args,row,snap,msgs = _restore(root,digest)
    before = dict(row=row,snapshot=snap,history=msgs)
    if disclosure is None:
        return before,None
    raw = (root/"released").read_bytes()
    require(trial.digest(raw)==disclosure,"Wrong external outcome")
    source,receipt = json.loads(raw)
    require(source==digest,"Wrong decision")
    report = lr.compare(*args,[receipt])
    sessions = linked._verified([args[3][SID].ref],args[4][1][1][1],[receipt])
    report["single_case"] = case_pairs.summarize(report,sessions)
    return before,report


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:#142843;font:16px/1.45 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:22px}header,article,section{padding:16px 20px;border-radius:14px}
header{background:#102742;color:white;display:flex;align-items:center;justify-content:space-between;gap:12px}
h1,h2,p{margin:0 0 6px}h1{font-size:24px}h2{font-size:18px}small,footer{font-size:13px}
header strong{color:#83ecdb}small{color:#47617a}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
article,section{background:white;border:1px solid #d9e2eb;margin:12px 0 0}
svg{display:block;width:100%;height:78px}b{font-variant-numeric:tabular-nums;color:#145675}
.good{color:#087560}.bad{color:#ae3522}.line{padding-top:8px;border-top:1px solid #d9e2eb}
footer{padding:14px 2px;color:#486078;overflow-wrap:anywhere}.alert{background:#fff4e2}
@media(max-width:760px){.grid{grid-template-columns:1fr;gap:0}main{padding:10px}header{display:block}}
"""


def _chart(prices):
    low,high = min(prices),max(prices)
    points = " ".join(f"{15+80*i},{53-40*(p-low)/max(high-low,1):.2f}"
                      for i,p in enumerate(prices))
    labels = "".join(f'<text x="{15+80*i}" y="73" text-anchor="middle">{p}</text>'
                     for i,p in enumerate(prices))
    return (f'<svg viewBox="0 0 270 78" role="img" aria-label="Цены {escape(str(prices))}">'
            f'<polyline fill="none" stroke="#127e84" stroke-width="3" points="{points}"/>'
            f'<g font-size="13" fill="#39556a">{labels}</g></svg>')


def _partial(report):
    summary = report["single_case"]
    states = {"missing_exit":"Нет цены выхода", "withheld":"Выход запрещён",
              "pass":"Отказ по правилу", "capital":"Не хватило средств",
              "denied":"Вход запрещён", "closed":"Закрыта"}
    cards = []
    for role in ROLES:
        v = summary["values"][role]
        name = v["key"][1]+" · " if v["key"] else ""
        net = "Итог неизвестен" if v["net"] is None else f'{v["net"]:+d} чистыми'
        details = [name+states[v["state"]],f'Учтено комиссий {v["fees"]}']
        for key in v["skipped"]:
            details.append(key[1]+" · мало средств")
        for key in v["denied"]:
            details.append(key[1]+" · вход запрещён")
        cards.append((NAMES[role],net,details))
    pairs = []
    for pair in summary["pairs"]:
        suffix = " при общей цене исполнения" if pair["conditional"] else ""
        pairs.append(f'{NAMES[pair["left"]]} − {NAMES[pair["right"]]} = {pair["delta"]:+d}'+suffix)
    return cards,pairs


def _results(report):
    if report is None:
        return ('<section><h2>Исход закрыт</h2>Решения сохранены. Для раскрытия запустите '
                'reveal с контрольной суммой исходного среза.</section>')
    if report["status"]!="complete" and report["single_case"]:
        cards,pairs = _partial(report)
        html = "".join(f'<article><h2>{escape(name)}</h2><b>{net}</b><div>'+
                       "<br>".join(map(escape,details))+"</div></article>"
                       for name,net,details in cards)
        return ('<div class="grid">'+html+'</div><section class="alert">Без общего рейтинга. '+
                escape(" · ".join(pairs) or "Нет подтверждённых пар.")+"</section>")
    if report["status"] != "complete" or any(len(report[m] or []) != 1
                                              for m in ("shared","separate")):
        return ('<section class="alert"><h2>Сравнение недоступно</h2>'
                'Неполные данные или неоднозначный порядок. Общего итога нет. '
                'Пропуск цены нельзя заменить нулём.</section>')
    witness = report["shared"][0]
    require(witness == report["separate"][0],"Different execution paths")
    cards = []
    for role,account in zip(report["roles"],witness["accounts"],strict=True):
        net,fee = account["net"],account["fees"]
        shade = "good" if net>0 else "bad" if net<0 else ""
        lines = []
        for event in account["ledger"]:
            symbol = escape(event["key"][1])
            change = event["after"]-event["before"]
            if event["action"] == "enter":
                text = f'вход { -change-event["fee"]}, осталось {event["after"]}'
            elif event["action"] == "exit":
                text = f'выход {change+event["fee"]}, зачислено +{event["at_ms"]-D} мс'
            else:
                require(event["action"]=="skip" and event["reason"]=="capital","Unexpected skip")
                text = f'пропуск, доступно {event["before"]}'
            lines.append(f"<div>{symbol} · {text}</div>")
        detail = "".join(lines) or "Ни одной заявки"
        dd = account["valuation"]["drawdown"]
        draw = dd["exact"] if dd and dd["exact"] is not None else "неизвестна"
        cards.append(f'<article><h2>{NAMES[role]} <span class="{shade}">{net:+d}</span></h2>'
                     f'<p>До затрат {net+fee:+d} · комиссии {fee}</p>'
                     f'<p>Итог счёта <b>{account["cash"]}</b> · просадка {draw}</p>'
                     f'<div class="line"><small>{detail}</small></div></article>')
    return '<div class="grid">'+"".join(cards)+'</div>'


def render(root,digest,disclosure=None):
    return _html(*view(root,digest,disclosure),digest,disclosure)


def _html(before,report,digest,disclosure):
    row = before["row"]
    data = {c["symbol"]:c["inputs"] for c in before["snapshot"]["candidates"]}
    cards = []
    for uid in PLAN.initial:
        prices = [m["price"] for m in sorted(before["history"],key=lambda m:m.get("event_ms",0))
                  if m["kind"]=="trade" and m["symbol"]==uid]
        measure = row["selection"]["selected"][uid]
        intro = f'<h2>{escape(uid)} · оборот {measure["value"]}</h2>'+_chart(prices)
        if uid in row["rejected"]:
            plan = '<p>Отсев · '+escape(row["rejected"][uid])+'</p><small>До оценки не дошёл</small>'
        else:
            item = data[uid]
            answers = {a["actor"]:a for a in row["answers"] if a["symbol"]==uid}
            local = answers["local"]
            require(local["status"]=="idea" and local["entry"]=="now","Unexpected intent")
            simple = "вход" if answers["A"]["status"]=="idea" else "пропуск"
            plan = (f'<p>Цена {item["price"]["value"]} · OI <b>{item["oi"]["value"]}</b></p>'
                    f'<div>План Енота · вход {local["trigger"]["level"]}</div>'
                    f'<div>Отмена {local["cancel"]["level"]} · цель {local["target"]["level"]}</div>'
                    f'<small>По обороту · {simple} · отказ без входа</small>')
        cards.append(f'<article>{intro}{plan}</article>')
    cost = {s: data[s]["price"]["value"]+linked.FEE for s in (A,B)}
    require(data[A]["oi"]["value"] > data[B]["oi"]["value"] and
            cost[A] <= linked.INITIAL < cost[A]+cost[B],"Fixture priority changed")
    stage = "Результат" if disclosure else "До раскрытия"
    identity = "Эпизод "+digest[:12]+(" · исход "+disclosure[:12] if disclosure else "")
    outcome = "Исход "+disclosure if disclosure else "Исход не раскрыт"
    return f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Енот · M1 · {stage} · {identity}</title><style>{STYLE}</style><main>
<header><div><h1>Енот / Один момент M1</h1>Синтетика · имитация решений · 3 инструмента · 2 кандидата</div>
<div><strong>{stage} · без торговли</strong><br>{identity}</div></header>
<section><h2>Что было известно</h2>
<p>Оборот от {M.rule.reject_below} за минуту. Енот проверяет оба входа по убыванию открытого интереса (OI).
Простое правило берёт лидера оборота. Третий вариант пропускает оба входа.</p>
<small>Цены сделок с шагом 15 с · своя шкала у каждого графика · конец M1 за 1500 мс до решения.
Оборот подтверждён за {D-row["selection"]["selected"][A]["available_ms"]} мс до решения.</small></section>
<div class="grid">{"".join(cards)}</div>
<section><h2>Один счёт на вариант · старт {linked.INITIAL}</h2>
<p>Покупка одной единицы. Комиссия {linked.FEE} за сторону. После входа в A остаётся {linked.INITIAL-cost[A]}, на B нужно {cost[B]}.
Уровни описывают план. В этой проверке выход через 60 с, без исполнения по уровням.</p>
<small>Результат после обеих комиссий. Просадка на сетке 10 с в условных единицах.
Деньги освобождаются при зачислении.</small></section>
{_results(report)}
<footer>Статическая копия. Открытие файла не проверяет журнал. Сверьте квитанции через read --check.
<br>Срез {digest}<br>{outcome}<br>Один случай не доказывает прибыльность.</footer>
</main></html>"""


def poster(root,digest,disclosure=None):
    """Static GitHub preview from the same verified ledger, without scripting."""
    return _svg(*view(root,digest,disclosure),digest,disclosure)


def _svg(before,report,digest,disclosure):
    row = before["row"]
    inputs = {c["symbol"]:c["inputs"] for c in before["snapshot"]["candidates"]}
    navy,muted,teal = "#152f49","#466077","#007566"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="728" viewBox="0 0 1080 728">',
           '<rect width="1080" height="728" fill="#eff4f8"/>']

    def rect(x,y,w,h,fill="white"):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="13" fill="{fill}"/>')

    def label(x,y,value,size=16,color=navy,bold=False):
        weight = 700 if bold else 400
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans,sans-serif" '
                   f'font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>')

    rect(22,18,1036,82,navy)
    label(44,54,"Енот   /   Один момент M1",26,"white",True)
    label(44,81,"Синтетика   •   Имитация решений   •   3 инструмента   /   2 кандидата   •   Без торговли",15,"white")
    label(745,49,"После раскрытия" if report else "До раскрытия",19,"#84efcc",True)
    label(745,71,"Эпизод   "+digest[:12],14,"white")
    if disclosure:
        label(745,90,"Исход     "+disclosure[:12],14,"white")
    label(28,130,f"Оборот от {M.rule.reject_below} за минуту. Четыре сделки с шагом 15 с. Конец минуты за 1,5 с до решения.",17)
    for i,s in enumerate(PLAN.initial):
        x = 22+i*350
        rect(x,148,336,194)
        label(x+16,180,s,19,navy,True)
        label(x+176,180,'Оборот '+str(row["selection"]["selected"][s]["value"]),17,muted)
        series = sorted((m["event_ms"],m["price"]) for m in before["history"]
                        if m["kind"]=="trade" and m["symbol"]==s)
        coords = []
        for j,(_,price) in enumerate(series):
            px,py = x+27+92*j,267-price
            coords.append(f"{px},{py}")
            label(px-10,py+22,price,14,muted)
        out.append('<polyline fill="none" stroke="#008e85" stroke-width="3" points="'+" ".join(coords)+'"/>')
        if s in inputs:
            a = next(a for a in row["answers"] if a["symbol"]==s and a["actor"]=="local")
            label(x+16,298,'План входа '+str(a["trigger"]["level"])+'   •   OI '+str(inputs[s]["oi"]["value"]),17,navy,True)
            label(x+16,324,'Отмена '+str(a["cancel"]["level"])+'   /   цель '+str(a["target"]["level"]),16,muted)
        else:
            label(x+16,298,"Отсев радара",17,navy,True)
            label(x+16,324,row["rejected"][s],16,muted)
    label(28,375,"Енот проверяет входы по убыванию открытого интереса (OI). Альтернатива берёт лидера оборота.",16)
    label(28,400,f"Старт {linked.INITIAL} на вариант. Одна единица, комиссия {linked.FEE} за сторону. Выход через 60 с, без исполнения по уровням.",16)
    if report and report["status"]=="complete":
        require(len(report["shared"])==1 and report["shared"]==report["separate"],"Ambiguous result")
        for i,(role,a) in enumerate(zip(report["roles"],report["shared"][0]["accounts"],strict=True)):
            x = 22+i*350
            rect(x,420,336,168)
            label(x+16,451,NAMES[role],18,navy,True)
            net = a["net"]
            label(x+16,484,f"{net:+d} чистыми" if net else "0 чистыми",22,
                  teal if net>=0 else "#ac3c28",True)
            label(x+16,514,f'Счёт {a["cash"]}   /   комиссии {a["fees"]}',16)
            entries = [r for r in a["ledger"] if r["action"]=="enter"]
            if entries:
                entry = entries[0]
                sale = next(r for r in a["ledger"] if r["action"]=="exit")
                px = sale["after"]-sale["before"]+sale["fee"]
                label(x+16,542,f'{entry["key"][1]}   •   выход {px}',16,muted)
                if a["capital_skips"]:
                    label(x+16,570,f'B пропущен, осталось {entry["after"]}',16,muted)
            else:
                label(x+16,542,"Оба входа пропущены",16,muted)
    elif report and report["single_case"]:
        cards,pairs = _partial(report)
        for i,(name,net,details) in enumerate(cards):
            x = 22+i*350
            rect(x,420,336,168)
            label(x+16,450,name,18,navy,True)
            label(x+16,482,net,20,navy,True)
            for j,line in enumerate(details):
                label(x+16,511+22*j,line,15,muted)
        label(28,620,"Без общего рейтинга. "+(" · ".join(pairs) or "Нет подтверждённых пар."),16,muted)
    else:
        rect(22,420,1036,168)
        label(44,474,"Сравнение недоступно" if report else "Планы зафиксированы",22,navy,True)
        label(44,515,"Не хватает данных для общего результата." if report else
              "У каждой стратегии свой счёт. Третий вариант пропускает оба входа.",18,muted)
        label(44,550,"Пропуск цены не означает нулевой результат." if report else
              "Будущие цены в этот экран не входят.",17,muted)
    if not report or not report["single_case"] or report["status"]=="complete":
        label(28,623,"Одно наблюдение не доказывает прибыльность. Время зачисления и просадка доступны в HTML при полном исходе.",15,muted)
    label(28,654,"Статическая копия. Открытие файла не проверяет журнал. Сверьте квитанции через read --check.",15,navy,True)
    label(28,681,"Срез   "+digest,14,muted)
    label(28,705,"Исход   "+disclosure if disclosure else "Исход не раскрыт",14,muted)
    return "".join(out)+"</svg>\n"


def export(root,digest,disclosure=None,check=None):
    before,report = view(root,digest,disclosure)
    def screen(ext,result):
        draw = _html if ext=="html" else _svg
        return draw(before,report if result else None,digest,result)
    expected = case_export.bundle(screen,digest,disclosure)
    if check is not None:
        case_export.check(check,expected)
        return check.absolute()
    return case_export.publish(root.resolve().parent,expected,digest,disclosure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","reveal","read"))
    parser.add_argument("root",type=Path)
    parser.add_argument("digest",nargs="?")
    parser.add_argument("disclosure",nargs="?")
    parser.add_argument("--world",choices=("demo","reverse","gap","gap-b","gap-both"),default="demo")
    parser.add_argument("--check",type=Path,help="verify the exact set of exported files")
    args = parser.parse_args()
    if args.check is not None and args.action!="read":
        parser.error("--check is only available with read")
    digest,disclosure = args.digest,args.disclosure
    if args.action=="prepare":
        require(not digest,"New directory only")
        digest = prepare(args.root)
    elif args.action=="reveal":
        require(digest and not disclosure,"Need registration only")
        disclosure = reveal(args.root,digest,args.world)
    else:
        require(digest,"Missing original digest")
    try:
        folder = export(args.root,digest,disclosure,args.check)
    except Exception:
        if args.action!="read":
            print("Журнал записан. Квитанция для повтора read "+(disclosure or digest),
                  file=sys.stderr)
        raise
    stage = "after" if disclosure else "before"
    print(json.dumps(dict(verified=str(folder),html=str(folder/(stage+".html")),
                          svg=str(folder/(stage+".svg")))),file=sys.stderr)
    print(disclosure or digest)


if __name__=="__main__":
    try:
        main()
    except Exception as error:
        print("Проверка не пройдена. Не открывайте старые копии как новый результат.",
              type(error).__name__,file=sys.stderr)
        sys.exit(1)

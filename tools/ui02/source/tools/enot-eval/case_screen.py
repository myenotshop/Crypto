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
import minute_chart as chart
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
                                  for p in (__file__,case_pairs.__file__,case_export.__file__,chart.__file__)]))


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


def prepare(root,permission="normal"):
    require(permission in ("normal","held","held-b","unconfirmed","late-entry"),"Bad fixture")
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
    prefix = lr.seal_snapshot(root, pin, SID, prefix, root/"source", head)
    folder = root/"trial"
    key = trial.start(folder,root/"source",head,SID,D,dict.fromkeys(ROLES,"case1"),
                      [dict(fx.obs(prices[s],T+1100),symbol=s) for s in (A,B)],
                      needs=["oi"],outcome_source=tape.SOURCE,tape_wait_ms=5000)
    values = {s:result["measured"][s]["value"] for s in result["candidates"]}
    for role in ROLES:
        answers = _policy(role,candidates,values)
        trial.run(folder,key,role,lambda _:answers)
    # Synthetic permissions are sealed after decisions and before any outcome.
    permissions = [dict(kind="mark",source=SOURCE,through_ms=D,last=0,got_ms=D+100)]
    if permission=="late-entry":
        permissions[0]["last"] = 1
        permissions.insert(0,dict(kind="stop",source=SOURCE,seq=1,uid=A,
                                  effective_ms=D,got_ms=D+100))
    if permission in ("held","held-b"):
        permissions.append(dict(kind="stop_exit",source=SOURCE,seq=1,
                                uid=A if permission=="held" else B,
                                effective_ms=D+30000,got_ms=D+30100))
    if permission!="unconfirmed":
        permissions.append(dict(kind="mark",source=SOURCE,through_ms=Q,
                                last=len(permissions)-1,got_ms=Q+100))
    raw = as_bytes(permissions)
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
    elif name=="even":
        paths[B] = [70,70,30,70,70,70,72]
    elif name in ("gap","gap-b","gap-both"):
        for uid in { "gap": [A], "gap-b": [B], "gap-both": [A,B] }[name]:
            paths[uid].pop()
    else:
        require(name in ("demo","mid-gap","mid-gap-b"),"Unknown fixture")
    messages = {}
    for s,prices in paths.items():
        rows = messages[s] = []
        stream = "synthetic/trade/v1/"+s
        for i,p in enumerate(prices):
            h = D+10000*i
            if i!=2 or (name,s) not in (("mid-gap",A),("mid-gap-b",B)):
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


def _proof_times(evidence, selected):
    """Called only after _restore verified the registered roster and minute."""
    require(set(selected)==set(PLAN.initial),"Missing instrument clock")
    turnover = max(item["available_ms"] for item in selected.values())
    require(T<=turnover<=M.at_ms,"Turnover outside snapshot")
    raw = Path(evidence.path).read_bytes()
    require(trial.digest(raw)==evidence.head,"Listing journal changed")
    messages = json.loads(raw)
    # A covering mark can arrive before the events it certifies.
    # Track the contiguous prefix, ignoring repeated sequence numbers.
    received = set()
    through = 0
    need = None
    for event in messages:
        got = event["got_ms"]
        if got>M.deadline_ms:
            break
        if event["kind"]=="mark":
            if event["through_ms"]>=M.at_ms:
                need = event["last"] if need is None else min(need,event["last"])
        else:
            received.add(event["seq"])
            while through+1 in received:
                through += 1
        if need is not None and through>=need:
            return turnover,got
    raise ValueError("No complete listing proof")


def _timing(before):
    turnover,roster = before["proof_times"]
    first = f"Оборот всех трёх подтверждён за {D-turnover} мс до решения."
    if roster>D:
        when = f"через {roster-D} мс после решения"
    elif roster<D:
        when = f"за {D-roster} мс до решения"
    else:
        when = "в момент решения"
    return first+" Полнота списка подтверждена "+when+"."


def view(root,digest,disclosure=None):
    args,row,snap,msgs = _restore(root,digest)
    minutes = chart.series(M.rule,M.at_ms,row["selection"]["selected"],msgs)
    before = dict(row=row,snapshot=snap,minutes=minutes,
                  proof_times=_proof_times(args[2],row["selection"]["selected"]))
    if disclosure is None:
        return before,None
    raw = (root/"released").read_bytes()
    require(trial.digest(raw)==disclosure,"Wrong external outcome")
    source,receipt = json.loads(raw)
    require(source==digest,"Wrong decision")
    report = lr.compare(*args,[receipt])
    sessions = linked._verified([args[3][SID].ref],args[4][1][1][1],[receipt])
    sessions = linked._scheduled(sessions,report["planned_exits"])
    report["single_case"] = case_pairs.summarize(report,sessions,PLAN.grid)
    report["exit_facts"] = case_pairs.conditional_facts(report,sessions)
    return before,report


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:#142843;font:16px/1.45 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:22px}header,article,section{padding:16px 20px;border-radius:14px}
header{background:#102742;color:white;display:flex;align-items:center;justify-content:space-between;gap:12px}
h1,h2,p{margin:0 0 6px}h1{font-size:24px}h2{font-size:18px}small,footer{font-size:13px}
header strong{color:#83ecdb}small{color:#47617a}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
article,section{background:white;border:1px solid #d9e2eb;margin:12px 0 0}
svg{display:block;width:100%;height:auto}b{font-variant-numeric:tabular-nums;color:#145675}
.good{color:#087560}.bad{color:#ae3522}.line{padding-top:8px;border-top:1px solid #d9e2eb}
footer{padding:14px 2px;color:#486078;overflow-wrap:anywhere}.alert{background:#fff4e2}
@media(max-width:760px){.grid{grid-template-columns:1fr;gap:0}main{padding:10px}header{display:block}}
"""


def _chart(symbol, points):
    return (f'<svg viewBox="0 0 304 {chart.height(points)}" role="img" '
            f'aria-label="Цены {escape(str([p for _,_,p,_ in points]))}">'
            +chart.drawing(symbol,points)+'</svg>')


def _drawdown(dd):
    if not dd:
        return "Просадка неизвестна"
    if dd["exact"] is not None:
        return f'Просадка {dd["exact"]}'
    if dd["upper"] is None:
        return f'Просадка от {dd["lower"]} · верх неизвестен'
    return f'Просадка от {dd["lower"]} до {dd["upper"]}'


def _accounts(report):
    """Use only the verified single-case ledger and its own valuation."""
    summary = report["single_case"]
    accounts = {}
    if report["shared"] is not None:
        require(report["shared"]==report["separate"] and len(report["shared"])==1,
                "Ambiguous result")
        accounts = dict(zip(report["roles"],report["shared"][0]["accounts"],strict=True))
    names = dict(NAMES)
    if any(a["actor"]=="local" and a["status"]=="pass" for a in report["coverage"][0]["answers"]):
        names["local"] = "Енот · выбор по плану"
    cards = []
    for role in ROLES:
        v = summary["values"][role]
        ledger = v["ledger"]
        tail = ledger[-1] if ledger else None
        cash = tail["after"] if tail else linked.INITIAL
        locked = tail["locked"] if tail else 0
        dd = v["valuation"]["drawdown"]
        if role in accounts:
            account = accounts[role]
            require(account["cash"]==cash and account.get("locked",0)==locked,
                    "Position mismatch")
        net = v["net"]
        title = "Итог неизвестен" if net is None else f"{net:+d} чистыми" if net else "0 чистыми"
        lines = [f'Свободно {cash} · комиссии {v["fees"]}']
        name = v["key"][1] if v["key"] else None
        if v["state"]=="withheld":
            require(locked>0,"No open unit")
            lines += ["Выход запрещён",f"{name} · открыта 1 по {locked}"]
        elif v["state"]=="missing_exit":
            lines += ["Нет цены выхода",f"{name} · вход по {locked}"]
        elif v["state"]=="closed":
            sale, = (r for r in ledger if r["action"]=="exit")
            px = sale["after"]-sale["before"]+sale["fee"]
            lines += [f"{name} · выход {px}",f'Зачислено +{sale["at_ms"]-D} мс']
        elif v["state"]=="pass":
            lines.append("Отказ по правилу")
        lines += [_drawdown(dd)]
        for _,symbol in v["denied"]:
            lines.append(f"{symbol} · вход запрещён")
        for r in ledger:
            if r["action"]=="skip" and r["reason"]=="capital":
                lines.append(f'{r["key"][1]} · пропуск, доступно {r["before"]}')
        cards.append((names[role],title,lines,net))
    pairs = []
    for pair in summary["pairs"]:
        suffix = " при общей цене исполнения" if pair["conditional"] else ""
        pairs.append(f'{names[pair["left"]]} − {names[pair["right"]]} = {pair["delta"]:+d}'+suffix)
    return cards,"Без общего рейтинга. "+(" · ".join(pairs) or "Нет подтверждённых пар.")


def _unresolved(report):
    if report["status"] in ("unproven_exit","unproven_entry"):
        entry_gap = any(r["status"]=="unproven" for r in report["attempts"])
        if entry_gap and report["status"]=="unproven_exit":
            reason = "Допуск входа и выхода не подтверждён"
        else:
            reason = "Допуск входа не подтверждён" if entry_gap else "Допуск выхода не подтверждён"
        checks = (report["planned_exits"] or [])+(report["attempts"] or [])
        if any(r["status"]=="unproven" and r["reason"]=="no_mark" for r in checks):
            reason += " · нет отметки"
        # validate_choices checked the refusal for every candidate.
        return reason,f"Полный отказ · свободно {linked.INITIAL}, комиссий 0, открытых позиций 0, просадка 0."
    return "Сравнение недоступно","Не хватает данных или не установлен порядок исполнения."


def _conditional_lines(report):
    facts = report["exit_facts"]
    lines = []
    for role,label in (("local","Енот"),("A","Лидер оборота")):
        proof = facts["entries"][role]
        rows = proof["rows"]
        buy = next((r for r in rows if r["action"]=="enter"),None)
        notes = [s+" · вход запрещён" for _,s in proof["denied"]]
        notes += [r["key"][1]+" · мало средств" for r in rows if r["action"]=="skip"]
        if not buy:
            notes = notes or ["Пропуск по плану"]
            lines.append((label+" · "+", ".join(notes),f"Входов нет · свободно {linked.INITIAL}, комиссий 0"))
            continue
        key = buy["key"]
        first = (f'{label} · {key[1]} по {buy["locked"]}, комиссия {buy["fee"]}. '
                 f'После входа свободно {buy["after"]}.')
        if notes:
            first += " "+", ".join(notes)
        states = [branch[role] for branch in facts["branches"].values()]
        # Group outcomes under one permission for the unit actually held.
        by_state = {}
        for state in states:
            require(by_state.setdefault(state["state"],state)==state,"Non-unique role outcome")
        floor = min(v["minimum"] for v in states)
        if "missing_exit" in by_state:
            last = f"Нет цены выхода. Свободно от {floor}. Состояние позиции и итог неизвестны."
        elif len(by_state)==2:
            held,sold = by_state["withheld"],by_state["closed"]
            last = (f'Возможны два исхода · открыта, свободно {held["cash"]}, комиссия {held["fees"]} '
                    f'или закрыта, свободно {sold["cash"]}, комиссии {sold["fees"]}.')
        else:
            state = states[0]
            title = "Открыта · выход запрещён" if state["state"]=="withheld" else "Закрыта"
            last = f'{title} · свободно {state["cash"]}, комиссии {state["fees"]}.'
        lines.append((first,last))
    return lines


def _entry_note(report):
    if not report:
        return ""
    batch = report["entry_round"]
    proofs = [r["proof_ms"] for r in report["attempts"]]
    require(report["ledger_basis"]=="retrospective" and batch["status"]=="atomic_batch"
            and batch["at_ms"]==D and proofs, "Missing reservation evidence")
    if None in proofs:
        return "Допуск входов не доказан. Резерв не подтверждает покупку."
    if any(r["status"]=="denied" for r in report["attempts"]):
        return "Карточки показывают реконструкцию. Вариант с резервом учитывает время отказа."
    lag = max(proofs)-D
    when = f"через {lag} мс" if lag>0 else "в ту же миллисекунду, порядок неизвестен"
    return f"Проводки восстановлены позже. Допуск входов подтверждён {when}. Резерв не означает покупку."


def _reserve_lines(report):
    if not report:
        return []
    variants = report["entry_round"]["variants"]
    if len(variants)!=1:
        return []
    account = variants[0]["accounts"]["local"]
    if not account["released"]:
        return []
    release, = account["released"]
    first,second = account["decisions"]
    require(first["action"]=="reserve" and first["key"]==release["key"]==(SID,A)
            and second["key"]==(SID,B) and second["action"]=="skip"
            and release["at_ms"]>D, "Unexpected reservation pattern")
    result,curve = account["settled"],account["valuation"]
    node = curve["nodes"][0]
    require(not result["ledger"] and node["at_ms"]==D and node["reserved"]==first["amount"]
            and node["free"]==first["free"], "Inconsistent reserve view")
    return ["Енот с резервом · один раунд",
            f'На A отложено {node["reserved"]}, свободно {node["free"]}. B пропущена. Запрет A получен через {release["at_ms"]-D} мс.',
            f'Остаток {result["cash"]} · комиссии {result["fees"]} · '+_drawdown(curve["drawdown"])]


def _results(report):
    if report is None:
        return ('<section><h2>Исход закрыт</h2>Решения сохранены. Для раскрытия запустите '
                'reveal с контрольной суммой исходного среза.</section>')
    if not report["single_case"]:
        reason,known = _unresolved(report)
        detail = ""
        if report.get("exit_facts"):
            detail = "".join(f'<p><b>{escape(first)}</b><br>{escape(last)}</p>'
                             for first,last in _conditional_lines(report))
            detail += "<p>Для одного инструмента допуск общий.</p>"
        return (f'<section class="alert"><h2>{escape(reason)}</h2>{detail}'
                f'{escape(known)} Без общего рейтинга.</section>')
    cards,note = _accounts(report)
    html = []
    for role,(name,title,lines,net) in zip(ROLES,cards,strict=True):
        shade = "bad" if net and net<0 else "good" if net else ""
        detail = "<br>".join(map(escape,lines))
        v = report["single_case"]["values"][role]
        if net is not None:
            detail += f'<div>До затрат {net+v["fees"]:+d}</div>'
        if v["key"]:
            entry = next(r for r in v["ledger"] if r["action"]=="enter")
            detail += f'<small>Вход {entry["locked"]}, осталось {entry["after"]}</small>'
        html.append(f'<article><h2>{escape(name)}</h2><p class="{shade}"><strong>{title}</strong></p>'
                    f'<div class="line">{detail}</div></article>')
    alert = "" if report["status"]=="complete" else f'<section class="alert">{escape(note)}</section>'
    return '<div class="grid">'+"".join(html)+'</div>'+alert


def render(root,digest,disclosure=None):
    return _html(*view(root,digest,disclosure),digest,disclosure)


def _html(before,report,digest,disclosure):
    row = before["row"]
    data = {c["symbol"]:c["inputs"] for c in before["snapshot"]["candidates"]}
    cards = []
    for uid in PLAN.initial:
        points = before["minutes"][uid]
        measure = row["selection"]["selected"][uid]
        intro = f'<h2>{escape(uid)} · оборот {measure["value"]}</h2>'+_chart(uid,points)
        if uid in row["rejected"]:
            plan = '<p>Отсев · '+escape(row["rejected"][uid])+'</p><small>До оценки не дошёл</small>'
        else:
            item = data[uid]
            answers = {a["actor"]:a for a in row["answers"] if a["symbol"]==uid}
            local = answers["local"]
            simple = "вход" if answers["A"]["status"]=="idea" else "пропуск"
            plan = f'<p>Цена {item["price"]["value"]} · OI <b>{item["oi"]["value"]}</b></p>'
            if local["status"]=="pass":
                plan += '<div>План Енота · пропуск</div>'
            else:
                plan += (f'<div>План Енота · вход {local["trigger"]["level"]}</div>'
                         f'<div>Отмена {local["cancel"]["level"]} · цель {local["target"]["level"]}</div>')
            plan += f'<small>По обороту · {simple} · отказ без входа</small>'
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
<p>Оборот от {M.rule.reject_below} за минуту. Енот проверяет запланированные входы по убыванию открытого интереса (OI).
Простое правило берёт лидера оборота. Третий вариант пропускает оба входа.</p>
<small>Цена и секунды от начала M1, совпадения по номеру · своя шкала у каждого графика · конец M1 за 1500 мс до решения.
<br>{_timing(before)}</small></section>
<div class="grid">{"".join(cards)}</div>
<section><h2>Один счёт на вариант · старт {linked.INITIAL}</h2>
<p>Покупка одной единицы. Комиссия {linked.FEE} за сторону. Если купить A, останется {linked.INITIAL-cost[A]}, на B нужно {cost[B]}.
Уровни описывают план. Выход запланирован через 60 с, без исполнения по уровням.</p>
<small>Комиссия списывается только при исполнении. Просадка на сетке 10 с в условных единицах.
Деньги освобождаются при зачислении.</small></section>
{("<p class=alert>"+escape(_entry_note(report))+"</p>") if report else ""}
{_results(report)}
{"".join("<p>"+escape(line)+"</p>" for line in _reserve_lines(report))}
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
    extra = max(chart.height(v) for v in before["minutes"].values())-92
    reserve = _reserve_lines(report)
    offset = 84 + 96*bool(reserve)
    total = 773+extra+(offset if report else 0)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{total}" viewBox="0 0 1080 {total}">',
           f'<rect width="1080" height="{total}" fill="#eff4f8"/>']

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
    label(28,130,f"Оборот от {M.rule.reject_below} за минуту. Цена и секунды от начала M1. При равном времени — по номеру.",17)
    label(28,156,_timing(before),15,navy,True)
    out.append('<g transform="translate(0 29)">')
    for i,s in enumerate(PLAN.initial):
        x = 22+i*350
        rect(x,148,336,210+extra)
        label(x+16,180,s,19,navy,True)
        label(x+176,180,'Оборот '+str(row["selection"]["selected"][s]["value"]),17,muted)
        out.append(f'<g transform="translate({x+16} 185)">'
                   +chart.drawing(s,before["minutes"][s])+'</g>')
        if s in inputs:
            a = next(a for a in row["answers"] if a["symbol"]==s and a["actor"]=="local")
            if a["status"]=="pass":
                label(x+16,305+extra,"План Енота · пропуск",17,navy,True)
                label(x+16,332+extra,"OI "+str(inputs[s]["oi"]["value"]),16,muted)
            else:
                label(x+16,305+extra,'План входа '+str(a["trigger"]["level"])+'   •   OI '+str(inputs[s]["oi"]["value"]),17,navy,True)
                label(x+16,332+extra,'Отмена '+str(a["cancel"]["level"])+'   /   цель '+str(a["target"]["level"]),16,muted)
        else:
            label(x+16,305+extra,"Отсев радара",17,navy,True)
            label(x+16,332+extra,row["rejected"][s],16,muted)
    out.append(f'<g transform="translate(0 {16+extra})">')
    label(28,375,"Енот проверяет входы по убыванию открытого интереса (OI). Альтернатива берёт лидера оборота.",16)
    label(28,400,f"Старт {linked.INITIAL} на вариант. Одна единица, комиссия {linked.FEE} за сторону. План выхода через 60 с, без сделок по уровням.",16)
    if report and report["single_case"]:
        cards,note = _accounts(report)
        for i,(name,title,lines,net) in enumerate(cards):
            x = 22+i*350
            rect(x,420,336,212)
            label(x+16,449,name,18,navy,True)
            color = "#ac3c28" if net and net<0 else teal if net else navy
            label(x+16,480,title,21,color,True)
            for j,line in enumerate(lines):
                label(x+16,509+22*j,line,15,muted)
        if report["status"]!="complete":
            label(28,660,note,15,muted)
    elif report and report.get("exit_facts"):
        reason,known = _unresolved(report)
        rect(22,420,1036,223,"#fff7e6")
        label(44,451,reason,20,navy,True)
        for i,(first,last) in enumerate(_conditional_lines(report)):
            label(44,483+i*60,first,16,navy,True)
            label(44,506+i*60,last,16,muted)
        label(44,596,known,16,navy,True)
        label(44,622,"Для одного инструмента допуск общий. Без общего рейтинга.",15,muted)
    else:
        rect(22,420,1036,168)
        title,known = _unresolved(report) if report else (
            "Планы зафиксированы","У каждой стратегии свой счёт. Третий вариант пропускает оба входа.")
        label(44,474,title,22,navy,True)
        label(44,515,known,18,muted)
        label(44,550,"Без общего рейтинга." if report else "Будущие цены в этот экран не входят.",17,muted)
    if report:
        label(28,708,_entry_note(report),15,navy,True)
        label(28,686,"Просадка на сетке 10 с. Для открытой позиции указана цена входа. Один случай не доказывает прибыльность.",15,muted)
    if reserve:
        rect(22,722,1036,88,"#e4f6f2")
        for i,line in enumerate(reserve):
            label(38,745+i*25,line,16,navy,i==0)
    out.append(f'<g transform="translate(0 {offset})">' if report else "<g>")
    label(28,654,"Статическая копия. Открытие файла не проверяет журнал. Сверьте квитанции через read --check.",15,navy,True)
    label(28,681,"Срез   "+digest,14,muted)
    label(28,705,"Исход   "+disclosure if disclosure else "Исход не раскрыт",14,muted)
    return "".join(out)+"</g></g></g></svg>\n"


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
    parser.add_argument("--world",choices=("demo","even","reverse","gap","gap-b","gap-both","mid-gap","mid-gap-b"))
    parser.add_argument("--permission",choices=("normal","held","held-b","unconfirmed","late-entry"),
                        help="synthetic permission evidence for prepare only")
    parser.add_argument("--check",type=Path,help="verify the exact set of exported files")
    args = parser.parse_args()
    if args.permission is not None and args.action!="prepare":
        parser.error("--permission is only available with prepare")
    if args.world is not None and args.action!="reveal":
        parser.error("--world is only available with reveal")
    if args.check is not None and args.action!="read":
        parser.error("--check is only available with read")
    digest,disclosure = args.digest,args.disclosure
    if args.action=="prepare":
        require(not digest,"New directory only")
        digest = prepare(args.root,args.permission or "normal")
    elif args.action=="reveal":
        require(digest and not disclosure,"Need registration only")
        disclosure = reveal(args.root,digest,args.world or "demo")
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

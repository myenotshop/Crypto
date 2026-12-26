"""Self-contained inspection of the fixed synthetic fixture, no external data."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import linked
import trial
from test_linked import demo

REVISION = "0f06ec2b5253f5073c24d7474e640fc3a7f21465"
A, B, C = "TEST-A", "TEST-B", "TEST-C"
ORDER = [(2,"До обеих проверок","Сначала выход из TEST-A. На B хватает денег, после покупки остаётся 8. Для C нужно 51."),
         (1,"Между проверками","На B есть только 10. Затем выход из A возвращает 99, и C проходит. На C потеряно 12 с комиссиями."),
         (0,"После обеих проверок","Обе заявки проверены, пока свободно лишь 10. Выход из A происходит позднее. Второй сделки нет.")]
NAMES = {"local":"Енот", "A":"Модель A", "B":"Модель B"}
ACTIONS = {"enter":"Вход", "exit":"Выход", "skip":"Не хватило средств"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def audit(run, cards, prices):
    """Independent cash arithmetic. Only this 1-unit, no-gap fixture is supported."""
    balance = 101
    holding = {}
    fees = gross = 0
    attempts = set()
    sequence = []
    for row in run["ledger"]:
        key, action = tuple(row["key"]), row["action"]
        c = cards[key]
        check(c["status"] == c["action"] == "idea" and c["side"]=="long", "Not a long idea")
        buy = c["trigger"]["level"]
        check(c["confirmation"]["value"] == buy and c["actor"]=="local", "Wrong price or actor")
        check(row["before"]==balance and action in ACTIONS, "Invalid balance or action")
        fee = int(action != "skip")
        check(row["fee"] == fee, "Fee mismatch")
        if action == "exit":
            check(key in holding and row["at_ms"]==c["at_ms"]+60000, "Bad exit")
            price = prices[key]
            pnl = price-holding.pop(key)
            check(row["net"] == pnl-2, "Wrong trade result")
            gross += pnl
            balance += price-fee
        else:
            check(key not in attempts and row["at_ms"]==c["at_ms"], "Duplicate or late entry")
            attempts.add(key)
            if action=="enter":
                check(balance >= buy+1, "Overdraw")
                holding[key]=buy
                balance -= buy+1
            else:
                check(balance < buy+1 and row["reason"]=="capital", "Incorrect rejection")
        fees += fee
        sequence.append((action,key[1]))
        check(row["after"] == balance and sum(holding.values())==row["locked"], "Posting mismatch")
    check(not holding and not run["open_keys"] and balance==run["cash"], "Closing balance mismatch")
    check(attempts == {k for k,c in cards.items() if c["action"]=="idea"}, "Lost idea")
    check(gross == run["gross_closed"] and fees==run["fees"]
          and balance-101 == gross-fees == run["net"], "Total mismatch")
    return tuple(sequence)


def session(root):
    refs, pin, heads = demo(root)
    results = linked.evaluate(refs,pin,heads)
    check(results == linked.evaluate(refs,pin,heads), "Unstable replay")
    cards, prices, sessions = {}, {}, []
    for (folder,p), head in zip(refs,heads):
        result = trial.release(folder,p,None,expected_head=head)
        rows = trial.j.load(folder/"brain.jsonl",head)
        snap = next(x for x in rows if x["kind"]=="snapshot")
        check(not any(x["kind"]=="recheck" for x in rows), "Only a clean fixture")
        index = {(c["actor"],c["symbol"]):c for c in result["cards"]}
        check(len(index)==9 and len(result["cards"])==9, "Incomplete group")
        table=[]
        for x in snap["candidates"]:
            sym = x["symbol"]
            key = snap["id"],sym
            prices[key] = result["future"]["prices"][sym]
            cards[key] = index["local",sym]
            choices=[]
            for role in NAMES:
                c = index[role,sym]
                recorded = next(r for r in rows if r["id"] == c["id"])
                check(c["status"] == c["action"] == recorded["action"]
                      and c["status"] in ("idea","pass"), "Decision mismatch")
                choices.append(c["status"])
            table.append((sym, x["inputs"]["price"]["value"], x["inputs"]["oi"]["value"],choices))
        sessions.append((cards[snap["id"],A]["at_ms"],table))
    runs = results["local"]["diagnostic"]["runs"]
    check(len(runs)==3 and results["local"]["status"]=="order_sensitive", "Unexpected fixture")
    seq = [audit(r,cards,prices) for r in runs]
    check([s.index(("exit",A)) for s in seq] == [3,2,1], "Event order changed")
    check([r["net"] for r in runs] == [8,-4,9], "Recheck narrative after fixture changes")
    return sessions, runs


def clock(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime("%H:%M:%S.%f")[:-3]


def number(x):
    return ("+" if x>0 else "−" if x<0 else "")+str(abs(x))


def matrix(t,rows):
    body=""
    for s,p,oi,choices in rows:
        cells="".join('<td class="pick">Идея</td>' if v=="idea" else "<td>Пропуск</td>" for v in choices)
        body+=f"<tr><th>{escape(s)}</th><td>{p}</td><td>{oi}</td>{cells}</tr>"
    return f"""<section><h3>{clock(t)} UTC</h3><div class="wide"><table>
    <thead><tr><th>Пара</th><th>Цена</th><th>OI</th><th>Енот</th><th>Роль A</th><th>Роль B</th></tr></thead>
    <tbody>{body}</tbody></table></div></section>"""


def scene(i,title,why,run):
    rows=""
    for n,v in enumerate(run["ledger"],1):
        a = v["action"]
        rows+=f"""<tr><td>{n}</td><td>{clock(v['at_ms'])}</td><th>{v['key'][1]}</th>
        <td class="{a}">{ACTIONS[a]}</td><td>{v['before']}</td><td>{number(v['after']-v['before'])}</td>
        <td>{v['fee']}</td><th>{v['after']}</th></tr>"""
    g,f,z,b = [run[k] for k in ("gross_closed","fees","net","cash")]
    color = "loss" if z<0 else "gain"
    return f"""<section class="scene s{i}" id="path{i}">
    <h3>{title}</h3><div class="summary"><div><span>До комиссий</span><b>{number(g)}</b></div>
    <div><span>Комиссии</span><b>−{f}</b></div><div class="{color}"><span>Чистый итог</span><b>{number(z)}</b></div>
    <div><span>Остаток</span><b>{b}</b></div></div><p class="why">{why}</p>
    <div class="wide"><table class="moves" aria-label="Проводки"><thead><tr><th>№</th><th>Время UTC</th>
    <th>Пара</th><th>Событие</th><th>Было</th><th>Изменение</th><th>Комиссия</th><th>Стало</th></tr></thead>
    <tbody>{rows}</tbody></table></div><small>Комиссия уже включена в изменение остатка. Все суммы в условных единицах.</small></section>"""


def render(root):
    sessions, runs = session(root)
    tabs = "".join(f'<label for="p{i}">{name}</label>' for i,name,_ in ORDER)
    inputs = "".join(f'<input type="radio" name="order" id="p{i}" aria-controls="path{i}"'+
                     (' checked' if i==1 else '')+'>' for i,_,_ in ORDER)
    body = "".join(scene(i,t,w,runs[i]) for i,t,w in ORDER)
    tables = "".join(matrix(*s) for s in sessions)
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Енот · Порядок событий</title>
<style>{Path(__file__).with_name('replay_view.css').read_text(encoding="utf-8")}</style></head>
<body><main><header><strong><i>◈</i> ЕНОТ <em>/ ШТАБ 3.1</em></strong><span>СИМУЛЯЦИЯ · M1</span></header>
<div class="intro"><div class="tag">РАЗБОР 01 &nbsp; / &nbsp; ОДНА МЕТКА ВРЕМЕНИ</div>
<h1>Когда деньги снова доступны?</h1>
<p>На старте 101 единица. Покупка TEST-A за 90 и комиссия 1 оставляют 10.
Через минуту продажа TEST-A и проверка двух новых заявок попадают в одну миллисекунду.</p></div>
<article><h2>Когда зачислить выручку за TEST-A?</h2>
<p>Переключите порядок. Сначала проверяется TEST-B, затем TEST-C. Карточки и цены во всех вариантах одинаковые.</p>
<fieldset><legend>Момент зачисления выручки</legend>{inputs}<div class="tabs">{tabs}</div>{body}</fieldset></article>
<details open><summary>Исходные решения · 18 карточек</summary>
<p>Два среза, три пары и три имитатора. A и B в шапке таблицы обозначают роли консультантов. Выше показан только отдельный счёт Енота.
Правила выбора заданы тестом. Идея может остаться без исполнения.</p>
<div class="matrices">{tables}</div><small>OI — открытый интерес. В примере приоритет выше у большего OI. Цены взяты в момент решения.</small></details>
<details><summary>Откуда взялись суммы</summary>
<p>Условный вход на одну единицу при совпадении цены среза, подтверждения и условия. При выходе через 60 секунд цена TEST-A равна 100, TEST-B — 103, TEST-C — 40. За вход и выход списывается по 1. Кешбэка нет.</p>
<p>Все карточки записаны до раскрытия исходов. Для каждой проводки заново проверены остаток, занятые средства и комиссия. Порядок событий задан условиями опыта.</p>
<p>Это вымышленный пример для проверки учёта. Он не доказывает прибыльность. Отдельная проверка отзыва данных между срезами и соответствия статуса карточке описана в <a href="https://github.com/myenotshop/Crypto/pull/171">№171</a>.</p>
<a href="https://github.com/myenotshop/Crypto/tree/{REVISION}/tools/enot-eval">Исходная сборка · {REVISION[:8]}</a></details>
<footer>ЕНОТ &nbsp; / &nbsp; 26.12.2026 <span>Вымышленные цены · Без реальных заявок</span></footer></main></body></html>"""


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        page = render(Path(tmp))
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as f:
        f.write(page)

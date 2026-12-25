# запуск из tools/brain02: OLD=<старый brain02> python3 -B verify_old.py
import sys,os,random,subprocess,tempfile,json,sqlite3
from pathlib import Path
import fixture as f
from journal import *
from review import *
from review import confirmed_price
n=0
def ok(c,m):
    global n;n+=1
    assert c,m
T=f.T;at=T+1000;R=random.Random(4)
def Q(v,e,a,ver=None,s="TEST-A"):return dict(symbol=s,source="x",value=v,event_ms=e,available_ms=a,verified_ms=ver)
# 1. случайные потоки против независимого эталона
for i in range(20000):
    qs=[]
    for k in range(R.randrange(8)):
        e=at+R.randrange(-3000,300);a=e+R.randrange(-20,900);v=R.choice([None,a+R.randrange(-10,500)])
        qs.append(Q(100+k,e,a,v,R.choice(["TEST-A"]*4+["TEST-B"])))
    good=[(q["event_ms"],q["available_ms"],i) for i,q in enumerate(qs) if q["symbol"]=="TEST-A" and q["event_ms"]<=q["available_ms"]<=at]
    c=with_confirmation(f.card("t","TEST-A",at),iter(qs));got=c["confirmation"];check(c)
    if not good: ok(got is None and confirmed_price(c)["state"]=="missing",qs)
    else:
        w=qs[max(good)[2]];v=w["verified_ms"];known=v is not None and w["available_ms"]<=v<=at
        st="stale" if at-w["event_ms"]>2000 else "ok" if known else "unverified"
        ok(got["value"]==w["value"] and got["verified_ms"]==(v if known else None) and confirmed_price(c)["state"]==st,qs)
print("поток",n)
# 2. старая метка, пришла только что / на 1 мс позже решения / граница возраста
for q,want in ((Q(90,at-60000,at-1,at),"stale"),(Q(90,at-10,at+1),"missing"),(Q(90,at-10,at,at),"ok"),
               (Q(90,at-2000,at-1,at),"ok"),(Q(90,at-2001,at-1,at),"stale")):
    ok(confirmed_price(with_confirmation(f.card("t","TEST-A",at),[q]))["state"]==want,want)
c=with_confirmation(f.card("t","TEST-A",at),[Q(101,at-100,at-90,at-80),Q(90,at-60000,at-1,at)])
ok(c["confirmation"]["value"]==101,"опоздавшая вытеснила новую")
# 3. старый экспорт и база, созданные старым кодом
old=os.environ["OLD"]
with tempfile.TemporaryDirectory() as d:
    db=d+"/o.sqlite";o=subprocess.run([sys.executable,"-B","app.py",db,"--demo"],cwd=old,capture_output=True,text=True,check=True)
    head=o.stdout.split("Последний хеш: ")[1].strip()
    before=json.loads(subprocess.run([sys.executable,"-B","review.py",db+".jsonl","--head",head,"--json"],cwd=old,capture_output=True,text=True,check=True).stdout)
    new=review(load(db+".jsonl",head))
    ok([x["confirmation"] for x in new["cards"]]==[dict(state="legacy")]*3,"legacy")
    for x in new["cards"]:x.pop("confirmation")
    ok(json.loads(json.dumps(new))==before,"старый разбор изменился")
    j=Journal(db,lambda:at+5)
    for r in f.market("n",T):j.add(r)
    c=with_confirmation(f.card("n","TEST-A",at),[Q(101,at-100,at-90,at-80)]);j.add(c);ok(j.add(c) is False,"повтор")
    h2=j.export(d+"/n.jsonl");a=review(j.rows());j.close();j=Journal(db)
    ok(review(j.rows())==a==review(load(d+"/n.jsonl",h2)),"перезапуск")
    ok(a["cards"][-1]["confirmation"]["value"]==101,"цена")
    r=subprocess.run([sys.executable,"-B","review.py",d+"/n.jsonl","--head",h2],cwd=old,capture_output=True,text=True);ok(r.returncode==0,"старый код читает новый экспорт")
    # прямого импорта в журнал нет: строки load() не принимаются
    k=Journal(":memory:")
    try:k.add(load(db+".jsonl",head)[0]);ok(False,"?")
    except ValueError:ok(True,"")
print("всего",n)

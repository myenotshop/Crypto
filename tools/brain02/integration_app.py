"""HQ-LINK-05 local fixture only. No orders, external connections, or live data."""
import argparse,json,threading,re
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from mono_gate import Ledger,need,canonical
from attempt_ledger import BAD, CATEGORY, collect, stored
from audit_ledger import audit_record
import paper_frames
import sqlite3

def validate_card(fields):
    # Legacy fixture requests are retained; the new form opts into a versioned contract.
    if "schema" not in fields:return
    need(type(fields["schema"]) is int and fields["schema"]==1,"Неизвестная схема карточки")
    need(set(fields)=={"schema","action","style","reason","needs","plan"},"Поля карточки")
    need(fields["action"] in ("idea","pass","unknown") and fields["style"] in ("scalp","intraday"),"Действие или стиль")
    def bounded(x,n,required=False):
        return isinstance(x,str) and len(x)<=n and (not required or bool(x.strip()))
    need(bounded(fields["reason"],1000,True) and bounded(fields["needs"],1000),"Причина или вопрос")
    plan=fields["plan"]
    if fields["action"]!="idea":need(plan is None,"Для пропуска нет плана");return
    need(isinstance(plan,dict) and set(plan)=={"side","trigger","cancel","target","minutes"},"Нет полного плана")
    need(plan["side"] in ("long","short"),"Сторона плана")
    need(all(bounded(plan[k],500,True) for k in ("trigger","cancel","target")),"Условия плана")
    need(isinstance(plan["minutes"],str) and re.fullmatch(r"[0-9]{1,4}",plan["minutes"]) and 1<=int(plan["minutes"])<=1440,"Срок плана")

def read_decisions(db, rid=None):
    """Quarantine individual rows, even malformed SQLite TEXT, before HTTP encoding."""
    sql = """SELECT CAST(id AS BLOB),typeof(id),CAST(request AS BLOB),typeof(request),
                    CAST(result AS BLOB),typeof(result) FROM decisions """
    rows = (db.execute(sql+"ORDER BY rowid DESC LIMIT 100") if rid is None
            else db.execute(sql+"WHERE id=?", (rid,)))
    valid, skipped = [], 0
    for key, kind, req, req_type, raw, raw_type in rows:
        try:
            need(kind=="text","id_format")
            request, result = stored(req,req_type), stored(raw,raw_type)
            audit_record(db,key.decode(),request,result,has_links=True,has_rejections=True)
            canonical(result).encode("utf-8")
            valid.append(result)
        except BAD:
            skipped += 1
    return valid, skipped


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def paper_error(self,e):
        if getattr(e,"sqlite_errorcode",0) & 255 in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
            return self.out(503,{"error":"Журнал занят. Повтори шаг позже."})
        return self.out(409,{"error":"Срез M1 или сохранённая история не прошли проверку"})
    def local(self):
        hosts={f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
        return self.headers.get("Host") in hosts and self.headers.get("Origin") in {None,*("http://"+h for h in hosts)}
    def out(self,status,data,kind="application/json"):
        body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        # Forbid external access even if an experimental HTML makes a network request.
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        if not self.local():return self.out(403,{"error":"Только локально"})
        paper=re.fullmatch(r"/api/bridge/paper/([A-Za-z0-9._-]{1,64})",self.path)
        if paper:
            try:
                with self.server.ledger.lock:
                    report=paper_frames.snapshot(self.server.ledger.db,paper.group(1),self.headers.get("X-Fixture-Checkpoint"))
            except (ValueError,KeyError,TypeError,OverflowError,RecursionError,sqlite3.Error) as e:
                return self.paper_error(e)
            return self.out(200,report)
        if self.path=="/api/bridge/attempts":
            try:
                report=collect(self.server.fixture_path)
            except (ValueError,OSError,sqlite3.Error):
                return self.out(503,{"error":"Не удалось проверить журнал попыток"})
            for item in report["attempts"]:
                item.pop("id",None)
            return self.out(200,report)
        receipt=re.fullmatch(r"/api/bridge/receipt/([A-Za-z0-9_-]{1,80})",self.path)
        if receipt:
            with self.server.ledger.lock:
                rows,skipped=read_decisions(self.server.ledger.db,receipt.group(1))
            if skipped:return self.out(409,{"error":"Квитанция не прошла проверку"})
            if not rows:return self.out(404,{"error":"Нет квитанции"})
            return self.out(200,rows[0])
        if self.path=="/":
            # Only the shared calculation and chart. Never mount the market page or its stores.
            try:
                html=(self.server.radar/"fixture.html").read_text(encoding="utf-8")
                for name in ("radar.js","focus.js"):
                    token="/* "+name+" */"
                    source=(self.server.radar/name).read_text(encoding="utf-8")
                    if html.count(token)!=1 or not source.strip() or "</script" in source.lower():
                        raise ValueError(name)
                    html=html.replace(token,source)
            except (OSError,ValueError):
                return self.out(503,"Учебный стенд · синтетика. Не удалось загрузить страницу.".encode(),"text/plain")
            return self.out(200,html.encode(),"text/html")
        if self.path in ("/bridge_client.cjs","/transport.cjs","/outbox.cjs","/bridge_form.js"):
            try:
                source=(self.server.radar/self.path[1:]).read_bytes()
            except OSError:
                return self.out(404,{"error":"Компонент стенда недоступен"})
            return self.out(200,source,"text/javascript")
        if self.path in ("/api/bridge/history","/api/bridge/history?with_count=1"):
            with self.server.ledger.lock:
                parsed,skipped=read_decisions(self.server.ledger.db)
                count=self.server.ledger.db.execute("SELECT count(*) FROM decisions").fetchone()[0]
            return self.out(200,{"rows":parsed,"total":count,"skipped":skipped} if "with_count" in self.path else parsed)
        if self.path=="/api/bridge/history-count":
            with self.server.ledger.lock:
                count=self.server.ledger.db.execute("SELECT count(*) FROM decisions").fetchone()[0]
            return self.out(200,{"total":count})
        return self.out(404,{"error":"Не найдено"})
    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type")!="application/json":return self.out(403,{"error":"Только локально"})
        try:
            n=int(self.headers.get("Content-Length","0"));need(0<n<=128000,"Размер запроса")
            p=json.loads(self.rfile.read(n));need(isinstance(p,dict),"Формат")
            ledger=self.server.ledger
            kind=self.path
            if kind=="/api/bridge/paper":
                try:
                    with ledger.lock:
                        result=paper_frames.append(ledger.db,p,self.headers.get("X-Fixture-Checkpoint"))
                except (ValueError,KeyError,TypeError,OverflowError,RecursionError,sqlite3.Error) as e:
                    return self.paper_error(e)
            elif kind=="/api/bridge/select":
                need(p["binding"]["mode"]=="fixture","Только тест")
                result={"selection":ledger.select(p["binding"],p["origin"],p["mono"],p["localId"])}
            elif kind=="/api/bridge/observe":
                need(p["event"]["mode"]=="fixture","Только тест")
                with ledger.lock:
                    row=ledger.db.execute("SELECT selection FROM local_choices WHERE local_id=?",(p["localId"],)).fetchone()
                    need(row is not None and row[0]==p["selection"],"Чужой выбор")
                result=ledger.observe(p["selection"],p["event"])
            elif kind=="/api/bridge/decide":
                need(p["binding"]["mode"]=="fixture","Только тест")
                need(isinstance(p["fields"],dict),"Нет карточки")
                return self.decide(ledger,p)
            else:return self.out(404,{"error":"Не найдено"})
            self.out(200,result)
        except (ValueError,TypeError,KeyError,OverflowError) as e:self.out(409,{"error":str(e)})
    def decide(self,ledger,p):
        rid=p.get("requestId")
        need(isinstance(rid,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}",rid),"Некорректный ID")
        raw=canonical(p)
        cut=ledger.clock()
        with ledger.lock:
            old=ledger.db.execute("""SELECT CAST(request AS BLOB),typeof(request),CAST(error AS BLOB),
                                     typeof(error) FROM rejected_decisions WHERE id=?""",(rid,)).fetchone()
            if old:
                if old[1]!="text" or old[0]!=raw.encode():return self.out(409,{"error":"Ключ занят отклонённым запросом"})
                if ledger.db.execute("SELECT 1 FROM decisions WHERE id=?",(rid,)).fetchone():
                    return self.out(409,{"error":"Конфликт записей"})
                reason=old[2].decode(errors="replace") if old[3]=="text" else None
                if reason not in CATEGORY:reason="Причина отказа не подтверждена"
                return self.out(409,{"error":reason,"rejected":True,"requestId":rid})
            if read_decisions(ledger.db,rid)[1]:
                return self.out(409,{"error":"Квитанция не прошла проверку"})
            try:
                validate_card(p["fields"])
                if "correctionOf" in p:need(isinstance(p["correctionOf"],str),"Нет исходного отказа")
                result=ledger.decide(rid,p["selection"],p["binding"],p["origin"],p["mono"],p["through"],p["client_acks"],fields=p["fields"],local_id=p["localId"],transport=p["transport"],failed_sequences=p["failedSequences"],stream_stopped=p.get("streamStopped"),decision_ingress=cut,correction_of=p.get("correctionOf"))
            except (ValueError,TypeError,KeyError,OverflowError) as e:
                if ledger.db.execute("SELECT 1 FROM decisions WHERE id=?",(rid,)).fetchone():
                    return self.out(409,{"error":str(e)})
                with ledger.db:ledger.db.execute("INSERT INTO rejected_decisions VALUES(?,?,?)",(rid,raw,str(e)))
                return self.out(409,{"error":str(e),"rejected":True,"requestId":rid})
        return self.out(200,result)

def make(db,radar,port=0):
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.radar=Path(radar);server.ledger=Ledger(db)
    server.fixture_path=Path(db).resolve()
    conn=server.ledger.db
    paper_frames.install(conn)
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rejected_decisions'").fetchone():
        # Preserve the pre-upgrade gap across restarts, even after the first new refusal.
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS fixture_rejection_history_gap(marker INTEGER)")
            conn.execute("CREATE TABLE IF NOT EXISTS rejected_decisions(id TEXT PRIMARY KEY,request TEXT NOT NULL,error TEXT NOT NULL)")
    return server
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("database");p.add_argument("radar");p.add_argument("--port",type=int,default=8047);a=p.parse_args()
    s=make(a.database,a.radar,a.port)
    print("http://127.0.0.1:"+str(s.server_port),flush=True)
    try:s.serve_forever()
    finally:s.server_close();s.ledger.close()

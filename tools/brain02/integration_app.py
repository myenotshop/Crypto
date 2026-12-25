"""HQ-LINK-05 local fixture only. No orders, external connections, or live data."""
import argparse,json,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from mono_gate import Ledger,need

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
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
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        if not self.local():return self.out(403,{"error":"Только локально"})
        if self.path=="/":
            html=(self.server.radar/"Enot-Radar.html").read_text()
            needle="?installFocus():null"
            need(html.count(needle)==1,"Неизвестная сборка")
            html=html.replace(needle,"?installFocus('fixture',observer):null")
            html=html.replace("<script>",'<script src="/bridge_client.cjs"></script><script src="/transport.cjs"></script><script src="/outbox.cjs"></script><script src="/bridge_form.js"></script><script>',1)
            return self.out(200,html.encode(),"text/html")
        if self.path in ("/bridge_client.cjs","/transport.cjs","/outbox.cjs","/bridge_form.js"):
            return self.out(200,(self.server.radar/self.path[1:]).read_bytes(),"text/javascript")
        if self.path=="/api/bridge/history":
            with self.server.ledger.lock:
                rows=self.server.ledger.db.execute("SELECT result FROM decisions ORDER BY rowid DESC LIMIT 100").fetchall()
            return self.out(200,[json.loads(x[0]) for x in rows])
        return self.out(404,{"error":"Не найдено"})
    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type")!="application/json":return self.out(403,{"error":"Только локально"})
        try:
            n=int(self.headers.get("Content-Length","0"));need(0<n<=128000,"Размер запроса")
            p=json.loads(self.rfile.read(n));need(isinstance(p,dict),"Формат")
            ledger=self.server.ledger
            kind=self.path
            if kind=="/api/bridge/select":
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
                result=ledger.decide(p["requestId"],p["selection"],p["binding"],p["origin"],p["mono"],p["through"],p["client_acks"],fields=p["fields"],local_id=p["localId"],transport=p["transport"],failed_sequences=p["failedSequences"])
            else:return self.out(404,{"error":"Не найдено"})
            self.out(200,result)
        except (ValueError,TypeError,KeyError,OverflowError) as e:self.out(409,{"error":str(e)})
def make(db,radar,port=0):
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.radar=Path(radar);server.ledger=Ledger(db)
    return server
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("database");p.add_argument("radar");p.add_argument("--port",type=int,default=8047);a=p.parse_args()
    s=make(a.database,a.radar,a.port)
    print("http://127.0.0.1:"+str(s.server_port),flush=True)
    try:s.serve_forever()
    finally:s.server_close();s.ledger.close()

"""Открывает локальное окно. Обмен с GitHub только по запросам вкладки."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sys
import threading
import time
import webbrowser

from live.sync import Monitor, read_json, write_json

PAGE = Path(__file__).with_name("page.html").read_text(encoding="utf-8")
APP_VERSION = "v4.1"
PING = ("EnotLive" + APP_VERSION.upper()).encode("ascii")

class ViewHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def do_GET(self):
        s=self.server
        origin=self.headers.get("Origin")
        if (self.headers.get("Host")!=s.host or (origin is not None and origin!="http://"+s.host)
                or not self.path.startswith(s.key)):
            return self.send_error(404)
        mode=self.path[len(s.key):]
        if mode not in ("","last","check","refresh","ping"): return self.send_error(404)
        if mode not in ("","ping") and self.headers.get("X-Enot-View")!="1": return self.send_error(403)
        s.seen=time.monotonic()
        nonce=secrets.token_hex(16)
        if mode=="ping": body=PING
        elif mode=="": body=PAGE.replace("%%NONCE%%",nonce).encode()
        else:
            try:
                state=s.monitor.snapshot() if mode=="last" else s.monitor.check(mode=="refresh")
                body=json.dumps(state,ensure_ascii=False,separators=(",",":")).encode()
            finally:
                s.seen=time.monotonic()
        self.send_response(200)
        self.send_header("Content-Type",("application/json" if mode else "text/html")+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; "
            "connect-src 'self'; script-src 'nonce-"+nonce+"'; style-src 'nonce-"+nonce+"'; img-src data:")
        self.end_headers()
        try: self.wfile.write(body)
        except OSError: pass

class LocalPage(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,folder):
        super().__init__(("127.0.0.1",0),ViewHandler)
        self.monitor=Monitor(folder)
        self.host="127.0.0.1:"+str(self.server_port)
        self.key="/"+secrets.token_urlsafe(24)+"/"
        self.timeout=2
        self.seen=time.monotonic()

def launch_url(url):
    if os.name=="nt": os.startfile(url)
    elif not webbrowser.open(url,new=2): raise OSError("browser")

def resume(active):
    info=read_json(active)
    port,key=info.get("port"),info.get("key")
    if not (type(port) is int and 1024<=port<=65535 and isinstance(key,str)
            and re.fullmatch(r"/[a-zA-Z0-9_-]{32}/",key)): return False
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=1.5)
    try:
        conn.request("GET",key+"ping")
        response=conn.getresponse()
        if response.status!=200 or response.read(32)!=PING: return False
    except (OSError,http.client.HTTPException): return False
    finally: conn.close()
    launch_url("http://127.0.0.1:"+str(port)+key)
    return True

def run():
    root=Path(os.getenv("LOCALAPPDATA") or Path.home()/".cache")/"EnotNavigator"
    # An older tab can keep polling. Give this release its own session and Git cache.
    folder=root/APP_VERSION
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chdir(folder)
    if os.name=="nt": os.environ["NoDefaultCurrentDirectoryInExePath"]="1"
    active=folder/"session.json"
    if resume(active): return
    with LocalPage(folder) as s:
        if s.monitor.data is None:
            s.monitor.data=Monitor(root/"v4").data or Monitor(root/"v3").data or Monitor(root/"v2").data or Monitor(root).data
        write_json(active,dict(port=s.server_port,key=s.key))
        try:
            launch_url("http://"+s.host+s.key)
            while time.monotonic()-s.seen<420 or s.monitor.lock.locked():
                s.handle_request()
        finally:
            if read_json(active).get("key")==s.key: active.unlink(missing_ok=True)

if __name__=="__main__":
    try: run()
    except Exception:
        if os.name!="nt": raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,"Проверь доступ к локальной папке приложений и браузер по умолчанию. Закрой старую вкладку и повтори запуск.","Енот · Не удалось открыть навигатор",16)

"""HQ-LINK-04 experiment. Durable receipt and separate monotonic orders, no market or app writes."""
import json
import math
import secrets
import sqlite3
import threading
import time
import uuid
from journal import need
from link_m1 import binding_source

MAX_WINDOW=500


def integer(x):
    return type(x) is int and 0 <= x < 2**63


def browser_time(x):
    return type(x) in (int,float) and math.isfinite(x) and x >= 0


def identity(binding):
    label=binding_source(binding,binding.get("symbol"),binding.get("mode"))
    return label


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))


class Ledger:
    """Separate test DB. No trade, no market data import. Server stamps are never client parameters."""
    def __init__(self,path,clock=None,*,require_client_ack=True):
        self.require_client_ack=require_client_ack
        self.clock=clock or time.monotonic_ns
        self.epoch=str(uuid.uuid4())  # refuse comparing timestamps across process epochs
        self.lock=threading.RLock()
        self.db=sqlite3.connect(path,check_same_thread=False)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS selections(id TEXT PRIMARY KEY,body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(selection TEXT, seq INTEGER,body TEXT NOT NULL, PRIMARY KEY(selection,seq));
        CREATE TABLE IF NOT EXISTS receipts(selection TEXT,seq INTEGER,epoch TEXT,committed INTEGER,PRIMARY KEY(selection,seq));
        CREATE TABLE IF NOT EXISTS ack_tokens(selection TEXT,seq INTEGER,token TEXT NOT NULL,PRIMARY KEY(selection,seq));
        CREATE TABLE IF NOT EXISTS local_choices(local_id TEXT PRIMARY KEY,selection TEXT NOT NULL,request TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS decisions(id TEXT PRIMARY KEY,request TEXT NOT NULL,result TEXT NOT NULL);
        """)

    def close(self):
        self.db.close()

    def select(self,binding,origin,mono,local_id=None):
        """Called on actual selection handler, before any subsequent event."""
        need(browser_time(origin) and browser_time(mono),"Нет монотонной метки вкладки")
        label=identity(binding)
        selection=str(uuid.uuid4())
        data=dict(binding=dict(binding),label=label,origin=origin,mono=mono,epoch=self.epoch)
        request=canonical(dict(binding=binding,origin=origin,mono=mono))
        need(local_id is None or isinstance(local_id,str) and 0<len(local_id)<=80,"Некорректный ключ выбора")
        with self.lock,self.db:
            if local_id is not None:
                old=self.db.execute("SELECT selection,request FROM local_choices WHERE local_id=?",(local_id,)).fetchone()
                if old:
                    need(old[1]==request,"Ключ выбора занят")
                    return old[0]
            self.db.execute("INSERT INTO selections VALUES(?,?)",(selection,canonical(data)))
            if local_id is not None:self.db.execute("INSERT INTO local_choices VALUES(?,?,?)",(local_id,selection,request))
        return selection

    def _selection(self,selection):
        row=self.db.execute("SELECT body FROM selections WHERE id=?",(selection,)).fetchone()
        need(row is not None,"Нет сохранённого выбора")
        return json.loads(row[0])

    def observe(self,selection,event,*,lose_receipt=False):
        """Capture receipt before lock. Observe success only after the payload transaction returns.
        lose_receipt simulates crash between payload commit and proof persistence."""
        received=self.clock()
        with self.lock:
            s=self._selection(selection)
            need(s["epoch"]==self.epoch,"Сеанс сервера изменился")
            b=s["binding"]
            need(isinstance(event,dict) and all(event.get(k)==b[k] for k in ("source","mode","tab","stream","symbol")),
                 "Чужое событие")
            seq=event.get("seq"); tick=event.get("tick")
            need(integer(seq) and b["through"]<seq<2**53 and isinstance(tick,dict) and
                 tick.get("origin")==s["origin"] and browser_time(tick.get("received"))
                 and tick["received"]>=s["mono"],"Событие раньше выбора или другой отсчёт")
            body=canonical(event)
            row=self.db.execute("SELECT body FROM observations WHERE selection=? AND seq=?",(selection,seq)).fetchone()
            if row:
                old=json.loads(row[0])
                need(old["event"]==event,"Конфликт повтора")
                ack=self.db.execute("SELECT epoch,committed FROM receipts WHERE selection=? AND seq=?",(selection,seq)).fetchone()
                token=self.db.execute("SELECT token FROM ack_tokens WHERE selection=? AND seq=?",(selection,seq)).fetchone()
                return dict(seq=seq,received=old["received"],committed=ack[1] if ack else None,token=token[0] if token else None,duplicate=True)
            need(integer(received),"Некорректные часы сервера")
            # Transport may reorder packets; sequence and within-tab monotonic order may not conflict.
            for other_seq,raw in self.db.execute("SELECT seq,body FROM observations WHERE selection=?",(selection,)):
                other=json.loads(raw)["event"]["tick"]["received"]
                need((other_seq<seq and other<=tick["received"]) or
                     (other_seq>seq and other>=tick["received"]),"Номер противоречит монотонному времени")
            with self.db:
                self.db.execute("INSERT INTO observations VALUES(?,?,?)",
                    (selection,seq,canonical(dict(event=event,received=received,epoch=self.epoch))))
            committed=self.clock()  # after durable payload commit; not a timestamp before write
            need(integer(committed) and committed>=received,"Нарушен отсчёт сервера")
            token=None
            if not lose_receipt:
                token=secrets.token_hex(32)
                with self.db:
                    self.db.execute("INSERT INTO receipts VALUES(?,?,?,?)",(selection,seq,self.epoch,committed))
                    self.db.execute("INSERT INTO ack_tokens VALUES(?,?,?)",(selection,seq,token))
            return dict(seq=seq,received=received,committed=None if lose_receipt else committed,token=token,duplicate=False)

    def decide(self,decision_id,selection,binding,origin,mono,through,client_acks=None,*,fields=None,local_id=None,transport=None,failed_sequences=None,stream_stopped=None,decision_ingress=None):
        """Capture decision ingress before lock. Browser and server clocks are never subtracted."""
        cut=self.clock() if decision_ingress is None else decision_ingress
        need(isinstance(decision_id,str) and decision_id and integer(cut) and browser_time(mono)
             and browser_time(origin) and integer(through) and through<2**53,"Некорректное решение")
        acks={} if client_acks is None else client_acks
        need(isinstance(acks,dict) and len(acks)<=MAX_WINDOW and all(
            type(k) is str and k.isascii() and k.isdecimal() and len(k)<=16 and str(int(k))==k
            and 0<int(k)<=through and type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
            for k,v in acks.items()),"Некорректные квитанции вкладки")
        need(fields is None or isinstance(fields,dict) and fields.get("action") in ("idea","pass","unknown") and len(canonical(fields))<=10000,"Некорректные поля решения")
        need(local_id is None or isinstance(local_id,str) and 0<len(local_id)<=80,"Некорректный ключ выбора")
        need(transport in (None,"pending","failed","acknowledged","degraded"),"Некорректный транспорт")
        failed=[] if failed_sequences is None else failed_sequences
        need(isinstance(failed,list) and len(failed)<=MAX_WINDOW and all(integer(x) and x<=through for x in failed),"Некорректные пропуски транспорта")
        need(stream_stopped is None or type(stream_stopped) is bool,"Некорректный поток")
        need(isinstance(binding,dict),"Нет привязки")
        identity(binding)
        request_data=dict(selection=selection,binding=binding,origin=origin,mono=mono,through=through,client_acks=acks,require_client_ack=self.require_client_ack,fields=fields,local_id=local_id,transport=transport,failed_sequences=failed)
        if stream_stopped is not None:request_data["stream_stopped"]=stream_stopped
        request=canonical(request_data)
        with self.lock:
            old=self.db.execute("SELECT request,result FROM decisions WHERE id=?",(decision_id,)).fetchone()
            if old:
                need(old[0]==request,"Ключ занят другим решением")
                return json.loads(old[1])
            if selection is None:
                need(local_id is not None and transport in ("pending","failed","degraded"),"Нет сохранённого выбора")
                need(not acks,"Квитанции без выбора")
                need(integer(binding["through"]) and binding["through"]<=through and through-binding["through"]<=MAX_WINDOW,"Неполное или чрезмерное окно")
                result=dict(id=decision_id,selection=None,server_epoch=self.epoch,server_decision=cut,browser_decision=mono,through=through,coverage="partial",evidence=[],missing=[dict(seq=i,reason="selection_unknown") for i in range(binding["through"]+1,through+1)],flags=["selection_unknown"]+(["stream_stopped"] if stream_stopped else []),fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
                with self.db:self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(decision_id,request,canonical(result)))
                return result
            s=self._selection(selection);b=s["binding"]
            if local_id is not None:
                row=self.db.execute("SELECT selection FROM local_choices WHERE local_id=?",(local_id,)).fetchone()
                need(row is not None and row[0]==selection,"Чужой ключ выбора")
            need(binding==b and identity(binding)==s["label"] and origin==s["origin"] and mono>=s["mono"],
                 "Чужая вкладка, поток или порядок выбора")
            need(through>=b["through"] and through-b["through"]<=MAX_WINDOW,"Неполное или чрезмерное окно")
            evidence=[];missing=[]
            for seq in range(b["through"]+1,through+1):
                row=self.db.execute("""SELECT o.body,r.epoch,r.committed,a.token FROM observations o
                       LEFT JOIN receipts r ON r.selection=o.selection AND r.seq=o.seq
                       LEFT JOIN ack_tokens a ON a.selection=o.selection AND a.seq=o.seq
                       WHERE o.selection=? AND o.seq=?""",(selection,seq)).fetchone()
                if row is None: missing.append(dict(seq=seq,reason="missing"));continue
                x=json.loads(row[0]);t=x["event"]["tick"]["received"]
                reason=None
                if s["epoch"]!=self.epoch or x["epoch"]!=self.epoch or (row[1] is not None and row[1]!=self.epoch):reason="server_restart"
                elif row[2] is None:reason="durability_unknown"
                elif t==mono or x["received"]==cut or row[2]==cut:reason="equal_time"
                elif t>mono or x["received"]>cut or row[2]>cut:reason="late"
                elif self.require_client_ack and (row[3] is None or str(seq) not in acks):reason="client_ack_unknown"
                elif self.require_client_ack and not secrets.compare_digest(row[3],acks[str(seq)]):reason="client_ack_invalid"
                if reason: missing.append(dict(seq=seq,reason=reason))
                else: evidence.append(dict(seq=seq,event=x["event"],browser_received=t,server_received=x["received"],server_committed=row[2]))
            # A cursor lower than already observed pre-decision events is itself incomplete.
            extra=self.db.execute("SELECT seq,body FROM observations WHERE selection=? AND seq>? ORDER BY seq",
                                  (selection,through)).fetchall()
            for seq,raw in extra:
                x=json.loads(raw)
                if x["epoch"]==self.epoch and x["received"]<cut and x["event"]["tick"]["received"]<=mono:
                    missing.append(dict(seq=seq,reason="cursor_conflict"))
            flags=["stream_stopped"] if stream_stopped else []
            if s["epoch"]!=self.epoch:flags.append("server_restart")
            if transport in ("failed","degraded") or failed:flags.append("transport_incomplete")
            result=dict(id=decision_id,selection=selection,server_epoch=self.epoch,server_decision=cut,
                        browser_decision=mono,through=through,
                        coverage="partial" if missing or flags else "observed_only" if evidence else "empty",
                        evidence=evidence,missing=missing,flags=flags,fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
            with self.db:
                self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(decision_id,request,canonical(result)))
            return result

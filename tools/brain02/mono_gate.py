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


def window_end(start,through):
    """Last number that may be proven. Everything after it is one range, never a list."""
    return min(through,start+MAX_WINDOW)


def window_tail(start,through):
    end=window_end(start,through)
    return None if through==end else {"from":end+1,"to":through}


def check_window(start,through,seqs,missing,flags,untracked):
    """Shared by audit and archive. Every number is proven, missing with a reason, or in the untracked tail."""
    need(type(start) is int and type(through) is int and 0<=start<=through<2**53,"window")
    end=window_end(start,through);tail=window_tail(start,through)
    need(untracked==tail and ("window_overflow" in flags)==(tail is not None),"window_overflow_mismatch")
    allowed={"stream_stopped","window_overflow","server_restart","selection_unknown","transport_incomplete"}
    need(all(isinstance(f,str) and f in allowed for f in flags) and len(set(flags))==len(flags),"window_flags")
    need(not seqs or not {"server_restart","selection_unknown"}.intersection(flags),"window_unavailable")
    need(all(type(m["seq"]) is int and start<m["seq"]<=start+MAX_WINDOW for m in missing),"window_missing_bounds")
    need(all(m["reason"]!="server_restart" or "server_restart" in flags for m in missing),"window_restart")
    inside=[e["seq"] for e in missing if e["seq"]<=through]
    numbers=seqs+[e["seq"] for e in missing]
    need(all(type(n) is int for n in numbers) and len(set(numbers))==len(numbers) and
         len(seqs)+len(inside)==end-start and set(seqs+inside)==set(range(start+1,end+1)),"window_not_partitioned")
    need(all((e["seq"]>through)==(e["reason"]=="cursor_conflict") for e in missing),"unexpected_missing")


class Ledger:
    """Separate test DB. No trade, no market data import. Server stamps are never client parameters."""
    def __init__(self,path,clock=None,*,require_client_ack=True):
        self.require_client_ack=require_client_ack
        self.clock=clock or time.monotonic_ns
        self.epoch=str(uuid.uuid4())  # refuse comparing timestamps across process epochs
        self.lock=threading.RLock()
        self.db=sqlite3.connect(path,check_same_thread=False)
        self.db.execute("PRAGMA synchronous=FULL")
        # New fixture ledgers distinguish known zero from missing legacy history.
        if not self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
            self.db.execute("CREATE TABLE IF NOT EXISTS rejected_decisions(id TEXT PRIMARY KEY,request TEXT NOT NULL,error TEXT NOT NULL)")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS selections(id TEXT PRIMARY KEY,body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(selection TEXT, seq INTEGER,body TEXT NOT NULL, PRIMARY KEY(selection,seq));
        CREATE TABLE IF NOT EXISTS receipts(selection TEXT,seq INTEGER,epoch TEXT,committed INTEGER,PRIMARY KEY(selection,seq));
        CREATE TABLE IF NOT EXISTS ack_tokens(selection TEXT,seq INTEGER,token TEXT NOT NULL,PRIMARY KEY(selection,seq));
        CREATE TABLE IF NOT EXISTS local_choices(local_id TEXT PRIMARY KEY,selection TEXT NOT NULL,request TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS decisions(id TEXT PRIMARY KEY,request TEXT NOT NULL,result TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS decision_corrections(root TEXT PRIMARY KEY NOT NULL,decision TEXT UNIQUE NOT NULL);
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
            need(seq<=b["through"]+MAX_WINDOW,"Событие за пределом окна")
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

    def _store_decision(self,decision_id,request,result,root):
        # The root claim and the accepted decision must commit or roll back together.
        with self.db:
            if root is not None:
                result["correction_of"]=root
                claim=self.db.execute("INSERT OR IGNORE INTO decision_corrections VALUES(?,?)",(root,decision_id))
                need(claim.rowcount==1,"Исправление уже сохранено. Проверь историю.")
            self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(decision_id,request,canonical(result)))
        return result

    def decide(self,decision_id,selection,binding,origin,mono,through,client_acks=None,*,fields=None,local_id=None,transport=None,failed_sequences=None,stream_stopped=None,decision_ingress=None,correction_of=None):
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
        if correction_of is not None:
            need(isinstance(correction_of,str) and 0<len(correction_of)<=80 and correction_of!=decision_id,"Неверный ID отказа")
            request_data["correction_of"]=correction_of
        request=canonical(request_data)
        with self.lock:
            old=self.db.execute("SELECT request,result FROM decisions WHERE id=?",(decision_id,)).fetchone()
            if old:
                need(old[0]==request,"Ключ занят другим решением")
                return json.loads(old[1])
            if correction_of is not None:
                row=self.db.execute("SELECT request FROM rejected_decisions WHERE id=?",(correction_of,)).fetchone()
                need(row is not None,"Нет исходного отказа")
                original=json.loads(row[0])
                need("correctionOf" not in original and original["requestId"]==correction_of,"Требуется исходный отказ")
                need(original["binding"]["symbol"]==binding["symbol"],"Пара исправления не совпадает с исходной")
            start=binding["through"];need(start<=through,"Неполное окно")
            end=window_end(start,through);tail=window_tail(start,through)
            need(all(start<n<=end for n in [*failed,*map(int,acks)]) and len({*failed,*map(int,acks)})==len(failed)+len(acks),
                 "Номера квитанций или пропусков вне окна, повторены или противоречат")
            if selection is None:
                need(local_id is not None and transport in ("pending","failed","degraded"),"Нет сохранённого выбора")
                need(not acks,"Квитанции без выбора")
                known=self.db.execute("SELECT request FROM local_choices WHERE local_id=?",(local_id,)).fetchone()
                if known:
                    k=json.loads(known[0])
                    need(k["binding"]==binding and k["origin"]==origin and k["mono"]<=mono,"Ключ выбора принадлежит другой привязке")
                result=dict(id=decision_id,selection=None,server_epoch=self.epoch,server_decision=cut,browser_decision=mono,through=through,coverage="partial",evidence=[],missing=[dict(seq=i,reason="selection_unknown") for i in range(start+1,end+1)],flags=["selection_unknown"]+(["stream_stopped"] if stream_stopped else [])+(["window_overflow"] if tail else []),fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
                if tail:result["untracked"]=tail
                return self._store_decision(decision_id,request,result,correction_of)
            s=self._selection(selection);b=s["binding"]
            if local_id is not None:
                row=self.db.execute("SELECT selection FROM local_choices WHERE local_id=?",(local_id,)).fetchone()
                need(row is not None and row[0]==selection,"Чужой ключ выбора")
            need(binding==b and identity(binding)==s["label"] and origin==s["origin"] and mono>=s["mono"],
                 "Чужая вкладка, поток или порядок выбора")
            evidence=[];missing=[]
            for seq in range(start+1,end+1):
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
            if tail:flags.append("window_overflow")
            result=dict(id=decision_id,selection=selection,server_epoch=self.epoch,server_decision=cut,
                        browser_decision=mono,through=through,
                        coverage="partial" if missing or flags else "observed_only" if evidence else "empty",
                        evidence=evidence,missing=missing,flags=flags,fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
            if tail:result["untracked"]=tail
            return self._store_decision(decision_id,request,result,correction_of)

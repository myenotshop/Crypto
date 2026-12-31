"""Read-only list of every saved attempt: one row per stored ID. No training, no trade outcome.
python -B attempt_ledger.py PATH.sqlite    exit 0 complete, 2 incomplete or damaged, 1 not readable
"""
import argparse,hashlib,json,re,sqlite3
from pathlib import Path
from audit_ledger import audit_record,AuditIssue
from mono_gate import canonical

MAIN={"decisions":["id","request","result"],"rejected_decisions":["id","request","error"]}
SUPPORT={"selections","observations","receipts","ack_tokens","local_choices"}
BAD=(ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,sqlite3.OperationalError)
# Exact texts only. Anything else becomes "unrecognized" and the text itself is never copied.
CATEGORY={text:name for name,texts in {
 "card":["Неизвестная схема карточки","Поля карточки","Действие или стиль","Причина или вопрос","Для пропуска нет плана",
         "Нет полного плана","Сторона плана","Условия плана","Срок плана","Некорректные поля решения"],
 "binding":["Нет привязки","Источник, пара или режим не совпали","Нет ID вкладки","Нет номера потока",
            "badly formed hexadecimal UUID string"],
 "selection":["Нет сохранённого выбора","Некорректный ключ выбора","Чужой ключ выбора",
              "Ключ выбора принадлежит другой привязке","Чужая вкладка, поток или порядок выбора"],
 "receipts":["Некорректные квитанции вкладки","Квитанции без выбора",
             "Номера квитанций или пропусков вне окна, повторены или противоречат"],
 "transport":["Некорректный транспорт","Некорректные пропуски транспорта","Некорректный поток"],
 "window":["Неполное окно"],
 "correction":["Нет исходного отказа","Требуется исходный отказ","Неверный ID отказа",
               "Пара исправления не совпадает с исходной","Исправление уже сохранено. Проверь историю."],
 "request":["Некорректное решение",*(repr(k) for k in ("selection","origin","mono","through","client_acks","localId","transport","failedSequences","action"))],
}.items() for text in texts}

def safe_id(x):  # 64 hex digits look like a receipt token
    return isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}",x) and not re.fullmatch(r"[0-9a-fA-F]{64}",x)

def symbol_or_none(x):
    return x if isinstance(x,str) and re.fullmatch(r"[A-Z0-9]{1,20}(-[A-Z0-9]{1,10})?",x) else None

def stored(cell,kind):
    if kind!="text":raise ValueError("cell_type")
    data=json.loads(cell.decode())
    if not isinstance(data,dict) or canonical(data)!=cell.decode():raise ValueError("not_canonical")
    return data

def code(e):  # our own codes only; texts of Python and SQLite errors may quote the data
    local={"cell_type","not_canonical","id_format","id_mismatch","id_in_both_tables","non_fixture",
           "support_table_missing","not_sqlite","wal_not_supported","database_integrity","count_mismatch"}
    return str(e) if isinstance(e,AuditIssue) or type(e) is ValueError and str(e) in local else "unreadable"

def reference(kind,raw):
    return hashlib.sha256(kind.encode()+b":"+raw).hexdigest()[:16]

def decision(db,rid,request,result,support,links,rejections):
    if support:raise ValueError("support_table_missing")
    q=stored(*request)
    r=audit_record(db,rid,q,stored(*result),has_links=links,has_rejections=rejections)
    symbol=symbol_or_none(r["binding"]["symbol"])
    state="unrecognized" if symbol is None else "recorded" if q["selection"] is None else "confirmed"
    root=q.get("correction_of")
    return dict(symbol=symbol,symbol_state=state,action=(r["fields"] or {}).get("action"),
                correction_of_ref=reference("text",root.encode()) if root else None)

def saved_binding(db,p):
    """Pair of a refused request is proven only by the choice the server had stored separately."""
    try:
        if p.get("selection") is not None:row=db.execute("SELECT body FROM selections WHERE id=?",(p["selection"],)).fetchone()
        else:row=db.execute("SELECT request FROM local_choices WHERE local_id=?",(p.get("localId"),)).fetchone()
        x=json.loads(row[0]) if row else None
        return x and (x["binding"],x["origin"])
    except (*BAD,sqlite3.Error):return None

def rejection(db,rid,request):
    p=stored(*request)
    if p.get("requestId")!=rid:raise ValueError("id_mismatch")
    b=p["binding"]
    if b["mode"]!="fixture":raise ValueError("non_fixture")
    known=saved_binding(db,p)
    symbol=symbol_or_none(b.get("symbol")) if known==(b,p.get("origin")) else None
    state="unconfirmed" if not known else "contradicted" if known!=(b,p.get("origin")) else "confirmed" if symbol else "unrecognized"
    fields=p.get("fields");action=fields.get("action") if isinstance(fields,dict) else None
    return dict(symbol=symbol,symbol_state=state,requested_action=action if action in ("idea","pass","unknown") else None)

def collect(path):
    path=Path(path).resolve()
    with path.open("rb") as f:head=f.read(20)
    if head[:16]!=b"SQLite format 3\0":raise ValueError("not_sqlite")
    if 2 in head[18:20]:raise ValueError("wal_not_supported")  # even a reader would create -shm next to it
    db=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("database_integrity")
        names={n for n,in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        support=sorted(SUPPORT-names);tables={};found={}
        for table,columns in MAIN.items():
            if table not in names:tables[table]=dict(state="missing",rows=None);continue
            if [c[1] for c in db.execute(f"PRAGMA table_info({table})")]!=columns:
                tables[table]=dict(state="unknown_schema",rows=None);continue
            a,b=columns[1:];n=0
            for kind,raw,*cells in db.execute(f"SELECT typeof(id),CAST(id AS BLOB),CAST({a} AS BLOB),typeof({a}),CAST({b} AS BLOB),typeof({b}) FROM {table} ORDER BY rowid").fetchall():
                n+=1;key=(kind,raw) if kind!="null" else (kind,f"{table}{n}".encode())  # TEXT PRIMARY KEY permits NULL
                found.setdefault(key,{})[table]=(cells[:2],cells[2:])
            if n!=db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]:raise ValueError("count_mismatch")
            tables[table]=dict(state="ok",rows=n)
        links="decision_corrections" in names
        rejections=tables["rejected_decisions"]["state"]=="ok"
        attempts=[]
        for (kind,raw),where in sorted(found.items()):  # by ID; the database does not store the order of attempts
            row=dict(ref=reference(kind,raw),id=None,status=None,symbol=None,symbol_state=None,correction_of_ref=None,
                     action=None,requested_action=None,rejection_category=None,issue=None,outcome=None,training_eligible=False)
            try:
                if kind!="text":raise ValueError("id_format")
                rid=raw.decode();row["id"]=rid if safe_id(rid) else None
                if len(where)==2:raise ValueError("id_in_both_tables")
                if "decisions" in where:row.update(decision(db,rid,*where["decisions"],support,links,rejections))
                else:row.update(rejection(db,rid,where["rejected_decisions"][0]))
            except BAD as e:row["issue"]=code(e)
            row["status"]="id_conflict" if len(where)==2 else "saved" if "decisions" in where else "rejected"
            if row["status"]=="rejected":
                text,kind=where["rejected_decisions"][1]
                row["rejection_category"]=CATEGORY.get(text.decode(errors="replace"),"unrecognized") if kind=="text" else "unrecognized"
            attempts.append(row)
        by_ref={x["ref"]:x for x in attempts}
        if len(by_ref)!=len(attempts):raise ValueError("count_mismatch")
        for x in attempts:
            if x["correction_of_ref"] is None:continue
            source=by_ref.get(x["correction_of_ref"])
            if not source or source["status"]!="rejected" or source["issue"]:
                x.update(issue="invalid_correction_root",correction_of_ref=None,symbol=None,symbol_state=None,action=None)
        count=lambda f:sum(map(f,attempts))
        conflicts=count(lambda x:x["status"]=="id_conflict")
        # A reason can be unreadable even when the saved request proves the link.
        unknown=count(lambda x:x["rejection_category"]=="unrecognized")
        issues=count(lambda x:x["issue"] is not None or x["rejection_category"]=="unrecognized")
        if len(attempts)!=sum(t["rows"] or 0 for t in tables.values())-conflicts:raise ValueError("count_mismatch")
        legacy="fixture_rejection_history_gap" in names
        linked=count(lambda x:x["correction_of_ref"] is not None)
        unverified_links=db.execute("SELECT count(*) FROM decision_corrections").fetchone()[0]-linked if links else 0
        summary=dict(version=2,mode="fixture_attempts",tables=tables,support_missing=support,unique_attempts=len(attempts),
            linked_corrections=linked,unverified_links=unverified_links,rejection_history_known=rejections and not legacy,
            saved=count(lambda x:x["status"]=="saved"),rejected=count(lambda x:x["status"]=="rejected"),id_conflicts=conflicts,
            with_issue=issues,unknown_reasons=unknown,saved_passes=count(lambda x:x["action"]=="pass"),eligible_for_market_training=0,
            complete=not issues and not unverified_links and not support and not legacy and all(t["state"]=="ok" for t in tables.values()),
            not_stored=([] if links else ["correction_link"])+["attempt_order","repeat_count","fill","outcome"])
        return dict(summary=summary,attempts=attempts)
    finally:db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("database");a=p.parse_args()
    try:report=collect(a.database)
    except (ValueError,OSError,sqlite3.Error) as e:
        print(canonical({"error":code(e)}));raise SystemExit(1)
    print(canonical(report));raise SystemExit(0 if report["summary"]["complete"] else 2)

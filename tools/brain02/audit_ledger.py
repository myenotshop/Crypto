"""Read-only audit of frozen fixture decisions. Never labels them trade outcomes or training samples.
python -B audit_ledger.py PATH.sqlite [--export]
"""
import argparse,hashlib,json,re,sqlite3
from pathlib import Path
from mono_gate import canonical,check_window,window_end

class AuditIssue(ValueError):
    """Only fixed, non-payload diagnostic codes may leave the audit."""

def require(ok,why):
    if not ok:raise AuditIssue(why)

def decode_cell(raw):
    text=raw.decode("utf-8")
    data=json.loads(text)
    require(isinstance(data,dict) and canonical(data)==text,"invalid_encoding")
    return data

def audit_record(db,rid,q,r,*,has_links=False,has_rejections=False):
    require(isinstance(q,dict) and isinstance(r,dict),"format")
    expected={"id":rid,"selection":q["selection"],"binding":q["binding"],"browser_decision":q["mono"],"through":q["through"],"fields":q["fields"],"local_id":q["local_id"],"transport":q["transport"],"failed_sequences":q["failed_sequences"]}
    require(all(k in r and r[k]==v for k,v in expected.items()),"frozen_request_mismatch")
    b=q["binding"];require(b["mode"]=="fixture","non_fixture")
    fields=r["fields"]
    require(fields is None or isinstance(fields,dict) and fields.get("action") in ("idea","pass","unknown"),"invalid_action")
    if has_rejections:
        require(not db.execute("SELECT 1 FROM rejected_decisions WHERE id=?",(rid,)).fetchone(),"id_in_both_tables")
    link=db.execute("SELECT root FROM decision_corrections WHERE decision=?",(rid,)).fetchone() if has_links else None
    if link or "correction_of" in q or "correction_of" in r:
        root=q.get("correction_of")
        require(isinstance(root,str) and root and root!=rid and link==(root,) and r.get("correction_of")==root,"correction_link_mismatch")
        require(has_rejections,"missing_rejection_table")
        require(not db.execute("SELECT 1 FROM decisions WHERE id=?",(root,)).fetchone(),"correction_root_conflict")
        row=db.execute("SELECT CAST(request AS BLOB) FROM rejected_decisions WHERE id=? AND typeof(request)='text'",(root,)).fetchone()
        require(row is not None,"missing_rejection")
        original=decode_cell(row[0])
        require(isinstance(original,dict) and "correctionOf" not in original and original["requestId"]==root and original["binding"]["symbol"]==b["symbol"],"correction_source_mismatch")
    start,end=b["through"],q["through"]
    flags,ev,missing=r["flags"],r["evidence"],r["missing"]
    require(isinstance(flags,list) and isinstance(ev,list) and isinstance(missing,list),"coverage_format")
    try:
        check_window(start,end,[e["seq"] for e in ev],missing,flags,r.get("untracked"))
    except ValueError as exc:
        known={"window","window_overflow_mismatch","window_flags","window_unavailable",
               "window_missing_bounds","window_restart","window_not_partitioned","unexpected_missing"}
        raise AuditIssue(str(exc) if str(exc) in known else "invalid_window") from None
    failed,acked=q["failed_sequences"],[int(k) for k in q["client_acks"]]
    require(all(type(n) is int and start<n<=window_end(start,end) for n in failed+acked) and len(set(failed+acked))==len(failed+acked),"transport_numbers")
    require(r["coverage"]==("partial" if flags or missing else "observed_only" if ev else "empty"),"coverage_inconsistent")
    require(not q.get("stream_stopped") or "stream_stopped" in flags,"stopped_flag_missing")
    require(q["selection"] is None or not (q["transport"] in ("failed","degraded") or q["failed_sequences"]) or "transport_incomplete" in flags,"transport_flag_missing")
    require(q["require_client_ack"] is True,"legacy_without_client_ack")
    if q["selection"] is None:
        require(not ev and "selection_unknown" in flags and all(e["reason"]=="selection_unknown" for e in missing),"unknown_selection_evidence")
        # The choice may be saved after this decision. A contradiction is quarantined, never repaired.
        local=db.execute("SELECT request FROM local_choices WHERE local_id=?",(q["local_id"],)).fetchone()
        if local:
            k=json.loads(local[0]);require(k["binding"]==b and k["origin"]==q["origin"] and k["mono"]<=q["mono"],"local_choice_mismatch")
    else:
        row=db.execute("SELECT body FROM selections WHERE id=?",(q["selection"],)).fetchone()
        require(row is not None,"missing_selection")
        s=json.loads(row[0]);require(s["binding"]==b and s["origin"]==q["origin"] and s["mono"]<=q["mono"],"selection_mismatch")
        if q["local_id"] is not None:
            local=db.execute("SELECT selection FROM local_choices WHERE local_id=?",(q["local_id"],)).fetchone()
            require(local is not None and local[0]==q["selection"],"local_choice_mismatch")
        require(s["epoch"]==r["server_epoch"] or "server_restart" in flags,"restart_flag_missing")
        for e in ev:
            seq=e["seq"]
            row=db.execute("""SELECT o.body,p.epoch,p.committed,a.token FROM observations o
                LEFT JOIN receipts p ON o.selection=p.selection AND o.seq=p.seq
                LEFT JOIN ack_tokens a ON o.selection=a.selection AND o.seq=a.seq
                WHERE o.selection=? AND o.seq=?""",(q["selection"],seq)).fetchone()
            require(row is not None,"observation_missing")
            o=json.loads(row[0]);tick=o["event"]["tick"]
            require(o["event"]["seq"]==seq and all(o["event"][k]==b[k] for k in ("source","mode","tab","stream","symbol")),"observation_binding")
            require(s["epoch"]==o["epoch"]==row[1]==r["server_epoch"],"observation_epoch")
            require(e["event"]==o["event"] and e["browser_received"]==tick["received"] and e["server_received"]==o["received"] and e["server_committed"]==row[2],"evidence_payload_mismatch")
            require(tick["origin"]==q["origin"] and s["mono"]<=tick["received"]<q["mono"] and o["received"]<=row[2]<r["server_decision"],"evidence_order")
            require(isinstance(row[3],str) and q["client_acks"].get(str(seq))==row[3],"receipt_mismatch")
    # No raw request or tokens. No later observations, no P&L or label derived from future.
    out={"decision_id":rid,"source_mode":"fixture","training_eligible":False,"outcome":None,"coverage":r["coverage"],"fields":r["fields"],"binding":b,"decision_mono":q["mono"],"through":end,"flags":flags,"missing":missing,"observations":[e["event"] for e in ev]}
    return out|({"untracked":r["untracked"]} if "untracked" in r else {})

def audit(path):
    uri=Path(path).resolve().as_uri()+"?mode=ro"
    db=sqlite3.connect(uri,uri=True)
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        require(db.execute("PRAGMA quick_check").fetchall()==[("ok",)],"database_integrity")
        records=[];errors=[]
        tables={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        links="decision_corrections" in tables
        exists="rejected_decisions" in tables
        # Decode within the per-record boundary. sqlite3's normal TEXT conversion
        # would abort the cursor before a malformed record can be quarantined.
        sql="""SELECT rowid,CAST(id AS BLOB),CAST(request AS BLOB),CAST(result AS BLOB),
               typeof(id)='text' AND typeof(request)='text' AND typeof(result)='text'
               FROM decisions ORDER BY rowid"""
        for index,raw,request,result,typed in db.execute(sql):
            try:
                require(typed,"invalid_cell_type")
                rid=raw.decode()
                require(re.fullmatch(r"[A-Za-z0-9_-]{1,80}",rid) and not re.fullmatch(r"[a-fA-F0-9]{64}",rid),"invalid_id")
                item=audit_record(db,rid,decode_cell(request),decode_cell(result),has_links=links,has_rejections=exists)
                canonical(item).encode()
                records.append(item)
            except (ValueError,TypeError,KeyError,OverflowError,IndexError,AttributeError,RecursionError,sqlite3.OperationalError) as e:
                errors.append({"row":index,"reason":str(e) if isinstance(e,AuditIssue) else "unreadable"})
        known=exists and "fixture_rejection_history_gap" not in tables and [
            c[1] for c in db.execute("PRAGMA table_info(rejected_decisions)")]==["id","request","error"]
        rejected=db.execute("SELECT count(*) FROM rejected_decisions").fetchone()[0] if known else None
        counts={c:sum(x["coverage"]==c for x in records) for c in ("empty","partial","observed_only")}
        summary={"version":1,"mode":"fixture_audit","decisions":len(records)+len(errors),"verified":len(records),"quarantined":len(errors),"rejected_attempts":rejected,"coverage":counts,"eligible_for_market_training":0,"errors":errors}
        payload={"summary":summary,"records":records}
        return payload|{"sha256":hashlib.sha256(canonical(payload).encode()).hexdigest()}
    finally:db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("database");p.add_argument("--export",action="store_true");a=p.parse_args()
    report=audit(a.database)
    # Export fails closed: even verified records are not emitted if any record is quarantined.
    blocked=bool(report["summary"]["quarantined"]) or report["summary"]["rejected_attempts"] is None
    if a.export and not blocked:print(canonical(report))
    else:print(canonical(report["summary"]))
    raise SystemExit(2 if blocked else 0)

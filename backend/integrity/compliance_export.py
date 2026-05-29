import csv
import io

PSEUDONYMS = {
    "U-MEERA": "ACTOR-HOD-001", "U-VIKRAM": "ACTOR-HOD-002",
    "U-PRIYA": "ACTOR-VIEW-001", "U-ANANYA": "ACTOR-EDIT-001",
    "U-SURESH": "ACTOR-ADMIN-001", "SYSTEM": "ACTOR-SYSTEM",
}

def generate_compliance_export_raw(entries):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["timestamp","action","node_id","actor_pseudonym","actor_role","old_summary","new_summary","reason"])
    for e in (entries or []):
        old = str(e.get("old_value") or "")[:80]
        new = str(e.get("new_value") or "")[:80]
        w.writerow([
            e.get("timestamp",""), e.get("action",""), e.get("node_id",""),
            PSEUDONYMS.get(str(e.get("actor_id","")), "ACTOR-UNKNOWN"),
            e.get("actor_role",""), old, new, e.get("reason","")
        ])
    return out.getvalue()
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import os
import json
import urllib.request
import urllib.parse
import urllib.error
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

app = FastAPI(title="BRAHMO Data Integrity API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")


def query(table: str, params: dict = None, admin: bool = True):
    key = SUPABASE_SERVICE_KEY if admin else SUPABASE_KEY
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    })
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise HTTPException(status_code=e.code, detail=e.read().decode())


def insert(table: str, data: dict, admin: bool = True):
    key = SUPABASE_SERVICE_KEY if admin else SUPABASE_KEY
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    })
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise HTTPException(status_code=e.code, detail=e.read().decode())


def update(table: str, match_col: str, match_val: str, data: dict, admin: bool = True):
    key = SUPABASE_SERVICE_KEY if admin else SUPABASE_KEY
    url = f"{SUPABASE_URL}/rest/v1/{table}?{match_col}=eq.{match_val}"
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method="PATCH", headers={
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    })
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise HTTPException(status_code=e.code, detail=e.read().decode())


def anon_update(table: str, match_col: str, match_val: str, data: dict):
    """Uses anon key — REVOKE should block this for full-row updates"""
    return update(table, match_col, match_val, data, admin=False)


# ── Models ──────────────────────────────────────────────────────────────

class SupersedeRequest(BaseModel):
    new_content: str
    new_title: str
    actor_id: str
    reason: str

class LegalHoldRequest(BaseModel):
    actor_id: str
    reason: str

class StatusTransitionRequest(BaseModel):
    new_status: str
    actor_id: str
    reason: Optional[str] = None


# ── Routes ──────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "BRAHMO Data Integrity API running", "version": "1.0.0"}


@app.get("/nodes")
def get_nodes(department: Optional[str] = None, status: Optional[str] = None):
    params = {"select": "*", "order": "created_at.desc"}
    if department:
        params["department"] = f"eq.{department}"
    if status:
        params["status"] = f"eq.{status}"
    return {"nodes": query("knowledge_nodes", params)}


@app.get("/nodes/{node_id}")
def get_node(node_id: str):
    result = query("knowledge_nodes", {"select": "*", "id": f"eq.{node_id}"})
    if not result:
        raise HTTPException(status_code=404, detail="Node not found")
    return result[0]


@app.post("/nodes/{node_id}/supersede")
def supersede(node_id: str, req: SupersedeRequest):
    from integrity.supersede_handler import supersede_node_raw
    return supersede_node_raw(query, insert, update, node_id, req.new_content, req.new_title, req.actor_id, req.reason)


@app.post("/nodes/{node_id}/legal-hold")
def hold(node_id: str, req: LegalHoldRequest):
    from integrity.legal_hold import place_legal_hold_raw
    return place_legal_hold_raw(query, insert, update, node_id, req.actor_id, req.reason)


@app.post("/nodes/{node_id}/release-hold")
def release(node_id: str, req: LegalHoldRequest):
    from integrity.legal_hold import release_legal_hold_raw
    return release_legal_hold_raw(query, insert, update, node_id, req.actor_id, req.reason)


@app.get("/audit")
def audit(node_id: Optional[str] = None, action: Optional[str] = None, limit: int = 50):
    params = {"select": "*", "order": "timestamp.desc", "limit": str(limit)}
    if node_id:
        params["node_id"] = f"eq.{node_id}"
    if action:
        params["action"] = f"eq.{action}"
    return {"entries": query("audit_log", params)}


@app.get("/audit/point-in-time")
def pit_query(node_id: str, timestamp: str):
    params = {
        "select": "*",
        "node_id": f"eq.{node_id}",
        "action": "in.(CREATE,SUPERSEDE)",
        "timestamp": f"lte.{timestamp}",
        "order": "timestamp.desc",
        "limit": "1"
    }
    result = query("audit_log", params)
    if not result:
        return {"found": False, "node_id": node_id, "timestamp": timestamp, "message": "No record found before this timestamp."}
    entry = result[0]
    content = entry["new_value"] if entry["action"] == "CREATE" else entry["old_value"]
    return {"found": True, "node_id": node_id, "query_timestamp": timestamp, "content_at_time": content,
            "recorded_at": entry["timestamp"], "action": entry["action"], "actor_id": entry["actor_id"]}


@app.get("/users")
def get_users():
    return {"users": query("users", {"select": "*"})}


@app.get("/revoke/verify")
def verify_revoke():
    results = []

    # Test 1: UPDATE content — should FAIL with anon key
    try:
        anon_update("knowledge_nodes", "id", "N-G01", {"content": "HACKED"})
        results.append({"test": "UPDATE content", "sql": "UPDATE knowledge_nodes SET content='HACKED'",
                        "expected": "FAIL", "actual": "ALLOWED — REVOKE NOT WORKING!", "passed": False,
                        "protection": "REVOKE UPDATE on knowledge_nodes"})
    except Exception as e:
        results.append({"test": "UPDATE content", "sql": "UPDATE knowledge_nodes SET content='HACKED'",
                        "expected": "FAIL (permission denied)", "actual": f"BLOCKED ✓ — {str(e)[:80]}",
                        "passed": True, "protection": "REVOKE UPDATE on knowledge_nodes"})

    # Test 2: UPDATE audit_log — should FAIL
    try:
        al = query("audit_log", {"select": "id", "limit": "1"})
        if al:
            anon_update("audit_log", "id", al[0]["id"], {"old_value": "TAMPERED"})
            results.append({"test": "UPDATE audit_log", "sql": "UPDATE audit_log SET old_value='TAMPERED'",
                            "expected": "FAIL", "actual": "ALLOWED — AUDIT LOG NOT PROTECTED!", "passed": False,
                            "protection": "REVOKE UPDATE on audit_log"})
    except Exception as e:
        results.append({"test": "UPDATE audit_log", "sql": "UPDATE audit_log SET old_value='TAMPERED'",
                        "expected": "FAIL (permission denied)", "actual": f"BLOCKED ✓ — {str(e)[:80]}",
                        "passed": True, "protection": "REVOKE UPDATE on audit_log"})

    # Test 3: Column-level UPDATE status — should SUCCEED
    try:
        anon_update("knowledge_nodes", "id", "N-O02", {"status": "REVIEW_REQUIRED"})
        update("knowledge_nodes", "id", "N-O02", {"status": "ACTIVE"})
        results.append({"test": "Column-level UPDATE (status)", "sql": "UPDATE knowledge_nodes SET status='REVIEW_REQUIRED'",
                        "expected": "SUCCEED", "actual": "SUCCESS ✓ — Column-level GRANT working",
                        "passed": True, "protection": "GRANT UPDATE(status, superseded_by)"})
    except Exception as e:
        results.append({"test": "Column-level UPDATE (status)", "sql": "UPDATE knowledge_nodes SET status='REVIEW_REQUIRED'",
                        "expected": "SUCCEED", "actual": f"FAILED — {str(e)[:80]}",
                        "passed": False, "protection": "GRANT UPDATE(status, superseded_by)"})

    all_passed = all(r["passed"] for r in results)
    return {"tests": results, "all_passed": all_passed,
            "summary": "Database-level protections verified ✓" if all_passed else "WARNING: Some protections failed!"}


@app.get("/compliance/export")
def compliance_export(start_date: str, end_date: str):
    from backend.integrity.compliance_export import generate_compliance_export_raw
    params = {"select": "*", "timestamp": f"gte.{start_date}", "order": "timestamp.asc"}
    entries = query("audit_log", params)
    csv_content = generate_compliance_export_raw(entries)
    return StreamingResponse(iter([csv_content]), media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=compliance_{start_date}_{end_date}.csv"})

"""
REVOKE Verification — runs 4 live SQL tests against the database.
Uses the anon client (NOT service_role) to prove REVOKE is enforced.
"""


def run_revoke_verification(anon_client, admin_client):
    """
    Runs all 4 verification tests. Returns results for the UI panel.
    anon_client uses the restricted role — REVOKE should block it.
    admin_client uses service_role — used only to reset state.
    """
    results = []

    # Test 1: UPDATE content — should FAIL
    try:
        anon_client.table("knowledge_nodes") \
            .update({"content": "HACKED CONTENT"}) \
            .eq("id", "N-G01") \
            .execute()
        results.append({
            "test": "UPDATE content",
            "sql": "UPDATE knowledge_nodes SET content = 'HACKED' WHERE id = 'N-G01'",
            "expected": "FAIL (permission denied)",
            "actual": "PASS — UPDATE succeeded (REVOKE NOT ENFORCED!)",
            "passed": False,
            "protection": "REVOKE UPDATE on knowledge_nodes"
        })
    except Exception as e:
        results.append({
            "test": "UPDATE content",
            "sql": "UPDATE knowledge_nodes SET content = 'HACKED' WHERE id = 'N-G01'",
            "expected": "FAIL (permission denied)",
            "actual": f"BLOCKED — {str(e)[:120]}",
            "passed": True,
            "protection": "REVOKE UPDATE on knowledge_nodes"
        })

    # Test 2: DELETE node — should FAIL
    try:
        anon_client.table("knowledge_nodes").delete().eq("id", "N-M08").execute()
        results.append({
            "test": "DELETE node",
            "sql": "DELETE FROM knowledge_nodes WHERE id = 'N-M08'",
            "expected": "FAIL (permission denied)",
            "actual": "PASS — DELETE succeeded (REVOKE NOT ENFORCED!)",
            "passed": False,
            "protection": "REVOKE DELETE on knowledge_nodes"
        })
    except Exception as e:
        results.append({
            "test": "DELETE node",
            "sql": "DELETE FROM knowledge_nodes WHERE id = 'N-M08'",
            "expected": "FAIL (permission denied)",
            "actual": f"BLOCKED — {str(e)[:120]}",
            "passed": True,
            "protection": "REVOKE DELETE on knowledge_nodes"
        })

    # Test 3: UPDATE audit_log — should FAIL
    try:
        audit_entry = admin_client.table("audit_log").select("id").limit(1).execute()
        if audit_entry.data:
            audit_id = audit_entry.data[0]["id"]
            anon_client.table("audit_log").update({"old_value": "TAMPERED"}).eq("id", audit_id).execute()
            results.append({
                "test": "UPDATE audit_log",
                "sql": "UPDATE audit_log SET old_value = 'TAMPERED'",
                "expected": "FAIL (permission denied)",
                "actual": "PASS — audit_log UPDATE succeeded (CRITICAL FAILURE!)",
                "passed": False,
                "protection": "REVOKE UPDATE on audit_log"
            })
        else:
            results.append({
                "test": "UPDATE audit_log",
                "sql": "UPDATE audit_log SET old_value = 'TAMPERED'",
                "expected": "FAIL (permission denied)",
                "actual": "No audit entries found to test",
                "passed": None,
                "protection": "REVOKE UPDATE on audit_log"
            })
    except Exception as e:
        results.append({
            "test": "UPDATE audit_log",
            "sql": "UPDATE audit_log SET old_value = 'TAMPERED'",
            "expected": "FAIL (permission denied)",
            "actual": f"BLOCKED — {str(e)[:120]}",
            "passed": True,
            "protection": "REVOKE UPDATE on audit_log"
        })

    # Test 4: Column-level UPDATE on status — should SUCCEED
    try:
        anon_client.table("knowledge_nodes") \
            .update({"status": "REVIEW_REQUIRED"}) \
            .eq("id", "N-O02") \
            .execute()
        # Reset using admin client
        admin_client.table("knowledge_nodes") \
            .update({"status": "ACTIVE"}) \
            .eq("id", "N-O02") \
            .execute()
        results.append({
            "test": "Column-level UPDATE (status only)",
            "sql": "UPDATE knowledge_nodes SET status = 'REVIEW_REQUIRED' WHERE id = 'N-O02'",
            "expected": "SUCCEED (column-level GRANT)",
            "actual": "SUCCESS — column-level GRANT working correctly",
            "passed": True,
            "protection": "GRANT UPDATE(status, superseded_by) TO authenticated"
        })
    except Exception as e:
        results.append({
            "test": "Column-level UPDATE (status only)",
            "sql": "UPDATE knowledge_nodes SET status = 'REVIEW_REQUIRED' WHERE id = 'N-O02'",
            "expected": "SUCCEED (column-level GRANT)",
            "actual": f"FAILED — {str(e)[:120]}",
            "passed": False,
            "protection": "GRANT UPDATE(status, superseded_by) TO authenticated"
        })

    all_passed = all(r["passed"] for r in results if r["passed"] is not None)
    return {
        "tests": results,
        "all_passed": all_passed,
        "summary": "All database-level protections verified" if all_passed else "WARNING: Some protections are not enforced!"
    }

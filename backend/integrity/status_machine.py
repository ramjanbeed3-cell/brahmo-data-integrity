"""
Status Transition State Machine
Valid transitions enforced here + at API level.
"""

VALID_TRANSITIONS = {
    "ACTIVE": ["SUPERSEDED", "REVIEW_REQUIRED", "EXPIRED", "LEGAL_HOLD"],
    "REVIEW_REQUIRED": ["ACTIVE"],
    "LEGAL_HOLD": ["ACTIVE", "REVIEW_REQUIRED"],  # only via ADMIN release
    "SUPERSEDED": [],   # FINAL — no transitions allowed
    "EXPIRED": [],      # FINAL
}


def is_valid_transition(current_status: str, new_status: str) -> bool:
    return new_status in VALID_TRANSITIONS.get(current_status, [])


def transition_status(supabase, node_id: str, new_status: str, actor_id: str, reason: str = None):
    result = supabase.table("knowledge_nodes").select("*").eq("id", node_id).single().execute()
    if not result.data:
        raise ValueError(f"Node {node_id} not found")

    node = result.data
    current_status = node["status"]

    if not is_valid_transition(current_status, new_status):
        raise ValueError(
            f"Invalid transition: {current_status} → {new_status}. "
            f"SUPERSEDED and EXPIRED are FINAL — no further transitions allowed."
        )

    # Apply column-level UPDATE (REVOKE allows status + superseded_by)
    supabase.table("knowledge_nodes").update({"status": new_status}).eq("id", node_id).execute()

    # Audit the status change
    supabase.table("audit_log").insert({
        "node_id": node_id,
        "action": "STATUS_CHANGE",
        "old_value": current_status,
        "new_value": new_status,
        "actor_id": actor_id,
        "actor_role": "SYSTEM",
        "org_id": node["org_id"],
        "reason": reason or f"Status changed from {current_status} to {new_status}",
        "metadata": {}
    }).execute()

    return {
        "success": True,
        "node_id": node_id,
        "old_status": current_status,
        "new_status": new_status
    }

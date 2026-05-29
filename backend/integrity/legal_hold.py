def place_legal_hold_raw(query_fn, insert_fn, update_fn, node_id, actor_id, reason):
    users = query_fn("users", {"select": "*", "id": f"eq.{actor_id}"})
    if not users or users[0]["role"] != "ADMIN":
        raise ValueError("Only ADMIN can place a legal hold")
    nodes = query_fn("knowledge_nodes", {"select": "*", "id": f"eq.{node_id}"})
    if not nodes:
        raise ValueError(f"Node {node_id} not found")
    node = nodes[0]
    if node["status"] == "LEGAL_HOLD":
        raise ValueError(f"Node {node_id} already under LEGAL_HOLD")
    if node["status"] == "SUPERSEDED":
        raise ValueError("Cannot hold a SUPERSEDED node")
    previous_status = node["status"]
    update_fn("knowledge_nodes", "id", node_id, {"status": "LEGAL_HOLD"})
    insert_fn("audit_log", {"node_id": node_id, "action": "LEGAL_HOLD",
        "old_value": node["content"], "new_value": None,
        "actor_id": actor_id, "actor_role": "ADMIN", "org_id": node["org_id"],
        "reason": reason, "metadata": {"previous_status": previous_status}})
    return {"success": True, "node_id": node_id, "previous_status": previous_status, "new_status": "LEGAL_HOLD"}


def release_legal_hold_raw(query_fn, insert_fn, update_fn, node_id, actor_id, reason):
    users = query_fn("users", {"select": "*", "id": f"eq.{actor_id}"})
    if not users or users[0]["role"] != "ADMIN":
        raise ValueError("Only ADMIN can release a legal hold")
    nodes = query_fn("knowledge_nodes", {"select": "*", "id": f"eq.{node_id}"})
    if not nodes:
        raise ValueError(f"Node {node_id} not found")
    node = nodes[0]
    if node["status"] != "LEGAL_HOLD":
        raise ValueError(f"Node {node_id} is not under LEGAL_HOLD")
    hold_entries = query_fn("audit_log", {"select": "*", "node_id": f"eq.{node_id}",
        "action": "eq.LEGAL_HOLD", "order": "timestamp.desc", "limit": "1"})
    previous_status = "ACTIVE"
    if hold_entries:
        meta = hold_entries[0].get("metadata") or {}
        previous_status = meta.get("previous_status", "ACTIVE")
    update_fn("knowledge_nodes", "id", node_id, {"status": previous_status})
    insert_fn("audit_log", {"node_id": node_id, "action": "LEGAL_RELEASE",
        "old_value": node["content"], "new_value": None,
        "actor_id": actor_id, "actor_role": "ADMIN", "org_id": node["org_id"],
        "reason": reason, "metadata": {"restored_status": previous_status}})
    return {"success": True, "node_id": node_id, "restored_status": previous_status}

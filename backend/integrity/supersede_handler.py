from datetime import datetime, timezone

def supersede_node_raw(query_fn, insert_fn, update_fn, old_node_id, new_content, new_title, actor_id, reason):
    result = query_fn("knowledge_nodes", {"select": "*", "id": f"eq.{old_node_id}"})
    if not result:
        raise ValueError(f"Node {old_node_id} not found")
    old_node = result[0]

    if old_node["status"] == "SUPERSEDED":
        raise ValueError(f"Node {old_node_id} is SUPERSEDED — FINAL state, cannot supersede again")

    if old_node["status"] == "LEGAL_HOLD":
        insert_fn("audit_log", {
            "node_id": old_node_id, "action": "ACCESS_LOGGED",
            "old_value": old_node["content"], "new_value": None,
            "actor_id": actor_id, "actor_role": "SYSTEM", "org_id": old_node["org_id"],
            "reason": f"REJECTED: Supersede attempt on LEGAL_HOLD node. Reason: {reason}",
            "metadata": {"rejected_action": "SUPERSEDE"}
        })
        raise ValueError(f"Node {old_node_id} is under LEGAL_HOLD — supersede REJECTED and logged.")

    new_node_id = f"{old_node_id}-V{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    insert_fn("knowledge_nodes", {
        "id": new_node_id, "org_id": old_node["org_id"], "type": old_node["type"],
        "title": new_title, "content": new_content, "importance": old_node["importance"],
        "status": "ACTIVE", "department": old_node.get("department"),
        "compliance_tags": old_node.get("compliance_tags", []), "created_by": actor_id,
    })

    update_fn("knowledge_nodes", "id", old_node_id, {"status": "SUPERSEDED", "superseded_by": new_node_id})

    insert_fn("audit_log", {
        "node_id": old_node_id, "action": "SUPERSEDE",
        "old_value": old_node["content"], "new_value": new_content,
        "actor_id": actor_id, "actor_role": "HOD", "org_id": old_node["org_id"],
        "reason": reason, "metadata": json_safe({"old_node_id": old_node_id, "new_node_id": new_node_id})
    })
    insert_fn("audit_log", {
        "node_id": new_node_id, "action": "CREATE",
        "old_value": None, "new_value": new_content,
        "actor_id": actor_id, "actor_role": "HOD", "org_id": old_node["org_id"],
        "reason": f"Created as replacement for {old_node_id}", "metadata": {}
    })

    cascade = cascade_invalidate_raw(query_fn, insert_fn, update_fn, old_node_id, actor_id, old_node["org_id"])
    return {"success": True, "old_node_id": old_node_id, "new_node_id": new_node_id,
            "message": f"Superseded. Old content preserved. Nothing deleted.", "cascade": cascade}


def cascade_invalidate_raw(query_fn, insert_fn, update_fn, source_id, actor_id, org_id, depth=0):
    if depth >= 3:
        return []
    edges = query_fn("edges", {"select": "source_id", "target_id": f"eq.{source_id}", "edge_type": "eq.DERIVED_FROM"})
    results = []
    for edge in (edges or []):
        child_id = edge["source_id"]
        children = query_fn("knowledge_nodes", {"select": "*", "id": f"eq.{child_id}"})
        if not children:
            continue
        child = children[0]
        if child["status"] == "LEGAL_HOLD":
            insert_fn("audit_log", {"node_id": child_id, "action": "CASCADE_SKIP",
                "old_value": child["status"], "new_value": None, "actor_id": actor_id,
                "actor_role": "SYSTEM", "org_id": org_id,
                "reason": f"CASCADE SKIP: LEGAL_HOLD. Triggered by {source_id}", "metadata": {}})
            results.append({"node_id": child_id, "action": "SKIPPED_LEGAL_HOLD"})
            continue
        if child["status"] == "SUPERSEDED":
            results.append({"node_id": child_id, "action": "SKIPPED_SUPERSEDED"})
            continue
        update_fn("knowledge_nodes", "id", child_id, {"status": "REVIEW_REQUIRED"})
        insert_fn("audit_log", {"node_id": child_id, "action": "STATUS_CHANGE",
            "old_value": child["status"], "new_value": "REVIEW_REQUIRED",
            "actor_id": actor_id, "actor_role": "SYSTEM", "org_id": org_id,
            "reason": f"CASCADE from {source_id} depth {depth}", "metadata": {}})
        results.append({"node_id": child_id, "action": "SET_REVIEW_REQUIRED"})
        results += cascade_invalidate_raw(query_fn, insert_fn, update_fn, child_id, actor_id, org_id, depth+1)
    return results

def json_safe(d):
    return d

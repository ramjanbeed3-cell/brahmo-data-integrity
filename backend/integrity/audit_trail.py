"""
Audit Trail — query, point-in-time reconstruction.
The audit_log table has REVOKE UPDATE/DELETE — it is 100% immutable.
"""


def get_audit_trail(supabase, node_id: str = None, action: str = None, limit: int = 50):
    query = supabase.table("audit_log").select("*").order("timestamp", desc=True).limit(limit)
    if node_id:
        query = query.eq("node_id", node_id)
    if action:
        query = query.eq("action", action)
    result = query.execute()
    return result.data or []


def point_in_time_query(supabase, node_id: str, target_timestamp: str):
    """
    Reconstruct what a node's content was at a given timestamp.
    Looks at CREATE and SUPERSEDE entries before that timestamp.
    Returns the most recent full content snapshot before that point.
    """
    result = supabase.table("audit_log") \
        .select("*") \
        .eq("node_id", node_id) \
        .in_("action", ["CREATE", "SUPERSEDE"]) \
        .lte("timestamp", target_timestamp) \
        .order("timestamp", desc=True) \
        .limit(1) \
        .execute()

    if not result.data:
        return {
            "found": False,
            "node_id": node_id,
            "timestamp": target_timestamp,
            "message": "No audit record found for this node before the given timestamp."
        }

    entry = result.data[0]
    # For CREATE: content is in new_value. For SUPERSEDE: old content is in old_value.
    content = entry["new_value"] if entry["action"] == "CREATE" else entry["old_value"]

    return {
        "found": True,
        "node_id": node_id,
        "query_timestamp": target_timestamp,
        "content_at_time": content,
        "recorded_at": entry["timestamp"],
        "action": entry["action"],
        "actor_id": entry["actor_id"],
        "reason": entry.get("reason")
    }

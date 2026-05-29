"""
Cascade Invalidation — walks DERIVED_FROM edges up to max_depth=3.
Skips LEGAL_HOLD and already-SUPERSEDED nodes (with logging).
"""

MAX_DEPTH = 3


def cascade_invalidate(supabase, source_node_id: str, actor_id: str, org_id: str, depth: int = 0):
    if depth >= MAX_DEPTH:
        return {"skipped_depth_bound": True, "depth": depth}

    # Find all nodes DERIVED_FROM this source
    edges = supabase.table("edges") \
        .select("source_id") \
        .eq("target_id", source_node_id) \
        .eq("edge_type", "DERIVED_FROM") \
        .execute()

    results = []

    for edge in (edges.data or []):
        child_id = edge["source_id"]

        child_result = supabase.table("knowledge_nodes").select("*").eq("id", child_id).single().execute()
        if not child_result.data:
            continue

        child = child_result.data

        # Skip LEGAL_HOLD — log the skip
        if child["status"] == "LEGAL_HOLD":
            supabase.table("audit_log").insert({
                "node_id": child_id,
                "action": "CASCADE_SKIP",
                "old_value": child["status"],
                "new_value": None,
                "actor_id": actor_id,
                "actor_role": "SYSTEM",
                "org_id": org_id,
                "reason": f"CASCADE SKIP: Node is under LEGAL_HOLD. Triggered by supersede of {source_node_id}",
                "metadata": {
                    "triggered_by": source_node_id,
                    "skip_reason": "LEGAL_HOLD",
                    "depth": depth
                }
            }).execute()
            results.append({"node_id": child_id, "action": "SKIPPED_LEGAL_HOLD"})
            continue

        # Skip already SUPERSEDED
        if child["status"] == "SUPERSEDED":
            results.append({"node_id": child_id, "action": "SKIPPED_ALREADY_SUPERSEDED"})
            continue

        # Set to REVIEW_REQUIRED via column-level UPDATE
        supabase.table("knowledge_nodes").update({"status": "REVIEW_REQUIRED"}).eq("id", child_id).execute()

        # Audit the cascade status change
        supabase.table("audit_log").insert({
            "node_id": child_id,
            "action": "STATUS_CHANGE",
            "old_value": child["status"],
            "new_value": "REVIEW_REQUIRED",
            "actor_id": actor_id,
            "actor_role": "SYSTEM",
            "org_id": org_id,
            "reason": f"CASCADE: Derived from superseded node {source_node_id} (depth {depth})",
            "metadata": {
                "triggered_by": source_node_id,
                "cascade_depth": depth
            }
        }).execute()

        results.append({"node_id": child_id, "action": "SET_REVIEW_REQUIRED", "depth": depth})

        # Recurse — bounded at MAX_DEPTH
        child_results = cascade_invalidate(supabase, child_id, actor_id, org_id, depth + 1)
        results.append({"node_id": child_id, "children": child_results})

    return results

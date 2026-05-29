# BRAHMO Data Integrity — Architecture Notes

## Core Philosophy: Trust the Database, Not the Application

The central insight of this system: **application code can be buggy, bypassed, or compromised.
PostgreSQL role permissions cannot.** Every protection in this system is grounded at the database
level, with application code adding logic on top — not instead of it.

---

## Layer 1: Database-Level REVOKE

### What We Did
```sql
REVOKE UPDATE, DELETE, TRUNCATE ON knowledge_nodes FROM authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM authenticated;
GRANT UPDATE(status, superseded_by) ON knowledge_nodes TO authenticated;
```

### Why This Matters
- The `authenticated` role is what the application uses. It literally cannot execute UPDATE or DELETE.
- Even if an attacker gains API access, or a junior admin opens Supabase SQL Editor — the database rejects destructive operations.
- The `service_role` key is used only for admin operations and is never exposed to the application's normal flow.

### Column-Level GRANT vs. Status Transitions Table
We chose **column-level GRANT** for status changes because:
- Simpler implementation
- Single source of truth (still in knowledge_nodes)
- The SUPERSEDE pattern only needs to touch `status` and `superseded_by`

Alternative: A separate `status_transitions` table (INSERT-only) where the application reads the
latest row to determine status. Tradeoff: more query complexity but even purer immutability.

---

## Layer 2: The SUPERSEDE Pattern

### How "Updating" Works Without UPDATE
```
Doctor modifies Sepsis Protocol:
  1. INSERT new node (Sepsis v3) — new ID, new content
  2. UPDATE knowledge_nodes SET status='SUPERSEDED', superseded_by='N-M02' WHERE id='N-M08'
     (column-level GRANT permits this narrow UPDATE)
  3. INSERT audit_log entry:
     - old_value: COMPLETE content of N-M08 (not a diff — the full text)
     - new_value: COMPLETE content of N-M02
     - action: 'SUPERSEDE'
     - actor_id, timestamp, reason
```

### ORM Compatibility
We use **raw SQL / Supabase client calls** for all mutations. ORMs like Prisma/SQLAlchemy generate
full-row UPDATEs (`.save()` → `UPDATE table SET col1=v1, col2=v2 WHERE id=X`), which REVOKE blocks.
Solution: Use the ORM for reads, raw SQL client for writes — or create custom INSERT-based methods.

### Why Full Snapshots, Not Diffs
A compliance query asks: "What did this node say on June 3, 2024 at 2 PM?"
- With diffs: you must reconstruct state by replaying every diff — error-prone and slow.
- With full snapshots: one query, one row, exact content. No reconstruction needed.

---

## Layer 3: Audit Trail Immutability

The `audit_log` table has `REVOKE UPDATE, DELETE, TRUNCATE`. Every mutation creates one or more
entries. The audit trail is the single source of truth for compliance, legal holds, and
point-in-time reconstruction.

### Point-in-Time Query
```sql
SELECT old_value, timestamp, actor_id
FROM audit_log
WHERE node_id = 'N-M08'
  AND action IN ('CREATE', 'SUPERSEDE')
  AND timestamp <= '2025-01-15T00:00:00Z'
ORDER BY timestamp DESC LIMIT 1;
```
- For CREATE: content is in `new_value`
- For SUPERSEDE: the old content before the change is in `old_value`

### Audit Log Scalability (at 5M+ rows)
- Partition by timestamp: `CREATE TABLE audit_log_2024 PARTITION OF audit_log FOR VALUES FROM ('2024-01-01') TO ('2025-01-01')`
- Index on (node_id, timestamp) — already created
- Archive to S3 (read-only CSV) — since REVOKE prevents DELETE, archiving means exporting + referencing, not deleting
- Cold storage: rows older than 7 years moved to a read-only archive schema (schema-level REVOKE, no writes ever)

---

## Layer 4: Legal Hold

### Behavior
- ADMIN places hold → status = `LEGAL_HOLD`
- **Supersede attempts** → REJECTED + audit entry (action=`ACCESS_LOGGED`) + admin notification
- **Cascade invalidation** → SKIPS legal-held nodes + audit entry (action=`CASCADE_SKIP`)
- **Every read access** → logged with full content snapshot
- **Release** → ADMIN only → LEGAL_RELEASE audit entry → status restored to previous

### Why Cascade Skips (Not Rejects)
When a parent node is superseded, its children auto-cascade to `REVIEW_REQUIRED`. If a child is
under LEGAL_HOLD, we SKIP it (not reject the entire cascade) because:
1. The cascade is a system-level operation, not a human intent to modify the held node
2. We log the skip so auditors can see: "this node was NOT cascaded because it was frozen"
3. After the hold is released, a manual review determines if the node needs `REVIEW_REQUIRED`

---

## Three-Layer Rollback Strategy

| Layer | Trigger | Mechanism | Recovery Time | Data Loss |
|-------|---------|-----------|:---:|:---:|
| **1: PR Revert** | Bad code deployed (logic bug, broken endpoint) | `git revert <commit>` → CI/CD deploys to staging in minutes | Minutes | Zero |
| **2: Point-in-Time Restore** | Data corruption (bad migration, bulk failure) | Supabase/RDS snapshot restore to specific timestamp | Hours | Up to 24h |
| **3: Release Rollback** | Systemic failure (multiple broken features) | Revert ECS/Cloud Run task definition to last-known-good tag | Hours | Up to 1 sprint |

### Demo-Safe Tags
Before every demo: `git tag demo-stable-$(date +%Y-%m-%d)`
If demo breaks mid-session: `git checkout demo-stable-2026-05-28` → redeploy in 3 minutes.

### DBA Role Separation
The DBA role has separate credentials from the application role:
- Application: `authenticated` role — REVOKE UPDATE/DELETE enforced
- DBA: `postgres` (superuser) — can UPDATE, but every DBA session is logged in infrastructure audit (CloudWatch/Supabase logs), which is separate from the application audit_log
- This ensures the application's immutability guarantee holds for all normal operations while still allowing infrastructure recovery from genuine data corruption (e.g., character encoding corruption)

**Wrong approach:** Giving the application role UPDATE access "for emergencies" — this defeats the entire architecture.

---

## Cascade Invalidation: Depth Bounding

Max depth = 3 (configurable via `organizations.config.cascade_max_depth`).

```
N-M08 (superseded) → N-DRV-01 (depth 1) → (no children)
                   → N-DRV-04 (depth 1) → N-DRV-04-A (depth 2) → (stop at 3)
```

Beyond max_depth: nodes are flagged for **manual review** rather than auto-cascaded.
Unbounded recursion on a deep knowledge graph could cascade thousands of nodes — always bound it.

---

## Compliance Export Design

- Actor IDs → pseudonyms (U-MEERA → ACTOR-HOD-001) — never expose real identities in export
- `old_value` / `new_value` → 80-character summaries, NOT full content (PHI risk)
- Full content viewable in-app by authorized users only
- CSV format for Excel compatibility
- Date range filter to scope export for specific legal/audit requests

---

*Architecture v1.0 — BRAHMO Data Integrity*

-- ============================================================
-- REVOKE — Database-Level Protection
-- Run this AFTER seed.sql
-- ============================================================

-- Step 1: Revoke destructive operations on knowledge_nodes
REVOKE UPDATE, DELETE, TRUNCATE ON knowledge_nodes FROM authenticated;

-- Step 2: Grant column-level UPDATE for status transitions ONLY
GRANT UPDATE(status, superseded_by) ON knowledge_nodes TO authenticated;

-- Step 3: Revoke ALL modifications on audit_log (100% immutable)
REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM authenticated;

-- Step 4: Ensure INSERT + SELECT still works
GRANT INSERT ON knowledge_nodes TO authenticated;
GRANT INSERT ON audit_log TO authenticated;
GRANT SELECT ON knowledge_nodes TO authenticated;
GRANT SELECT ON audit_log TO authenticated;

-- Step 5: Edges table — INSERT only
REVOKE UPDATE, DELETE, TRUNCATE ON edges FROM authenticated;
GRANT INSERT, SELECT ON edges TO authenticated;

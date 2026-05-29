# BRAHMO Data Integrity — Append-Only Audit Trail

A data integrity system for BRAHMO's healthcare knowledge graph.
UPDATE and DELETE are **REVOKED at the PostgreSQL level** — not application code.

---

## Quick Start (5 minutes)

### 1. Supabase Setup

1. Go to [supabase.com](https://supabase.com) → Sign up (free)
2. Create project: **brahmo-data-integrity**
3. Wait ~2 minutes for provisioning
4. Go to **Settings → API** and copy:
   - **Project URL** → `SUPABASE_URL`
   - **anon key** → `SUPABASE_KEY`
   - **service_role key** → `SUPABASE_SERVICE_ROLE_KEY`

5. Go to **SQL Editor** and run these files **in order**:
   ```
   supabase/schema.sql   ← Creates all tables
   supabase/seed.sql     ← Loads 20 nodes + 5 users + edges
   supabase/revoke.sql   ← Applies REVOKE + column-level GRANT
   ```

6. Verify REVOKE works:
   ```
   supabase/verify.sql   ← Run Tests 1-4 (check expected results in comments)
   ```

> **Note:** If your Supabase project uses `anon` instead of `authenticated`,
> replace `authenticated` with `anon` in `revoke.sql`.

---

### 2. Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: .\venv\Scripts\Activate.ps1
pip install fastapi uvicorn supabase python-dotenv

cp ../.env.example ../.env
# Edit .env and fill in your Supabase credentials

uvicorn main:app --reload --port 8000
```

API runs at: http://localhost:8000

---

### 3. Frontend

Open `frontend/index.html` directly in a browser (no build step needed).

Or serve it:
```bash
cd frontend
python3 -m http.server 3000
# Open http://localhost:3000
```

---

## Environment Variables

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
```

Copy `.env.example` to `.env` and fill in values.
**Never commit `.env`** — it's in `.gitignore`.

---

## Project Structure

```
brahmo-data-integrity/
├── README.md
├── .env.example
├── docs/
│   └── architecture.md         ← REVOKE strategy, SUPERSEDE, rollback
├── backend/
│   ├── main.py                 ← FastAPI app
│   └── integrity/
│       ├── supersede_handler.py
│       ├── status_machine.py
│       ├── legal_hold.py
│       ├── cascade.py
│       ├── audit_trail.py
│       ├── compliance_export.py
│       └── revoke_manager.py
├── frontend/
│   └── index.html              ← Full UI (single file, no build needed)
└── supabase/
    ├── schema.sql
    ├── seed.sql
    ├── revoke.sql
    └── verify.sql
```

---

## Demo Scenarios

### Scenario 1: REVOKE Proof
- Open frontend → **REVOKE Verify** tab → click **Run All Tests**
- Or open Supabase SQL Editor and run `supabase/verify.sql` manually

### Scenario 2: SUPERSEDE
- Select Dr. Meera (HOD) as active user
- Find **Sepsis Protocol v2 (N-M08)** or any ACTIVE node
- Click **Supersede** → enter new content → submit
- Old node preserved, new node active, cascade runs on children

### Scenario 3: Legal Hold
- Select Admin Suresh as active user
- Find **Patient Rajan** nodes (N-O13, N-O14)
- Click **Legal Hold** → enter legal reason
- Try to supersede a held node → rejected + logged

### Scenario 4: Point-in-Time
- Open **Point-in-Time** tab
- Enter Node ID: `N-M08`, Timestamp: `2025-01-01T00:00`
- Returns exact content from audit trail

### Scenario 5: Surprise Test (Warfarin correction)
- Find N-G01-ORIG → click Supersede
- Enter corrected content (remove the incorrect 15% figure)
- Reason: "Correction: allergy cross-reactivity percentage was inaccurate"
- Old (incorrect) content preserved forever in audit trail

---

## Key Technical Decisions

| Decision | Choice | Reason |
|---|---|---|
| UPDATE prevention | REVOKE at DB level | Bypasses application bugs and direct DB access |
| Status changes | Column-level GRANT | Allows SUPERSEDE pattern without full-row UPDATE |
| Audit snapshots | Full content, not diffs | Instant point-in-time reconstruction, no replay needed |
| Cascade depth | Max 3 | Prevents unbounded recursion on deep graphs |
| Compliance export | Pseudonyms + summaries | PHI protection without losing audit utility |

---

## API Endpoints

```
GET  /nodes                         List all nodes (filter by dept, status)
GET  /nodes/{id}                    Get single node
POST /nodes/{id}/supersede          SUPERSEDE a node
POST /nodes/{id}/legal-hold         Place legal hold (ADMIN only)
POST /nodes/{id}/release-hold       Release legal hold (ADMIN only)
POST /nodes/{id}/status             Transition status
GET  /audit                         Audit trail (filter by node, action)
GET  /audit/point-in-time           Historical content query
GET  /users                         List users
GET  /revoke/verify                 Run 4 REVOKE verification tests
GET  /compliance/export             Download anonymized CSV
```

---

## data_sources.md

See `data_sources.md` for clinical data sourcing documentation.

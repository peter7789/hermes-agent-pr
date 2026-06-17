-- =============================================================================
-- 001_init.sql — Hermes Dashboard initial schema (Phase 1)
--
-- Source spec: docs/PRD.md §5.1 ER + docs/design/issues/phase1-issues.json
--   phase1-11.
--
-- Idempotent / re-entrant:
--   * Every CREATE uses IF NOT EXISTS.
--   * Every constraint / index uses CREATE ... IF NOT EXISTS.
--   * Re-running this script on an already-bootstrapped database is a no-op.
--
-- Count note:
--   The phase1-11 issue body says "11 实体". The explicit entity list and the
--   ER diagram in PRD §5.1 together enumerate 12 distinct tables (users, teams,
--   team_members, team_templates, workflows, workflow_steps, tasks, runs,
--   comments, attachments, assets, asset_bindings). We materialise all 12 —
--   they are all referenced by the ER and by the Python data model in
--   src/hermes_dashboard/teams.py / kanban_db.py. Dropping any one would
--   leave a dangling FK edge. If the operator wants exactly 11, the most
--   defensible merge is assets+asset_bindings into a single denormalised
--   table, but that contradicts the ER diagram's many-to-many
--   ASSET ||--o{ ASSET_BINDING relation.
--
-- Target: PostgreSQL ≥ 14 (uses ON CONFLICT-friendly patterns; no PG 15+
--   specific syntax).
-- Connection: matches config.toml [database]:
--   host=127.0.0.1 port=5432 user=root password=mypass7789 default_db=postgres
-- Run:
--   PGPASSWORD=mypass7789 psql -h 127.0.0.1 -U root -d htms -f migrations/001_init.sql
-- Database creation (run once, separately):
--   PGPASSWORD=mypass7789 psql -h 127.0.0.1 -U root -d postgres -c "CREATE DATABASE htms;"
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. users
-- ER: USER { id PK, email, phone, role, created_at }
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    email         TEXT,
    phone         TEXT,
    role          TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users (created_at);
CREATE INDEX IF NOT EXISTS idx_users_email       ON users (email) WHERE email IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 2. teams
-- ER: TEAM { id PK, slug UK, name, description, status, created_at,
--           created_by FK→users, template_id FK→team_templates }
-- status enum: active | paused | archived  (DESIGN §3.2 + §5.2.1)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS teams (
    id            TEXT PRIMARY KEY,
    slug          TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    description   TEXT,
    status        TEXT NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'paused', 'archived')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by    TEXT REFERENCES users(id) ON DELETE SET NULL,
    template_id   TEXT
);
CREATE INDEX IF NOT EXISTS idx_teams_status     ON teams (status);
CREATE INDEX IF NOT EXISTS idx_teams_created_at ON teams (created_at);
CREATE INDEX IF NOT EXISTS idx_teams_created_by ON teams (created_by);
CREATE INDEX IF NOT EXISTS idx_teams_template   ON teams (template_id);

-- -----------------------------------------------------------------------------
-- 3. team_members
-- ER: TEAM_MEMBER { id PK, team_id FK→teams, profile UK, role, order, is_lead }
-- `profile` is the FK target on the existing `profiles` concept; the Phase 1
-- physical representation lives in src/hermes_dashboard/ (filesystem YAML,
-- not a SQL table). We keep `profile` as TEXT here and validate via app code
-- to avoid forcing a profile-table change in this migration.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS team_members (
    id            TEXT PRIMARY KEY,
    team_id       TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    profile       TEXT NOT NULL,
    role          TEXT,
    "order"       INTEGER NOT NULL DEFAULT 0,
    is_lead       BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (team_id, profile)
);
CREATE INDEX IF NOT EXISTS idx_team_members_team   ON team_members (team_id);
CREATE INDEX IF NOT EXISTS idx_team_members_profile ON team_members (profile);
CREATE INDEX IF NOT EXISTS idx_team_members_lead   ON team_members (team_id) WHERE is_lead;

-- -----------------------------------------------------------------------------
-- 4. team_templates
-- ER: TEAM_TEMPLATE { id PK, name, description, category, clone_count, builtin }
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS team_templates (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    description   TEXT,
    category      TEXT,
    clone_count   INTEGER NOT NULL DEFAULT 0,
    builtin       BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS idx_team_templates_category ON team_templates (category);
CREATE INDEX IF NOT EXISTS idx_team_templates_builtin  ON team_templates (builtin);

-- FK from teams.template_id (deferred to here so forward references work).
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE constraint_name = 'teams_template_id_fkey'
          AND table_name = 'teams'
    ) THEN
        ALTER TABLE teams
            ADD CONSTRAINT teams_template_id_fkey
            FOREIGN KEY (template_id) REFERENCES team_templates(id) ON DELETE SET NULL;
    END IF;
END $$;

-- -----------------------------------------------------------------------------
-- 5. workflows
-- ER: WORKFLOW { id PK, team_id FK→teams, start, schema_version }
-- 1:1 with team per Phase 1 design (PRD §5.1 关键设计决策 #3).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workflows (
    id              TEXT PRIMARY KEY,
    team_id         TEXT NOT NULL UNIQUE REFERENCES teams(id) ON DELETE CASCADE,
    "start"         TEXT,
    schema_version  TEXT NOT NULL DEFAULT '1.0'
);
CREATE INDEX IF NOT EXISTS idx_workflows_team          ON workflows (team_id);
-- UNIQUE on (team_id) above already creates a btree, so workflow id-PK is
-- the 2nd index. Add a schema_version lookup for forward-migration queries.
CREATE INDEX IF NOT EXISTS idx_workflows_schema_version ON workflows (schema_version);

-- -----------------------------------------------------------------------------
-- 6. workflow_steps
-- ER: WORKFLOW_STEP { id PK, workflow_id FK→workflows, key, profile FK,
--                     inputs_from (json), outputs_to (json), timeout_seconds,
--                     on_failure }
-- on_failure enum: block | retry | skip
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workflow_steps (
    id                TEXT PRIMARY KEY,
    workflow_id       TEXT NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    key               TEXT NOT NULL,  -- non-reserved, but quoted at use-sites below
    profile           TEXT NOT NULL,
    inputs_from       JSONB NOT NULL DEFAULT '[]'::jsonb,
    outputs_to        JSONB NOT NULL DEFAULT '[]'::jsonb,
    timeout_seconds   INTEGER NOT NULL DEFAULT 1800,
    on_failure        TEXT NOT NULL DEFAULT 'block'
                      CHECK (on_failure IN ('block', 'retry', 'skip')),
    UNIQUE (workflow_id, key)
);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_workflow ON workflow_steps (workflow_id);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_profile  ON workflow_steps (profile);

-- -----------------------------------------------------------------------------
-- 7. tasks
-- ER: TASK { id PK, title, body, assignee FK→profile (text),
--            status, priority, tenant FK→teams.slug, workflow_template_id,
--            claim_lock, claim_expires, worker_pid, consecutive_failures,
--            session_id, created_at }
-- status enum mirrors PRD §5.2.2 (9 态).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tasks (
    id                    TEXT PRIMARY KEY,
    title                 TEXT NOT NULL,
    body                  TEXT,
    assignee              TEXT,
    status                TEXT NOT NULL DEFAULT 'triage'
                          CHECK (status IN ('triage','todo','scheduled','ready',
                                            'running','blocked','review','done','archived')),
    priority              INTEGER NOT NULL DEFAULT 5,
    tenant                TEXT,
    workflow_template_id  TEXT,
    claim_lock            TEXT,
    claim_expires         BIGINT,
    worker_pid            INTEGER,
    consecutive_failures  INTEGER NOT NULL DEFAULT 0,
    session_id            TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_tasks_status      ON tasks (status);
CREATE INDEX IF NOT EXISTS idx_tasks_tenant      ON tasks (tenant);
CREATE INDEX IF NOT EXISTS idx_tasks_assignee    ON tasks (assignee);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at  ON tasks (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_tasks_claim_lock  ON tasks (claim_lock) WHERE claim_lock IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_tenant_status ON tasks (tenant, status);

-- -----------------------------------------------------------------------------
-- 8. runs
-- ER-implied (TASK ||--o{ RUN : executes). Each run is one dispatcher attempt
-- on a task. Mirrors task_runs in the SQLite kanban DB.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS runs (
    id            TEXT PRIMARY KEY,
    task_id       TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    profile       TEXT,
    status        TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending','running','done','crashed','timed_out','blocked')),
    started_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at      TIMESTAMPTZ,
    summary       TEXT,
    error         TEXT
);
CREATE INDEX IF NOT EXISTS idx_runs_task        ON runs (task_id);
CREATE INDEX IF NOT EXISTS idx_runs_status      ON runs (status);
CREATE INDEX IF NOT EXISTS idx_runs_started_at  ON runs (started_at DESC);

-- -----------------------------------------------------------------------------
-- 9. comments
-- ER: TASK ||--o{ COMMENT : has
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS comments (
    id            TEXT PRIMARY KEY,
    task_id       TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    author        TEXT,
    body          TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_comments_task       ON comments (task_id);
CREATE INDEX IF NOT EXISTS idx_comments_created_at ON comments (created_at);

-- -----------------------------------------------------------------------------
-- 10. attachments
-- ER: TASK ||--o{ ATTACHMENT : has
-- path = filesystem path or URL; mime_type drives the dashboard preview.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS attachments (
    id            TEXT PRIMARY KEY,
    task_id       TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    path          TEXT NOT NULL,
    mime_type     TEXT,
    size_bytes    BIGINT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_attachments_task        ON attachments (task_id);
CREATE INDEX IF NOT EXISTS idx_attachments_mime_type   ON attachments (mime_type) WHERE mime_type IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 11. assets
-- ER: ASSET { id PK, name, entity_type, content_path }
-- entity_type discriminates "knowledge/file", "image", "dataset", etc.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS assets (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    entity_type   TEXT NOT NULL,
    content_path  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assets_entity_type ON assets (entity_type);
CREATE INDEX IF NOT EXISTS idx_assets_name        ON assets (name);

-- -----------------------------------------------------------------------------
-- 12. asset_bindings
-- ER: ASSET ||--o{ ASSET_BINDING ; TEAM ||--o{ ASSET_BINDING : binds
-- Polymorphic binding: bind one asset to any owner (team, task, workflow).
-- owner_type ∈ {'team','task','workflow','user'}; owner_id is the FK value.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS asset_bindings (
    id            TEXT PRIMARY KEY,
    asset_id      TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    owner_type    TEXT NOT NULL
                  CHECK (owner_type IN ('team','task','workflow','user')),
    owner_id      TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (asset_id, owner_type, owner_id)
);
CREATE INDEX IF NOT EXISTS idx_asset_bindings_asset ON asset_bindings (asset_id);
CREATE INDEX IF NOT EXISTS idx_asset_bindings_owner ON asset_bindings (owner_type, owner_id);

COMMIT;

-- =============================================================================
-- Verification (manual, run after this script):
--   \dt                       -- expect 12 tables
--   \di                       -- expect 25+ indexes (≥ 2 per table on average)
--   SELECT COUNT(*) FROM information_schema.tables
--     WHERE table_schema = 'public' AND table_name LIKE '%'  ;
--   -- Re-run this file: must succeed with no errors (idempotent).
-- =============================================================================

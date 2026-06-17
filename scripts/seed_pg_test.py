"""Seed the htms_test PG database with phase1-13 fixtures.

Run as: ``python scripts/seed_pg_test.py``

Creates a separate ``htms_test`` database (NOT the production ``htms``),
applies the 12-table DDL, and seeds two teams + two templates + workflow
data. The 5 dashboard endpoints can then be exercised against PG
without touching the live ``htms`` instance.

Idempotent: re-running drops the DB and re-creates it from scratch.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

import psycopg  # noqa: E402

DB_NAME = "htms_test"
DB_HOST = "127.0.0.1"
DB_PORT = 5432
DB_USER = "root"
DB_PASS = "mypass7789"
ADMIN_DSN = f"host={DB_HOST} port={DB_PORT} user={DB_USER} password={DB_PASS} dbname=postgres"
DB_DSN = (
    f"host={DB_HOST} port={DB_PORT} user={DB_USER} password={DB_PASS} dbname={DB_NAME}"
)
DDL_PATH = REPO / "migrations" / "001_init.sql"


def main() -> int:
    # 1. Drop + recreate htms_test (idempotent)
    admin = psycopg.connect(ADMIN_DSN, autocommit=True)
    with admin.cursor() as c:
        c.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = %s AND pid <> pg_backend_pid()",
            (DB_NAME,),
        )
        c.execute(f'DROP DATABASE IF EXISTS {DB_NAME}')
        c.execute(f'CREATE DATABASE {DB_NAME}')
    admin.close()
    print(f"[seed] created database {DB_NAME}")

    # 2. Apply DDL on a short-lived connection
    ddl = DDL_PATH.read_text(encoding="utf-8")
    with psycopg.connect(DB_DSN) as ddl_conn:
        with ddl_conn.cursor() as c:
            c.execute(ddl)
        ddl_conn.commit()
    print(f"[seed] applied 001_init.sql")

    # 3. Insert fixtures on a fresh connection — some PG DDL statements
    # above leave the original conn in a state where autocommit quirks
    # (psycopg's `the connection is closed` after a later commit) bite.
    # A fresh connection sidesteps it.
    conn = psycopg.connect(DB_DSN)

    # 3. Insert fixtures — the ``created_by`` FK on teams points at
    # ``users.id`` (ON DELETE SET NULL), so we leave it NULL to avoid
    # a hard dependency on a users row.
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO teams (id, slug, name, description, status, created_by) "
            "VALUES ('t-pg-alpha', 'pg-alpha', 'PG Alpha', 'phase1-13 fixture', "
            "'active', NULL)"
        )
        cur.execute(
            "INSERT INTO teams (id, slug, name, description, status, created_by) "
            "VALUES ('t-pg-beta',  'pg-beta',  'PG Beta',  'phase1-13 fixture', "
            "'paused', NULL)"
        )
        cur.execute(
            'INSERT INTO team_members (id, team_id, profile, role, "order", is_lead) '
            "VALUES ('m-a-1', 't-pg-alpha', 'ba', '业务分析师', 1, true)"
        )
        cur.execute(
            'INSERT INTO team_members (id, team_id, profile, role, "order", is_lead) '
            "VALUES ('m-a-2', 't-pg-alpha', 'dataclean', '数据清洗', 2, false)"
        )
        cur.execute(
            'INSERT INTO team_members (id, team_id, profile, role, "order", is_lead) '
            "VALUES ('m-b-1', 't-pg-beta', 'writer', '内容编辑', 1, true)"
        )
        cur.execute(
            "INSERT INTO workflows (id, team_id, \"start\", schema_version) "
            "VALUES ('w-pg-alpha', 't-pg-alpha', '业务分析师', '1.0')"
        )
        cur.execute(
            "INSERT INTO workflow_steps (id, workflow_id, key, profile, "
            "inputs_from, outputs_to) VALUES "
            "('ws-pg-1', 'w-pg-alpha', '业务分析师', '业务分析师', "
            "'[]'::jsonb, '[\"数据清洗\"]'::jsonb)"
        )
        cur.execute(
            "INSERT INTO workflow_steps (id, workflow_id, key, profile, "
            "inputs_from, outputs_to) VALUES "
            "('ws-pg-2', 'w-pg-alpha', '数据清洗', '数据清洗', "
            "'[\"业务分析师\"]'::jsonb, '[]'::jsonb)"
        )
        cur.execute(
            "INSERT INTO team_templates (id, name, description, category, "
            "clone_count, builtin) VALUES "
            "('tt-pg-1', 'PG Template 1', 'first pg fixture', 'data', 5, true)"
        )
        cur.execute(
            "INSERT INTO team_templates (id, name, description, category, "
            "clone_count, builtin) VALUES "
            "('tt-pg-2', 'PG Template 2', 'second pg fixture', 'dev', 0, false)"
        )
    finally:
        cur.close()
    conn.commit()
    print(f"[seed] inserted 2 teams + 3 members + workflow + 2 templates")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

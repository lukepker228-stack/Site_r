"""SQLite storage for the partner program."""
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data.db"

REF_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no ambiguous 0/O/1/I/L

SCHEMA = """
CREATE TABLE IF NOT EXISTS partners (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    ref_code    TEXT NOT NULL UNIQUE,
    token       TEXT NOT NULL UNIQUE,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS clicks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    partner_id  INTEGER NOT NULL REFERENCES partners(id),
    ip          TEXT,
    user_agent  TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS leads (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    partner_id  INTEGER REFERENCES partners(id),
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL,
    comment     TEXT,
    created_at  TEXT NOT NULL
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def _new_ref_code(conn: sqlite3.Connection) -> str:
    while True:
        code = "".join(secrets.choice(REF_ALPHABET) for _ in range(8))
        if conn.execute("SELECT 1 FROM partners WHERE ref_code = ?", (code,)).fetchone() is None:
            return code


def create_partner(name: str, phone: str, email: str) -> dict | None:
    """Returns the new partner row, or None if the email is already registered."""
    with get_conn() as conn:
        code = _new_ref_code(conn)
        token = secrets.token_urlsafe(24)
        try:
            cur = conn.execute(
                "INSERT INTO partners (name, phone, email, ref_code, token, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (name, phone, email.lower(), code, token, now_iso()),
            )
        except sqlite3.IntegrityError:
            return None
        return dict(conn.execute("SELECT * FROM partners WHERE id = ?", (cur.lastrowid,)).fetchone())


def partner_by_code(code: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM partners WHERE ref_code = ?", (code.upper(),)).fetchone()
        return dict(row) if row else None


def partner_by_token(token: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM partners WHERE token = ?", (token,)).fetchone()
        return dict(row) if row else None


def record_click(partner_id: int, ip: str, user_agent: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO clicks (partner_id, ip, user_agent, created_at) VALUES (?, ?, ?, ?)",
            (partner_id, ip, user_agent[:400], now_iso()),
        )


def create_lead(partner_id: int | None, name: str, phone: str, comment: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO leads (partner_id, name, phone, comment, created_at) VALUES (?, ?, ?, ?, ?)",
            (partner_id, name, phone, comment[:2000], now_iso()),
        )


def partner_stats(partner_id: int) -> dict:
    with get_conn() as conn:
        clicks = conn.execute(
            "SELECT COUNT(*) FROM clicks WHERE partner_id = ?", (partner_id,)
        ).fetchone()[0]
        leads = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM leads WHERE partner_id = ? ORDER BY id DESC", (partner_id,)
            ).fetchall()
        ]
        return {"clicks": clicks, "leads": leads}


def admin_overview() -> dict:
    with get_conn() as conn:
        partners = [
            dict(r)
            for r in conn.execute(
                """
                SELECT p.*,
                       (SELECT COUNT(*) FROM clicks c WHERE c.partner_id = p.id) AS clicks,
                       (SELECT COUNT(*) FROM leads l WHERE l.partner_id = p.id) AS leads
                FROM partners p ORDER BY p.id DESC
                """
            ).fetchall()
        ]
        leads = [
            dict(r)
            for r in conn.execute(
                """
                SELECT l.*, p.name AS partner_name, p.ref_code AS partner_code
                FROM leads l LEFT JOIN partners p ON p.id = l.partner_id
                ORDER BY l.id DESC
                """
            ).fetchall()
        ]
        totals = {
            "partners": len(partners),
            "clicks": conn.execute("SELECT COUNT(*) FROM clicks").fetchone()[0],
            "leads": len(leads),
        }
        return {"partners": partners, "leads": leads, "totals": totals}

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "incidents.db"

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            impact TEXT NOT NULL,
            urgency TEXT NOT NULL,
            recommendations TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ANALYZED',
            ticket_id TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)
        conn.commit()

def save_incident(data):
    with connect() as conn:
        cur = conn.execute("""
        INSERT INTO incidents
        (message,title,summary,category,priority,impact,urgency,recommendations)
        VALUES (?,?,?,?,?,?,?,?)
        """, (data["message"], data["title"], data["summary"], data["category"],
              data["priority"], data["impact"], data["urgency"], "\n".join(data["recommendations"])))
        conn.commit()
        return cur.lastrowid

def get_incident(incident_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
        return dict(row) if row else None

def list_incidents():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM incidents ORDER BY id DESC").fetchall()]

def mark_ticket(incident_id, ticket_id):
    with connect() as conn:
        conn.execute("UPDATE incidents SET status='TICKET_CREATED', ticket_id=? WHERE id=?",
                     (ticket_id, incident_id))
        conn.commit()

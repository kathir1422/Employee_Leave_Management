"""
database.py — SQLite schema + seed data for LeaveFlow
"""
import sqlite3, hashlib, os
from datetime import date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leave_management.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def hash_password(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()

def init_db():
    conn = get_connection()
    cur  = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id      TEXT UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            email       TEXT UNIQUE NOT NULL,
            password    TEXT NOT NULL,
            role        TEXT NOT NULL CHECK(role IN ('admin','manager','employee')),
            department  TEXT NOT NULL DEFAULT 'General',
            manager_id  INTEGER REFERENCES users(id),
            is_active   INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
        )""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS leave_balances (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL REFERENCES users(id),
            year     INTEGER NOT NULL,
            casual   REAL NOT NULL DEFAULT 12,
            sick     REAL NOT NULL DEFAULT 12,
            earned   REAL NOT NULL DEFAULT 15,
            UNIQUE(user_id, year)
        )""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS leave_requests (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL REFERENCES users(id),
            leave_type      TEXT NOT NULL CHECK(leave_type IN ('Casual','Sick','Earned')),
            from_date       TEXT NOT NULL,
            to_date         TEXT NOT NULL,
            days            REAL NOT NULL,
            reason          TEXT NOT NULL,
            status          TEXT NOT NULL DEFAULT 'Pending'
                            CHECK(status IN ('Pending','Approved','Rejected','Cancelled')),
            approver_id     INTEGER REFERENCES users(id),
            approver_role   TEXT,
            manager_remarks TEXT,
            applied_on      TEXT NOT NULL DEFAULT (datetime('now')),
            updated_on      TEXT NOT NULL DEFAULT (datetime('now'))
        )""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id  INTEGER REFERENCES users(id),
            action    TEXT NOT NULL,
            entity    TEXT,
            entity_id INTEGER,
            detail    TEXT,
            timestamp TEXT NOT NULL DEFAULT (datetime('now'))
        )""")

    # Indexes for speed
    cur.execute("CREATE INDEX IF NOT EXISTS idx_lr_user     ON leave_requests(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_lr_approver ON leave_requests(approver_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_lr_status   ON leave_requests(status)")
    conn.commit()

    # Seed only if no admin exists
    if conn.execute("SELECT id FROM users WHERE role='admin'").fetchone():
        conn.close()
        return

    cur.execute("INSERT INTO users (emp_id,name,email,password,role,department) VALUES (?,?,?,?,?,?)",
                ("ADM001","System Admin","admin@company.com",hash_password("Admin@123"),"admin","Administration"))
    admin_id = cur.lastrowid

    cur.execute("INSERT INTO users (emp_id,name,email,password,role,department) VALUES (?,?,?,?,?,?)",
                ("MGR001","Arjun Kumar","arjun@company.com",hash_password("Manager@123"),"manager","Engineering"))
    mgr1_id = cur.lastrowid

    cur.execute("INSERT INTO users (emp_id,name,email,password,role,department) VALUES (?,?,?,?,?,?)",
                ("MGR002","Priya Sharma","priya@company.com",hash_password("Manager@123"),"manager","HR"))
    mgr2_id = cur.lastrowid

    cur.execute("INSERT INTO users (emp_id,name,email,password,role,department,manager_id) VALUES (?,?,?,?,?,?,?)",
                ("EMP001","Ravi Selvan","ravi@company.com",hash_password("Employee@123"),"employee","Engineering",mgr1_id))
    emp1_id = cur.lastrowid

    cur.execute("INSERT INTO users (emp_id,name,email,password,role,department,manager_id) VALUES (?,?,?,?,?,?,?)",
                ("EMP002","Meena Raj","meena@company.com",hash_password("Employee@123"),"employee","HR",mgr2_id))
    emp2_id = cur.lastrowid

    year = date.today().year
    for uid in [mgr1_id, mgr2_id, emp1_id, emp2_id]:
        cur.execute("INSERT OR IGNORE INTO leave_balances (user_id,year,casual,sick,earned) VALUES (?,?,12,12,15)",
                    (uid, year))
    conn.commit()
    conn.close()

def log_audit(conn, actor_id, action, entity=None, entity_id=None, detail=None):
    conn.execute("INSERT INTO audit_log (actor_id,action,entity,entity_id,detail) VALUES (?,?,?,?,?)",
                 (actor_id, action, entity, entity_id, detail))
    conn.commit()

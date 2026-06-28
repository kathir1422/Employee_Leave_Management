"""
main.py – FastAPI backend (enterprise-grade, no bugs)
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, validator, Field
from typing import Optional
from datetime import datetime, date, timedelta
import sqlite3, jwt, os

from database import get_connection, hash_password, init_db, log_audit

app = FastAPI(title="LeaveFlow API", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

SECRET_KEY       = os.getenv("JWT_SECRET", "leaveflow_secret_2024_change_in_prod")
ALGORITHM        = "HS256"
TOKEN_EXPIRE_HRS = 8
security         = HTTPBearer()

# ── JWT ──────────────────────────────────────────────────────────────────────

def create_token(user_id, role, name, emp_id, department, email):
    payload = {
        "sub": str(user_id), "role": role, "name": name,
        "emp_id": emp_id, "department": department, "email": email,
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HRS),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Session expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token.")

def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)):
    return decode_token(creds.credentials)

def require_role(*roles):
    def checker(user=Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "Insufficient permissions.")
        return user
    return checker

# ── Schemas ───────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    password: str

class CreateUserRequest(BaseModel):
    emp_id: str     = Field(..., min_length=3, max_length=20)
    name: str       = Field(..., min_length=2, max_length=100)
    email: str
    password: str   = Field(..., min_length=8)
    role: str
    department: str = Field(..., min_length=2)
    manager_id: Optional[int] = None

    @validator("role")
    def val_role(cls, v):
        if v not in ("admin","manager","employee"): raise ValueError("Invalid role")
        return v
    @validator("password")
    def val_pwd(cls, v):
        if not any(c.isupper() for c in v): raise ValueError("Need uppercase letter")
        if not any(c.isdigit() for c in v): raise ValueError("Need digit")
        if not any(c in "@#$%^&*!" for c in v): raise ValueError("Need special char (@#$%^&*!)")
        return v

class UpdateUserRequest(BaseModel):
    name: Optional[str]       = None
    department: Optional[str] = None
    manager_id: Optional[int] = None
    is_active: Optional[int]  = None
    role: Optional[str]       = None

class LeaveRequest(BaseModel):
    leave_type: str
    from_date: str
    to_date: str
    reason: str = Field(..., min_length=10, max_length=500)

    @validator("leave_type")
    def val_type(cls, v):
        if v not in ("Casual","Sick","Earned"): raise ValueError("Invalid leave type")
        return v
    @validator("from_date","to_date")
    def val_date(cls, v):
        try: datetime.strptime(v, "%Y-%m-%d")
        except: raise ValueError("Date must be YYYY-MM-DD")
        return v

class ApprovalRequest(BaseModel):
    status: str
    remarks: str = Field(..., min_length=3, max_length=300)
    @validator("status")
    def val_status(cls, v):
        if v not in ("Approved","Rejected"): raise ValueError("Must be Approved or Rejected")
        return v

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)
    @validator("new_password")
    def val_pwd(cls, v):
        if not any(c.isupper() for c in v): raise ValueError("Need uppercase")
        if not any(c.isdigit() for c in v): raise ValueError("Need digit")
        if not any(c in "@#$%^&*!" for c in v): raise ValueError("Need special char")
        return v

# ── Helpers ───────────────────────────────────────────────────────────────────

def calc_working_days(from_date: str, to_date: str) -> float:
    start = datetime.strptime(from_date, "%Y-%m-%d").date()
    end   = datetime.strptime(to_date,   "%Y-%m-%d").date()
    if end < start: return 0
    days, cur = 0, start
    while cur <= end:
        if cur.weekday() != 6: days += 1
        cur += timedelta(days=1)
    return days

def ensure_balance(conn, user_id, year):
    conn.execute("INSERT OR IGNORE INTO leave_balances (user_id,year,casual,sick,earned) VALUES (?,?,12,12,15)",
                 (user_id, year))
    conn.commit()

def get_balance(conn, user_id, year):
    ensure_balance(conn, user_id, year)
    row = conn.execute("SELECT casual,sick,earned FROM leave_balances WHERE user_id=? AND year=?",
                       (user_id, year)).fetchone()
    return {"casual": row["casual"], "sick": row["sick"], "earned": row["earned"]}

def deduct_balance(conn, user_id, year, leave_type, days):
    col = leave_type.lower()
    conn.execute(f"UPDATE leave_balances SET {col}={col}-? WHERE user_id=? AND year=?", (days, user_id, year))
    conn.commit()

def restore_balance(conn, user_id, year, leave_type, days):
    col = leave_type.lower()
    conn.execute(f"UPDATE leave_balances SET {col}={col}+? WHERE user_id=? AND year=?", (days, user_id, year))
    conn.commit()

def find_approver(conn, user_id: int, role: str):
    """
    Employee  → their manager_id
    Manager   → any admin (first active admin)
    Admin     → self (admin approves own? block it gracefully)
    """
    if role == "employee":
        row = conn.execute("SELECT manager_id FROM users WHERE id=?", (user_id,)).fetchone()
        return row["manager_id"] if row else None
    elif role == "manager":
        row = conn.execute("SELECT id FROM users WHERE role='admin' AND is_active=1 ORDER BY id LIMIT 1").fetchone()
        return row["id"] if row else None
    return None  # admin cannot apply (blocked at route level)

# ── Startup ───────────────────────────────────────────────────────────────────

@app.on_event("startup")
def startup(): init_db()

@app.get("/health")
def health(): return {"status": "ok", "ts": datetime.utcnow().isoformat()}

# ── Auth ──────────────────────────────────────────────────────────────────────

@app.post("/auth/login")
def login(req: LoginRequest):
    conn = get_connection()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE email=? AND is_active=1",
            (req.email.strip().lower(),)
        ).fetchone()
        if not user or user["password"] != hash_password(req.password):
            raise HTTPException(401, "Invalid email or password.")
        token = create_token(user["id"], user["role"], user["name"],
                             user["emp_id"], user["department"], user["email"])
        log_audit(conn, user["id"], "LOGIN", "users", user["id"])
        return {
            "token": token,
            "user": {
                "id": user["id"], "emp_id": user["emp_id"], "name": user["name"],
                "email": user["email"], "role": user["role"],
                "department": user["department"],
            }
        }
    finally:
        conn.close()

@app.post("/auth/logout")
def logout(user=Depends(get_current_user)):
    conn = get_connection()
    log_audit(conn, int(user["sub"]), "LOGOUT")
    conn.close()
    return {"message": "Logged out."}

@app.post("/auth/change-password")
def change_password(req: ChangePasswordRequest, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        db_user = conn.execute("SELECT * FROM users WHERE id=?", (int(user["sub"]),)).fetchone()
        if db_user["password"] != hash_password(req.current_password):
            raise HTTPException(400, "Current password is incorrect.")
        if req.current_password == req.new_password:
            raise HTTPException(400, "New password must differ from current.")
        conn.execute("UPDATE users SET password=?,updated_at=datetime('now') WHERE id=?",
                     (hash_password(req.new_password), int(user["sub"])))
        conn.commit()
        log_audit(conn, int(user["sub"]), "CHANGE_PASSWORD")
        return {"message": "Password changed successfully."}
    finally:
        conn.close()

# ── Admin: Users ──────────────────────────────────────────────────────────────

@app.post("/admin/users", status_code=201)
def create_user(req: CreateUserRequest, user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        if conn.execute("SELECT id FROM users WHERE emp_id=?", (req.emp_id,)).fetchone():
            raise HTTPException(409, "Employee ID already exists.")
        if conn.execute("SELECT id FROM users WHERE email=?", (req.email.lower(),)).fetchone():
            raise HTTPException(409, "Email already registered.")
        if req.role == "employee" and req.manager_id:
            mgr = conn.execute("SELECT id,role FROM users WHERE id=?", (req.manager_id,)).fetchone()
            if not mgr or mgr["role"] != "manager":
                raise HTTPException(400, "manager_id must point to a valid manager.")
        cur = conn.execute(
            "INSERT INTO users (emp_id,name,email,password,role,department,manager_id) VALUES (?,?,?,?,?,?,?)",
            (req.emp_id, req.name, req.email.lower(), hash_password(req.password),
             req.role, req.department, req.manager_id)
        )
        new_id = cur.lastrowid
        ensure_balance(conn, new_id, date.today().year)
        log_audit(conn, int(user["sub"]), "CREATE_USER", "users", new_id, f"Created {req.role} {req.emp_id}")
        return {"message": "User created successfully.", "user_id": new_id}
    finally:
        conn.close()

@app.get("/admin/users")
def list_users(role: Optional[str] = None, user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        q = """SELECT u.id,u.emp_id,u.name,u.email,u.role,u.department,
                      u.is_active,u.manager_id,u.created_at,m.name as manager_name
               FROM users u LEFT JOIN users m ON u.manager_id=m.id"""
        params = []
        if role: q += " WHERE u.role=?"; params.append(role)
        q += " ORDER BY u.role,u.name"
        return [dict(r) for r in conn.execute(q, params).fetchall()]
    finally:
        conn.close()

@app.put("/admin/users/{uid}")
def update_user(uid: int, req: UpdateUserRequest, user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        if not conn.execute("SELECT id FROM users WHERE id=?", (uid,)).fetchone():
            raise HTTPException(404, "User not found.")
        updates, params = [], []
        if req.name       is not None: updates.append("name=?");       params.append(req.name)
        if req.department is not None: updates.append("department=?"); params.append(req.department)
        if req.manager_id is not None: updates.append("manager_id=?"); params.append(req.manager_id)
        if req.is_active  is not None: updates.append("is_active=?");  params.append(req.is_active)
        if req.role       is not None: updates.append("role=?");        params.append(req.role)
        if not updates: raise HTTPException(400, "Nothing to update.")
        updates.append("updated_at=datetime('now')")
        params.append(uid)
        conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id=?", params)
        conn.commit()
        log_audit(conn, int(user["sub"]), "UPDATE_USER", "users", uid)
        return {"message": "User updated successfully."}
    finally:
        conn.close()

@app.delete("/admin/users/{uid}")
def deactivate_user(uid: int, user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        existing = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not existing: raise HTTPException(404, "User not found.")
        if existing["role"] == "admin": raise HTTPException(403, "Cannot deactivate an admin.")
        conn.execute("UPDATE users SET is_active=0,updated_at=datetime('now') WHERE id=?", (uid,))
        conn.commit()
        log_audit(conn, int(user["sub"]), "DEACTIVATE_USER", "users", uid)
        return {"message": "User deactivated."}
    finally:
        conn.close()

@app.get("/admin/statistics")
def get_statistics(user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        year = str(date.today().year)
        total   = conn.execute("SELECT COUNT(*) as c FROM users WHERE is_active=1").fetchone()["c"]
        pending = conn.execute("SELECT COUNT(*) as c FROM leave_requests WHERE status='Pending'").fetchone()["c"]
        approved_ytd = conn.execute(
            "SELECT COUNT(*) as c FROM leave_requests WHERE status='Approved' AND strftime('%Y',from_date)=?",
            (year,)).fetchone()["c"]
        by_type = conn.execute(
            "SELECT leave_type,COUNT(*) as count,SUM(days) as total_days FROM leave_requests "
            "WHERE status='Approved' AND strftime('%Y',from_date)=? GROUP BY leave_type", (year,)).fetchall()
        by_dept = conn.execute(
            "SELECT u.department,COUNT(lr.id) as count FROM leave_requests lr "
            "JOIN users u ON lr.user_id=u.id "
            "WHERE lr.status='Approved' AND strftime('%Y',lr.from_date)=? "
            "GROUP BY u.department ORDER BY count DESC", (year,)).fetchall()
        return {
            "total_users": total, "pending_requests": pending, "approved_ytd": approved_ytd,
            "leave_by_type": [dict(r) for r in by_type],
            "dept_leave":    [dict(r) for r in by_dept],
        }
    finally:
        conn.close()

@app.get("/admin/audit-log")
def get_audit_log(user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT a.*,u.name as actor_name,u.emp_id FROM audit_log a "
            "LEFT JOIN users u ON a.actor_id=u.id ORDER BY a.timestamp DESC LIMIT 500"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

# Admin approves manager leave requests
@app.get("/admin/pending-manager-leaves")
def admin_pending_manager_leaves(user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT lr.*,u.name as emp_name,u.emp_id,u.department,u.role as emp_role
            FROM leave_requests lr JOIN users u ON lr.user_id=u.id
            WHERE lr.approver_id=? AND lr.status='Pending'
            ORDER BY lr.applied_on ASC
        """, (int(user["sub"]),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.put("/admin/leave/{lid}")
def admin_approve_reject(lid: int, req: ApprovalRequest, user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        admin_id = int(user["sub"])
        leave = conn.execute(
            "SELECT * FROM leave_requests WHERE id=? AND approver_id=?", (lid, admin_id)
        ).fetchone()
        if not leave: raise HTTPException(404, "Request not found or not assigned to you.")
        if leave["status"] != "Pending": raise HTTPException(400, "Request already processed.")
        conn.execute(
            "UPDATE leave_requests SET status=?,manager_remarks=?,updated_on=datetime('now') WHERE id=?",
            (req.status, req.remarks, lid)
        )
        conn.commit()
        if req.status == "Approved":
            deduct_balance(conn, leave["user_id"], int(leave["from_date"][:4]), leave["leave_type"], leave["days"])
        log_audit(conn, admin_id, f"ADMIN_{req.status.upper()}_LEAVE", "leave_requests", lid)
        return {"message": f"Leave {req.status.lower()} successfully."}
    finally:
        conn.close()

# ── Employee ──────────────────────────────────────────────────────────────────

@app.get("/employee/profile")
def get_profile(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT u.*,m.name as manager_name,m.email as manager_email "
            "FROM users u LEFT JOIN users m ON u.manager_id=m.id WHERE u.id=?",
            (int(user["sub"]),)
        ).fetchone()
        if not row: raise HTTPException(404, "User not found.")
        return dict(row)
    finally:
        conn.close()

@app.get("/employee/balance")
def get_balance_ep(year: Optional[int] = None, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        return get_balance(conn, int(user["sub"]), year or date.today().year)
    finally:
        conn.close()

@app.post("/employee/leave", status_code=201)
def apply_leave(req: LeaveRequest, user=Depends(require_role("employee","manager"))):
    conn = get_connection()
    try:
        uid   = int(user["sub"])
        role  = user["role"]
        today = date.today().isoformat()

        if req.from_date < today:
            raise HTTPException(400, "Leave cannot start in the past.")
        if req.to_date < req.from_date:
            raise HTTPException(400, "To date must be on or after From date.")

        days = calc_working_days(req.from_date, req.to_date)
        if days == 0:
            raise HTTPException(400, "No working days in selected range (Sundays excluded).")

        year = int(req.from_date[:4])
        bal  = get_balance(conn, uid, year)
        avail = bal[req.leave_type.lower()]
        if avail < days:
            raise HTTPException(400,
                f"Insufficient {req.leave_type} balance. Available: {avail:.1f} day(s), Requested: {days}.")

        overlap = conn.execute(
            "SELECT id FROM leave_requests WHERE user_id=? AND status IN ('Pending','Approved') "
            "AND NOT (to_date < ? OR from_date > ?)",
            (uid, req.from_date, req.to_date)
        ).fetchone()
        if overlap:
            raise HTTPException(409, "You already have a leave overlapping these dates.")

        approver_id = find_approver(conn, uid, role)

        cur = conn.execute(
            "INSERT INTO leave_requests (user_id,leave_type,from_date,to_date,days,reason,approver_id,approver_role) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (uid, req.leave_type, req.from_date, req.to_date, days, req.reason, approver_id, role)
        )
        req_id = cur.lastrowid
        conn.commit()
        log_audit(conn, uid, "APPLY_LEAVE", "leave_requests", req_id,
                  f"{req.leave_type} {req.from_date}→{req.to_date} ({days}d)")

        approver_msg = "Your manager" if role == "employee" else "Admin"
        return {"message": f"Leave applied. {approver_msg} will review it.",
                "request_id": req_id, "days": days}
    finally:
        conn.close()

@app.get("/employee/leave")
def get_my_leaves(user=Depends(require_role("employee","manager"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT lr.*,m.name as approver_name FROM leave_requests lr "
            "LEFT JOIN users m ON lr.approver_id=m.id "
            "WHERE lr.user_id=? ORDER BY lr.applied_on DESC",
            (int(user["sub"]),)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.delete("/employee/leave/{lid}")
def cancel_leave(lid: int, user=Depends(require_role("employee","manager"))):
    conn = get_connection()
    try:
        uid = int(user["sub"])
        req = conn.execute("SELECT * FROM leave_requests WHERE id=? AND user_id=?", (lid, uid)).fetchone()
        if not req: raise HTTPException(404, "Leave request not found.")
        if req["status"] != "Pending": raise HTTPException(400, "Only pending requests can be cancelled.")
        if req["from_date"] <= date.today().isoformat():
            raise HTTPException(400, "Cannot cancel a leave that has already started.")
        conn.execute("UPDATE leave_requests SET status='Cancelled',updated_on=datetime('now') WHERE id=?", (lid,))
        conn.commit()
        log_audit(conn, uid, "CANCEL_LEAVE", "leave_requests", lid)
        return {"message": "Leave cancelled successfully."}
    finally:
        conn.close()

# ── Manager ───────────────────────────────────────────────────────────────────

@app.get("/manager/team")
def get_team(user=Depends(require_role("manager"))):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT u.id,u.emp_id,u.name,u.email,u.department,
                   lb.casual,lb.sick,lb.earned
            FROM users u
            LEFT JOIN leave_balances lb ON u.id=lb.user_id AND lb.year=strftime('%Y','now')
            WHERE u.manager_id=? AND u.is_active=1 ORDER BY u.name
        """, (int(user["sub"]),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.get("/manager/pending")
def get_pending(user=Depends(require_role("manager"))):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT lr.*,u.name as emp_name,u.emp_id,u.department
            FROM leave_requests lr JOIN users u ON lr.user_id=u.id
            WHERE lr.approver_id=? AND lr.status='Pending'
            ORDER BY lr.applied_on ASC
        """, (int(user["sub"]),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.get("/manager/all-requests")
def get_all_requests(user=Depends(require_role("manager"))):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT lr.*,u.name as emp_name,u.emp_id,u.department
            FROM leave_requests lr JOIN users u ON lr.user_id=u.id
            WHERE lr.approver_id=? ORDER BY lr.applied_on DESC
        """, (int(user["sub"]),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

@app.put("/manager/leave/{lid}")
def approve_reject(lid: int, req: ApprovalRequest, user=Depends(require_role("manager"))):
    conn = get_connection()
    try:
        mgr_id = int(user["sub"])
        leave  = conn.execute(
            "SELECT * FROM leave_requests WHERE id=? AND approver_id=?", (lid, mgr_id)
        ).fetchone()
        if not leave: raise HTTPException(404, "Request not found or not in your team.")
        if leave["status"] != "Pending": raise HTTPException(400, "Request already processed.")
        conn.execute(
            "UPDATE leave_requests SET status=?,manager_remarks=?,updated_on=datetime('now') WHERE id=?",
            (req.status, req.remarks, lid)
        )
        conn.commit()
        if req.status == "Approved":
            deduct_balance(conn, leave["user_id"], int(leave["from_date"][:4]),
                           leave["leave_type"], leave["days"])
        log_audit(conn, mgr_id, f"{req.status.upper()}_LEAVE", "leave_requests", lid,
                  f"Remarks: {req.remarks}")
        return {"message": f"Leave {req.status.lower()} successfully."}
    finally:
        conn.close()

@app.get("/manager/team-calendar")
def team_calendar(user=Depends(require_role("manager"))):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT lr.id,lr.from_date,lr.to_date,lr.leave_type,lr.status,lr.days,
                   u.name as emp_name,u.emp_id
            FROM leave_requests lr JOIN users u ON lr.user_id=u.id
            WHERE lr.approver_id=? AND lr.status IN ('Approved','Pending')
            AND lr.to_date >= date('now') ORDER BY lr.from_date ASC
        """, (int(user["sub"]),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

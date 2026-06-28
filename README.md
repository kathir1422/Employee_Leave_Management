# 🗓️ LeaveFlow — Employee Leave Management System

A full-stack Leave Management System built with **FastAPI** (backend), **Streamlit** (frontend), and **SQLite** (database).

---

## 🏗️ Project Structure

```
leave_mgmt/
├── main.py              # FastAPI backend (all API routes)
├── database.py          # SQLite setup, schema, seed data
├── app.py               # Streamlit frontend entry point
├── requirements.txt     # Python dependencies
├── leave_management.db  # Auto-created SQLite database
└── ui/
    ├── __init__.py
    ├── styles.py        # Global CSS
    ├── api.py           # HTTP client for FastAPI
    ├── auth.py          # Login screen
    ├── components.py    # Shared UI widgets
    ├── employee.py      # Employee dashboard
    ├── manager.py       # Manager dashboard
    └── admin.py         # Admin dashboard
```

---

## ⚡ Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the FastAPI backend (Terminal 1)
```bash
uvicorn main:app --reload --port 8000
```
API docs available at: http://localhost:8000/docs

### 3. Start the Streamlit frontend (Terminal 2)
```bash
streamlit run app.py --server.port 8501
```
Open: http://localhost:8501

---

## 🔐 Demo Credentials

| Role     | Email                  | Password      |
|----------|------------------------|---------------|
| Admin    | admin@company.com      | Admin@123     |
| Manager  | arjun@company.com      | Manager@123   |
| Manager  | priya@company.com      | Manager@123   |
| Employee | ravi@company.com       | Employee@123  |
| Employee | meena@company.com      | Employee@123  |

---

## 🎯 Features by Role

### 👤 Employee
- View leave balance (Casual / Sick / Earned) with progress bars
- Apply for leave with validation (past date, insufficient balance, overlap check)
- View and filter own leave history
- Cancel pending requests (before start date)
- Change password

### 🧑‍💼 Manager
- All employee features (apply own leave)
- View pending requests with expandable approve/reject forms
- Full team leave history with filters
- Team member list with leave balances
- Team calendar (upcoming/active leaves)

### 🔴 Admin
- Statistics dashboard (KPIs, charts by type and department)
- Create users (employee / manager / admin)
- Edit user details (name, dept, manager assignment)
- Deactivate users
- Full audit log with search
- Change password

---

## 🛡️ Edge Cases & Validations

| Case | Handling |
|------|----------|
| Past date leave | Blocked at both API and UI level |
| Overlapping leaves | Blocked — checks against Pending + Approved |
| Insufficient balance | Blocked with clear error message |
| Sunday-only date range | Detected as 0 working days, rejected |
| Cancelled/started leave | Cannot cancel if already started or non-Pending |
| Session timeout | 30-minute inactivity auto-logout |
| JWT expiry | 8-hour token lifetime, graceful error |
| Duplicate emp_id / email | 409 Conflict response |
| Manager acting on wrong team | Ownership check on every approval |
| Password policy | Uppercase + digit + special char enforced |
| Deactivating admin | Blocked at API level |

---

## 📊 Leave Policy

| Type   | Annual Entitlement |
|--------|--------------------|
| Casual | 12 days            |
| Sick   | 12 days            |
| Earned | 15 days            |

- Working days: **Monday – Saturday** (Sundays excluded)
- Balance is per **calendar year**
- Balance is auto-provisioned on first access for any year

---

## 🔧 Environment Variables

| Variable   | Default                        | Description        |
|------------|--------------------------------|--------------------|
| JWT_SECRET | `leave_mgmt_secret_key_2024`   | JWT signing secret |

Set in production:
```bash
export JWT_SECRET="your-secure-random-key-here"
```

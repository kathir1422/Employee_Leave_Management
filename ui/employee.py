"""
ui/employee.py — Employee dashboard with logout button + strong password UI.
"""
import streamlit as st
import re
from datetime import date, timedelta
from ui.api import api_get, api_post, api_delete
from ui.components import render_balance_bars, render_leave_table, page_header, leave_chip, status_badge

def _logout():
    try: api_post("/auth/logout", {})
    except: pass
    st.query_params.clear()
    for k in list(st.session_state.keys()): del st.session_state[k]
    st.rerun()

def _password_strength(pwd: str) -> tuple:
    rules = [
        (len(pwd) >= 8,                        "At least 8 characters"),
        (bool(re.search(r'[A-Z]', pwd)),       "At least 1 uppercase letter"),
        (bool(re.search(r'[a-z]', pwd)),       "At least 1 lowercase letter"),
        (bool(re.search(r'\d',    pwd)),       "At least 1 number"),
        (bool(re.search(r'[@#$%^&*!]', pwd)), "At least 1 special character (@#$%^&*!)"),
    ]
    passed = sum(1 for ok,_ in rules if ok)
    failed = [msg for ok,msg in rules if not ok]
    color  = ["#EF4444","#F97316","#EAB308","#22C55E","#16A34A"][min(passed, 4)]
    return passed, failed, color

def _render_password_strength(pwd: str):
    if not pwd: return
    score, failed, color = _password_strength(pwd)
    labels = ["Very Weak","Weak","Fair","Strong","Very Strong"]
    pct    = int(score / 5 * 100)
    st.markdown(f"""
    <div style="margin-top:4px;">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
            <span style="color:{color};font-weight:600;">{labels[min(score,4)]}</span>
            <span style="color:#64748B;">{score}/5 rules passed</span>
        </div>
        <div style="background:#F1F5F9;border-radius:999px;height:6px;overflow:hidden;">
            <div style="width:{pct}%;height:100%;background:{color};
                        border-radius:999px;transition:width .3s;"></div>
        </div>
        {''.join(f'<div style="font-size:11px;color:#EF4444;margin-top:3px;">✗ {r}</div>' for r in failed)}
    </div>
    """, unsafe_allow_html=True)

def render_employee_dashboard():
    page_header("👤","My Dashboard", f"Welcome back, {st.session_state.user['name']} 👋")

    # ── Top-right logout ──────────────────────────────────────────────────────
    _, col_logout = st.columns([9, 1])
    with col_logout:
        if st.button("🚪 Logout", use_container_width=True, type="secondary", key="emp_logout_top"):
            _logout()

    st.divider()

    tab1, tab2, tab3, tab4 = st.tabs(["🏠 Overview","📝 Apply Leave","📋 My Requests","⚙️ Settings"])

    # ── Overview ──────────────────────────────────────────────────────────────
    with tab1:
        try:
            bal    = api_get("/employee/balance")
            leaves = api_get("/employee/leave")
            pending_n = sum(1 for l in leaves if l["status"] == "Pending")

            c1,c2,c3,c4 = st.columns(4)
            c1.metric("🟦 Casual",  f"{bal['casual']:.0f} days",  "available")
            c2.metric("🟪 Sick",    f"{bal['sick']:.0f} days",    "available")
            c3.metric("🟩 Earned",  f"{bal['earned']:.0f} days",  "available")
            c4.metric("⏳ Pending", pending_n, "awaiting approval")
            st.markdown("<br>", unsafe_allow_html=True)
            render_balance_bars(bal)

            today    = date.today().isoformat()
            upcoming = [l for l in leaves if l["status"] in ("Approved","Pending") and l["to_date"] >= today]
            if upcoming:
                st.markdown("**📅 Upcoming Leaves**")
                for l in upcoming[:5]:
                    badge = status_badge(l["status"])
                    chip  = leave_chip(l["leave_type"])
                    st.markdown(f"""
                    <div class="leave-row">
                        <div>{chip}
                            <span style="margin-left:10px;font-size:13px;color:#334155;">
                                <b>{l['from_date']}</b> → <b>{l['to_date']}</b>
                                &nbsp;·&nbsp; {l['days']:.0f} day(s)
                            </span>
                        </div>{badge}
                    </div>""", unsafe_allow_html=True)
        except RuntimeError as e:
            st.error(str(e))

    # ── Apply Leave ────────────────────────────────────────────────────────────
    with tab2:
        try:
            bal = api_get("/employee/balance")
        except RuntimeError as e:
            st.error(str(e))
            return

        st.markdown("**📝 New Leave Request**")
        with st.form("emp_apply_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                ltype     = st.selectbox("Leave Type *", ["Casual","Sick","Earned"])
                from_date = st.date_input("From Date *",
                    value=date.today()+timedelta(days=1), min_value=date.today())
            with c2:
                avail = bal.get(ltype.lower() if isinstance(ltype,str) else "casual", 0)
                st.metric("Available Balance", f"{avail:.1f} days")
                to_date = st.date_input("To Date *",
                    value=date.today()+timedelta(days=1), min_value=date.today())

            reason    = st.text_area("Reason *",
                placeholder="Describe your reason clearly (minimum 10 characters)…",
                max_chars=500, height=100)
            submitted = st.form_submit_button("🚀 Submit Leave Request",
                                               type="primary", use_container_width=True)

        if submitted:
            errs = []
            if len(reason.strip()) < 10: errs.append("Reason must be at least 10 characters.")
            if to_date < from_date:      errs.append("'To date' must be on or after 'From date'.")
            if errs:
                for e in errs: st.error(e)
            else:
                with st.spinner("Submitting your leave request…"):
                    try:
                        res = api_post("/employee/leave", {
                            "leave_type": ltype,
                            "from_date":  from_date.isoformat(),
                            "to_date":    to_date.isoformat(),
                            "reason":     reason.strip(),
                        })
                        st.success(f"✅ {res['message']} ({res['days']:.0f} working day(s))")
                        st.rerun()
                    except RuntimeError as e:
                        st.error(str(e))

    # ── My Requests ────────────────────────────────────────────────────────────
    with tab3:
        try:
            leaves = api_get("/employee/leave")
        except RuntimeError as e:
            st.error(str(e))
            return

        c1, c2 = st.columns(2)
        with c1: sf = st.selectbox("Filter by Status", ["All","Pending","Approved","Rejected","Cancelled"], key="e_sf")
        with c2: tf = st.selectbox("Filter by Type",   ["All","Casual","Sick","Earned"], key="e_tf")

        filtered = [l for l in leaves
                    if (sf=="All" or l["status"]==sf)
                    and (tf=="All" or l["leave_type"]==tf)]
        render_leave_table(filtered)

        cancellable = [l for l in leaves
                      if l["status"]=="Pending" and l["from_date"] > date.today().isoformat()]
        if cancellable:
            st.divider()
            st.markdown("**🗑️ Cancel a Pending Request**")
            opts = {f"#{l['id']} · {l['leave_type']} · {l['from_date']} → {l['to_date']}": l["id"]
                    for l in cancellable}
            with st.form("cancel_form"):
                sel       = st.selectbox("Select request", list(opts.keys()))
                cancelled = st.form_submit_button("Cancel Request", type="secondary", use_container_width=True)
            if cancelled:
                with st.spinner("Cancelling…"):
                    try:
                        res = api_delete(f"/employee/leave/{opts[sel]}")
                        st.success(res["message"])
                        st.rerun()
                    except RuntimeError as e:
                        st.error(str(e))

    # ── Settings ───────────────────────────────────────────────────────────────
    with tab4:
        c1, c2 = st.columns(2)

        with c1:
            st.markdown("**👤 My Profile**")
            try:
                p = api_get("/employee/profile")
                for label, val in [
                    ("Name",       p.get("name")),
                    ("Emp ID",     p.get("emp_id")),
                    ("Email",      p.get("email")),
                    ("Department", p.get("department")),
                    ("Manager",    p.get("manager_name","—")),
                    ("Role",       p.get("role","").title()),
                ]:
                    st.markdown(f"""
                    <div style="display:flex;justify-content:space-between;padding:9px 0;
                                border-bottom:1px solid #F1F5F9;font-size:14px;">
                        <span style="color:#64748B;font-weight:500;">{label}</span>
                        <span style="color:#0F172A;font-weight:600;">{val}</span>
                    </div>""", unsafe_allow_html=True)
            except RuntimeError as e:
                st.error(str(e))

        with c2:
            st.markdown("**🔐 Change Password**")
            with st.form("e_pwd_form"):
                cp = st.text_input("Current Password", type="password")
                np = st.text_input("New Password", type="password",
                                   help="Min 8 · uppercase · lowercase · digit · special (@#$%^&*!)",
                                   key="emp_new_pwd")
                rp = st.text_input("Confirm New Password", type="password")
                ok = st.form_submit_button("Update Password", type="primary", use_container_width=True)

            # Live strength meter shown outside form
            if np:
                _render_password_strength(np)

            if ok:
                errs = []
                if not all([cp, np, rp]):
                    errs.append("All fields are required.")
                elif np != rp:
                    errs.append("New passwords do not match.")
                else:
                    score, failed, _ = _password_strength(np)
                    if score < 5:
                        for f in failed: errs.append(f"Password: {f}")
                if errs:
                    for e in errs: st.error(e)
                else:
                    with st.spinner("Updating password…"):
                        try:
                            res = api_post("/auth/change-password",
                                          {"current_password": cp, "new_password": np})
                            st.success(res["message"])
                        except RuntimeError as e:
                            st.error(str(e))

"""
ui/admin.py — Admin dashboard with top-right logout + strong password UI.
"""
import streamlit as st
import pandas as pd
import re
from ui.api import api_get, api_post, api_put, api_delete
from ui.components import page_header, leave_chip, status_badge, render_leave_table

def _logout():
    try: api_post("/auth/logout", {})
    except: pass
    st.query_params.clear()
    for k in list(st.session_state.keys()): del st.session_state[k]
    st.rerun()

def _password_strength(pwd: str) -> tuple[int, list[str], str]:
    """Returns (score 0-4, failed_rules, color)"""
    rules = [
        (len(pwd) >= 8,          "At least 8 characters"),
        (bool(re.search(r'[A-Z]', pwd)), "At least 1 uppercase letter"),
        (bool(re.search(r'[a-z]', pwd)), "At least 1 lowercase letter"),
        (bool(re.search(r'\d',    pwd)), "At least 1 number"),
        (bool(re.search(r'[@#$%^&*!]', pwd)), "At least 1 special character (@#$%^&*!)"),
    ]
    passed = sum(1 for ok,_ in rules if ok)
    failed = [msg for ok,msg in rules if not ok]
    color  = ["#EF4444","#F97316","#EAB308","#22C55E","#16A34A"][min(passed,4)]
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

def render_admin_dashboard():
    page_header("🔴","Admin Control Panel", f"Logged in as {st.session_state.user['name']}")

    # ── Top-right logout ──────────────────────────────────────────────────────
    _, col_logout = st.columns([9, 1])
    with col_logout:
        if st.button("🚪 Logout", use_container_width=True, type="secondary", key="admin_logout_top"):
            _logout()

    st.divider()

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Dashboard","👥 Manage Users","✅ Manager Leaves","📜 Audit Log","⚙️ Settings"
    ])

    # ── Dashboard ─────────────────────────────────────────────────────────────
    with tab1:
        try:
            stats       = api_get("/admin/statistics")
            users       = api_get("/admin/users")
            mgr_pending = api_get("/admin/pending-manager-leaves")

            total     = stats["total_users"]
            pending   = stats["pending_requests"]
            approved  = stats["approved_ytd"]
            emp_count = sum(1 for u in users if u["role"]=="employee" and u["is_active"])
            mgr_count = sum(1 for u in users if u["role"]=="manager"  and u["is_active"])

            c1,c2,c3,c4,c5 = st.columns(5)
            c1.metric("👥 Active Users",       total)
            c2.metric("⏳ Employee Pending",   pending,          "need manager action")
            c3.metric("✅ Approved YTD",        approved)
            c4.metric("🏢 Emp / Mgr",           f"{emp_count}/{mgr_count}")
            c5.metric("📋 Mgr Leaves Pending",  len(mgr_pending), "need your approval")

            if mgr_pending:
                st.warning(f"⚠️ **{len(mgr_pending)}** manager leave request(s) need your approval — see **Manager Leaves** tab.")

            st.divider()
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**📊 Leave Usage by Type (YTD)**")
                if stats["leave_by_type"]:
                    df = pd.DataFrame(stats["leave_by_type"])
                    df.rename(columns={"leave_type":"Type","count":"Requests","total_days":"Days"}, inplace=True)
                    st.dataframe(df, use_container_width=True, hide_index=True)
                else:
                    st.info("No approved leave data yet.")
            with col2:
                st.markdown("**🏢 Leave by Department (YTD)**")
                if stats["dept_leave"]:
                    df = pd.DataFrame(stats["dept_leave"])
                    df.rename(columns={"department":"Department","count":"Approved Leaves"}, inplace=True)
                    st.dataframe(df, use_container_width=True, hide_index=True)
                    st.bar_chart(df.set_index("Department")["Approved Leaves"])
                else:
                    st.info("No department data yet.")
        except RuntimeError as e:
            st.error(str(e))

    # ── Manage Users ──────────────────────────────────────────────────────────
    with tab2:
        sub1, sub2, sub3 = st.tabs(["👥 All Users","➕ Create User","✏️ Edit / Deactivate"])

        with sub1:
            try:
                role_f = st.selectbox("Filter by Role",["All","admin","manager","employee"], key="a_rf")
                users  = api_get("/admin/users", params={"role": role_f} if role_f != "All" else {})
                if users:
                    df   = pd.DataFrame(users)
                    cols = [c for c in ["emp_id","name","email","role","department",
                                        "manager_name","is_active","created_at"] if c in df.columns]
                    df   = df[cols].copy()
                    df["is_active"] = df["is_active"].map({1:"✅ Active", 0:"❌ Inactive"})
                    df.rename(columns={"emp_id":"Emp ID","name":"Name","email":"Email","role":"Role",
                                       "department":"Dept","manager_name":"Manager",
                                       "is_active":"Status","created_at":"Created"}, inplace=True)
                    st.dataframe(df, use_container_width=True, hide_index=True)
                else:
                    st.info("No users found.")
            except RuntimeError as e:
                st.error(str(e))

        with sub2:
            st.markdown("**➕ Create New User**")
            try:
                all_u    = api_get("/admin/users")
                managers = [u for u in all_u if u["role"]=="manager" and u["is_active"]]
                mgr_map  = {f"{m['name']} ({m['emp_id']})": m["id"] for m in managers}

                # Password typed outside form so we can show strength meter live
                if "cu_pwd" not in st.session_state:
                    st.session_state["cu_pwd"] = ""

                with st.form("create_user_form", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    with c1:
                        emp_id = st.text_input("Employee ID *", placeholder="EMP003", max_chars=20)
                        name   = st.text_input("Full Name *", max_chars=100)
                        email  = st.text_input("Email *", placeholder="user@company.com")
                        role   = st.selectbox("Role *", ["employee","manager","admin"])
                    with c2:
                        dept = st.text_input("Department *", placeholder="Engineering")
                        pwd  = st.text_input("Password *", type="password",
                                              help="Min 8 · uppercase · lowercase · digit · special (@#$%^&*!)",
                                              key="create_pwd_input")
                        cpwd = st.text_input("Confirm Password *", type="password")
                        mgr_id = None
                        if role == "employee":
                            if mgr_map:
                                ms     = st.selectbox("Assign Manager", ["— None —"]+list(mgr_map.keys()))
                                mgr_id = mgr_map.get(ms)
                            else:
                                st.warning("No managers yet — create a manager first.")

                    submitted = st.form_submit_button("Create User →", type="primary", use_container_width=True)

                # Show strength meter outside form so it updates live
                if pwd:
                    _render_password_strength(pwd)

                if submitted:
                    errs = []
                    if not emp_id.strip(): errs.append("Employee ID required.")
                    if not name.strip():   errs.append("Name required.")
                    if not email.strip():  errs.append("Email required.")
                    if not dept.strip():   errs.append("Department required.")
                    if not pwd:            errs.append("Password required.")
                    elif pwd != cpwd:      errs.append("Passwords do not match.")
                    else:
                        score, failed, _ = _password_strength(pwd)
                        if score < 5:
                            for f in failed: errs.append(f"Password: {f}")
                    if errs:
                        for e in errs: st.error(e)
                    else:
                        with st.spinner("Creating user…"):
                            try:
                                res = api_post("/admin/users", {
                                    "emp_id": emp_id.strip(), "name": name.strip(),
                                    "email": email.strip().lower(), "password": pwd,
                                    "role": role, "department": dept.strip(), "manager_id": mgr_id
                                })
                                st.success(f"✅ {res['message']}")
                            except RuntimeError as e:
                                st.error(str(e))
            except RuntimeError as e:
                st.error(str(e))

        with sub3:
            st.markdown("**✏️ Edit or Deactivate a User**")
            try:
                all_u    = api_get("/admin/users")
                user_map = {f"{u['name']} ({u['emp_id']}) — {u['role']}": u
                            for u in all_u if u["role"] != "admin"}

                if "edit_idx" not in st.session_state:
                    st.session_state["edit_idx"] = 0

                options  = ["— Choose user —"] + list(user_map.keys())
                selected = st.selectbox("Select User", options,
                                        index=st.session_state["edit_idx"], key="edit_sel")

                if selected != "— Choose user —":
                    sel      = user_map[selected]
                    managers = [u for u in all_u if u["role"]=="manager" and u["is_active"]]
                    mgr_map2 = {"— None —": None,
                                **{f"{m['name']} ({m['emp_id']})": m["id"] for m in managers}}

                    st.divider()
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"**Emp ID:** `{sel['emp_id']}` &nbsp;|&nbsp; **Email:** `{sel['email']}`")
                        new_name = st.text_input("Name",       value=sel["name"],       key=f"en_{sel['id']}")
                        new_dept = st.text_input("Department", value=sel["department"], key=f"ed_{sel['id']}")
                    with c2:
                        new_status = st.selectbox("Status", [1, 0],
                            format_func=lambda x: "Active" if x else "Inactive",
                            index=0 if sel["is_active"] else 1, key=f"es_{sel['id']}")
                        new_mgr = None
                        if sel["role"] == "employee":
                            cur_mgr = sel.get("manager_id")
                            def_mgr = next((k for k,v in mgr_map2.items() if v==cur_mgr), "— None —")
                            ms2     = st.selectbox("Manager", list(mgr_map2.keys()),
                                        index=list(mgr_map2.keys()).index(def_mgr), key=f"em_{sel['id']}")
                            new_mgr = mgr_map2[ms2]

                    st.divider()
                    ca, cb, _ = st.columns([2, 2, 3])
                    with ca:
                        if st.button("💾 Save Changes", type="primary",
                                     key=f"sv_{sel['id']}", use_container_width=True):
                            with st.spinner("Saving…"):
                                try:
                                    payload = {"name": new_name, "department": new_dept, "is_active": new_status}
                                    if sel["role"] == "employee": payload["manager_id"] = new_mgr
                                    res = api_put(f"/admin/users/{sel['id']}", payload)
                                    st.success(res["message"])
                                    st.session_state["edit_idx"] = 0
                                    st.rerun()
                                except RuntimeError as e:
                                    st.error(str(e))
                    with cb:
                        if sel["is_active"]:
                            if st.button("🚫 Deactivate", type="secondary",
                                         key=f"da_{sel['id']}", use_container_width=True):
                                with st.spinner("Deactivating…"):
                                    try:
                                        res = api_delete(f"/admin/users/{sel['id']}")
                                        st.success(res["message"])
                                        st.session_state["edit_idx"] = 0
                                        st.rerun()
                                    except RuntimeError as e:
                                        st.error(str(e))
                        else:
                            st.warning("⚠️ Already inactive.")
            except RuntimeError as e:
                st.error(str(e))

    # ── Manager Leave Approvals ────────────────────────────────────────────────
    with tab3:
        st.markdown("**✅ Manager Leave Requests — Pending Your Approval**")
        st.info("Managers cannot approve their own leave. These requests are escalated to Admin.")
        try:
            mgr_pending = api_get("/admin/pending-manager-leaves")
            if not mgr_pending:
                st.success("✅ No pending manager leave requests.")
            else:
                for req in mgr_pending:
                    label = (f"#{req['id']} · {req['emp_name']} ({req['emp_id']}) · "
                             f"{req['leave_type']} · {req['from_date']} → {req['to_date']} · {req['days']:.0f}d")
                    with st.expander(label, expanded=True):
                        st.markdown(f"**Dept:** {req.get('department','—')} &nbsp;|&nbsp; "
                                    f"**Applied:** {req['applied_on'][:10]}")
                        st.markdown(f"**Reason:** {req['reason']}")
                        with st.form(f"adm_mgr_{req['id']}"):
                            remarks = st.text_area("Remarks *",
                                placeholder="Required before approving or rejecting…",
                                max_chars=300, key=f"ar_{req['id']}")
                            ca2, cr2 = st.columns(2)
                            approve  = ca2.form_submit_button("✅ Approve", type="primary", use_container_width=True)
                            reject   = cr2.form_submit_button("❌ Reject",  use_container_width=True)
                        if approve or reject:
                            if not remarks or len(remarks.strip()) < 3:
                                st.error("Remarks are required.")
                            else:
                                action = "Approved" if approve else "Rejected"
                                with st.spinner(f"{'Approving' if approve else 'Rejecting'}…"):
                                    try:
                                        res = api_put(f"/admin/leave/{req['id']}",
                                                      {"status": action, "remarks": remarks.strip()})
                                        st.success(res["message"])
                                        st.rerun()
                                    except RuntimeError as e:
                                        st.error(str(e))
        except RuntimeError as e:
            st.error(f"Error loading manager leaves: {e}")

    # ── Audit Log ─────────────────────────────────────────────────────────────
    with tab4:
        st.markdown("**📜 System Audit Log**")
        try:
            logs = api_get("/admin/audit-log")
            if logs:
                df   = pd.DataFrame(logs)
                cols = [c for c in ["timestamp","actor_name","emp_id","action","entity","entity_id","detail"]
                        if c in df.columns]
                df   = df[cols].copy()
                df.rename(columns={"timestamp":"Time","actor_name":"Actor","emp_id":"Emp ID",
                                   "action":"Action","entity":"Entity","entity_id":"Entity ID",
                                   "detail":"Detail"}, inplace=True)
                q = st.text_input("🔍 Search logs…", key="audit_q")
                if q:
                    mask = df.apply(lambda r: r.astype(str).str.contains(q, case=False).any(), axis=1)
                    df   = df[mask]
                st.dataframe(df, use_container_width=True, hide_index=True, height=420)
                st.caption(f"Showing {len(df)} record(s)")
            else:
                st.info("No audit entries yet.")
        except RuntimeError as e:
            st.error(str(e))

    # ── Settings ──────────────────────────────────────────────────────────────
    with tab5:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**🔐 Change Admin Password**")
            with st.form("admin_pwd"):
                cp  = st.text_input("Current Password", type="password")
                np  = st.text_input("New Password", type="password",
                                    help="Min 8 · uppercase · lowercase · digit · special (@#$%^&*!)",
                                    key="admin_new_pwd")
                rp  = st.text_input("Confirm New Password", type="password")
                ok  = st.form_submit_button("Update Password", type="primary", use_container_width=True)

            if np:
                _render_password_strength(np)

            if ok:
                errs = []
                if not all([cp, np, rp]): errs.append("All fields are required.")
                elif np != rp:            errs.append("Passwords don't match.")
                else:
                    score, failed, _ = _password_strength(np)
                    if score < 5:
                        for f in failed: errs.append(f"Password: {f}")
                if errs:
                    for e in errs: st.error(e)
                else:
                    with st.spinner("Updating…"):
                        try:
                            res = api_post("/auth/change-password",
                                          {"current_password": cp, "new_password": np})
                            st.success(res["message"])
                        except RuntimeError as e:
                            st.error(str(e))

        with c2:
            st.markdown("**ℹ️ System Info**")
            st.markdown("""
| Setting | Value |
|---------|-------|
| App | LeaveFlow v1.0 |
| Backend | FastAPI + SQLite |
| Frontend | Streamlit |
| Casual Leave | 12 days/yr |
| Sick Leave | 12 days/yr |
| Earned Leave | 15 days/yr |
| Session Timeout | 30 min |
| Working Days | Mon–Sat |
| Token TTL | 8 hrs |
| Manager Approval | via Admin |
            """)

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("**🔑 Password Policy**")
            st.markdown("""
- Minimum **8 characters**
- At least **1 uppercase** letter (A–Z)
- At least **1 lowercase** letter (a–z)
- At least **1 number** (0–9)
- At least **1 special character** (`@#$%^&*!`)
            """)

"""
ui/manager.py — Manager dashboard with logout button + strong password UI.
"""
import streamlit as st
import pandas as pd
import re
from datetime import date, timedelta
from ui.api import api_get, api_post, api_delete, api_put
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

def render_manager_dashboard():
    page_header("🧑‍💼","Manager Dashboard", f"Welcome, {st.session_state.user['name']} 👋")

    # ── Top-right logout ──────────────────────────────────────────────────────
    _, col_logout = st.columns([9, 1])
    with col_logout:
        if st.button("🚪 Logout", use_container_width=True, type="secondary", key="mgr_logout_top"):
            _logout()

    st.divider()

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏠 Overview","✅ Approvals","👥 My Team","📅 Calendar","📝 My Leave"
    ])

    # ── Overview ──────────────────────────────────────────────────────────────
    with tab1:
        try:
            pending  = api_get("/manager/pending")
            all_reqs = api_get("/manager/all-requests")
            team     = api_get("/manager/team")
            bal      = api_get("/employee/balance")
            approved_n = sum(1 for r in all_reqs if r["status"] == "Approved")
            total_bal  = bal["casual"] + bal["sick"] + bal["earned"]

            c1,c2,c3,c4 = st.columns(4)
            c1.metric("⏳ Pending",      len(pending),   "need your action")
            c2.metric("👥 Team Size",    len(team),      "active members")
            c3.metric("✅ Approved YTD",  approved_n,    "this year")
            c4.metric("📅 My Balance",   f"{total_bal:.0f} days", "remaining")

            st.markdown("<br>", unsafe_allow_html=True)
            if pending:
                st.markdown(f"**⏳ {len(pending)} Pending Request(s) — Action Required**")
                for req in pending[:5]:
                    chip = leave_chip(req["leave_type"])
                    st.markdown(f"""
                    <div class="leave-row">
                        <div><b>{req['emp_name']}</b>
                            <span style="color:#94A3B8;font-size:12px;margin-left:6px;">({req['emp_id']})</span>
                            <br>{chip}
                            <span style="font-size:13px;color:#475569;margin-left:8px;">
                                {req['from_date']} → {req['to_date']} · {req['days']:.0f}d
                            </span>
                        </div>
                        <span style="font-size:12px;color:#64748B;">Applied {req['applied_on'][:10]}</span>
                    </div>""", unsafe_allow_html=True)
                if len(pending) > 5:
                    st.caption(f"+ {len(pending)-5} more in Approvals tab")
            else:
                st.success("✅ All caught up — no pending requests!")
        except RuntimeError as e:
            st.error(str(e))

    # ── Approvals ─────────────────────────────────────────────────────────────
    with tab2:
        try:
            pending  = api_get("/manager/pending")
            all_reqs = api_get("/manager/all-requests")
        except RuntimeError as e:
            st.error(str(e))
            return

        sub_p, sub_h = st.tabs(["⏳ Pending","📜 History"])

        with sub_p:
            if not pending:
                st.success("✅ No pending requests.")
            else:
                for req in pending:
                    label = (f"#{req['id']} · {req['emp_name']} ({req['emp_id']}) · "
                             f"{req['leave_type']} · {req['from_date']} → {req['to_date']} · {req['days']:.0f}d")
                    with st.expander(label):
                        st.markdown(f"**Dept:** {req.get('department','—')} &nbsp;|&nbsp; "
                                    f"**Applied:** {req['applied_on'][:10]}")
                        st.markdown(f"**Reason:** {req['reason']}")
                        with st.form(f"mgr_form_{req['id']}"):
                            remarks = st.text_area("Remarks *",
                                placeholder="Required before approving or rejecting…",
                                max_chars=300, key=f"rm_{req['id']}")
                            ca, cr = st.columns(2)
                            approve = ca.form_submit_button("✅ Approve", type="primary", use_container_width=True)
                            reject  = cr.form_submit_button("❌ Reject",  use_container_width=True)
                        if approve or reject:
                            if not remarks or len(remarks.strip()) < 3:
                                st.error("Please add remarks.")
                            else:
                                action = "Approved" if approve else "Rejected"
                                with st.spinner(f"{'Approving' if approve else 'Rejecting'}…"):
                                    try:
                                        res = api_put(f"/manager/leave/{req['id']}",
                                                      {"status": action, "remarks": remarks.strip()})
                                        st.success(res["message"])
                                        st.rerun()
                                    except RuntimeError as e:
                                        st.error(str(e))

        with sub_h:
            c1, c2 = st.columns(2)
            with c1: sf = st.selectbox("Status", ["All","Pending","Approved","Rejected","Cancelled"], key="mh_sf")
            with c2: tf = st.selectbox("Type",   ["All","Casual","Sick","Earned"], key="mh_tf")
            filtered = [r for r in all_reqs
                       if (sf=="All" or r["status"]==sf)
                       and (tf=="All" or r["leave_type"]==tf)]
            render_leave_table(filtered, show_emp=True)

    # ── My Team ───────────────────────────────────────────────────────────────
    with tab3:
        try:
            team = api_get("/manager/team")
            if not team:
                st.info("No team members assigned yet.")
            else:
                st.markdown(f"**👥 Your Team — {len(team)} Member(s)**")
                df   = pd.DataFrame(team)
                cols = [c for c in ["emp_id","name","email","department","casual","sick","earned"]
                        if c in df.columns]
                df   = df[cols].rename(columns={
                    "emp_id":"Emp ID","name":"Name","email":"Email",
                    "department":"Dept","casual":"Casual","sick":"Sick","earned":"Earned"})
                st.dataframe(df, use_container_width=True, hide_index=True)
        except RuntimeError as e:
            st.error(str(e))

    # ── Team Calendar ─────────────────────────────────────────────────────────
    with tab4:
        try:
            cal = api_get("/manager/team-calendar")
            if not cal:
                st.info("No upcoming leaves in your team.")
            else:
                st.markdown("**📅 Upcoming & Active Team Leaves**")
                for item in cal:
                    chip  = leave_chip(item["leave_type"])
                    badge = status_badge(item["status"])
                    st.markdown(f"""
                    <div class="leave-row">
                        <div><b>{item['emp_name']}</b>
                            <span style="color:#94A3B8;font-size:12px;margin-left:4px;">({item['emp_id']})</span>
                            <br>{chip}
                            <span style="font-size:13px;color:#475569;margin-left:8px;">
                                {item['from_date']} → {item['to_date']} · {item['days']:.0f} day(s)
                            </span>
                        </div>{badge}
                    </div>""", unsafe_allow_html=True)
        except RuntimeError as e:
            st.error(str(e))

    # ── Manager's Own Leave ───────────────────────────────────────────────────
    with tab5:
        st.info("ℹ️ As a manager, your leave requests are reviewed and approved by **Admin** — not by yourself.")

        try:
            bal = api_get("/employee/balance")
            render_balance_bars(bal)

            with st.form("mgr_own_leave", clear_on_submit=True):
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
                reason    = st.text_area("Reason *", placeholder="Min 10 characters…", max_chars=500)
                submitted = st.form_submit_button("🚀 Submit to Admin for Approval",
                                                   type="primary", use_container_width=True)

            if submitted:
                errs = []
                if len(reason.strip()) < 10: errs.append("Reason must be at least 10 characters.")
                if to_date < from_date:      errs.append("'To date' must be on or after 'From date'.")
                if errs:
                    for e in errs: st.error(e)
                else:
                    with st.spinner("Submitting to Admin…"):
                        try:
                            res = api_post("/employee/leave", {
                                "leave_type": ltype,
                                "from_date":  from_date.isoformat(),
                                "to_date":    to_date.isoformat(),
                                "reason":     reason.strip(),
                            })
                            st.success(f"✅ {res['message']} ({res['days']:.0f} day(s)). Admin will review.")
                            st.rerun()
                        except RuntimeError as e:
                            st.error(str(e))

            st.divider()
            st.markdown("**My Leave History**")
            my_leaves   = api_get("/employee/leave")
            render_leave_table(my_leaves)

            cancellable = [l for l in my_leaves
                          if l["status"]=="Pending" and l["from_date"] > date.today().isoformat()]
            if cancellable:
                st.divider()
                st.markdown("**🗑️ Cancel a Pending Request**")
                opts = {f"#{l['id']} · {l['leave_type']} · {l['from_date']}→{l['to_date']}": l["id"]
                        for l in cancellable}
                with st.form("mgr_cancel"):
                    sel  = st.selectbox("Select", list(opts.keys()))
                    done = st.form_submit_button("Cancel Request", type="secondary", use_container_width=True)
                if done:
                    with st.spinner("Cancelling…"):
                        try:
                            res = api_delete(f"/employee/leave/{opts[sel]}")
                            st.success(res["message"])
                            st.rerun()
                        except RuntimeError as e:
                            st.error(str(e))

            # ── Change Password ───────────────────────────────────────────────
            st.divider()
            st.markdown("**🔐 Change My Password**")
            with st.form("mgr_pwd_form"):
                cp = st.text_input("Current Password", type="password")
                np = st.text_input("New Password", type="password",
                                   help="Min 8 · uppercase · lowercase · digit · special (@#$%^&*!)",
                                   key="mgr_new_pwd")
                rp = st.text_input("Confirm New Password", type="password")
                ok = st.form_submit_button("Update Password", type="primary", use_container_width=True)

            if np:
                _render_password_strength(np)

            if ok:
                errs = []
                if not all([cp, np, rp]):
                    errs.append("All fields are required.")
                elif np != rp:
                    errs.append("Passwords do not match.")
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

        except RuntimeError as e:
            st.error(str(e))

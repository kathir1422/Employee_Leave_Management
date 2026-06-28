"""
app.py — LeaveFlow entry point. Clean routing, no flash, persistent login.
"""
import streamlit as st
from datetime import datetime, timedelta
import jwt

st.set_page_config(
    page_title="LeaveFlow",
    page_icon="🗓️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui.styles   import inject_styles
from ui.auth     import render_login
from ui.employee import render_employee_dashboard
from ui.manager  import render_manager_dashboard
from ui.admin    import render_admin_dashboard

SECRET_KEY  = "leaveflow_secret_2024_change_in_prod"
ALGORITHM   = "HS256"
TIMEOUT_MIN = 30

def _init():
    for k,v in [("token",None),("user",None),("logged_in",False),("last_activity",None)]:
        if k not in st.session_state:
            st.session_state[k] = v

def _restore():
    if st.session_state.logged_in:
        return
    token = st.query_params.get("token","")
    if not token:
        return
    try:
        p = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        st.session_state.token         = token
        st.session_state.user          = {
            "id":int(p["sub"]), "name":p["name"], "role":p["role"],
            "emp_id":p["emp_id"], "department":p.get("department",""),
            "email":p.get("email",""),
        }
        st.session_state.logged_in     = True
        st.session_state.last_activity = datetime.now()
    except Exception:
        st.query_params.clear()

def _timeout():
    if not st.session_state.logged_in:
        return
    if st.session_state.last_activity:
        if datetime.now() - st.session_state.last_activity > timedelta(minutes=TIMEOUT_MIN):
            st.query_params.clear()
            st.session_state.token         = None
            st.session_state.user          = None
            st.session_state.logged_in     = False
            st.session_state.last_activity = None
            st.warning("⏳ Session expired. Please sign in again.")
            st.stop()
    st.session_state.last_activity = datetime.now()

def _sidebar():
    u = st.session_state.user
    role_badge = {"admin":"🔴 Admin","manager":"🟡 Manager","employee":"🟢 Employee"}
    with st.sidebar:
        st.markdown(f"""
        <div class="sidebar-profile">
            <div class="avatar">{u['name'][0].upper()}</div>
            <div>
                <div class="profile-name">{u['name']}</div>
                <div class="profile-role">{role_badge.get(u['role'],u['role'])}</div>
                <div class="profile-id">{u['emp_id']} · {u.get('department','')}</div>
            </div>
        </div>""", unsafe_allow_html=True)
        st.divider()
        if st.button("🚪 Sign Out", use_container_width=True, key="sidebar_logout"):
            try:
                from ui.api import api_post
                api_post("/auth/logout", {})
            except Exception:
                pass
            st.query_params.clear()
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

def main():
    _init()
    inject_styles()
    _restore()
    _timeout()

    if not st.session_state.logged_in:
        render_login()
        return

    st.query_params["token"] = st.session_state.token
    _sidebar()

    role = st.session_state.user["role"]
    if   role == "admin":    render_admin_dashboard()
    elif role == "manager":  render_manager_dashboard()
    else:                    render_employee_dashboard()

if __name__ == "__main__":
    main()

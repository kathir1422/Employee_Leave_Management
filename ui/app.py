"""
app.py – Entry point. Session management, routing, timeout.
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

from ui.styles import inject_styles
from ui.auth   import render_login
from ui.employee import render_employee_dashboard
from ui.manager  import render_manager_dashboard
from ui.admin    import render_admin_dashboard

SECRET_KEY  = "leave_mgmt_secret_key_2024_change_in_prod"
ALGORITHM   = "HS256"
TIMEOUT_MIN = 30

def _defaults():
    for k, v in [("token",None),("user",None),("logged_in",False),("last_activity",None)]:
        if k not in st.session_state:
            st.session_state[k] = v

def _restore_from_url():
    """Called once on load — restores session from ?token= param after browser refresh."""
    if st.session_state.logged_in:
        return
    token = st.query_params.get("token")
    if not token:
        return
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        st.session_state.token         = token
        st.session_state.user          = {
            "id": int(payload["sub"]), "name": payload["name"],
            "role": payload["role"],   "emp_id": payload["emp_id"],
            "department": payload.get("department",""),
            "email": payload.get("email",""),
        }
        st.session_state.logged_in     = True
        st.session_state.last_activity = datetime.now()
    except jwt.ExpiredSignatureError:
        st.query_params.clear()
    except Exception:
        st.query_params.clear()

def _check_timeout():
    if not st.session_state.logged_in:
        return
    if st.session_state.last_activity:
        if datetime.now() - st.session_state.last_activity > timedelta(minutes=TIMEOUT_MIN):
            st.query_params.clear()
            for k in ["token","user","logged_in","last_activity"]:
                st.session_state[k] = None if k != "logged_in" else False
            st.warning("⏳ Session expired. Please sign in again.")
            st.stop()
    st.session_state.last_activity = datetime.now()

def _sidebar():
    user = st.session_state.user
    badge = {"admin":"🔴 Admin","manager":"🟡 Manager","employee":"🟢 Employee"}
    with st.sidebar:
        st.markdown(f"""
        <div class="sidebar-profile">
            <div class="avatar">{user['name'][0].upper()}</div>
            <div class="profile-info">
                <div class="profile-name">{user['name']}</div>
                <div class="profile-role">{badge.get(user['role'],user['role'])}</div>
                <div class="profile-id">{user['emp_id']} · {user.get('department','')}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.divider()
        st.markdown('<div class="logout-btn">', unsafe_allow_html=True)
        if st.button("🚪 Sign Out", use_container_width=True):
            try:
                from ui.api import api_post
                api_post("/auth/logout", {})
            except Exception:
                pass
            st.query_params.clear()
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

def main():
    _defaults()
    inject_styles()
    _restore_from_url()
    _check_timeout()

    if not st.session_state.logged_in:
        # Centre login form
        col = st.columns([1, 1.4, 1])[1]
        with col:
            render_login()
        return

    # Keep token in URL
    st.query_params["token"] = st.session_state.token
    _sidebar()

    role = st.session_state.user["role"]
    if role == "admin":
        render_admin_dashboard()
    elif role == "manager":
        render_manager_dashboard()
    else:
        render_employee_dashboard()

if __name__ == "__main__":
    main()

"""
ui/auth.py — Login page. Enter key works. Spinner stops on error immediately.
"""
import streamlit as st
from datetime import datetime
from ui.api import api_post

def render_login():
    # Centre column
    _, col, _ = st.columns([1, 1.6, 1])
    with col:
        st.markdown("""
        <div style="text-align:center;padding:32px 0 24px;">
            <div style="font-family:'Space Grotesk',sans-serif;font-size:34px;font-weight:700;
                        background:linear-gradient(135deg,#4F6AF5,#7C3AED);
                        -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
                🗓️ LeaveFlow
            </div>
            <div style="color:#64748B;font-size:14px;margin-top:6px;">
                Employee Leave Management · Sign in to continue
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form", clear_on_submit=False):
            email    = st.text_input("Email address", placeholder="you@company.com", key="f_email")
            password = st.text_input("Password", type="password", placeholder="••••••••", key="f_pass")
            st.markdown("<br>", unsafe_allow_html=True)
            # form_submit_button responds to Enter key automatically
            submitted = st.form_submit_button(
                "Sign In →", use_container_width=True, type="primary"
            )

        if submitted:
            if not email.strip() or not password:
                st.error("Please enter both email and password.")
            else:
                with st.spinner("Signing in…"):
                    try:
                        data = api_post("/auth/login", {
                            "email": email.strip().lower(),
                            "password": password,
                        })
                    except RuntimeError as e:
                        st.error(f"❌ {e}")
                        st.stop()

                st.session_state.token         = data["token"]
                st.session_state.user          = data["user"]
                st.session_state.logged_in     = True
                st.session_state.last_activity = datetime.now()
                st.query_params["token"]       = data["token"]
                st.rerun()

        st.divider()
        with st.expander("👀 Demo credentials"):
            st.markdown("""
| Role | Email | Password |
|------|-------|----------|
| Admin | admin@company.com | Admin@123 |
| Manager | arjun@company.com | Manager@123 |
| Employee | ravi@company.com | Employee@123 |
            """)

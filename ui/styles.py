"""
ui/styles.py – Enterprise-grade CSS for LeaveFlow
"""
import streamlit as st

def inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

    /* ── Reset & base ── */
    html, body, [class*="css"] { font-family:'Inter',sans-serif !important; }
    #MainMenu, footer, header { visibility:hidden; }
    .block-container { padding:1.5rem 2.5rem 3rem !important; max-width:1280px; }

    /* ── Animated gradient background ── */
    .stApp {
        background: linear-gradient(135deg, #f0f4ff 0%, #faf5ff 35%, #f0fdf4 70%, #fff7ed 100%);
        background-size: 400% 400%;
        animation: gradientShift 20s ease infinite;
    }
    @keyframes gradientShift {
        0%   { background-position: 0% 50%; }
        50%  { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    /* ── Floating orbs (decorative) ── */
    .stApp::before {
        content:'';
        position:fixed; top:-200px; right:-200px;
        width:600px; height:600px;
        background: radial-gradient(circle, rgba(79,106,245,0.06) 0%, transparent 70%);
        border-radius:50%; pointer-events:none; z-index:0;
        animation: float 8s ease-in-out infinite;
    }
    .stApp::after {
        content:'';
        position:fixed; bottom:-150px; left:-150px;
        width:500px; height:500px;
        background: radial-gradient(circle, rgba(34,197,94,0.05) 0%, transparent 70%);
        border-radius:50%; pointer-events:none; z-index:0;
        animation: float 10s ease-in-out infinite reverse;
    }
    @keyframes float {
        0%,100% { transform: translateY(0px) rotate(0deg); }
        50%      { transform: translateY(-30px) rotate(5deg); }
    }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%) !important;
        border-right: 1px solid rgba(255,255,255,0.05);
    }
    section[data-testid="stSidebar"] * { color:#CBD5E1 !important; }
    section[data-testid="stSidebar"] .stButton button {
        background:rgba(255,255,255,0.06) !important;
        border:1px solid rgba(255,255,255,0.1) !important;
        color:#CBD5E1 !important; border-radius:10px !important;
        transition: all 0.2s ease !important;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        background:rgba(239,68,68,0.2) !important;
        border-color:rgba(239,68,68,0.3) !important;
    }

    /* ── Sidebar profile ── */
    .sidebar-profile {
        display:flex; align-items:center; gap:12px;
        padding:16px 14px;
        background:linear-gradient(135deg,rgba(79,106,245,0.2),rgba(168,85,247,0.1));
        border-radius:12px; margin-bottom:8px;
        border:1px solid rgba(79,106,245,0.2);
    }
    .avatar {
        width:46px; height:46px; border-radius:50%;
        background:linear-gradient(135deg,#4F6AF5,#7C3AED);
        color:#fff; display:flex; align-items:center; justify-content:center;
        font-family:'Space Grotesk',sans-serif;
        font-size:18px; font-weight:700; flex-shrink:0;
        box-shadow:0 4px 12px rgba(79,106,245,0.3);
    }
    .profile-name { font-weight:600; font-size:14px; color:#F1F5F9 !important; }
    .profile-role { font-size:11px; color:#94A3B8 !important; margin-top:2px; }
    .profile-id   { font-size:11px; color:#64748B !important; margin-top:1px; }

    /* ── Page title ── */
    .page-title {
        font-family:'Space Grotesk',sans-serif;
        font-size:28px; font-weight:700;
        background:linear-gradient(135deg,#1E293B,#4F6AF5);
        -webkit-background-clip:text; -webkit-text-fill-color:transparent;
        background-clip:text; margin-bottom:0.5rem;
        display:flex; align-items:center; gap:10px;
    }

    /* ── Metric cards ── */
    [data-testid="metric-container"] {
        background:#fff !important;
        border:1px solid rgba(226,232,240,0.8) !important;
        border-radius:14px !important;
        padding:20px !important;
        box-shadow:0 1px 3px rgba(0,0,0,0.04),0 4px 16px rgba(0,0,0,0.04) !important;
        transition:transform 0.2s ease, box-shadow 0.2s ease !important;
        backdrop-filter:blur(10px);
    }
    [data-testid="metric-container"]:hover {
        transform:translateY(-2px) !important;
        box-shadow:0 4px 20px rgba(79,106,245,0.12) !important;
    }
    [data-testid="stMetricValue"] {
        font-family:'Space Grotesk',sans-serif !important;
        font-size:30px !important; font-weight:700 !important;
        color:#0F172A !important;
    }
    [data-testid="stMetricLabel"] { color:#64748B !important; font-size:13px !important; font-weight:500 !important; }
    [data-testid="stMetricDelta"] { font-size:12px !important; }

    /* ── Cards ── */
    .card {
        background:rgba(255,255,255,0.85);
        border-radius:14px;
        border:1px solid rgba(226,232,240,0.8);
        padding:24px;
        box-shadow:0 1px 3px rgba(0,0,0,0.04),0 4px 16px rgba(0,0,0,0.04);
        backdrop-filter:blur(10px);
        margin-bottom:16px;
        transition: box-shadow 0.2s ease;
    }
    .card:hover { box-shadow:0 4px 24px rgba(0,0,0,0.08); }

    /* ── Balance bars ── */
    .balance-wrap { margin-bottom:14px; }
    .balance-label { display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px; font-weight:500; color:#334155; }
    .balance-track { background:#F1F5F9; border-radius:999px; height:10px; overflow:hidden; }
    .balance-fill  { height:100%; border-radius:999px; transition:width .6s cubic-bezier(0.4,0,0.2,1); }
    .fill-casual { background:linear-gradient(90deg,#4F6AF5,#818CF8); }
    .fill-sick   { background:linear-gradient(90deg,#A855F7,#C084FC); }
    .fill-earned { background:linear-gradient(90deg,#22C55E,#4ADE80); }

    /* ── Leave chips ── */
    .chip-casual { background:#EEF2FF; color:#3730A3; border-radius:6px; padding:3px 9px; font-size:12px; font-weight:600; }
    .chip-sick   { background:#FDF4FF; color:#6B21A8; border-radius:6px; padding:3px 9px; font-size:12px; font-weight:600; }
    .chip-earned { background:#F0FDF4; color:#14532D; border-radius:6px; padding:3px 9px; font-size:12px; font-weight:600; }

    /* ── Status badges ── */
    .badge { display:inline-block; padding:4px 12px; border-radius:999px; font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.06em; }
    .badge-pending   { background:#FEF9C3; color:#854D0E; }
    .badge-approved  { background:#DCFCE7; color:#14532D; }
    .badge-rejected  { background:#FEE2E2; color:#7F1D1D; }
    .badge-cancelled { background:#F1F5F9; color:#64748B; }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        gap:4px; background:rgba(241,245,249,0.8);
        border-radius:12px; padding:5px;
        backdrop-filter:blur(10px);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius:9px !important; font-weight:500;
        padding:8px 18px; transition:all 0.2s ease;
        color:#64748B !important;
    }
    .stTabs [aria-selected="true"] {
        background:#fff !important; color:#4F6AF5 !important;
        box-shadow:0 2px 8px rgba(0,0,0,0.08);
        font-weight:600 !important;
    }

    /* ── Buttons ── */
    .stButton button {
        border-radius:10px !important;
        font-weight:600 !important;
        transition: all 0.2s ease !important;
    }
    .stButton button[kind="primary"] {
        background:linear-gradient(135deg,#4F6AF5,#6366F1) !important;
        border:none !important;
        box-shadow:0 4px 12px rgba(79,106,245,0.3) !important;
    }
    .stButton button[kind="primary"]:hover {
        background:linear-gradient(135deg,#3751D7,#4F46E5) !important;
        box-shadow:0 6px 20px rgba(79,106,245,0.4) !important;
        transform:translateY(-1px) !important;
    }
    .stButton button:active { transform:translateY(0px) !important; }

    /* ── Forms ── */
    .stTextInput input, .stTextArea textarea, .stSelectbox > div > div {
        border-radius:10px !important;
        border:1px solid #E2E8F0 !important;
        background:rgba(255,255,255,0.9) !important;
        transition: border-color 0.2s, box-shadow 0.2s !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color:#4F6AF5 !important;
        box-shadow:0 0 0 3px rgba(79,106,245,0.1) !important;
    }
    .stDateInput input { border-radius:10px !important; border:1px solid #E2E8F0 !important; }

    /* ── Expanders ── */
    .streamlit-expanderHeader {
        background:rgba(255,255,255,0.8) !important;
        border-radius:10px !important;
        border:1px solid #E2E8F0 !important;
        font-weight:500 !important;
        padding:12px 16px !important;
        transition: background 0.2s !important;
    }
    .streamlit-expanderHeader:hover { background:#fff !important; }

    /* ── Dataframes ── */
    .stDataFrame { border-radius:12px !important; overflow:hidden; border:1px solid #E2E8F0 !important; }
    .stDataFrame [data-testid="StyledDataFrameDataCell"] { font-size:13px !important; }

    /* ── Info / success / error boxes ── */
    .stAlert { border-radius:10px !important; }
    [data-baseweb="notification"] { border-radius:10px !important; }

    /* ── Leave request card ── */
    .leave-row {
        display:flex; justify-content:space-between; align-items:center;
        padding:12px 16px; background:rgba(255,255,255,0.8);
        border-radius:10px; border:1px solid #E2E8F0;
        margin-bottom:8px; transition:all 0.2s ease;
    }
    .leave-row:hover { background:#fff; box-shadow:0 2px 12px rgba(0,0,0,0.06); }

    /* ── Login ── */
    .login-wrap {
        max-width:420px; margin:50px auto 0;
        background:rgba(255,255,255,0.9);
        border-radius:20px; padding:40px;
        border:1px solid rgba(226,232,240,0.8);
        box-shadow:0 8px 40px rgba(79,106,245,0.1);
        backdrop-filter:blur(20px);
    }
    .login-logo {
        font-family:'Space Grotesk',sans-serif;
        font-size:30px; font-weight:700;
        background:linear-gradient(135deg,#4F6AF5,#7C3AED);
        -webkit-background-clip:text; -webkit-text-fill-color:transparent;
        text-align:center; margin-bottom:4px;
    }
    .login-sub { text-align:center; color:#64748B; font-size:14px; margin-bottom:28px; }

    /* ── Spinner override ── */
    .stSpinner > div { border-color:#4F6AF5 transparent transparent transparent !important; }

    /* ── Divider ── */
    hr { border-color:rgba(226,232,240,0.6) !important; }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width:6px; height:6px; }
    ::-webkit-scrollbar-track { background:transparent; }
    ::-webkit-scrollbar-thumb { background:#CBD5E1; border-radius:99px; }
    ::-webkit-scrollbar-thumb:hover { background:#94A3B8; }

    /* ── Logout button top-right ── */
    .logout-btn button {
        background:rgba(239,68,68,0.08) !important;
        border:1px solid rgba(239,68,68,0.2) !important;
        color:#DC2626 !important;
        font-size:13px !important; padding:6px 16px !important;
    }
    .logout-btn button:hover {
        background:rgba(239,68,68,0.15) !important;
        border-color:rgba(239,68,68,0.4) !important;
        transform:none !important; box-shadow:none !important;
    }

    /* ── Responsive ── */
    @media (max-width:768px) {
        .block-container { padding:1rem !important; }
    }
    </style>
    """, unsafe_allow_html=True)

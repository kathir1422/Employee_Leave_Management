"""
ui/components.py – Shared UI widgets
"""
import streamlit as st
import pandas as pd
from datetime import date

def status_badge(status: str) -> str:
    cls = {"Pending":"badge-pending","Approved":"badge-approved",
           "Rejected":"badge-rejected","Cancelled":"badge-cancelled"}.get(status,"badge-pending")
    return f'<span class="badge {cls}">{status}</span>'

def leave_chip(leave_type: str) -> str:
    cls = {"Casual":"chip-casual","Sick":"chip-sick","Earned":"chip-earned"}.get(leave_type,"")
    return f'<span class="{cls}">{leave_type}</span>'

def render_balance_bars(bal: dict):
    mx = {"casual":12,"sick":12,"earned":15}
    items = [
        ("Casual Leave","casual","fill-casual"),
        ("Sick Leave","sick","fill-sick"),
        ("Earned Leave","earned","fill-earned"),
    ]
    html = ""
    for label, key, cls in items:
        avail = bal.get(key, 0)
        pct   = max(0, min(100, avail / mx[key] * 100))
        html += f"""
        <div class="balance-wrap">
            <div class="balance-label">
                <span>{label}</span>
                <span style="font-weight:600;color:#4F6AF5;">{avail:.1f} / {mx[key]} days</span>
            </div>
            <div class="balance-track">
                <div class="balance-fill {cls}" style="width:{pct:.0f}%"></div>
            </div>
        </div>"""
    st.markdown(
        f'<div class="card" style="margin-bottom:20px;">'
        f'<div style="font-weight:600;font-size:14px;color:#334155;margin-bottom:14px;">'
        f'📊 Leave Balance — {date.today().year}</div>{html}</div>',
        unsafe_allow_html=True
    )

def render_leave_table(rows: list, show_emp: bool = False):
    if not rows:
        st.info("📭 No leave records found.")
        return
    df = pd.DataFrame(rows)
    base = ["id","leave_type","from_date","to_date","days","reason","status"]
    if show_emp:
        base = ["emp_name","emp_id","department"] + base
    if "manager_remarks" in df.columns:
        base.append("manager_remarks")
    available = [c for c in base if c in df.columns]
    df = df[available].copy()
    df.rename(columns={
        "id":"Req #","leave_type":"Type","from_date":"From","to_date":"To",
        "days":"Days","reason":"Reason","status":"Status",
        "emp_name":"Employee","emp_id":"Emp ID","department":"Dept",
        "manager_remarks":"Remarks"
    }, inplace=True)
    st.dataframe(df, use_container_width=True, hide_index=True)

def page_header(icon: str, title: str, subtitle: str = ""):
    sub_html = f'<div style="font-size:14px;color:#64748B;margin-top:2px;">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="page-title">{icon} {title}</div>{sub_html}',
        unsafe_allow_html=True
    )

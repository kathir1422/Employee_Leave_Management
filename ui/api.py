"""
ui/api.py — HTTP client. Fast timeouts, clean errors.
"""
import requests, streamlit as st

API_BASE = "http://localhost:8000"
TIMEOUT  = 10   # seconds — fast fail

def _headers():
    t = st.session_state.get("token")
    return {"Authorization": f"Bearer {t}"} if t else {}

def _err(resp):
    try:    detail = resp.json().get("detail", resp.text)
    except: detail = resp.text or f"HTTP {resp.status_code}"
    raise RuntimeError(detail)

def api_get(path, params=None):
    try:
        r = requests.get(f"{API_BASE}{path}", headers=_headers(), params=params, timeout=TIMEOUT)
    except requests.ConnectionError:
        raise RuntimeError("Cannot reach the server. Is the FastAPI backend running?")
    except requests.Timeout:
        raise RuntimeError("Request timed out. Please try again.")
    if not r.ok: _err(r)
    return r.json()

def api_post(path, data):
    try:
        r = requests.post(f"{API_BASE}{path}", json=data, headers=_headers(), timeout=TIMEOUT)
    except requests.ConnectionError:
        raise RuntimeError("Cannot reach the server. Is the FastAPI backend running?")
    except requests.Timeout:
        raise RuntimeError("Request timed out.")
    if not r.ok: _err(r)
    return r.json()

def api_put(path, data):
    try:
        r = requests.put(f"{API_BASE}{path}", json=data, headers=_headers(), timeout=TIMEOUT)
    except requests.ConnectionError:
        raise RuntimeError("Cannot reach the server.")
    except requests.Timeout:
        raise RuntimeError("Request timed out.")
    if not r.ok: _err(r)
    return r.json()

def api_delete(path):
    try:
        r = requests.delete(f"{API_BASE}{path}", headers=_headers(), timeout=TIMEOUT)
    except requests.ConnectionError:
        raise RuntimeError("Cannot reach the server.")
    except requests.Timeout:
        raise RuntimeError("Request timed out.")
    if not r.ok: _err(r)
    return r.json()

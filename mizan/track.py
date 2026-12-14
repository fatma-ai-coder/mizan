"""Private, anonymous usage log for the owner (not shown in the app).

Each event is saved as one small JSON file in a PRIVATE GitHub repo
(fatma-ai-coder/mizan-analytics), so nothing gets overwritten and only the owner can read it.

What is saved: time, a random visit id, the event name, and a short detail
(e.g. which ready-made question was clicked, or "scam"/"safe").
What is NEVER saved: the text people type or paste (it could be a real bank SMS).

Needs a token in Streamlit Secrets: TRACK_TOKEN = "github_pat_..."
No token (e.g. on your laptop) = tracking is off and the app works the same.
"""
import base64
import json
import os
import threading
import uuid
from datetime import datetime, timezone

import requests

REPO = "fatma-ai-coder/mizan-analytics"


def _token():
    try:
        import streamlit as st
        return st.secrets.get("TRACK_TOKEN") or os.environ.get("TRACK_TOKEN")
    except Exception:
        return os.environ.get("TRACK_TOKEN")


def _send(token, record):
    try:
        now = datetime.now(timezone.utc)
        path = f"events/{now:%Y-%m-%d}/{now:%H%M%S}-{uuid.uuid4().hex[:8]}.json"
        body = base64.b64encode(json.dumps(record, ensure_ascii=False).encode()).decode()
        requests.put(
            f"https://api.github.com/repos/{REPO}/contents/{path}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
            json={"message": record["event"], "content": body},
            timeout=10,
        )
    except Exception:
        pass  # tracking must never break the app


def log(event, detail=""):
    """Fire-and-forget: runs in the background so the app never waits for it."""
    token = _token()
    if not token:
        return
    try:
        import streamlit as st
        visit = st.session_state.setdefault("_visit_id", uuid.uuid4().hex[:10])
    except Exception:
        visit = "unknown"
    record = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "visit": visit, "event": event, "detail": str(detail)[:60]}
    threading.Thread(target=_send, args=(token, record), daemon=True).start()


def log_visit():
    """Once per visit (a browser tab opening the app)."""
    try:
        import streamlit as st
        if st.session_state.get("_visit_logged"):
            return
        st.session_state["_visit_logged"] = True
        ua = ""
        try:
            ua = st.context.headers.get("User-Agent", "")
        except Exception:
            pass
        device = "phone" if any(w in ua for w in ("Mobile", "Android", "iPhone")) else "computer"
        log("visit", device)
    except Exception:
        pass

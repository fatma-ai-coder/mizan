"""Private usage tracking: what visitors do, so Fatma can learn what users want.

Think of a shop's door counter plus a notebook at the till: it counts who came in and
what they asked for, but never writes down anyone's name or card number.

What we save (one row per event):
  time, a random visitor id (not a name, not an IP), the event, and small details.
What we NEVER save:
  the text of a pasted SMS (it could be real bank data), names, IPs, card numbers.

Where it goes:
  - Online: a Supabase table (a free database) if SUPABASE_URL and SUPABASE_KEY are set.
  - On your laptop: data/usage_log.csv (gitignored, never uploaded).
Tracking must never break the app, so every error is swallowed.
"""
import csv
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests

import mizan.llm  # noqa: F401  (loads keys from .env or Streamlit Secrets)

LOCAL_LOG = Path(__file__).resolve().parent.parent / "data" / "usage_log.csv"


def supabase_headers(key, extra=None):
    """New Supabase keys (sb_...) go only in "apikey"; old JWT keys also need "Authorization"."""
    h = {"apikey": key, **(extra or {})}
    if not key.startswith("sb_"):
        h["Authorization"] = f"Bearer {key}"
    return h


def new_visitor_id():
    return uuid.uuid4().hex[:10]  # random, means nothing outside this visit


def log(visitor, event, **details):
    row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "visitor": visitor, "event": event, "details": details}
    try:
        url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY")
        if url and key:
            requests.post(f"{url}/rest/v1/events", json=row, timeout=3,
                          headers=supabase_headers(key, {"Prefer": "return=minimal"}))
        else:
            new = not LOCAL_LOG.exists()
            with open(LOCAL_LOG, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["ts", "visitor", "event", "details"])
                w.writerow([row["ts"], visitor, event, json.dumps(details, ensure_ascii=False)])
    except Exception:
        pass  # never let tracking break the app

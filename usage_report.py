"""Your private dashboard: who used Mizan and what they did.

Run:  python usage_report.py
Reads Supabase if SUPABASE_URL + SUPABASE_READ_KEY are in .env (the secret
service key, laptop only), otherwise the local file data/usage_log.csv.
"""
import json
import os
from pathlib import Path

import pandas as pd
import requests
import mizan.llm  # noqa: F401  (loads .env, same as the app)
from mizan.usage import supabase_headers

url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_READ_KEY")
if url and key:
    rows = requests.get(f"{url}/rest/v1/events?select=*&order=ts", timeout=15,
                        headers=supabase_headers(key)).json()
    df = pd.DataFrame(rows)
    source = "Supabase (online)"
else:
    path = Path("data/usage_log.csv")
    if not path.exists():
        raise SystemExit("No usage yet: open the app first.")
    df = pd.read_csv(path)
    df["details"] = df["details"].map(json.loads)
    source = "local file"
if df.empty:
    raise SystemExit("No usage yet.")

df["ts"] = pd.to_datetime(df["ts"])
d = pd.json_normalize(df["details"]).set_index(df.index)
df = df.join(d)

print(f"\n=== Mizan usage ({source}) ===")
print(f"Visitors:            {df['visitor'].nunique()}")
print(f"Visits by day:\n{df[df.event == 'visit'].groupby(df.ts.dt.date).size().to_string()}")
actors = df[df.event != "visit"]["visitor"].nunique()
v = df[df.event == "visit"]
for col in ("src", "device"):
    if col in v:
        print(f"\nVisitors by {col}:\n{v[col].value_counts().to_string()}")
print(f"\nVisitors who DID something: {actors} of {df['visitor'].nunique()}")
print(f"\nWhat they did:\n{df[df.event != 'visit']['event'].value_counts().to_string()}")

q = df[df.event == "question"]
if len(q):
    print(f"\nQuestions: {len(q)}  (quick buttons: {int(q['quick'].sum())}, typed: {int((~q['quick'].astype(bool)).sum())})")
    print(f"Tools chosen:\n{q['tool'].value_counts().to_string()}")
    print(f"Times a visitor hit the AI limit: {int(q['ai_limit_hit'].sum())}")
    typed = q[~q["quick"].astype(bool)]["text"].tail(15)
    if len(typed):
        print("\nLatest typed questions (what people really want):")
        for t in typed:
            print("  -", t)

s = df[df.event == "scam_check"]
if len(s):
    print(f"\nScam checks: {len(s)}  (own messages pasted: {int((s['message'] == 'own message').sum())})")
    print(s["message"].value_counts().to_string())
f = df[df.event == "feedback"]
if len(f):
    print(f"\nFeedback: 👍 {int((f['vote'] == 'up').sum())}   👎 {int((f['vote'] == 'down').sum())}")
    for c in f["comment"].dropna():
        if c:
            print("  -", c)
e = df[df.event == "error"]
if len(e):
    print(f"\nErrors: {len(e)}\n{e['where'].value_counts().to_string()}")
print()

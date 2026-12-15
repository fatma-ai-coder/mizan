"""Mizan ميزان: an Arabic AI money assistant for Saudi bank SMS (synthetic data only).
Run: streamlit run app.py"""
import csv
import html
import os
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from mizan.metrics import score
from mizan.parser import parse_sms
from mizan.scam import explain, find_red_flags, is_scam, risk_score
from mizan.usage import log, new_visitor_id
from mizan.zakat import DEFAULT_START, estimate_savings, zakat_due

GOLD_PRICE = 485.0  # approx. SAR per gram of 24k gold, checked Dec 2026

ROOT = Path(__file__).parent
st.set_page_config(page_title="Mizan | ميزان", page_icon="⚖️", layout="centered", initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap');
:root{--ink:#10231e;--muted:#6b7c75;--g1:#0e8a5f;--g2:#06402e;--gold:#d9b25f;--soft:#e9f5ee;--line:#e6ece7;--red:#d64535;--redsoft:#fff0ee}
html,body,.stApp,.stApp *:not(.rs):not([data-testid="stIconMaterial"]){font-family:'IBM Plex Sans Arabic',sans-serif!important}
.stApp p,.stApp li,.stApp label,.stApp button{line-height:1.75;letter-spacing:0}
[data-testid="stVerticalBlock"]{gap:.85rem}
[data-testid="stHeader"],[data-testid="stToolbar"],footer{display:none!important}
.stApp{background:radial-gradient(1200px 600px at 50% -10%,#1d5c47 0%,#0b2a21 45%,#06140f 100%)}
.block-container{max-width:430px!important;background:#f6f8f5;border:11px solid #050807;border-radius:46px;
  box-shadow:0 40px 90px rgba(0,0,0,.55),0 0 0 2px #2b3a34 inset;padding:26px 22px 34px!important;margin:22px auto;height:calc(100vh - 44px);max-height:900px;overflow-y:auto;position:relative;scrollbar-width:none}
.block-container::-webkit-scrollbar{display:none}
[data-testid="stMain"],.stMain,section.main{overflow:hidden}
.block-container:before{content:"";position:sticky;display:block;margin:-26px auto 0;top:-26px;z-index:5;width:110px;height:26px;background:#050807;border-radius:0 0 16px 16px}
.stMarkdown,.stTextArea textarea,.stChatMessage,.stAlert,label,.stSelectbox,.stNumberInput{direction:rtl;text-align:right}
.rs{font-family:system-ui,'Segoe UI Symbol',sans-serif;font-weight:500;margin:0 2px}
.top{display:flex;justify-content:space-between;align-items:center;direction:rtl;margin:18px 2px 12px}
.top .hi{color:var(--muted);font-size:14px}.top .brand{font-size:28px;font-weight:800;color:var(--ink);line-height:1.2}
.top .bell{width:38px;height:38px;border-radius:12px;background:white;border:1px solid var(--line);display:flex;align-items:center;justify-content:center}
.balance{background:linear-gradient(135deg,var(--g1) 0%,var(--g2) 100%);border-radius:26px;padding:22px 22px 20px;margin-top:6px;color:white;direction:rtl;position:relative;overflow:hidden;box-shadow:0 14px 30px rgba(6,64,46,.35)}
.balance:after{content:"⚖";position:absolute;left:-10px;bottom:-34px;font-size:150px;opacity:.08}
.balance small{opacity:.85;font-size:14px}.balance .big{font-size:42px;font-weight:800;line-height:1.3;letter-spacing:-.02em;direction:ltr;text-align:right;margin:2px 0 10px}
.balance .row{display:flex;justify-content:space-between;font-size:13px;opacity:.95}.balance .row b{display:block;font-size:17px;margin-top:2px;direction:ltr;text-align:right}
.balance .gold{color:var(--gold)}
.chips{display:flex;gap:8px;direction:rtl;margin:14px 0 6px;flex-wrap:wrap}
.chip{background:white;border:1px solid var(--line);border-radius:99px;padding:6px 12px;font-size:12.5px;color:var(--muted)}
.chip b{color:var(--g1)}
[data-testid="stTabs"] [role="tablist"]{gap:4px;background:#eaefeb;border-radius:14px;padding:4px;border:0;direction:rtl}
[data-testid="stTabs"] [role="tab"]{border-radius:11px;padding:8px 6px;color:#56685f;flex:1}
[data-testid="stTabs"] [role="tab"] p{font-size:14.5px;font-weight:700}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:white;color:var(--g2);box-shadow:0 2px 6px rgba(0,0,0,.06)}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],[data-testid="stTabs"] [data-baseweb="tab-border"]{display:none}
div.stButton>button{border-radius:16px;border:1px solid var(--line);background:white;min-height:52px;padding:8px 6px}
div.stButton>button p{font-size:14px;font-weight:700;line-height:1.4}
div.stButton>button[kind="primary"]{background:linear-gradient(135deg,var(--g1),var(--g2));color:white;border:0;width:100%;padding:.7rem}
.card{background:white;border:1px solid var(--line);border-radius:20px;padding:16px 18px;line-height:1.8;direction:rtl;margin:10px 0}
.kpi{display:flex;gap:8px;direction:rtl;margin:8px 0}
.kpi div{flex:1;background:white;border:1px solid var(--line);border-radius:16px;padding:11px 12px}
.kpi .main{background:linear-gradient(135deg,var(--g1),var(--g2));border:0}.kpi .main *{color:white!important}
.kpi small{color:var(--muted);font-size:12.5px}.kpi b{display:block;font-size:19px;font-weight:800;color:var(--ink);direction:ltr;text-align:right}
.bar{display:flex;align-items:center;gap:8px;direction:rtl;margin:10px 0}
.bar .name{width:100px;white-space:nowrap;font-weight:600;color:var(--ink);font-size:13.5px}
.bar .track{flex:1;background:#eef2ee;border-radius:99px;height:10px;overflow:hidden}
.bar .fill{height:10px;border-radius:99px;background:linear-gradient(90deg,#3fd08f,#0e8a5f)}
.bar .val{width:78px;text-align:left;color:var(--muted);font-size:12.5px;direction:ltr}
.verdict{border-radius:20px;padding:16px;direction:rtl;margin:12px 0}
.verdict.bad{background:var(--redsoft);border:1px solid #f6c7c0}.verdict.ok{background:var(--soft);border:1px solid #c4e6d3}
.verdict h3{margin:0 0 6px;font-size:21px}.verdict.bad h3{color:var(--red)}.verdict.ok h3{color:var(--g1)}
.meter{height:7px;background:#f6d6d1;border-radius:99px;overflow:hidden;margin:6px 0 10px}.meter i{display:block;height:7px;background:var(--red)}
.verdict ul{direction:rtl;padding-right:20px;margin:0;font-size:15px;line-height:1.9}
.why{color:var(--muted);font-size:13.5px;direction:rtl;text-align:right;margin:4px 0 8px;line-height:1.7}
.answer{background:linear-gradient(135deg,var(--g1),var(--g2));color:white;border-radius:22px 22px 6px 22px;padding:18px 18px;direction:rtl;margin:10px 0;font-size:20px;font-weight:700;line-height:1.7}
.answer .rs{color:var(--gold)}
.ask{background:white;border:1px solid var(--line);border-radius:22px 22px 22px 6px;padding:12px 16px;direction:rtl;margin:12px 0 0 48px;font-size:15px}
[data-testid="stChatInput"] textarea{direction:rtl;text-align:right}
table.eval{width:100%;border-collapse:collapse;direction:rtl;background:white;border-radius:14px;overflow:hidden;font-size:12.5px}
table.eval th,table.eval td{padding:8px 6px;border-bottom:1px solid var(--line);text-align:center}
table.eval th{background:var(--soft);color:var(--ink)}
/* On a real phone: no phone-inside-a-phone. Plain full-screen app instead. */
@media (max-width:640px){.stApp{background:#f6f8f5}
  .block-container{border:0!important;border-radius:0!important;margin:0!important;box-shadow:none!important;height:auto!important;max-height:none!important;overflow:visible!important;padding:18px 16px 30px!important}
  .block-container:before{display:none}[data-testid="stMain"],.stMain,section.main{overflow:visible}}
</style>
""", unsafe_allow_html=True)
RS = '<span class="rs">\u20C1</span>'


def money(v, dec=0):
    return f'{RS}{v:,.{dec}f}'


CAT_AR = {"restaurants": "المطاعم", "groceries": "البقالة", "transport": "المواصلات",
          "shopping": "التسوق", "bills": "الفواتير", "other": "أخرى", "income": "دخل"}


@st.cache_data
def load_data():
    with (ROOT / "data" / "sms.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    df = pd.DataFrame([parse_sms(r["text"]) for r in rows if not is_scam(r["text"])])
    df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data
def load_scores():
    return {name: score(ROOT / "data" / f) for name, f in
            [("easy", "sms.csv"), ("hard", "sms_hard.csv"), ("used", "sms_blind.csv"), ("blind", "sms_blind2.csv")]}


df = load_data()

# ---------- Private usage tracking (only Fatma sees it; see mizan/usage.py) ----------
if "visitor" not in st.session_state:
    st.session_state["visitor"] = new_visitor_id()
    try:  # where they came from (?src=linkedin in the link) and phone or computer
        src = st.query_params.get("src", "direct")
        ua = (getattr(st, "context", None) and st.context.headers.get("User-Agent")) or ""
        device = "phone" if "Mobi" in ua else ("computer" if ua else "unknown")
    except Exception:
        src, device = "direct", "unknown"
    log(st.session_state["visitor"], "visit", src=str(src)[:30], device=device)


def track(event, **details):
    log(st.session_state["visitor"], event, **details)


def track_change(name, value):
    """Log a setting only when the visitor changes it (not on first load)."""
    key = f"_last_{name}"
    if key in st.session_state and st.session_state[key] != value:
        track(name, value=value)
    st.session_state[key] = value

S = load_scores()
blind = S["blind"]


# ---------- Extra style for the clearer layout ----------
st.markdown("""<style>
.hero{direction:rtl;margin:14px 2px 14px}
.hero .row1{display:flex;align-items:center;gap:12px}
.logo{width:54px;height:54px;border-radius:17px;background:linear-gradient(135deg,var(--g1),var(--g2));display:flex;align-items:center;justify-content:center;font-size:28px;color:white;box-shadow:0 8px 18px rgba(6,64,46,.3)}
.hero .hi{color:var(--muted);font-size:14px}
.hero .brand{font-size:40px;font-weight:800;color:var(--ink);line-height:1.05;letter-spacing:-.02em}
.hero .tag{font-size:16px;color:#33463f;margin-top:10px;line-height:1.7;font-weight:500}
.hero .pill{display:inline-block;background:var(--soft);color:var(--g1);font-size:12px;font-weight:600;border-radius:99px;padding:3px 10px;margin-top:8px}
.steps{display:flex;gap:6px;direction:rtl;margin:14px 0 4px}
.steps div{flex:1;background:white;border:1px solid var(--line);border-radius:16px;padding:10px 6px;text-align:center;font-size:12.5px;color:#33463f;line-height:1.5}
.steps div span{display:block;font-size:22px;margin-bottom:2px}
.intro{direction:rtl;background:white;border:1px solid var(--line);border-radius:20px;padding:14px 16px;margin:6px 0 10px;display:flex;gap:12px;align-items:flex-start}
.intro .ic{font-size:30px;line-height:1}
.intro b{font-size:17px;color:var(--ink);display:block;margin-bottom:2px}
.intro p{margin:0;color:var(--muted);font-size:14px;line-height:1.7}
[data-testid="stTabs"] [role="tablist"]{flex-wrap:wrap;row-gap:4px}
[data-testid="stTabs"] [role="tab"]{flex:1 1 30%}
[data-testid="stTabs"] [role="tab"] p{font-size:13.5px}
.insight{direction:rtl;background:var(--soft);border-radius:16px;padding:12px 14px;color:var(--g2);font-size:14.5px;line-height:1.8;margin:6px 0}
.tx{display:flex;align-items:center;gap:10px;direction:rtl;padding:10px 2px;border-bottom:1px solid var(--line)}
.tx:last-child{border-bottom:0}
.tx .e{width:38px;height:38px;border-radius:12px;background:#f1f5f2;display:flex;align-items:center;justify-content:center;font-size:18px}
.tx .m{flex:1}.tx .m b{display:block;font-size:14.5px;color:var(--ink)}.tx .m small{color:var(--muted);font-size:12px}
.tx .a{font-weight:700;color:var(--ink);direction:ltr}.tx .a.in{color:var(--g1)}
.zstep{display:flex;gap:12px;direction:rtl;align-items:center;background:white;border:1px solid var(--line);border-radius:18px;padding:12px 14px;margin:8px 0}
.zstep .n{width:30px;height:30px;border-radius:99px;background:var(--soft);color:var(--g1);font-weight:800;display:flex;align-items:center;justify-content:center;flex:none}
.zstep .t{flex:1;font-size:14px;color:#33463f;line-height:1.7}.zstep .t b{color:var(--ink)}
.zstep .v{font-weight:800;color:var(--ink);direction:ltr;white-space:nowrap}
.zbar{height:10px;background:#eef2ee;border-radius:99px;overflow:hidden;margin:4px 0 2px}.zbar i{display:block;height:10px;background:linear-gradient(90deg,#3fd08f,#0e8a5f)}
.zres{background:linear-gradient(135deg,var(--g1),var(--g2));color:white;border-radius:22px;padding:18px;direction:rtl;margin:10px 0}
.zres small{opacity:.85}.zres .big{font-size:34px;font-weight:800;direction:ltr;text-align:right}.zres .rs{color:var(--gold)}
.trust{direction:rtl;background:white;border:1px solid var(--line);border-radius:20px;padding:14px 16px;margin:8px 0;display:flex;gap:14px;align-items:center}
.trust .big{font-size:30px;font-weight:800;color:var(--g1);min-width:74px;text-align:center;white-space:nowrap;direction:ltr}
.trust b{display:block;font-size:15px;color:var(--ink)}.trust small{color:var(--muted);font-size:13px;line-height:1.6}
.trust.weak .big{color:#c98a12}
</style>""", unsafe_allow_html=True)

# ---------- v5 design layer: calm, spacious, Thmanyah Sans ----------
# Thmanyah is used only if installed on the visitor's device (its license forbids sharing the files).
# Otherwise it falls back to IBM Plex Sans Arabic.
st.markdown("""<style>
""" + "".join(f"""@font-face{{font-family:'Thmanyah';font-weight:{w};font-display:swap;
  src:local('thmanyah sans {n}')}}
""" for w, n, f in [(400, "Regular", "regular"), (500, "Medium", "medium"), (700, "Bold", "bold"), (900, "Black", "black")]) + """
:root{--ink:#0c0c0e;--muted:#7a7a80;--line:#ececee;--soft:#eef7f2}
html,body,.stApp,.stApp *:not(.rs):not([data-testid="stIconMaterial"]){font-family:'Thmanyah','IBM Plex Sans Arabic',sans-serif!important}
.stApp{background:#0c0c0e}
.block-container{background:#fff;border-color:#000;box-shadow:0 40px 100px rgba(0,0,0,.7),0 0 0 2px #26262a inset;padding:26px 24px 40px!important}
[data-testid="stVerticalBlock"]{gap:1.1rem}

/* top bar like a real app: name on the right, logo on the left */
.nav{display:flex;justify-content:space-between;align-items:center;direction:rtl;margin:16px 0 26px}
.nav b{font-size:21px;font-weight:700;color:var(--ink)}
.nav .logo{width:42px;height:42px;border-radius:13px;font-size:21px;box-shadow:0 6px 14px rgba(6,64,46,.25);animation:none}
/* hero: eyebrow, two-tone headline, one calm paragraph */
.hero{margin:0 2px 26px}
.hero .eyebrow{color:var(--muted);font-size:15px;margin-bottom:10px}
.hero .h{font-size:38px;font-weight:700;line-height:1.3;color:var(--ink)}
.hero .h .g{color:#b4b4ba}
.hero .tag{font-size:17px;color:#55555c;margin-top:16px;line-height:1.85;font-weight:400}
.hero .pill{background:var(--soft);border:0;color:#0e8a5f;font-weight:500;margin-top:14px;box-shadow:none}
.hero .en{direction:ltr;text-align:right;font-size:13px;color:#8a8a90;margin-top:4px;letter-spacing:.2px}

/* the green card stays, cleaner */
.balance{border-radius:26px;padding:24px;background:linear-gradient(150deg,#14a06c 0%,#0b7650 45%,#05392a 100%);
  box-shadow:0 22px 40px -18px rgba(6,64,46,.7);transform:none}
.balance:after{display:none}
.balance .big{font-size:46px;font-weight:700}
.balance .row{gap:8px}.balance .row>div{background:rgba(255,255,255,.1);border-radius:14px;padding:8px 10px}

/* how it works: numbered list 01 02 03 */
.section-t{direction:rtl;font-size:22px;font-weight:700;color:var(--ink);margin:30px 2px 4px}
.section-s{direction:rtl;font-size:15px;color:var(--muted);margin:0 2px 8px}
.num{direction:rtl}
.num div{display:flex;gap:16px;align-items:baseline;padding:16px 2px;border-bottom:1px solid var(--line)}
.num div:last-child{border-bottom:0}
.num i{font-style:normal;font-size:14px;color:#0e8a5f;font-weight:700;min-width:24px}
.num b{display:block;font-size:17px;font-weight:700;color:var(--ink)}
.num small{font-size:14.5px;color:var(--muted);line-height:1.7}

/* tabs: simple underline, not boxes */
[data-testid="stTabs"] [role="tablist"]{background:#f4f4f5;box-shadow:none;border-radius:16px;padding:5px}
[data-testid="stTabs"] [role="tab"] p{font-size:14px;font-weight:500;color:#55555c}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.08)}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p{color:var(--ink)!important;font-weight:700}

/* flat cards, thin lines, lots of air */
.card,.intro,.trust,.zstep{border:1px solid var(--line);box-shadow:none;border-radius:20px}
.intro{background:transparent;border:0;padding:6px 2px 2px}
.intro b{font-size:22px;font-weight:700}.intro p{font-size:15px}
.insight{background:var(--soft)}
div.stButton>button{border:1px solid var(--line);box-shadow:none;border-radius:14px;background:#fff}
div.stButton>button:hover{border-color:#0e8a5f;color:#0e8a5f}
div.stButton>button[kind="primary"]{background:#0e8a5f;box-shadow:none;border-radius:14px;min-height:52px}
div.stButton>button[kind="primary"]:hover{background:#0b7650;color:#fff}
.answer{background:#0e8a5f;box-shadow:none}
.zres{background:linear-gradient(150deg,#14a06c 0%,#0b7650 45%,#05392a 100%);box-shadow:none}
.zstep .n{width:44px;height:44px;border-radius:14px;font-size:21px;background:#f4f4f5;box-shadow:none}
.why{color:#9a9aa0}

/* v6: tighter top, air between sections, gold riyal, sticky tabs, tiny footer */
.block-container{padding-top:14px!important}
.nav{margin:12px 0 18px}
.num div{align-items:center;padding:14px 2px}
.num b{display:inline;font-size:16.5px}
.num{margin-bottom:34px}
[data-testid="stTabs"] [role="tablist"]{position:sticky;top:-14px;z-index:20;box-shadow:0 8px 16px -12px rgba(0,0,0,.25)}
.rs{color:#c99a2e}
.balance .rs,.zres .rs,.answer .rs,.kpi .main .rs{color:#f5cd57!important}
.foot{text-align:center;color:#6e6e74;font-size:11px;margin-top:28px;direction:rtl}
.intro p{margin-top:2px}

/* v7: one row of tabs that scrolls sideways, green second line, content higher */
.hero .h .g{color:#13905f}
.block-container{padding-top:4px!important}
.nav{margin:4px 0 14px}
[data-testid="stTabs"] [role="tablist"]{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;gap:4px}
[data-testid="stTabs"] [role="tablist"]::-webkit-scrollbar{display:none}
/* v8: iPhone-style tab bar: icon on top, word below, all 5 visible */
[data-testid="stTabs"] [role="tab"]{flex:1 1 0!important;padding:7px 2px;min-width:0;height:auto}
[data-testid="stTabs"] [role="tab"] p{white-space:pre-line!important;font-size:13px!important;line-height:1.35;text-align:center}
[data-testid="stTabs"] [role="tab"]{height:auto!important;padding:7px 2px!important;justify-content:center;border:0!important;border-bottom:0!important}
[data-testid="stTabs"] [role="tab"]::after,[data-testid="stTabs"] [role="tab"]::before{display:none!important}


.verdict h3{font-size:30px!important;font-weight:700}
.verdict.bad li{color:#d64535;font-weight:500}
.zres{padding:22px}.zres .big{font-size:52px;line-height:1.3}

/* card stats: 3 equal boxes, label on top, number below */
.balance .row{display:grid!important;grid-template-columns:1.25fr 1fr .8fr;gap:8px}
.balance .row>div{padding:10px 12px;border-radius:16px;background:rgba(255,255,255,.12)}
.balance .row small{display:block;font-size:12px;opacity:.85;white-space:nowrap}
.balance .row b{font-size:19px;font-weight:700;white-space:nowrap;margin-top:2px}
@media (max-width:640px){.stApp{background:#fff}[data-testid="stMain"],.stMain,section.main{overflow-y:auto!important;height:100dvh}}
</style>""", unsafe_allow_html=True)

CAT_EMOJI = {"restaurants": "🍔", "groceries": "🛒", "transport": "⛽", "shopping": "🛍️",
             "bills": "🧾", "income": "💰", "other": "•"}
MONTH_AR = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو", 7: "يوليو",
            8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}


def intro(icon, title, text):
    st.markdown(f'<div class="intro"><div class="ic">{icon}</div><div><b>{title}</b><p>{text}</p></div></div>',
                unsafe_allow_html=True)


# ---------- Header: what is Mizan, in 3 seconds ----------
this_month = df[(df["date"].dt.year == 2026) & (df["date"].dt.month == 12)]
m_spent = this_month.loc[this_month["direction"] == "debit", "amount"].sum()
m_count = int((this_month["direction"] == "debit").sum())
m_top = this_month[this_month["direction"] == "debit"].groupby("category")["amount"].sum().idxmax()
st.markdown(f"""
<div class="nav"><b>ميزان</b><div class="logo">⚖</div></div>
<div class="hero">
  <div class="eyebrow">هلا 👋 أنا مساعدك المالي</div>
  <div class="h"><div>أرتّب فلوسك</div><div class="g">وأحميك من الاحتيال</div></div>
  <div class="tag">أقرأ رسائل بنوكك وأكشف الاحتيال، وكل رقم محسوب مو تخمين.</div>
  <div class="en">Arabic AI money assistant · demo data</div>
  <span class="pill">نسخة تجريبية · بيانات وهمية</span>
</div>
<div class="tilt"><div class="balance">
  <small>مصاريفك هالشهر</small>
  <div class="big">{money(m_spent)}</div>
  <div class="row"><div><small>أكثر بند</small><b class="gold">{CAT_AR.get(m_top, m_top)} <bdi dir="ltr">{this_month.loc[(this_month["direction"] == "debit") & (this_month["category"] == m_top), "amount"].sum() / max(m_spent, 1) * 100:.0f}%</bdi></b></div><div><small>متوسط العملية</small><b>{money(m_spent / max(m_count, 1))}</b></div><div><small>العمليات</small><b>{m_count}</b></div></div>
</div></div>
<div class="section-t">كيف يشتغل؟</div>
<div class="num">
  <div><i>01</i><b>توصلك رسالة من البنك</b></div>
  <div><i>02</i><b>ميزان يفهمها ويرتّبها</b></div>
  <div><i>03</i><b>تعرف وين راحت فلوسك</b></div>
</div>
""", unsafe_allow_html=True)

tab_chat, tab_sms, tab_spend, tab_zakat, tab_eval = st.tabs(
    ["💬\nاسأل", "🛡️\nاحتيال؟", "📊\nمصاريفي", "🕌\nزكاتي", "✅\nليش تثق؟"])

# ---------- Safety for a public link ----------
# Every AI call costs IBM credit. Each visitor gets AI_PER_VISITOR calls, and the whole
# app gets AI_PER_DAY. After that, Mizan keeps working with the backup rules (no AI).
AI_PER_VISITOR, AI_PER_DAY = 15, 300


@st.cache_resource
def _daily_counter():
    return {"day": None, "n": 0}  # shared by every visitor (one copy per server)


def ai_allowed():
    day = _daily_counter()
    today = pd.Timestamp.now().date()
    if day["day"] != today:
        day["day"], day["n"] = today, 0
    return st.session_state.get("ai_used", 0) < AI_PER_VISITOR and day["n"] < AI_PER_DAY


def count_ai_call():
    st.session_state["ai_used"] = st.session_state.get("ai_used", 0) + 1
    _daily_counter()["n"] += 1


PRIVACY = '<div class="why">🔒 لا تلصق رسائل حقيقية فيها رقم بطاقتك أو رمز تحقق. هذي نسخة تجريبية.</div>'

# ---------- 1. Ask ----------
with tab_chat:
    intro("💬", "اسأل عن فلوسك", "اكتب سؤالك بلهجتك، أو جرّب سؤال جاهز:")
    quick = {"🍔 مطاعمي": "كم صرفت على المطاعم هالشهر؟",
             "🕌 زكاتي": "كم زكاتي؟",
             "💸 أكثر مصروف": "وين أكثر شي صرفت عليه هالشهر؟"}
    cols = st.columns(3)
    for c, (label, q) in zip(cols, quick.items()):
        if c.button(label, use_container_width=True):
            st.session_state["q"] = q
    typed = st.chat_input("مثلاً: كم صرفت على البنزين الشهر اللي فات؟", max_chars=300)
    question = typed or st.session_state.pop("q", None)
    if question:
        from mizan.agent import run
        use_ai = ai_allowed()
        with st.spinner("ميزان يفكّر..."):
            try:
                r = run(question, df, today=pd.Timestamp("2026-12-13").date(), gold_price=GOLD_PRICE, use_llm=use_ai)
            except Exception as e:
                track("error", where="chat", error=type(e).__name__)
                r = {"tool": "help", "args": {}, "source": "offline",
                     "reply": "صار خطأ بسيط، جرّب تكتب سؤالك بطريقة ثانية. مثلاً: كم صرفت على المطاعم هالشهر؟"}
        if use_ai:
            count_ai_call()
        track("question", text=re.sub(r"\d{6,}", "######", question)[:300],  # hide long numbers
              quick=question in quick.values(), tool=r["tool"], source=r["source"],
              ai_limit_hit=not use_ai)
        reply = re.sub(r"([\d,]+\.\d{2}) ريال", lambda m: RS + m.group(1), html.escape(r["reply"]))
        st.markdown(f'<div class="ask">{html.escape(question)}</div><div class="answer">{reply}</div>', unsafe_allow_html=True)
        tool_ar = {"spending": "📊 حاسبة المصاريف", "check_sms": "🛡️ فاحص الرسائل",
                   "zakat": "🕌 حاسبة الزكاة", "help": "💬 مساعدة"}[r["tool"]]
        who = "الذكاء الاصطناعي فهم سؤالك" if r["source"] == "llm" else "القواعد الاحتياطية فهمت سؤالك"
        tail = "" if r["tool"] == "help" else "، والرقم محسوب ببايثون من بياناتك، مو تخمين"
        st.markdown(f'<div class="why">✓ {who} واختار <b>{tool_ar}</b>{tail}.</div>', unsafe_allow_html=True)
    st.markdown(PRIVACY, unsafe_allow_html=True)

# ---------- 2. Suspicious message ----------
with tab_sms:
    intro("🛡️", "رسالة مشبوهة؟", "الصقها هنا وميزان يقولك إذا هي احتيال.")
    examples = {
        "🚨 جائزة وهمية": "مبروك! ربحت 5000 ريال من بنك الواحة. أدخل رقم بطاقتك ورمز التحقق لاستلام الجائزة: bit.ly/win-sa",
        "📦 شحنة وهمية": "SPL: شحنتك متوقفة بسبب عنوان غير مكتمل، حدّث العنوان وادفع 9 ريال: spl-track.xyz",
        "📞 موظف بنك وهمي": "معك موظف بنك الواحة، وصلك رمز على جوالك، أرسله لنا عشان نوقف العملية المشبوهة.",
        "✅ رمز تحقق من البنك": "رمز التحقق لعملية الشراء هو 482913. لا تشارك الرمز مع أي شخص. بنك الواحة",
        "🧾 عملية شراء عادية": "بنك الواحة\nشراء عبر نقاط البيع\nبطاقة: مدى *4821\nمبلغ: 245.50 ريال\nلدى: مطعم الريف\nفي: 03/12/2026",
    }
    pick = st.selectbox("اختر مثال", list(examples))
    text = st.text_area("نص الرسالة", examples[pick], height=110, max_chars=600)
    st.markdown(PRIVACY, unsafe_allow_html=True)
    if st.button("🔍 افحص الرسالة", type="primary"):
        flags = find_red_flags(text)
        pts = risk_score(flags)
        # never save the message itself: it could be someone's real bank SMS
        track("scam_check", message=pick if text == examples[pick] else "own message",
              verdict="scam" if is_scam(text) else "safe", flags=len(flags))
        if is_scam(text):
            level = min(100, pts * 25)
            items = "".join(f"<li>{f}</li>" for f in flags)
            st.markdown(f'<div class="verdict bad"><h3>🚨 غالباً احتيال</h3>'
                        f'<div class="meter"><i style="width:{level}%"></i></div><b>ليش؟</b><ul>{items}</ul></div>',
                        unsafe_allow_html=True)
            with st.spinner("ميزان يشرح لك..."):
                try:
                    if not ai_allowed():
                        raise RuntimeError("AI limit reached")
                    msg = explain(text, flags)
                    count_ai_call()
                except Exception:
                    msg = "لا تضغط على الرابط ولا تعطي أحد رمز التحقق أو رقم بطاقتك. تواصل مع بنكك من تطبيقه الرسمي."
            st.markdown(f'<div class="card"><b>وش أسوي؟</b><br>{html.escape(msg)}</div>', unsafe_allow_html=True)
        else:
            note = "لاحظنا: " + "، ".join(flags) + " (عادي في رسائل البنك الحقيقية)" if flags else "ما لقينا علامات احتيال معروفة."
            st.markdown(f'<div class="verdict ok"><h3>سليمة ✅</h3>{note}</div>', unsafe_allow_html=True)
            tx = parse_sms(text)
            if tx["amount"]:
                st.markdown(f'<div class="card"><b>ميزان قرأ العملية:</b><div class="tx"><div class="e">{CAT_EMOJI.get(tx["category"], "•")}</div>'
                            f'<div class="m"><b>{tx["merchant"] or "—"}</b><small>{CAT_AR.get(tx["category"], tx["category"])} · {tx["date"] or ""}</small></div>'
                            f'<div class="a">{money(tx["amount"], 2)}</div></div></div>', unsafe_allow_html=True)
        st.markdown('<div class="why">فحص تعليمي، مو ضمان. إذا شاكّ، كلّم بنكك من رقمه الرسمي.</div>', unsafe_allow_html=True)

# ---------- 3. Spending ----------
with tab_spend:
    intro("📊", "وين راحت فلوسك؟", "كل عملية مرتّبة تلقائياً.")
    months = sorted(df["date"].dt.to_period("M").unique(), reverse=True)
    opts = {**{f"{MONTH_AR[m.month]} {m.year}": str(m) for m in months}, "كل الفترة": "all"}  # newest month first = same story as the green card
    choice = opts[st.selectbox("اختر الشهر", list(opts))]
    track_change("month", choice)
    view = df if choice == "all" else df[df["date"].dt.to_period("M").astype(str) == choice]
    spent, income = view[view["direction"] == "debit"], view[view["direction"] == "credit"]
    total_out, total_in = spent["amount"].sum(), income["amount"].sum()
    st.markdown(f"""<div class="kpi">
      <div class="main"><small>صرفت</small><b>{money(total_out)}</b></div>
      {f'<div><small>دخل لك</small><b>{money(total_in)}</b></div>' if total_in else f'<div><small>العمليات</small><b>{len(spent)}</b></div>'}</div>""", unsafe_allow_html=True)
    by_cat = spent.groupby("category")["amount"].sum().sort_values(ascending=False)
    if len(by_cat):
        top_cat, top_val = by_cat.index[0], by_cat.iloc[0]
        tip = f"أكثر شي صرفت عليه: <b>{CAT_EMOJI.get(top_cat, '')} {CAT_AR.get(top_cat, top_cat)}</b>، يعني <b>{top_val / total_out * 100:.0f}%</b> من مصاريفك."
        if total_in:
            left = total_in - total_out
            tip += f"<br>{'وفّرت' if left >= 0 else 'صرفت أكثر من دخلك بـ'} <b>{money(abs(left))}</b> في هالفترة."
        st.markdown(f'<div class="insight">💡 {tip}</div>', unsafe_allow_html=True)
        bars = "".join(f'<div class="bar"><span class="name">{CAT_EMOJI.get(c, "")} {CAT_AR.get(c, c)}</span>'
                       f'<span class="track"><span class="fill" style="display:block;width:{v / top_val * 100:.0f}%"></span></span>'
                       f'<span class="val">{money(v)}</span></div>' for c, v in by_cat.items())
        st.markdown(f'<div class="card"><b>حسب التصنيف</b>{bars}</div>', unsafe_allow_html=True)
    recent = view.sort_values("date", ascending=False).head(8)
    rows = "".join(
        f'<div class="tx"><div class="e">{CAT_EMOJI.get(t.category, "•")}</div>'
        f'<div class="m"><b>{html.escape(str(t.merchant))}</b><small>{t.date.day} {MONTH_AR[t.date.month]} · {CAT_AR.get(t.category, t.category)}</small></div>'
        f'<div class="a{" in" if t.direction == "credit" else ""}">{"+" if t.direction == "credit" else "-"}{money(t.amount)}</div></div>'
        for t in recent.itertuples())
    st.markdown(f'<div class="card"><b>آخر العمليات</b>{rows}</div>', unsafe_allow_html=True)

# ---------- 4. Zakat ----------
with tab_zakat:
    intro("🕌", "كم زكاتي؟", "تقدير بسيط في ٣ خطوات.")
    result_box = st.container()  # the answer shows first, above the inputs
    start = st.number_input("رصيدك قبل هالرسائل", value=DEFAULT_START, step=10000.0)
    gold = GOLD_PRICE  # fixed: approx. 24k price per gram in SAR (Dec 2026)
    track_change("zakat_balance", start)
    savings = estimate_savings(df, start)
    nisab = 85 * gold
    fill = min(100, savings / nisab * 100) if nisab else 0
    due, _, _ = zakat_due(savings, gold, full_year_held=True)
    if due:
        note = "تجب إذا مرّت على فلوسك سنة هجرية كاملة وهي فوق النصاب."
    else:
        note = "فلوسك أقل من النصاب، فما عليك زكاة الحين."
    result_box.markdown(f'<div class="zres"><small>زكاتك (2.5%)</small><div class="big">{money(due)}</div>{note}</div>',
                        unsafe_allow_html=True)
    st.markdown(f"""
    <div class="zstep"><div class="n">💵</div><div class="t"><b>فلوسك</b><br>رصيدك + دخلك − مصاريفك</div><div class="v">{money(savings)}</div></div>
    <div class="zstep"><div class="n">⚖️</div><div class="t"><b>النصاب</b> (أقل مبلغ تجب فيه الزكاة)<br>قيمة 85 جرام ذهب × {gold:.0f} ريال للجرام (سعر تقريبي)
      <div class="zbar"><i style="width:{fill:.0f}%"></i></div>{'✅ فلوسك فوق النصاب' if savings >= nisab else '❌ فلوسك أقل من النصاب'}</div><div class="v">{money(nisab)}</div></div>
    <div class="zstep"><div class="n">🌙</div><div class="t"><b>الحول</b><br>لازم تمر سنة هجرية كاملة والمبلغ فوق النصاب</div></div>
    """, unsafe_allow_html=True)
    st.markdown('<div class="why">تقدير تعليمي مبسّط وليس فتوى. راجع جهة شرعية موثوقة.</div>', unsafe_allow_html=True)

# ---------- 5. Why trust Mizan? ----------
with tab_eval:
    intro("✅", "ليش تثق بميزان؟", "اختبرناه على رسائل ما شافها قبل:")
    b = blind
    caught = b["scams"] - b["missed_scams"]
    st.markdown(f"""
    <div class="trust"><div class="big">{b['field_accuracy']['amount'] * 100:.0f}%</div><div><b>المبالغ مقروءة صح</b><small>على {b['transactions']} رسالة بنك ما شافها قبل</small></div></div>
    <div class="trust weak"><div class="big">{b['field_accuracy']['merchant'] * 100:.0f}%</div><div><b>اسم المحل مقروء صح</b><small>نقطة ضعف: صيغ رسائل جديدة ما تعلّمها بعد. المبلغ يبقى صحيح.</small></div></div>
    <div class="trust"><div class="big">{b['false_alarms']}</div><div><b>إنذارات كاذبة</b><small>ما قال "احتيال" عن ولا رسالة سليمة من {b['legit']}</small></div></div>
    <div class="trust"><div class="big">0</div><div><b>أرقام من خيال الذكاء الاصطناعي</b><small>الذكاء الاصطناعي يفهم الكلام فقط، وكل رقم يحسبه بايثون</small></div></div>
    <div class="trust{' weak' if caught < b['scams'] else ''}"><div class="big">{caught}/{b['scams']}</div><div><b>رسائل احتيال التقطها</b><small>{'كان يفوّت الاحتيال اللي بدون رابط (مثل "موظف البنك" يطلب الرمز). لقينا نقطة الضعف وصلّحناها.' if caught == b['scams'] else 'فوّت رسالة فيها رابط عادي (.com) بدون كلمات تحذير. الخطوة الجاية: مقارنة الرابط بمواقع البنوك الرسمية.'}</small></div></div>
    """, unsafe_allow_html=True)
    with st.expander("للمهتمين بالتفاصيل التقنية"):
        def row(label, s):
            return (f"<tr><td>{label}</td><td>{s['messages']}</td><td>{s['full_accuracy'] * 100:.0f}%</td>"
                    f"<td>{s['scam_precision']:.2f}</td><td>{s['scam_recall']:.2f}</td><td>{s['false_alarms']}</td></tr>")
        st.markdown(f"""<table class="eval"><tr><th>مجموعة الاختبار</th><th>رسائل</th><th>كل الحقول صح</th><th>Precision</th><th>Recall</th><th>إنذار كاذب</th></tr>
        {row("سهلة (قوالب)", S["easy"])}{row("صعبة (للإصلاح)", S["hard"])}{row("عمياء ١ (استُخدمت للإصلاح)", S["used"])}{row("عمياء ٢ (الرقم الحقيقي)", S["blind"])}</table>
        <div class="why" style="margin-top:8px">المجموعة العمياء ما استخدمناها في أي تعديل. الحساب: python evaluate.py</div>""",
                    unsafe_allow_html=True)

try:
    import mizan.llm  # noqa: F401  (loads .env)
except Exception:
    pass
# ---------- Feedback: the most useful thing for learning what users want ----------
st.markdown('<div class="section-t" style="font-size:18px">وش رأيك في ميزان؟</div>', unsafe_allow_html=True)
if st.session_state.get("fb_done"):
    st.markdown('<div class="why">شكراً! رأيك وصل 💚</div>', unsafe_allow_html=True)
else:
    f1, f2 = st.columns(2)
    vote = "up" if f1.button("👍 عجبني", use_container_width=True) else ("down" if f2.button("👎 يحتاج تحسين", use_container_width=True) else None)
    if vote:
        st.session_state["fb_vote"] = vote
    if st.session_state.get("fb_vote"):
        comment = st.text_input("تبي تضيف شي؟ (اختياري)", max_chars=200)
        if st.button("أرسل", type="primary"):
            track("feedback", vote=st.session_state["fb_vote"], comment=re.sub(r"\d{6,}", "######", comment))
            st.session_state["fb_done"] = True
            st.rerun()

st.markdown('<div class="foot">نسخة تجريبية · بيانات وهمية · ليس نصيحة مالية أو شرعية<br>نجمع إحصاءات استخدام مجهولة لتحسين ميزان</div>', unsafe_allow_html=True)

# phone: when a tab is tapped while scrolled down, jump back to the top of the tabs
import streamlit.components.v1 as components
components.html("""<script>
const d = window.parent.document;
if (!d.mizanTabScroll) {
  d.mizanTabScroll = true;
  d.addEventListener('click', e => {
    if (!e.target.closest('[role="tab"]')) return;
    setTimeout(() => {
      const box = d.querySelector('[data-testid="stTabs"]');
      if (box && box.getBoundingClientRect().top < 0) box.scrollIntoView({block: 'start'});
    }, 60);
  }, true);
}
</script>""", height=0)
st.markdown('<style>.element-container:has(iframe[height="0"]),.stElementContainer:has(iframe[height="0"]){display:none}</style>', unsafe_allow_html=True)

import hashlib
import hmac
import os
import json
import re
import secrets
import sqlite3
from contextlib import closing
from urllib.parse import urlencode
from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from gtfs_upload import process_gtfs, REQUIRED_FILES

st.set_page_config(
    page_title="RouteRanker AI",
    page_icon="\U0001F68C",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

# Premium RouteRanker design system. Pure UI/CSS: all original model logic stays below.
# Run with the existing dark-theme launcher for the intended visual experience.
st.markdown(r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root {
  --rr-navy: #070D18;
  --rr-panel: #111E32;
  --rr-panel-2: #14263B;
  --rr-border: rgba(155,184,217,.15);
  --rr-ink: #EAF3FF;
  --rr-muted: #9DB2CC;
  --rr-cyan: #41D6F6;
  --rr-teal: #2EDCC2;
  --rr-gold: #F5C76E;
}
html, body, [data-testid="stApp"], .stApp {
  font-family: 'DM Sans', system-ui, -apple-system, sans-serif;
}
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(ellipse 850px 480px at 88% 0%, rgba(25,110,167,.18), transparent 72%),
    radial-gradient(ellipse 680px 440px at 5% 100%, rgba(22,122,113,.10), transparent 75%),
    #080F1C;
  color: var(--rr-ink);
}
.block-container {
  max-width: 1500px !important;
  padding: 1.5rem 2.2rem 4rem !important;
}
[data-testid="stHeader"] {background: rgba(8,15,28,.20) !important;}
[data-testid="stSidebar"] {
  background: linear-gradient(170deg, #0D1B2D 0%, #0A1423 53%, #0B1A29 100%) !important;
  border-right: 1px solid rgba(122,163,206,.16);
}
[data-testid="stSidebar"] > div:first-child {padding-top: 1.2rem;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color: #B3C7DF;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {font-weight: 600;}
[data-testid="stSidebar"] [role="radiogroup"] > label {
  border: 1px solid transparent;
  border-radius: 13px;
  padding: .5rem .65rem !important;
  margin: .10rem 0;
  transition: background .2s ease, border-color .2s ease, transform .2s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
  background: rgba(65,214,246,.09);
  border-color: rgba(65,214,246,.20);
  transform: translateX(2px);
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(100deg, rgba(65,214,246,.18),rgba(46,220,194,.09));
  border-color: rgba(65,214,246,.34);
}
[data-testid="stSidebar"] hr {border-color:rgba(134,170,209,.12);}
[data-testid="stMetric"] {
  background: linear-gradient(147deg, rgba(26,45,67,.93), rgba(13,27,45,.95));
  border: 1px solid var(--rr-border);
  box-shadow: 0 12px 35px rgba(0,0,0,.16), inset 0 1px rgba(255,255,255,.025);
  border-radius: 19px;
  padding: 1.14rem 1.22rem 1.05rem;
  min-height: 116px;
  position: relative;
  overflow: hidden;
  transition: transform .2s, border-color .2s, box-shadow .2s;
}
[data-testid="stMetric"]:hover {
  transform: translateY(-3px);
  border-color: rgba(65,214,246,.41);
  box-shadow: 0 16px 40px rgba(4,15,32,.33);
}
[data-testid="stMetric"]:after {
  content: '';
  position:absolute; height: 4px; width: 45px; left: 20px; bottom: 0;
  background: linear-gradient(90deg,#39D3F4,#37D6B4);
  border-radius: 8px 8px 0 0;
}
[data-testid="stMetricLabel"] {color:#AFC0D6 !important; font-weight: 600 !important;}
[data-testid="stMetricValue"] {
  color:#F5FBFF !important;
  font-family:'Space Grotesk', sans-serif;
  letter-spacing:-.045em;
  font-weight:700;
}
[data-testid="stMetricDelta"] {font-weight:700;}
h1,h2,h3,[data-testid="stHeadingWithActionElements"] {
  font-family:'Space Grotesk',system-ui,sans-serif;
  letter-spacing:-.035em;
}
h2 {font-size:1.65rem !important; margin-top:.6rem !important;}
h3 {font-size:1.19rem !important;}
[data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"] {
  border-color:var(--rr-border);
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {
  background:linear-gradient(100deg,#32CCEF 0%,#32D9B9 100%) !important;
  border:0 !important; color:#061522 !important;
  font-weight:800 !important;
  box-shadow:0 8px 24px rgba(36,197,219,.18);
}
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: 12px !important;
  font-weight: 700;
  padding: .48rem .95rem;
  transition: all .18s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  transform:translateY(-2px);
  border-color:rgba(65,214,246,.55) !important;
}
[data-testid="stTabs"] [data-baseweb="tab-list"] {gap:.35rem; border-bottom-color:rgba(132,170,207,.15);}
[data-testid="stTabs"] [data-baseweb="tab"] {
  border-radius:11px 11px 0 0;
  font-weight:700;
  padding:.62rem 1rem;
}
[data-testid="stFileUploader"] {
  background:linear-gradient(140deg,rgba(17,35,56,.9),rgba(13,31,49,.75));
  border:1px solid var(--rr-border);
  border-radius:17px;
  padding:.5rem;
}
[data-testid="stDataFrame"], [data-testid="stTable"] {
  border:1px solid var(--rr-border);
  border-radius:14px;
  overflow:hidden;
}
[data-testid="stPlotlyChart"], [data-testid="stVegaLiteChart"] {
  border-radius:17px;
  overflow:hidden;
}
[data-baseweb="select"] > div, [data-baseweb="input"] > div {
  border-radius:10px !important;
}
[data-testid="stAlert"] {border-radius:13px; border-width:1px;}
[data-testid="stExpander"] {border:1px solid var(--rr-border);border-radius:13px;}
[data-testid="stCaptionContainer"] {color:var(--rr-muted) !important;}
iframe[title*="streamlit"] {border-radius:18px;}
.rr-hero {
  position:relative;
  overflow:hidden;
  border:1px solid rgba(87,188,223,.24);
  border-radius:26px;
  background:linear-gradient(114deg,#172C46 0%,#0E2840 48%,#103F49 100%);
  padding:36px 43px;
  margin:0 0 28px;
  box-shadow:0 20px 55px rgba(2,9,20,.25);
  min-height:185px;
}
.rr-hero:before {
  content:''; position:absolute; width:440px; height:440px; border-radius:50%;
  right:-120px; top:-255px; border:1px solid rgba(145,229,245,.25);
  box-shadow:0 0 0 35px rgba(109,233,246,.035),0 0 0 88px rgba(109,233,246,.025),0 0 0 150px rgba(109,233,246,.018);
}
.rr-hero:after {
  content:''; position:absolute; width:7px;height:7px;right:200px;top:76px;
  border-radius:50%;background:#50E3EA;box-shadow:115px 45px 0 #F4C66A, -50px 86px 0 #56CBFF, 210px 72px 0 #66F1C9;
}
.rr-hero h1 {font-family:'Space Grotesk',sans-serif;font-size:clamp(2.1rem,3.8vw,3.25rem);
  line-height:1.06;color:#F8FCFF;margin:8px 0 11px;letter-spacing:-.055em;font-weight:700;max-width:810px;}
.rr-hero h1 em {font-style:normal;color:#51E4DB;}
.rr-hero p {font-size:1rem;color:#C6D8EB;margin:0;line-height:1.55;max-width:780px;}
.rr-eyebrow {color:#84E6EA !important;font-weight:800;font-size:.73rem !important;letter-spacing:.19em !important;text-transform:uppercase;}
.rr-pulse {display:inline-block;width:8px;height:8px;background:#56E9BA;border-radius:50%;box-shadow:0 0 0 5px rgba(86,233,186,.12);margin-right:10px;vertical-align:middle;}
.rr-tags {display:flex;gap:9px;flex-wrap:wrap;margin-top:21px;}
.rr-tag {font-size:.72rem;font-weight:700;letter-spacing:.02em;padding:6px 10px;border-radius:100px;
  border:1px solid rgba(171,225,240,.18);background:rgba(9,32,51,.55);color:#D5EFF8;}
.rr-section-head {display:flex;align-items:center;gap:10px;margin:9px 0 15px;
  font-size:.74rem;color:#85A9C7;text-transform:uppercase;letter-spacing:.17em;font-weight:800;}
.rr-section-head:before {content:'';background:linear-gradient(180deg,#43DEF4,#2ADBBF);width:4px;height:22px;border-radius:4px;}
.rr-sidebar-brand {padding:7px 0 7px;}
.rr-brand-logo {display:inline-flex;width:42px;height:42px;align-items:center;justify-content:center;
  font-size:24px;color:#051D2A;background:linear-gradient(145deg,#64E3F8,#26D7B5);
  border-radius:13px;box-shadow:0 7px 24px rgba(27,211,219,.16);vertical-align:middle;margin-right:10px;}
.rr-brand-word {font-family:'Space Grotesk';color:#F5FBFF;font-size:1.4rem;font-weight:700;letter-spacing:-.05em;}
.rr-brand-sub {font-size:.69rem;color:#8DAEC9;letter-spacing:.16em;text-transform:uppercase;margin:10px 0 5px;}
.rr-profile {display:flex;align-items:center;gap:11px;border:1px solid rgba(146,187,214,.16);
  border-radius:14px;background:rgba(31,61,79,.31);padding:12px 14px;margin:8px 0 15px;}
.rr-avatar {border:1px solid rgba(109,233,205,.34);border-radius:11px;width:34px;height:34px;
  display:inline-flex;align-items:center;justify-content:center;color:#4DE3D3;background:rgba(32,197,188,.13);font-weight:900;}
.rr-profile strong {display:block;color:#EDF8FF;font-size:.87rem;}
.rr-profile small {display:block;color:#83A9C7;font-size:.7rem;margin-top:1px;}
.rr-data-card {border-radius:13px;border:1px solid rgba(122,170,197,.18);
  background:rgba(46,99,121,.12);padding:13px;margin:9px 0 10px;}
.rr-data-card strong {color:#E2F7FF;display:block;font-size:.82rem;margin-bottom:4px;}
.rr-data-card small {color:#97B8CA;font-size:.72rem;line-height:1.5;}
.rr-model-card {border:1px solid rgba(150,191,217,.18);border-radius:16px;
  padding:20px 21px;background:linear-gradient(135deg,#14263E,#0B192B);
  box-shadow:0 8px 20px rgba(0,0,0,.12); min-height:122px;}
.rr-model-card .rr-icon {font-size:1.35rem;display:block;margin-bottom:10px;}
.rr-model-card h4 {font-family:'Space Grotesk';font-size:1.02rem;margin:0 0 4px;color:#F7FBFF;}
.rr-model-card p {color:#9CB8D0;font-size:.77rem;line-height:1.55;margin:0;}
.rr-insight {background:linear-gradient(100deg,rgba(18,59,71,.85),rgba(17,38,58,.75));
  border:1px solid rgba(73,219,201,.22);border-radius:16px;padding:18px 20px;margin:16px 0 20px;}
.rr-insight strong{color:#65E5D5;font-size:.9rem;}
.rr-insight p{color:#B5CBDC;margin:5px 0 0;font-size:.86rem;line-height:1.6;}
.rr-step {display:inline-block;border-radius:100px;background:rgba(63,213,225,.1);border:1px solid rgba(63,213,225,.2);
  color:#B7F4F3;font-size:.74rem;font-weight:700;padding:6px 12px;margin-right:8px;margin-bottom:8px;}
.rr-footer {border-top:1px solid rgba(137,177,216,.14);padding:20px 0 8px;
  color:#85A2BA;font-size:.78rem;display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;}
.rr-login-shell {max-width:580px;margin:28px auto 0;}
.rr-login-title {text-align:center;font-family:'Space Grotesk';font-size:2.3rem;font-weight:700;letter-spacing:-.05em;color:#F3FBFF;margin:12px 0 7px;}
.rr-login-copy {text-align:center;color:#B3C9DD;margin-bottom:22px;}
.rr-login-note {text-align:center;margin-top:21px;color:#86A9C3;font-size:.8rem;}
@media(max-width:800px) {
  .block-container{padding:1.05rem .85rem 3rem !important;}
  .rr-hero {padding:26px 22px;min-height:unset;border-radius:18px;}
  .rr-hero h1{font-size:2rem;}
  .rr-hero:after{display:none;}
  [data-testid="stMetric"]{min-height:98px;padding:14px 13px;}
}
@media(prefers-reduced-motion:reduce) {
  *,*:before,*:after{transition-duration:.01ms!important;animation-duration:.01ms!important;}
}
</style>
""", unsafe_allow_html=True)


EMBEDDED_CSS = '@import url(\'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap\');\n\n/* ===== Design tokens ===== */\n:root{\n  --bg:#0A1224; --card:rgba(20,33,58,.72); --line:rgba(125,165,225,.16); --line-strong:rgba(125,165,225,.32);\n  --text:#E6EDF8; --muted:#94A3B8;\n  --cyan:#22D3EE; --teal:#2DD4BF; --purple:#A78BFA; --violet:#8B5CF6; --amber:#FBBF24; --rose:#FB7185; --green:#34D399;\n  --radius:18px;\n}\n\n/* ===== Base ===== */\nhtml, body, .stApp, [data-testid="stAppViewContainer"]{font-family:\'Inter\',system-ui,-apple-system,\'Segoe UI\',Roboto,sans-serif;color:var(--text);}\n.stApp{\n  background:\n    radial-gradient(1100px 560px at 88% -8%, rgba(139,92,246,.20), transparent 60%),\n    radial-gradient(900px 520px at -8% 8%, rgba(34,211,238,.15), transparent 55%),\n    radial-gradient(800px 500px at 50% 110%, rgba(45,212,191,.08), transparent 60%),\n    #0A1224;\n}\nheader[data-testid="stHeader"]{background:transparent;}\n#MainMenu, footer, [data-testid="stAppDeployButton"]{visibility:hidden;}\n.block-container{padding:2rem 2.4rem 3rem; max-width:1500px;}\nh1,h2,h3,h4{font-family:\'Space Grotesk\',\'Inter\',sans-serif; letter-spacing:-.01em; color:#fff;}\n[data-testid="stCaptionContainer"], .stCaption{color:var(--muted);}\nhr{border-color:var(--line)!important;}\n::-webkit-scrollbar{width:10px;height:10px;} ::-webkit-scrollbar-thumb{background:rgba(125,165,225,.25);border-radius:10px;} ::-webkit-scrollbar-track{background:transparent;}\n\n/* ===== Animations ===== */\n@keyframes fadeUp{from{opacity:0;transform:translateY(12px);}to{opacity:1;transform:none;}}\n@keyframes sweep{0%{background-position:0% 0;}100%{background-position:200% 0;}}\n@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(52,211,153,.55);}70%{box-shadow:0 0 0 8px rgba(52,211,153,0);}100%{box-shadow:0 0 0 0 rgba(52,211,153,0);}}\n@keyframes dash{to{stroke-dashoffset:-400;}}\n@keyframes float{0%,100%{transform:translateY(0);}50%{transform:translateY(-6px);}}\n\n/* ===== Page header (hero) ===== */\n.page-hero{\n  position:relative; overflow:hidden; display:flex; justify-content:space-between; align-items:flex-end; gap:24px; flex-wrap:wrap;\n  padding:30px 34px; margin-bottom:26px; border-radius:22px; border:1px solid var(--line-strong);\n  background:linear-gradient(120deg,rgba(21,38,70,.95),rgba(14,45,70,.85) 55%,rgba(52,32,96,.8));\n  box-shadow:0 24px 60px -30px rgba(34,211,238,.4); animation:fadeUp .6s ease both;\n}\n.page-hero::before{content:"";position:absolute;top:-45%;right:-6%;width:420px;height:420px;background:radial-gradient(circle,rgba(139,92,246,.38),transparent 65%);pointer-events:none;}\n.page-hero::after{content:"";position:absolute;left:0;bottom:0;height:3px;width:100%;background:linear-gradient(90deg,transparent,var(--cyan),var(--violet),transparent);background-size:200% 100%;animation:sweep 6s linear infinite;}\n.hero-text,.hero-badges{position:relative;z-index:1;}\n.eyebrow{font-size:.74rem;letter-spacing:.16em;text-transform:uppercase;color:var(--cyan);font-weight:600;}\n.hero-title{font-family:\'Space Grotesk\',sans-serif;font-size:2.2rem;font-weight:700;line-height:1.15;margin:6px 0 8px;background:linear-gradient(90deg,#fff,#A5F3FC 60%,#C4B5FD);-webkit-background-clip:text;background-clip:text;color:transparent;}\n.hero-sub{color:#B7C5DB;max-width:660px;font-size:.98rem;}\n.hero-badges{display:flex;gap:8px;flex-wrap:wrap;}\n\n/* ===== Section titles ===== */\n.section{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:28px 0 12px;}\n.section-title{font-family:\'Space Grotesk\',sans-serif;font-size:1.28rem;font-weight:600;color:#fff;display:flex;align-items:center;gap:10px;}\n.section-title::before{content:"";width:4px;height:20px;border-radius:4px;background:linear-gradient(var(--cyan),var(--violet));}\n.section-sub{color:var(--muted);font-size:.86rem;margin:3px 0 0 14px;}\n.section-badges{display:flex;gap:8px;flex-wrap:wrap;}\n\n/* ===== Badges (estimated vs scheduled vs real-time) ===== */\n.badge{display:inline-flex;align-items:center;gap:7px;padding:5px 11px;border-radius:999px;font-size:.72rem;font-weight:600;letter-spacing:.02em;border:1px solid;white-space:nowrap;}\n.badge::before{content:none;display:none;}\n.b-cyan{color:#67E8F9;background:rgba(34,211,238,.10);border-color:rgba(34,211,238,.38);}\n.b-teal{color:#5EEAD4;background:rgba(45,212,191,.10);border-color:rgba(45,212,191,.38);}\n.b-purple{color:#C4B5FD;background:rgba(139,92,246,.14);border-color:rgba(167,139,250,.42);}\n.b-amber{color:#FCD34D;background:rgba(251,191,36,.10);border-color:rgba(251,191,36,.40);}\n.b-green{color:#6EE7B7;background:rgba(52,211,153,.10);border-color:rgba(52,211,153,.40);}\n.b-rose{color:#FDA4AF;background:rgba(251,113,133,.10);border-color:rgba(251,113,133,.40);}\n.b-slate{color:#A8B6CC;background:rgba(148,163,184,.10);border-color:rgba(148,163,184,.30);}\n\n/* ===== KPI cards ===== */\n.kpi-grid{display:grid;gap:16px;margin:6px 0 20px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));}\n.kpi{--a:#22D3EE;position:relative;overflow:hidden;padding:18px 20px 16px;border-radius:var(--radius);background:var(--card);border:1px solid var(--line);backdrop-filter:blur(8px);transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease;animation:fadeUp .55s ease both;}\n.kpi::before{content:"";position:absolute;top:0;left:0;right:0;height:2px;background:linear-gradient(90deg,var(--a),transparent);}\n.kpi:hover{transform:translateY(-4px);border-color:var(--a);box-shadow:0 20px 44px -24px var(--a);}\n.a-cyan{--a:#22D3EE;} .a-teal{--a:#2DD4BF;} .a-purple{--a:#A78BFA;} .a-amber{--a:#FBBF24;} .a-rose{--a:#FB7185;} .a-green{--a:#34D399;} .a-blue{--a:#38BDF8;}\n.kpi-top{display:flex;justify-content:space-between;align-items:center;gap:10px;}\n.kpi-label{font-size:.74rem;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;font-weight:600;}\n.kpi-icon{width:38px;height:38px;flex:none;display:grid;place-items:center;border-radius:12px;color:var(--a);background:rgba(34,211,238,.12);background:color-mix(in srgb,var(--a) 14%,transparent);}\n.kpi-value{font-family:\'Space Grotesk\',sans-serif;font-size:2rem;font-weight:700;color:#fff;margin:10px 0 2px;line-height:1.1;}\n.kpi-foot{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:10px;}\n.kpi-note{font-size:.78rem;color:var(--muted);}\n\n/* ===== Callouts ===== */\n.callout{display:flex;gap:14px;align-items:flex-start;padding:14px 18px;border-radius:14px;border:1px solid;margin:10px 0 16px;font-size:.92rem;line-height:1.55;animation:fadeUp .5s ease both;}\n.callout svg{flex:none;margin-top:2px;}\n.c-info{background:rgba(34,211,238,.07);border-color:rgba(34,211,238,.32);color:#CFFAFE;}\n.c-warn{background:rgba(251,191,36,.07);border-color:rgba(251,191,36,.34);color:#FEF3C7;}\n.c-ok{background:rgba(52,211,153,.07);border-color:rgba(52,211,153,.34);color:#D1FAE5;}\n.c-error{background:rgba(251,113,133,.08);border-color:rgba(251,113,133,.36);color:#FFE4E6;}\n.callout b{color:#fff;}\n\n/* ===== Glass panels (st.container with key="panel_...") ===== */\n[class*="st-key-panel_"]{padding:1.15rem 1.3rem;border:1px solid var(--line);border-radius:var(--radius);background:var(--card);backdrop-filter:blur(8px);margin-bottom:.6rem;animation:fadeUp .55s ease both;}\n[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"]{gap:.9rem;}\n\n/* ===== Upload steps and file chips ===== */\n.steps{display:flex;gap:12px;margin-bottom:20px;flex-wrap:wrap;}\n.step{flex:1;min-width:170px;display:flex;align-items:center;gap:12px;padding:12px 16px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--muted);font-weight:600;font-size:.9rem;transition:all .25s ease;}\n.step-num{width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-weight:700;border:1px solid var(--line-strong);flex:none;}\n.step.done{color:#fff;border-color:rgba(34,211,238,.38);}\n.step.done .step-num{background:linear-gradient(135deg,#06B6D4,#8B5CF6);border:none;color:#fff;}\n.chip-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-bottom:12px;}\n.chip{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:14px;border:1px solid var(--line);background:rgba(10,18,36,.5);transition:transform .2s ease;}\n.chip:hover{transform:translateY(-2px);}\n.chip-ico{width:34px;height:34px;display:grid;place-items:center;border-radius:10px;flex:none;}\n.chip-ok{border-color:rgba(52,211,153,.4);} .chip-ok .chip-ico{color:var(--green);background:rgba(52,211,153,.12);}\n.chip-miss{border-color:rgba(251,191,36,.4);} .chip-miss .chip-ico{color:var(--amber);background:rgba(251,191,36,.12);}\n.chip-name{font-weight:600;color:#fff;font-size:.9rem;word-break:break-all;} .chip-state{font-size:.76rem;color:var(--muted);}\n\n/* ===== Model cards and data-trust legend ===== */\n.model-grid,.trust-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:16px;margin-bottom:10px;}\n.model-card{padding:18px 20px;border-radius:var(--radius);border:1px solid var(--line);background:var(--card);transition:transform .25s ease,border-color .25s ease;animation:fadeUp .55s ease both;}\n.model-card:hover{transform:translateY(-4px);border-color:var(--line-strong);}\n.model-card.featured{border-color:rgba(167,139,250,.6);box-shadow:0 0 0 1px rgba(167,139,250,.2),0 22px 44px -26px rgba(139,92,246,.7);}\n.model-ico{width:40px;height:40px;display:grid;place-items:center;border-radius:12px;margin-bottom:12px;color:var(--cyan);background:rgba(34,211,238,.12);}\n.model-card.featured .model-ico{color:var(--purple);background:rgba(139,92,246,.18);}\n.model-name{font-family:\'Space Grotesk\',sans-serif;font-weight:600;font-size:1.08rem;color:#fff;} .model-role{color:var(--muted);font-size:.86rem;margin-top:2px;}\n.trust-item{padding:14px 16px;border-radius:14px;border:1px solid var(--line);background:rgba(10,18,36,.5);}\n.trust-item p{margin:10px 0 0;color:#B6C3D8;font-size:.86rem;line-height:1.5;}\n\n/* ===== Map ===== */\n.map-head{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:12px;}\n.map-title{color:#fff;font-weight:600;font-family:\'Space Grotesk\',sans-serif;font-size:1.15rem;} .map-sub{color:var(--muted);font-size:.84rem;margin-top:2px;}\n.legend{display:flex;gap:18px;flex-wrap:wrap;margin:4px 0 10px;}\n.legend span{display:inline-flex;align-items:center;gap:8px;font-size:.82rem;color:#CBD5E1;}\n.legend i{width:11px;height:11px;border-radius:50%;display:inline-block;}\niframe{border-radius:14px;border:1px solid var(--line)!important;}\n\n/* ===== Sidebar ===== */\n[data-testid="stSidebar"]{background:linear-gradient(180deg,#0B152B 0%,#09111F 100%);border-right:1px solid var(--line);}\n.sb-brand{display:flex;align-items:center;gap:12px;padding:6px 4px 14px;}\n.sb-logo{width:42px;height:42px;flex:none;border-radius:13px;display:grid;place-items:center;color:#fff;background:linear-gradient(135deg,#06B6D4,#8B5CF6);box-shadow:0 12px 26px -12px rgba(34,211,238,.9);}\n.sb-name{font-family:\'Space Grotesk\',sans-serif;font-weight:700;color:#fff;font-size:1.12rem;line-height:1.1;} .sb-tag{font-size:.72rem;color:var(--muted);margin-top:2px;}\n.sb-label{font-size:.66rem;letter-spacing:.18em;color:#6F819C;margin:20px 6px 8px;font-weight:600;}\n.sb-card{padding:12px 14px;border-radius:14px;border:1px solid var(--line);background:rgba(20,33,58,.6);font-size:.8rem;color:#B6C3D8;line-height:1.5;}\n.sb-card b{color:#fff;display:flex;align-items:center;gap:9px;margin-bottom:4px;font-size:.88rem;}\n.dot{width:8px;height:8px;border-radius:50%;background:var(--green);animation:pulse 2s infinite;display:inline-block;}\n.sb-trust{display:flex;flex-direction:column;gap:6px;align-items:flex-start;}\n.sb-trust .badge{font-size:.68rem;padding:4px 10px;}\n.sb-user{display:flex;gap:12px;align-items:center;padding:12px 14px;border-radius:14px;border:1px solid var(--line);background:rgba(20,33,58,.6);margin:18px 0 10px;}\n.avatar{width:38px;height:38px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#fff;background:linear-gradient(135deg,#8B5CF6,#06B6D4);flex:none;}\n.sb-user-name{color:#fff;font-weight:600;font-size:.9rem;} .sb-user-role{color:var(--muted);font-size:.74rem;}\n\n/* sidebar navigation (the st.radio) */\n[data-testid="stSidebar"] [role="radiogroup"]{gap:4px;}\n[data-testid="stSidebar"] [role="radiogroup"] label{display:flex;align-items:center;gap:12px;width:100%;padding:11px 14px;border-radius:12px;border:1px solid transparent;color:#A9B7CD;cursor:pointer;transition:all .2s ease;}\n[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(34,211,238,.07);color:#fff;transform:translateX(3px);}\n[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,rgba(34,211,238,.17),rgba(139,92,246,.13));border-color:rgba(34,211,238,.36);color:#fff;box-shadow:inset 3px 0 0 var(--cyan);}\n[data-testid="stSidebar"] [role="radiogroup"] label[data-baseweb="radio"] > div:first-child{display:none;}\n[data-testid="stSidebar"] [role="radiogroup"] label p{font-weight:500;font-size:.92rem;}\n[data-testid="stSidebar"] [role="radiogroup"] label::before{content:"";width:18px;height:18px;flex:none;background-color:currentColor;-webkit-mask:var(--ico) center/contain no-repeat;mask:var(--ico) center/contain no-repeat;}\n[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(1){--ico:url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'black\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'><rect x=\'3\' y=\'3\' width=\'7\' height=\'9\' rx=\'1\'/><rect x=\'14\' y=\'3\' width=\'7\' height=\'5\' rx=\'1\'/><rect x=\'14\' y=\'12\' width=\'7\' height=\'9\' rx=\'1\'/><rect x=\'3\' y=\'16\' width=\'7\' height=\'5\' rx=\'1\'/></svg>");}\n[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(2){--ico:url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'black\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'><path d=\'M12 16V4M7 9l5-5 5 5\'/><path d=\'M4 16v3a2 2 0 002 2h12a2 2 0 002-2v-3\'/></svg>");}\n[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(3){--ico:url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'black\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'><path d=\'M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 0116 0z\'/><circle cx=\'12\' cy=\'10\' r=\'3\'/></svg>");}\n[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(4){--ico:url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'black\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'><rect x=\'4\' y=\'4\' width=\'16\' height=\'16\' rx=\'2\'/><rect x=\'9\' y=\'9\' width=\'6\' height=\'6\'/><path d=\'M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3\'/></svg>");}\n[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(5){--ico:url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'black\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'><path d=\'M9 18h6M10 21h4M12 3a6 6 0 00-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0012 3z\'/></svg>");}\n[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(6){--ico:url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'black\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'><path d=\'M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6\'/></svg>");}\n\n/* ===== Main-area radio (map colour mode) as a segmented control ===== */\n[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"]{background:rgba(10,18,36,.6);border:1px solid var(--line);border-radius:12px;padding:4px;gap:4px;display:inline-flex;}\n[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"] label{padding:7px 16px;border-radius:9px;color:#9FB0C8;transition:all .2s ease;cursor:pointer;}\n[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked){background:linear-gradient(135deg,rgba(34,211,238,.28),rgba(139,92,246,.28));color:#fff;}\n[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"] label[data-baseweb="radio"] > div:first-child{display:none;}\n\n/* ===== Buttons ===== */\n.stButton > button, [data-testid="stDownloadButton"] > button, [data-testid="stFormSubmitButton"] > button{border-radius:12px;font-weight:600;border:1px solid var(--line-strong);background:rgba(20,33,58,.85);color:var(--text);padding:.55rem 1.1rem;transition:all .2s ease;}\n.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover, [data-testid="stFormSubmitButton"] > button:hover{border-color:var(--cyan);color:#fff;transform:translateY(-1px);box-shadow:0 10px 26px -10px rgba(34,211,238,.55);}\nbutton[kind="primary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(135deg,#06B6D4,#8B5CF6)!important;border:none!important;color:#fff!important;box-shadow:0 12px 28px -12px rgba(139,92,246,.8);}\nbutton[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover{filter:brightness(1.1);box-shadow:0 16px 34px -12px rgba(34,211,238,.75);}\nbutton:disabled{opacity:.45!important;}\n\n/* ===== Inputs, selects, labels ===== */\n[data-testid="stWidgetLabel"] p{color:#B6C3D8;font-weight:500;font-size:.84rem;}\n[data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="base-input"]{background:rgba(10,18,36,.7)!important;border-color:var(--line)!important;border-radius:12px!important;transition:border-color .2s ease;}\n[data-baseweb="select"] > div:hover, [data-baseweb="input"] > div:hover{border-color:var(--line-strong)!important;}\n[data-baseweb="input"]:focus-within > div, [data-baseweb="select"]:focus-within > div{border-color:var(--cyan)!important;}\n[data-testid="stFileUploaderDropzone"]{background:rgba(10,18,36,.55);border:1.5px dashed rgba(34,211,238,.4);border-radius:16px;transition:all .25s ease;}\n[data-testid="stFileUploaderDropzone"]:hover{border-color:var(--cyan);background:rgba(34,211,238,.06);}\n[data-testid="stForm"]{border:1px solid var(--line);border-radius:18px;background:var(--card);padding:1.4rem 1.4rem .8rem;}\n\n/* ===== Tabs, expanders, alerts, tables ===== */\n[data-baseweb="tab-list"]{gap:6px;border-bottom:1px solid var(--line);}\nbutton[data-baseweb="tab"]{background:transparent;color:#94A3B8;font-weight:600;padding:10px 18px;border-radius:10px 10px 0 0;transition:color .2s ease;}\nbutton[data-baseweb="tab"]:hover{color:#fff;}\nbutton[data-baseweb="tab"][aria-selected="true"]{color:#fff;}\n[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,var(--cyan),var(--violet))!important;height:3px!important;border-radius:3px;}\n[data-baseweb="tab-border"]{background:transparent!important;}\n[data-testid="stExpander"]{border:1px solid var(--line);border-radius:14px;background:rgba(20,33,58,.45);}\n[data-testid="stExpander"] details{border:none;}\n[data-testid="stAlert"]{border-radius:14px;border:1px solid var(--line);}\n[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden;}\n[data-testid="stMetric"]{background:var(--card);border:1px solid var(--line);padding:16px;border-radius:14px;}\n[data-testid="stMetricValue"]{color:var(--cyan);}\n\n/* ===== Login page ===== */\n.login-brand{position:relative;overflow:hidden;min-height:600px;display:flex;flex-direction:column;justify-content:space-between;gap:28px;padding:40px;border-radius:26px;border:1px solid var(--line-strong);background:linear-gradient(145deg,rgba(21,38,70,.96),rgba(12,48,72,.88) 50%,rgba(60,36,110,.88));box-shadow:0 30px 70px -34px rgba(34,211,238,.45);animation:fadeUp .7s ease both;}\n.login-brand::before{content:"";position:absolute;top:-30%;right:-20%;width:480px;height:480px;background:radial-gradient(circle,rgba(139,92,246,.4),transparent 65%);pointer-events:none;}\n.login-brand > *{position:relative;z-index:1;}\n.lb-top{display:flex;align-items:center;gap:12px;}\n.lb-title{font-family:\'Space Grotesk\',sans-serif;font-size:2.7rem;font-weight:700;line-height:1.1;margin:10px 0 14px;background:linear-gradient(90deg,#fff,#A5F3FC 55%,#C4B5FD);-webkit-background-clip:text;background-clip:text;color:transparent;}\n.lb-text{color:#B7C5DB;max-width:480px;line-height:1.6;}\n.lb-features{display:flex;flex-direction:column;gap:14px;margin-top:26px;}\n.lb-feature{display:flex;align-items:center;gap:14px;}\n.lb-ico{width:40px;height:40px;flex:none;display:grid;place-items:center;border-radius:12px;color:var(--cyan);background:rgba(34,211,238,.12);border:1px solid rgba(34,211,238,.25);}\n.lb-feature b{display:block;color:#fff;font-size:.95rem;} .lb-feature span{color:var(--muted);font-size:.84rem;}\n.route-art{width:100%;height:auto;opacity:.9;animation:float 6s ease-in-out infinite;}\n.route-art path{stroke-dasharray:7 9;animation:dash 22s linear infinite;}\n.login-head{margin:70px 0 18px;}\n.login-title{font-family:\'Space Grotesk\',sans-serif;font-size:2rem;font-weight:700;color:#fff;margin:6px 0 4px;} .login-sub{color:var(--muted);font-size:.92rem;}\n\n/* ===== Responsive ===== */\n@media (max-width:1000px){\n  .kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))!important;}\n  .block-container{padding:1.4rem 1.1rem 2.5rem;}\n  .hero-title{font-size:1.7rem;} .login-brand{min-height:auto;} .login-head{margin-top:20px;}\n}\n@media (max-width:600px){ .kpi-grid{grid-template-columns:1fr!important;} .page-hero{padding:22px 20px;} }\n@media (prefers-reduced-motion:reduce){ *{animation:none!important;transition:none!important;} }\n\n/* ================= V2 "Metro Control Room" layer (overrides everything above) ================= */\n.stApp{isolation:isolate;}\n.stApp::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background-image:radial-gradient(rgba(125,165,225,.16) 1px,transparent 1.2px);background-size:30px 30px;-webkit-mask-image:radial-gradient(ellipse at 50% 15%,#000 15%,transparent 75%);mask-image:radial-gradient(ellipse at 50% 15%,#000 15%,transparent 75%);}\n.stApp::after{content:"";position:fixed;inset:-20%;z-index:-1;pointer-events:none;filter:blur(40px);background:radial-gradient(38% 34% at 18% 22%,rgba(34,211,238,.20),transparent 70%),radial-gradient(34% 40% at 82% 18%,rgba(139,92,246,.26),transparent 70%),radial-gradient(40% 40% at 62% 92%,rgba(45,212,191,.15),transparent 70%);animation:drift 26s ease-in-out infinite alternate;}\n@keyframes drift{to{transform:translate3d(-4%,3%,0) scale(1.1);}}\n@keyframes stnpulse{0%,100%{stroke-width:3;opacity:1;}50%{stroke-width:5.5;opacity:.7;}}\n@keyframes shimmer{0%{background-position:0% 50%;}100%{background-position:200% 50%;}}\n\n/* glass cards with glowing edges */\n.kpi,.model-card,.trust-item,.chip,.step,[class*="st-key-panel_"]{background:linear-gradient(160deg,rgba(26,43,78,.72),rgba(11,20,42,.66));border:1px solid rgba(125,165,225,.2);box-shadow:inset 0 1px 0 rgba(255,255,255,.07),0 28px 56px -34px rgba(0,0,0,.9);}\n[class*="st-key-panel_"]{border-radius:22px;padding:1.3rem 1.5rem;}\n[class*="st-key-panel_"]:hover{border-color:rgba(34,211,238,.35);}\n\n/* KPI: orb glow, gradient numbers, station track, hover shine */\n.kpi{padding:20px 22px 16px;border-radius:22px;}\n.kpi::before{height:3px;background:linear-gradient(90deg,var(--a),transparent 80%);}\n.kpi::after{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(115deg,transparent 38%,rgba(255,255,255,.09) 50%,transparent 62%);transform:translateX(-130%);transition:transform .9s ease;}\n.kpi:hover::after{transform:translateX(130%);}\n.kpi:hover{transform:translateY(-6px) scale(1.01);box-shadow:0 30px 60px -28px var(--a),inset 0 1px 0 rgba(255,255,255,.1);}\n.kpi-orb{position:absolute;top:-34px;right:-34px;width:120px;height:120px;border-radius:50%;background:radial-gradient(circle,var(--a),transparent 70%);opacity:.26;filter:blur(8px);pointer-events:none;}\n.kpi-value{font-size:2.35rem;letter-spacing:-.02em;background:linear-gradient(180deg,#fff 35%,#9FE9FA);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent;}\n.kpi-icon{box-shadow:0 0 22px -4px var(--a);border:1px solid rgba(255,255,255,.08);}\n.kpi-track{height:10px;margin-top:14px;opacity:.55;background:radial-gradient(circle,var(--a) 3px,transparent 4px) 0 50%/64px 10px repeat-x,linear-gradient(var(--a),var(--a)) 0 50%/100% 2px no-repeat;-webkit-mask-image:linear-gradient(90deg,#000 40%,transparent);mask-image:linear-gradient(90deg,#000 40%,transparent);}\n\n/* hero: animated route lines with pulsing stations */\n.page-hero{padding:38px 40px;border-radius:26px;min-height:170px;background:linear-gradient(120deg,rgba(18,34,66,.92),rgba(10,40,66,.82) 50%,rgba(50,30,96,.82));box-shadow:0 30px 70px -34px rgba(34,211,238,.5),inset 0 1px 0 rgba(255,255,255,.08);}\n.hero-art{position:absolute;right:0;top:0;height:100%;width:52%;pointer-events:none;opacity:.95;-webkit-mask-image:linear-gradient(90deg,transparent,#000 45%);mask-image:linear-gradient(90deg,transparent,#000 45%);}\n.hero-art .flow{stroke-dasharray:9 11;animation:dash 26s linear infinite;filter:drop-shadow(0 0 6px rgba(34,211,238,.8));}\n.hero-art .slow{animation-duration:42s;filter:drop-shadow(0 0 6px rgba(167,139,250,.8));}\n.hero-art .stn{animation:stnpulse 3.2s ease-in-out infinite;}\n.hero-title{font-size:2.7rem;letter-spacing:-.025em;filter:drop-shadow(0 0 24px rgba(34,211,238,.25));}\n.eyebrow{display:inline-block;padding:4px 12px;border-radius:999px;background:rgba(34,211,238,.1);border:1px solid rgba(34,211,238,.3);}\n.hero-badges{align-self:flex-end;}\n\n/* section titles become stations on a line */\n.section{margin:36px 0 14px;}\n.section > div:first-child{flex:1;min-width:240px;}\n.section-title{font-size:1.35rem;}\n.section-title::before{width:12px;height:12px;border-radius:50%;background:#0A1224;border:3px solid var(--cyan);box-shadow:0 0 0 4px rgba(34,211,238,.15),0 0 16px rgba(34,211,238,.9);}\n.section-title::after{content:"";flex:1;height:1px;margin-left:10px;background:linear-gradient(90deg,rgba(34,211,238,.55),rgba(139,92,246,.25),transparent);}\n.section-sub{margin-left:22px;}\n\n/* glowing badges */\n.badge{backdrop-filter:blur(6px);box-shadow:0 0 18px -6px currentColor;}\n\n/* sidebar: the navigation is a metro line */\n[data-testid="stSidebar"]{background:linear-gradient(180deg,rgba(11,21,43,.96),rgba(8,14,28,.98));box-shadow:20px 0 60px -30px rgba(34,211,238,.25);}\n[data-testid="stSidebar"] [role="radiogroup"]{position:relative;padding-left:16px;gap:6px;}\n[data-testid="stSidebar"] [role="radiogroup"]::before{content:"";position:absolute;left:6px;top:20px;bottom:20px;width:2px;border-radius:2px;background:linear-gradient(var(--cyan),var(--violet));opacity:.6;}\n[data-testid="stSidebar"] [role="radiogroup"] label{position:relative;}\n[data-testid="stSidebar"] [role="radiogroup"] label::after{content:"";position:absolute;left:-15px;top:50%;width:10px;height:10px;margin-top:-5px;border-radius:50%;background:#0A1224;border:2px solid #4B6286;transition:all .25s ease;}\n[data-testid="stSidebar"] [role="radiogroup"] label:hover::after{border-color:var(--cyan);}\n[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked)::after{background:var(--cyan);border-color:var(--cyan);box-shadow:0 0 0 4px rgba(34,211,238,.2),0 0 16px var(--cyan);}\n[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){box-shadow:0 10px 30px -18px var(--cyan);}\n.sb-logo{animation:float 6s ease-in-out infinite;}\n\n/* buttons: shimmering neon */\nbutton[kind="primary"],[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(110deg,#06B6D4,#8B5CF6,#06B6D4)!important;background-size:200% 100%!important;}\nbutton[kind="primary"]:hover,[data-testid="stBaseButton-primary"]:hover,[data-testid="stBaseButton-primaryFormSubmit"]:hover{animation:shimmer 2.2s linear infinite;}\n.stButton > button,[data-testid="stDownloadButton"] > button{backdrop-filter:blur(6px);}\n\n/* tabs as glowing pills */\nbutton[data-baseweb="tab"][aria-selected="true"]{background:rgba(34,211,238,.1);box-shadow:0 8px 24px -16px var(--cyan);}\n\n/* login: bolder brand panel and glowing form */\n.login-brand{border-radius:30px;min-height:640px;box-shadow:0 40px 90px -40px rgba(34,211,238,.55),inset 0 1px 0 rgba(255,255,255,.08);}\n.lb-title{font-size:3.3rem;letter-spacing:-.03em;filter:drop-shadow(0 0 28px rgba(34,211,238,.3));}\n.route-art path{filter:drop-shadow(0 0 6px rgba(34,211,238,.9));}\n[data-testid="stForm"]{border-radius:22px;box-shadow:0 30px 80px -40px rgba(139,92,246,.8),inset 0 1px 0 rgba(255,255,255,.07);}\n.login-title{font-size:2.3rem;}\n\n@media (max-width:1000px){.hero-art{width:80%;opacity:.5;}.hero-title{font-size:1.9rem;}}\n@media (prefers-reduced-motion:reduce){.stApp::after{animation:none;}}\n'

from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

try:  # Altair is installed together with Streamlit.
    import altair as alt
except Exception:  # pragma: no cover - falls back to Streamlit's own charts
    alt = None


# Same colours the original app used for activity clusters.
ACTIVITY_HEX = {"Low": "#34D399", "Medium": "#38BDF8", "High": "#FB923C"}
STATUS_HEX = {"Balanced": "#34D399", "Overcrowded": "#FB7185"}
PALETTE = ["#22D3EE", "#A78BFA", "#2DD4BF", "#FBBF24", "#FB7185"]

# ------------------------------------------------------------------ icons
ICON_PATHS = {
    "route": '<circle cx="6" cy="19" r="3"/><circle cx="18" cy="5" r="3"/><path d="M9 19h7a4 4 0 000-8H8a4 4 0 010-8h7"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 0116 0z"/><circle cx="12" cy="10" r="3"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
    "users": '<path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75"/>',
    "alert": '<path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "check": '<path d="M22 11.08V12a10 10 0 11-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
    "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "bus": '<rect x="4" y="3" width="16" height="16" rx="3"/><path d="M4 11h16M8 7h8M7.5 15h.01M16.5 15h.01M6 19v2M18 19v2"/>',
    "file": '<path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/>',
    "gauge": '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1117.32 0"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "trend": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
}


def icon(name, size=20):
    inner = ICON_PATHS.get(name, ICON_PATHS["activity"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    )


# ------------------------------------------------------------- basic tools
def _flat(html):
    """Put HTML on one line so Markdown never mistakes it for a code block."""
    return " ".join(line.strip() for line in html.strip().splitlines() if line.strip())


def render(html):
    st.markdown(_flat(html), unsafe_allow_html=True)


def load_css():
    st.markdown("<style>" + EMBEDDED_CSS + "</style>", unsafe_allow_html=True)


def panel(name):
    """A glass-style card container. Falls back to a bordered box on old Streamlit."""
    try:
        return st.container(key=f"panel_{name}")
    except TypeError:
        return st.container(border=True)


# ----------------------------------------------------------------- badges
BADGES = {
    "saved": ("Saved report", "slate"),
}


def badge(kind, label=None):
    text, colour = BADGES.get(kind, (kind, "slate"))
    return f'<span class="badge b-{colour}">{escape(label or text)}</span>'


# ------------------------------------------------------------ page blocks
HERO_ART = (
    '<svg class="hero-art" viewBox="0 0 520 200" preserveAspectRatio="xMaxYMid slice" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path class="flow" d="M0 150 C80 150 100 60 190 70 S320 160 400 100 S480 40 520 50" stroke="#22D3EE" stroke-width="3" stroke-linecap="round"/>'
    '<path class="flow slow" d="M0 112 C90 122 140 172 230 132 S360 40 440 82 S500 122 520 112" stroke="#A78BFA" stroke-width="2.5" stroke-linecap="round" opacity=".75"/>'
    '<circle class="stn" cx="190" cy="70" r="7" stroke="#22D3EE" stroke-width="3" fill="#0A1224"/>'
    '<circle class="stn" cx="400" cy="100" r="7" stroke="#22D3EE" stroke-width="3" fill="#0A1224"/>'
    '<circle class="stn" cx="230" cy="132" r="6" stroke="#A78BFA" stroke-width="3" fill="#0A1224"/>'
    '<circle class="stn" cx="440" cy="82" r="6" stroke="#A78BFA" stroke-width="3" fill="#0A1224"/></svg>'
)

def page_header(eyebrow, title, subtitle, badges=()):
    chips = ""
    render(
        f'<div class="page-hero">{HERO_ART}<div class="hero-text">'
        f'<div class="eyebrow">{escape(eyebrow)}</div>'
        f'<div class="hero-title">{escape(title)}</div>'
        f'<div class="hero-sub">{escape(subtitle)}</div></div>'
        f'<div class="hero-badges">{chips}</div></div>'
    )


def section(title, subtitle=None, badges=()):
    chips = "".join(badge(b) for b in badges)
    sub = f'<div class="section-sub">{escape(subtitle)}</div>' if subtitle else ""
    render(
        f'<div class="section"><div><div class="section-title">{escape(title)}</div>{sub}</div>'
        f'<div class="section-badges">{chips}</div></div>'
    )


def kpi_row(items, cols=None):
    """items: list of dicts with label, value, icon, accent, badge, note."""
    cols = cols or min(len(items), 4)
    cards = []
    for i, it in enumerate(items):
        foot = ""
        if it.get("badge"):
            foot += badge(it["badge"])
        if it.get("note"):
            foot += f'<span class="kpi-note">{escape(it["note"])}</span>'
        foot_html = f'<div class="kpi-foot">{foot}</div>' if foot else ""
        cards.append(
            f'<div class="kpi a-{it.get("accent", "cyan")}" style="animation-delay:{i * 60}ms"><span class="kpi-orb"></span>'
            f'<div class="kpi-top"><span class="kpi-label">{escape(str(it["label"]))}</span>'
            f'<span class="kpi-icon">{icon(it.get("icon", "activity"), 20)}</span></div>'
            f'<div class="kpi-value">{escape(str(it["value"]))}</div>{foot_html}<div class="kpi-track"></div></div>'
        )
    render(
        f'<div class="kpi-grid" style="grid-template-columns:repeat({cols},minmax(0,1fr))">'
        + "".join(cards) + "</div>"
    )


CALLOUT_ICONS = {"info": "info", "warn": "alert", "ok": "check", "error": "alert"}


def callout(text, kind="info", title=None):
    head = f"<b>{escape(title)}</b> " if title else ""
    render(
        f'<div class="callout c-{kind}">{icon(CALLOUT_ICONS.get(kind, "info"), 20)}'
        f"<div>{head}{escape(text)}</div></div>"
    )


def legend(items):
    """items: list of (label, hex colour)."""
    dots = "".join(
        f'<span><i style="background:{c};box-shadow:0 0 10px {c}"></i>{escape(l)}</span>'
        for l, c in items
    )
    render(f'<div class="legend">{dots}</div>')


def map_header(title, subtitle, badges=()):
    chips = "".join(badge(b) for b in badges)
    render(
        f'<div class="map-head"><div><div class="map-title">{escape(title)}</div>'
        f'<div class="map-sub">{escape(subtitle)}</div></div><div class="hero-badges">{chips}</div></div>'
    )


def steps(labels, active):
    """Simple 1-2-3 progress strip. active = number of the current step."""
    parts = []
    for n, label in enumerate(labels, start=1):
        state = "done" if n <= active else ""
        parts.append(
            f'<div class="step {state}"><span class="step-num">{n}</span>{escape(label)}</div>'
        )
    render('<div class="steps">' + "".join(parts) + "</div>")


def chip_grid(items):
    """items: list of (name, ok, status text)."""
    chips = []
    for name, ok, text in items:
        cls, ico = ("chip-ok", "check") if ok else ("chip-miss", "alert")
        chips.append(
            f'<div class="chip {cls}"><span class="chip-ico">{icon(ico, 18)}</span>'
            f'<div><div class="chip-name">{escape(name)}</div>'
            f'<div class="chip-state">{escape(text)}</div></div></div>'
        )
    render('<div class="chip-grid">' + "".join(chips) + "</div>")


def model_cards(models):
    """models: list of (name, role, icon name, featured)."""
    cards = []
    for name, role, ico, featured in models:
        extra = " featured" if featured else ""
        cards.append(
            f'<div class="model-card{extra}"><div class="model-ico">{icon(ico, 22)}</div>'
            f'<div class="model-name">{escape(name)}</div>'
            f'<div class="model-role">{escape(role)}</div></div>'
        )
    render('<div class="model-grid">' + "".join(cards) + "</div>")




# ---------------------------------------------------------------- sidebar
def sidebar_brand():
    render(
        f'<div class="sb-brand"><div class="sb-logo">{icon("bus", 24)}</div>'
        '<div><div class="sb-name">RouteRanker AI</div>'
        '<div class="sb-tag">Transit Intelligence Platform</div></div></div>'
    )


def sidebar_label(text):
    render(f'<div class="sb-label">{escape(text)}</div>')


def sidebar_source(uploaded):
    title = "Processed GTFS upload" if uploaded else "Saved Bengaluru reports"
    render(
        f'<div class="sb-card"><b><span class="dot"></span>{title}</b>'
        "Saved passenger reports use simulated data.</div>"
    )




def sidebar_user():
    email = st.session_state.get("user_email", "User")
    render(
        f'<div class="sb-user"><div class="avatar">{escape(email[:1].upper())}</div>'
        '<div style="min-width:0;overflow-wrap:anywhere">'
        f'<div class="sb-user-name">{escape(email)}</div>'
        '<div class="sb-user-role">Signed in</div></div></div>'
    )


# ------------------------------------------------------------------ login
def login_brand():
    feats = [
        ("layers", "GTFS analytics", "Upload, validate and process transit feeds."),
        ("cpu", "XGBoost predictions", "Route-hour passenger pressure scores."),
        ("zap", "Optimization what-ifs", "Compare service-frequency scenarios."),
    ]
    items = "".join(
        f'<div class="lb-feature"><span class="lb-ico">{icon(i, 20)}</span>'
        f"<div><b>{escape(t)}</b><span>{escape(d)}</span></div></div>"
        for i, t, d in feats
    )
    render(
        '<div class="login-brand">'
        f'<div class="lb-top"><div class="sb-logo">{icon("bus", 24)}</div>'
        '<div><div class="sb-name">RouteRanker AI</div>'
        '<div class="sb-tag">Transit Intelligence Platform</div></div></div>'
        '<div class="lb-body"><div class="eyebrow">AI-powered public transit analytics</div>'
        '<div class="lb-title">Smarter routes.<br>Better journeys.</div>'
        '<div class="lb-text">Analyse GTFS schedules, group routes with K-Means, predict passenger '
        'pressure with XGBoost and test service scenarios in one workspace.</div>'
        f'<div class="lb-features">{items}</div></div>'
        '<svg class="route-art" viewBox="0 0 400 120" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M8 98 C90 98 90 30 170 46 S300 104 392 22" stroke="#22D3EE" stroke-width="2.5" stroke-linecap="round"/>'
        '<circle cx="8" cy="98" r="6" fill="#0A1224" stroke="#22D3EE" stroke-width="2.5"/>'
        '<circle cx="170" cy="46" r="6" fill="#0A1224" stroke="#A78BFA" stroke-width="2.5"/>'
        '<circle cx="392" cy="22" r="6" fill="#0A1224" stroke="#2DD4BF" stroke-width="2.5"/></svg></div>'
    )


def login_head():
    render(
        '<div class="login-head"><div class="eyebrow">Secure access</div>'
        '<div class="login-title">Welcome to RouteRanker</div>'
        '<div class="login-sub">Sign in or create an account to access your transit analytics workspace.</div></div>'
    )


# ----------------------------------------------------------------- charts
def _to_long(data):
    if isinstance(data, pd.Series):
        data = data.to_frame(name=data.name or "value")
    frame = data.copy()
    frame.index.name = "x"
    frame.columns.name = None
    return frame.reset_index().melt(id_vars="x", var_name="series", value_name="value")


def _style(chart, height):
    return (
        chart.properties(height=height)
        .configure(background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor="#94A3B8", titleColor="#A9B8CF", gridColor="rgba(148,163,184,0.14)",
            domainColor="rgba(148,163,184,0.3)", tickColor="rgba(148,163,184,0.3)",
            labelFontSize=12, titleFontSize=12, titleFontWeight=500,
        )
        .configure_legend(labelColor="#CBD5E1", labelFontSize=12, orient="top")
    )


def _show(chart):
    try:
        st.altair_chart(chart, width="stretch", theme=None)
    except Exception:
        st.altair_chart(chart, use_container_width=True, theme=None)


def line_chart(data, x_label="", y_label="", height=320, colors=None):
    if alt is None:
        return st.line_chart(data, x_label=x_label, y_label=y_label)
    try:
        frame = _to_long(data)
        names = list(dict.fromkeys(frame["series"]))
        rng = colors or PALETTE
        multi = len(names) > 1
        base = alt.Chart(frame).encode(
            x=alt.X("x:Q", title=x_label, axis=alt.Axis(tickMinStep=1, grid=False)),
            y=alt.Y("value:Q", title=y_label),
            color=alt.Color("series:N", scale=alt.Scale(domain=names, range=rng[: len(names)]),
                            legend=alt.Legend(title=None) if multi else None),
            tooltip=[alt.Tooltip("x:Q", title=x_label or "x"), alt.Tooltip("series:N", title="Series"),
                     alt.Tooltip("value:Q", title=y_label or "Value", format=",.2~f")],
        )
        layers = [
            base.mark_line(strokeWidth=3, interpolate="monotone"),
            base.mark_circle(size=45, opacity=0.9),
        ]
        if not multi:
            fade = alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0, stops=[
                alt.GradientStop(color="rgba(34,211,238,0)", offset=0),
                alt.GradientStop(color="rgba(34,211,238,0.38)", offset=1)])
            area = alt.Chart(frame).mark_area(color=fade, interpolate="monotone").encode(
                x=alt.X("x:Q", title=x_label), y=alt.Y("value:Q", title=y_label))
            layers.insert(0, area)
        _show(_style(alt.layer(*layers), height))
    except Exception:
        st.line_chart(data, x_label=x_label, y_label=y_label)


def bar_chart(data, x_label="", y_label="", colors=None, stacked=True, color_by_x=False, height=320):
    if alt is None:
        return st.bar_chart(data, x_label=x_label, y_label=y_label)
    try:
        frame = _to_long(data)
        frame["x"] = frame["x"].astype(str)
        colors = colors or {}
        names = list(dict.fromkeys(frame["series"]))
        if color_by_x:
            color = alt.Color("x:N", scale=alt.Scale(domain=list(colors), range=list(colors.values())), legend=None)
        else:
            rng = [colors.get(n, PALETTE[i % len(PALETTE)]) for i, n in enumerate(names)]
            color = alt.Color("series:N", scale=alt.Scale(domain=names, range=rng),
                              legend=alt.Legend(title=None) if len(names) > 1 else None)
        enc = dict(
            x=alt.X("x:O", sort=None, title=x_label, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("value:Q", title=y_label, stack="zero" if stacked else None),
            color=color,
            tooltip=[alt.Tooltip("x:O", title=x_label or "x"), alt.Tooltip("series:N", title="Series"),
                     alt.Tooltip("value:Q", title=y_label or "Value", format=",.2~f")],
        )
        if not stacked:
            enc["xOffset"] = alt.XOffset("series:N")
        chart = alt.Chart(frame).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(**enc)
        _show(_style(chart, height))
    except Exception:
        st.bar_chart(data, x_label=x_label, y_label=y_label)


def scatter_chart(df, x, y, color, colors, x_label="", y_label="", height=380):
    if alt is None:
        return st.scatter_chart(df, x=x, y=y, color=color)
    try:
        tips = [c for c in ("route_id", x, y, color) if c in df.columns]
        chart = alt.Chart(df).mark_circle(size=70, opacity=0.78).encode(
            x=alt.X(f"{x}:Q", title=x_label or x),
            y=alt.Y(f"{y}:Q", title=y_label or y),
            color=alt.Color(f"{color}:N", scale=alt.Scale(domain=list(colors), range=list(colors.values())),
                            legend=alt.Legend(title=None)),
            tooltip=tips,
        ).interactive()
        _show(_style(chart, height))
    except Exception:
        st.scatter_chart(df, x=x, y=y, color=color)


load_css()

def show_hero(title, subtitle, eyebrow="BENGALURU · TRANSIT INTELLIGENCE", tags=()):
    page_header(eyebrow, title, subtitle, tags)

def section_label(title):
    section(title)

def metric_card(label, value):
    low = label.lower()
    accent = "rose" if "overcrowded" in low else "green" if "balanced" in low or "low activity" in low else "amber" if "high activity" in low or "estimated" in low else "purple" if "threshold" in low or "score" in low else "cyan"
    ico = "users" if "passenger" in low or "journeys" in low else "route" if "route" in low else "clock" if "trip" in low else "activity"
    kpi_row([dict(label=label, value=value, accent=accent, icon=ico)], cols=1)

# Persistent local user accounts. The account database is outside the repository.
ACCOUNT_DIR = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".config")) / "RouteRanker"
ACCOUNT_DB = ACCOUNT_DIR / "accounts.sqlite3"
PASSWORD_ROUNDS = 600000


def normalize_email(email):
    return email.strip().casefold()


def valid_email(email):
    return len(email) <= 254 and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))


def password_record(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ROUNDS)
    return salt.hex() + ":" + digest.hex()


def verify_password(password, record):
    try:
        salt, expected = record.split(":", 1)
        salt, expected = bytes.fromhex(salt), bytes.fromhex(expected)
        if len(salt) != 16 or len(expected) != 32:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ROUNDS)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, AttributeError):
        return False


def init_accounts():
    ACCOUNT_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(sqlite3.connect(ACCOUNT_DB, timeout=10)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        # Import an earlier explicitly configured email account, without overwriting it.
        legacy_email = normalize_email(os.environ.get("ROUTERANKER_EMAIL", ""))
        legacy_hash = os.environ.get("ROUTERANKER_AUTH", "")
        if valid_email(legacy_email):
            try:
                salt, digest = legacy_hash.split(":", 1)
                valid_record = len(bytes.fromhex(salt)) == 16 and len(bytes.fromhex(digest)) == 32
            except ValueError:
                valid_record = False
            if valid_record:
                db.execute("INSERT OR IGNORE INTO users(email, password_hash) VALUES (?, ?)", (legacy_email, legacy_hash))


def register_account(email, password, confirm):
    email = normalize_email(email)
    if not valid_email(email):
        return False, "Enter a valid email address."
    if not 8 <= len(password) <= 128:
        return False, "Use a password with 8 to 128 characters."
    if password != confirm:
        return False, "Passwords do not match."
    record = password_record(password)
    try:
        with closing(sqlite3.connect(ACCOUNT_DB, timeout=10)) as db, db:
            db.execute("INSERT INTO users(email, password_hash) VALUES (?, ?)", (email, record))
    except sqlite3.IntegrityError:
        return False, "An account already exists for this email. Please sign in."
    return True, "Account created successfully. Open Sign In to continue."


def verify_login(email, password):
    email = normalize_email(email)
    if not valid_email(email) or not 1 <= len(password) <= 128:
        return False
    with closing(sqlite3.connect(ACCOUNT_DB, timeout=10)) as db:
        row = db.execute("SELECT password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if row is None:
        # Similar password hashing work for unknown accounts.
        verify_password(password, "00" * 16 + ":" + "00" * 32)
        return False
    return verify_password(password, row[0])


# Animated sign-in presentation (only rendered before authentication).
LOGIN_SCENE = '<div class="rr-login-scene" aria-hidden="true"><svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">\n<defs>\n<linearGradient id="rrSky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#030b1e"/><stop offset=".63" stop-color="#09243e"/><stop offset="1" stop-color="#020b1b"/></linearGradient>\n<radialGradient id="rrHalo"><stop stop-color="#126b9a" stop-opacity=".38"/><stop offset="1" stop-color="#126b9a" stop-opacity="0"/></radialGradient>\n<radialGradient id="rrViolet"><stop stop-color="#6039b3" stop-opacity=".25"/><stop offset="1" stop-color="#6039b3" stop-opacity="0"/></radialGradient>\n<linearGradient id="rrRoute"><stop stop-color="#24e5ee"/><stop offset=".55" stop-color="#2597ff"/><stop offset="1" stop-color="#9467ef"/></linearGradient>\n<linearGradient id="rrRoad" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#142e49"/><stop offset="1" stop-color="#07172a"/></linearGradient>\n<linearGradient id="rrBusPaint" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#e0edf5"/><stop offset=".6" stop-color="#c4d7e5"/><stop offset=".62" stop-color="#287db8"/><stop offset="1" stop-color="#0a487d"/></linearGradient>\n<linearGradient id="rrBeam"><stop stop-color="#ffe4a2" stop-opacity=".5"/><stop offset="1" stop-color="#ffe4a2" stop-opacity="0"/></linearGradient>\n<pattern id="rrGrid" width="128" height="88" patternUnits="userSpaceOnUse" patternTransform="rotate(-17)"><path d="M0 0H128V88H0Z M0 34H128 M44 0V88" fill="none" stroke="#25658b" stroke-width="1" opacity=".35"/></pattern>\n<filter id="rrGlow" x="-60%" y="-100%" width="220%" height="300%"><feGaussianBlur stdDeviation="5"/></filter>\n<filter id="rrBlur" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="18"/></filter>\n</defs>\n<rect width="1600" height="900" fill="url(#rrSky)"/>\n<ellipse cx="130" cy="375" rx="620" ry="420" fill="url(#rrHalo)"/><ellipse cx="1470" cy="310" rx="620" ry="420" fill="url(#rrViolet)"/>\n<path d="M-200 190 Q65 -60 510 -55" stroke="#11c4d5" stroke-width="19" fill="none" opacity=".25" filter="url(#rrBlur)"/><path d="M-200 190 Q65 -60 510 -55" stroke="#38cde7" stroke-width="2" fill="none" opacity=".55"/>\n<path d="M0 365 L1600 365 1600 780 0 780Z" fill="url(#rrGrid)" opacity=".55"/>\n<g fill="none" stroke="#154c76" stroke-width="2" opacity=".45"><path d="M-100 455L370 385 695 525 1200 410 1700 550"/><path d="M-80 610L240 500 650 640 1100 510 1700 605"/><path d="M190 350L390 700 M1350 365L1090 700 M0 550L490 600 850 400 1600 490"/></g>\n<g fill="none" stroke="url(#rrRoute)" stroke-linecap="round"><path d="M-30 505 C130 505 150 425 235 448 S360 545 475 490 S590 440 730 510 S970 525 1090 465 S1285 390 1400 455 S1530 510 1640 455" stroke-width="14" opacity=".27" filter="url(#rrGlow)"/><path class="rr-route-dash" d="M-30 505 C130 505 150 425 235 448 S360 545 475 490 S590 440 730 510 S970 525 1090 465 S1285 390 1400 455 S1530 510 1640 455" stroke-width="2.5" stroke-dasharray="10 16" opacity=".7"/></g>\n<g transform="translate(235 448)" stroke="#36dce9"><ellipse cy="2" rx="24" ry="7" fill="none" opacity=".5"/><path d="M0 0 C-6 -9 -19 -22 -19 -34 A19 19 0 1 1 19 -34 C19 -22 6 -9 0 0Z" fill="#0ba7c8"/><circle cy="-34" r="7" fill="#08223b"/></g>\n<g transform="translate(1400 455)" stroke="#9d80ff"><ellipse cy="2" rx="24" ry="7" fill="none" opacity=".5"/><path d="M0 0 C-6 -9 -19 -22 -19 -34 A19 19 0 1 1 19 -34 C19 -22 6 -9 0 0Z" fill="#7856cf"/><circle cy="-34" r="7" fill="#12213e"/></g>\n<g opacity=".92"><rect x="-30" y="594" width="43" height="101" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="-1" y="606" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="-1" y="621" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="-23" y="636" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="-12" y="636" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="-23" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="-12" y="666" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="-1" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="15" y="576" width="44" height="119" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="44" y="588" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="44" y="603" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="44" y="633" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="33" y="648" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="44" y="663" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="22" y="678" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="44" y="678" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="60" y="616" width="33" height="79" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="78" y="628" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="67" y="643" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="78" y="643" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="78" y="673" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="105" y="607" width="38" height="88" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="112" y="619" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="112" y="634" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="123" y="634" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="134" y="634" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="112" y="649" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="123" y="649" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="134" y="649" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="134" y="664" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="134" y="679" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="150" y="543" width="45" height="152" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="157" y="555" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="179" y="570" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="157" y="585" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="179" y="585" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="157" y="600" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="157" y="615" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="168" y="630" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="168" y="645" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="168" y="660" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="157" y="675" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="179" y="675" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><path d="M172.5 543v-14" stroke="#367ea9" stroke-width="1.5"/><rect x="195" y="601" width="33" height="94" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="202" y="643" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="202" y="658" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="213" y="658" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="202" y="673" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="213" y="673" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="240" y="572" width="41" height="123" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="247" y="584" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="269" y="584" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="269" y="599" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="247" y="614" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="258" y="614" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="269" y="614" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="247" y="629" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="247" y="644" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="258" y="644" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="269" y="644" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="258" y="659" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="247" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="269" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="285" y="579" width="41" height="116" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="292" y="606" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="314" y="606" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="303" y="621" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="314" y="621" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="292" y="636" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="292" y="651" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="292" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="314" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="330" y="606" width="36" height="89" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="337" y="618" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="348" y="618" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="348" y="633" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="359" y="633" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="337" y="648" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="348" y="648" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="359" y="648" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="359" y="663" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="337" y="678" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="359" y="678" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="375" y="550" width="46" height="145" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="404" y="562" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="382" y="577" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="404" y="577" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="415" y="577" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="382" y="592" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="393" y="592" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="415" y="592" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="393" y="607" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="382" y="622" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="393" y="622" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="404" y="622" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="382" y="637" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="393" y="637" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="404" y="637" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="382" y="652" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="415" y="652" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="404" y="667" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><path d="M398.0 550v-14" stroke="#367ea9" stroke-width="1.5"/><rect x="420" y="564" width="51" height="131" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="449" y="576" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="460" y="576" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="438" y="591" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="460" y="591" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="427" y="606" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="438" y="606" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="460" y="606" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="438" y="621" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="460" y="621" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="438" y="636" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="438" y="651" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="460" y="651" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="427" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="449" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="460" y="666" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><path d="M445.5 564v-14" stroke="#367ea9" stroke-width="1.5"/><rect x="465" y="636" width="47" height="59" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="472" y="648" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="494" y="648" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="505" y="648" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="494" y="663" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="494" y="678" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="510" y="586" width="47" height="109" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="517" y="598" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="539" y="598" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="550" y="598" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="517" y="613" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="528" y="613" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="539" y="613" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="528" y="643" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="539" y="643" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="550" y="643" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="539" y="658" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="550" y="658" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="539" y="673" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="550" y="673" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="555" y="613" width="37" height="82" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="562" y="640" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="573" y="640" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="562" y="655" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="584" y="655" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="584" y="670" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="600" y="631" width="33" height="64" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="618" y="643" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="607" y="658" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="618" y="658" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="607" y="673" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="618" y="673" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="645" y="648" width="36" height="47" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="674" y="660" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="652" y="675" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="663" y="675" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="690" y="617" width="37" height="78" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="697" y="629" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="719" y="629" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="697" y="644" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="697" y="674" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="735" y="622" width="45" height="73" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="742" y="634" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="742" y="649" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="764" y="649" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="742" y="664" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="753" y="664" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="780" y="646" width="34" height="49" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="787" y="673" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="825" y="616" width="33" height="79" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="843" y="628" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="832" y="643" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="832" y="658" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="843" y="658" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="832" y="673" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="870" y="611" width="38" height="84" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="877" y="623" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="888" y="623" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="888" y="638" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="877" y="653" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="888" y="653" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="888" y="668" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="915" y="653" width="46" height="42" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="955" y="665" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="960" y="637" width="31" height="58" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="978" y="664" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="967" y="679" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1005" y="662" width="39" height="33" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1012" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1023" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1050" y="647" width="41" height="48" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1057" y="659" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1057" y="674" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1079" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1095" y="616" width="30" height="79" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1113" y="628" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1102" y="658" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1102" y="673" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1140" y="620" width="43" height="75" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1147" y="632" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1158" y="632" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1169" y="632" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1158" y="647" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1169" y="647" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1169" y="662" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1169" y="677" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1185" y="581" width="37" height="114" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1192" y="608" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1203" y="608" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1214" y="608" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1214" y="623" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1192" y="638" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1214" y="638" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1214" y="653" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1214" y="668" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1230" y="557" width="47" height="138" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1237" y="569" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1259" y="569" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1270" y="569" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1237" y="599" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1248" y="599" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1237" y="614" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1248" y="614" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1270" y="614" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1237" y="629" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1248" y="629" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1237" y="644" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1270" y="644" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1259" y="659" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1237" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1248" y="674" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1259" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1270" y="674" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><path d="M1253.5 557v-14" stroke="#367ea9" stroke-width="1.5"/><rect x="1275" y="606" width="48" height="89" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1293" y="618" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1282" y="633" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1293" y="633" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1304" y="633" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1315" y="633" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1282" y="648" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1304" y="648" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1315" y="648" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1293" y="678" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1320" y="597" width="28" height="98" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1327" y="639" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1327" y="654" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1338" y="654" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1338" y="669" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1365" y="601" width="52" height="94" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1372" y="613" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1405" y="613" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1372" y="628" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1372" y="643" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1372" y="658" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1383" y="658" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1394" y="658" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1394" y="673" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1410" y="579" width="43" height="116" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1417" y="591" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1428" y="591" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1439" y="591" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1428" y="606" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1417" y="621" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1428" y="621" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1439" y="621" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1417" y="636" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1439" y="636" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1428" y="651" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1417" y="666" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1455" y="580" width="49" height="115" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1462" y="592" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1473" y="592" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1495" y="592" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1462" y="607" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1484" y="607" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1473" y="622" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1495" y="622" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1484" y="637" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1495" y="637" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1462" y="652" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1473" y="652" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1484" y="652" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1473" y="667" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1495" y="667" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1500" y="558" width="43" height="137" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1518" y="570" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1529" y="585" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1507" y="600" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1518" y="600" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1507" y="615" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1518" y="630" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1529" y="630" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1507" y="645" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1518" y="645" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1529" y="645" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1507" y="660" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1518" y="660" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1507" y="675" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1518" y="675" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><path d="M1521.5 558v-14" stroke="#367ea9" stroke-width="1.5"/><rect x="1545" y="635" width="33" height="60" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1552" y="647" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1563" y="647" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1552" y="677" width="4" height="5" rx=".7" fill="#46618f" opacity=".7"/><rect x="1563" y="677" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1590" y="620" width="27" height="75" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1597" y="632" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1608" y="662" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1608" y="677" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1635" y="629" width="37" height="66" rx="2" fill="#071b34" stroke="#174b70" stroke-width="1.1"/><rect x="1653" y="641" width="4" height="5" rx=".7" fill="#195e89" opacity=".7"/><rect x="1664" y="641" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/><rect x="1642" y="671" width="4" height="5" rx=".7" fill="#2789ae" opacity=".7"/></g>\n<path d="M0 700H1600V900H0Z" fill="#041326"/>\n<path d="M-140 710 Q800 930 1740 710" fill="none" stroke="#020a15" stroke-width="132"/>\n<path d="M-140 710 Q800 930 1740 710" fill="none" stroke="url(#rrRoad)" stroke-width="110"/>\n<path d="M-140 658 Q800 878 1740 658" fill="none" stroke="#32556e" stroke-width="2.5"/>\n<path d="M-140 762 Q800 982 1740 762" fill="none" stroke="#193c59" stroke-width="2.5"/>\n<path d="M-140 710 Q800 930 1740 710" fill="none" stroke="#a6d3e0" stroke-width="3" stroke-dasharray="30 30" opacity=".64"/>\n<path d="M-140 739 Q800 959 1740 739" fill="none" stroke="url(#rrRoute)" stroke-width="8" opacity=".5" filter="url(#rrGlow)"/>\n<g class="rr-moving-bus" transform="translate(-180 710)">\n<ellipse cx="70" cy="3" rx="78" ry="10" fill="#000" opacity=".5"/>\n<path d="M135 -14L244 -25 244 16 135 -5Z" fill="url(#rrBeam)"/>\n<rect x="0" y="-64" width="140" height="57" rx="9" fill="url(#rrBusPaint)" stroke="#7fb9dc" stroke-width="1.4"/>\n<path d="M9 -56H113L132 -51V-30H9Z" fill="#0b243c"/>\n<path d="M113 -56L132 -51V-30H113Z" fill="#244d67"/>\n<g fill="#183b55" stroke="#456f88" stroke-width=".8"><rect x="12" y="-53" width="18" height="21" rx="2"/><rect x="34" y="-53" width="19" height="21" rx="2"/><rect x="57" y="-53" width="19" height="21" rx="2"/><rect x="80" y="-53" width="19" height="21" rx="2"/><rect x="103" y="-53" width="8" height="37" rx="1"/></g>\n<path d="M6 -21H101 M115 -21H134" stroke="#a1dcf1" stroke-width="2"/><rect x="20" y="-69" width="74" height="5" rx="2" fill="#a6c7df"/><rect x="134" y="-23" width="6" height="7" rx="1" fill="#fff2b8"/><rect x="1" y="-23" width="4" height="7" rx="1" fill="#ee6b65"/>\n<g fill="#05111f" stroke="#43556a" stroke-width="2"><circle cx="27" cy="-7" r="12"/><circle cx="113" cy="-7" r="12"/></g><g fill="#a4b8c9"><circle cx="27" cy="-7" r="5"/><circle cx="113" cy="-7" r="5"/></g></g>\n<path d="M0 861 Q90 836 170 874T340 891 M1600 856Q1500 838 1410 880" fill="none" stroke="#061324" stroke-width="40"/>\n</svg></div>'
LOGIN_STYLE = '\n<style>\n.stApp:has(.rr-login-scene){--bg:#061226;--surface:#10213a;--surface2:#142944;--sunken:#0a172b;--border:#28425e;--border2:#36516e;--text:#f1f6ff;--text2:#bdcce0;--text3:#9fb4ce;--focus:#35d4ed;--focus-ring:rgba(53,212,237,.2);--btn-fg:#fff;--btn-bg:#1868d4;--btn-hover:#226fde;--bad:#ff9caa;--bad-soft:#412034;--bad-line:#704256;--good:#67e4bd;--good-soft:#10352f;--good-line:#28634e;color-scheme:dark;background:#061226;}\n.stApp:has(.rr-login-scene) [data-testid="stHeader"],.stApp:has(.rr-login-scene) [data-testid="stSidebar"],.stApp:has(.rr-login-scene) [data-testid="stSidebarCollapsedControl"]{display:none!important;}\n.stApp:has(.rr-login-scene) [data-testid="stMainBlockContainer"]{max-width:100%!important;width:100%;padding:clamp(1.6rem,6vh,4rem) 1.15rem 5.5rem!important;min-height:100vh;display:flex;flex-direction:column;justify-content:center;}\n.rr-login-scene{position:fixed;inset:0;overflow:hidden;z-index:0;pointer-events:none;}\n.rr-login-scene svg{display:block;width:100%;height:100%;}\n.rr-login-brand{position:relative;z-index:2;text-align:center;margin:0 auto 1.3rem;font-size:clamp(2.4rem,6.3vw,5.5rem);font-style:italic;font-weight:750;letter-spacing:-.055em;line-height:1.12;color:#eef6ff;text-shadow:0 5px 32px rgba(61,160,235,.2);white-space:nowrap;}\n.rr-login-brand span{background:linear-gradient(110deg,#28e4ed,#258bf4 55%,#a16bf5);background-clip:text;-webkit-background-clip:text;-webkit-text-fill-color:transparent;text-shadow:none;padding-right:.08em;}\n.st-key-rr_auth_card{position:relative;z-index:2;width:100%;max-width:440px;margin:0 auto!important;padding:clamp(1.25rem,3vw,2rem)!important;border-radius:22px;border:1px solid transparent!important;background:linear-gradient(150deg,rgba(9,29,52,.97),rgba(9,19,40,.96)) padding-box,linear-gradient(145deg,#28cde3,#2e547e 45%,#8565d3) border-box;box-shadow:0 24px 70px rgba(0,0,0,.45),0 0 28px rgba(35,168,233,.13);backdrop-filter:blur(15px);}\n.st-key-rr_auth_card .rr-login-head{text-align:center;margin:0 0 .25rem;}\n.st-key-rr_auth_card .rr-login-title{font-size:1.65rem;letter-spacing:-.02em;color:#f5f8ff;}\n.st-key-rr_auth_card .rr-login-sub{font-size:.9rem;color:#b1c3d8;}\n.st-key-rr_auth_card [data-baseweb="tab-list"]{gap:1rem;justify-content:center;}\n.st-key-rr_auth_card [data-baseweb="tab"]{flex:1;justify-content:center;}\n.st-key-rr_auth_card [data-baseweb="tab-highlight"]{background:#38d7f2!important;}\n.st-key-rr_auth_card [data-baseweb="input"],.st-key-rr_auth_card [data-baseweb="base-input"]{background:#0d2038!important;min-height:2.75rem;}\n.st-key-rr_auth_card [data-testid="stForm"]{background:transparent;}\n.st-key-rr_auth_card button[kind="primary"],.st-key-rr_auth_card [data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(105deg,#09bace,#2564e9 65%,#7751e9)!important;color:white!important;border:0!important;border-radius:10px!important;min-height:2.9rem;box-shadow:0 5px 20px rgba(26,121,224,.22);transition:filter .18s ease,transform .18s ease;}\n.st-key-rr_auth_card button[kind="primary"]:hover,.st-key-rr_auth_card [data-testid="stBaseButton-primaryFormSubmit"]:hover{filter:brightness(1.14);}\n.st-key-rr_auth_card [data-testid="stCaptionContainer"]{text-align:center;}\n.rr-moving-bus{animation:rr-drive 17s linear infinite;transform-origin:0 0;}\n@keyframes rr-drive{0%{transform:translate(-180px,696px) rotate(13deg)} 12%{transform:translate(60px,751px) rotate(10deg)} 25%{transform:translate(300px,789px) rotate(6deg)} 38%{transform:translate(540px,810px) rotate(3deg)} 50%{transform:translate(780px,820px) rotate(0deg)} 62%{transform:translate(1020px,811px) rotate(-3deg)} 75%{transform:translate(1260px,785px) rotate(-7deg)} 88%{transform:translate(1500px,743px) rotate(-10deg)} 100%{transform:translate(1740px,690px) rotate(-13deg)}}\n.rr-route-dash{animation:rr-route-flow 18s linear infinite;}\n@keyframes rr-route-flow{to{stroke-dashoffset:-260;}}\n@media(max-width:520px){.rr-login-brand{font-size:clamp(1.9rem,8vw,2.65rem);margin-bottom:1rem;}.st-key-rr_auth_card{padding:1.2rem!important;}.stApp:has(.rr-login-scene) [data-testid="stMainBlockContainer"]{padding-top:2rem!important;padding-bottom:4rem!important;}}\n@media(prefers-reduced-motion:reduce){.rr-moving-bus{animation:none!important;transform:translate(300px,789px) rotate(6deg);}.rr-route-dash{animation:none!important;}}\n\n/* Login-only overrides for the original Metro Control Room dashboard. */\n.stApp:has(.rr-login-scene)::before,.stApp:has(.rr-login-scene)::after{display:none!important;}\n.stApp:has(.rr-login-scene) [data-testid="stAppViewContainer"]{background:#061226!important;}\n.stApp:has(.rr-login-scene) [data-testid="stMainBlockContainer"],.stApp:has(.rr-login-scene) .block-container{max-width:100%!important;padding:clamp(1.6rem,6vh,4rem) 1.15rem 5.5rem!important;min-height:100vh;display:flex;flex-direction:column;justify-content:center;}\n.st-key-rr_auth_card [data-testid="stForm"]{border:0!important;padding:0!important;box-shadow:none!important;background:transparent!important;}\n.st-key-rr_auth_card [data-baseweb="input"] > div,.st-key-rr_auth_card [data-baseweb="base-input"]{background:#0d2038!important;border-color:#28425e!important;}\n.st-key-rr_auth_card [data-baseweb="input"] input{color:#f1f6ff!important;-webkit-text-fill-color:#f1f6ff!important;}\n.st-key-rr_auth_card input::placeholder{color:#9fb4ce!important;-webkit-text-fill-color:#9fb4ce!important;}\n.st-key-rr_auth_card [data-testid="stWidgetLabel"] p{color:#c5d7eb!important;}\n.st-key-rr_auth_card [data-baseweb="tab"]{color:#a9bfd8!important;box-shadow:none!important;}\n.st-key-rr_auth_card [data-baseweb="tab"][aria-selected="true"]{color:#fff!important;background:rgba(34,211,238,.08)!important;}\n.st-key-rr_auth_card [data-testid="stCaptionContainer"] p{color:#a9bfd8!important;}\n.st-key-rr_auth_card button[kind="primary"]:hover,.st-key-rr_auth_card [data-testid="stBaseButton-primaryFormSubmit"]:hover{animation:none!important;}\n@media(max-width:520px){.stApp:has(.rr-login-scene) [data-testid="stMainBlockContainer"],.stApp:has(.rr-login-scene) .block-container{padding:2rem .85rem 4rem!important;}}\n</style>'

if not (st.session_state.get("authenticated") and st.session_state.get("user_email")):
    st.markdown(LOGIN_STYLE, unsafe_allow_html=True)
    render(LOGIN_SCENE)
    render('<div class="rr-login-brand" role="heading" aria-level="1">RouteRanker <span>AI</span></div>')
    with st.container(key="rr_auth_card"):
        render('<div class="rr-login-head"><div class="rr-login-title">Welcome back</div>'
               '<div class="rr-login-sub">Sign in to continue</div></div>')
        try:
            init_accounts()
        except (OSError, sqlite3.Error):
            st.error("Unable to open the local account database. Check folder permissions.")
            st.stop()
        sign_in, sign_up = st.tabs(["Sign In", "Create Account"])
        with sign_in:
            with st.form("login_form", clear_on_submit=True):
                email = st.text_input("Email ID", placeholder="Enter your registered email address", max_chars=254)
                password = st.text_input("Password", type="password", placeholder="Enter your password", max_chars=128)
                login = st.form_submit_button("Sign In", type="primary", width="stretch")
            if login:
                try:
                    if verify_login(email, password):
                        st.session_state["authenticated"] = True
                        st.session_state["user_email"] = normalize_email(email)
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")
                except sqlite3.Error:
                    st.error("Unable to access the local account database.")
            st.caption("New here? Select Create Account above.")
        with sign_up:
            with st.form("signup_form", clear_on_submit=True):
                new_email = st.text_input("Email ID", placeholder="Enter your email address", max_chars=254)
                new_password = st.text_input("Password", type="password", placeholder="At least 8 characters", max_chars=128)
                confirm = st.text_input("Confirm password", type="password", max_chars=128)
                signup = st.form_submit_button("Create account", type="primary", width="stretch")
            if signup:
                try:
                    ok, message = register_account(new_email, new_password, confirm)
                    if ok:
                        st.success(message)
                    else:
                        st.error(message)
                except sqlite3.Error:
                    st.error("Unable to save the account. Try again.")
            st.caption("Already registered? Select Sign In.")
        st.caption("Local accounts only. Email ownership is not verified.")
    st.stop()

# Load saved Bengaluru reports only when needed.
def load_csv(name):
    path = REPORT_DIR / name
    if not path.is_file():
        return None
    return pd.read_csv(path, dtype={"route_id": str})


def show_summary(summary):
    items = [
        ("Total Routes", "total_routes"),
        ("Scheduled Trips", "total_trips"),
        ("Bus Stops", "total_stops"),
        ("Stop Events", "total_stop_events"),
        ("Active Routes", "active_routes"),
        ("Hourly Records", "hourly_records"),
    ]
    for start in (0, 3):
        for col, (label, key) in zip(st.columns(3), items[start:start+3]):
            with col:
                metric_card(label, f"{summary[key]:,}")


def show_hourly(result):
    hourly = result["hourly_profile"].groupby("hour")["stop_event_count"].sum()
    line_chart(hourly, x_label="Service hour", y_label="Scheduled stop events")
    st.caption("GTFS service hours may extend beyond 24:00. These are scheduled stop events, not passenger counts.")


# Load the project dataset only when the route explorer needs it.
@st.cache_data(show_spinner=False, max_entries=1)
def load_builtin_gtfs():
    data_dir = BASE_DIR / "data" / "processed"
    return process_gtfs({name: data_dir / name for name in REQUIRED_FILES})

CLUSTER_FEATURES = ["trip_count", "total_stop_events", "peak_hourly_events", "average_hourly_events", "active_hours"]
ACTIVITY_LABELS = {0: "Medium", 1: "High", 2: "Low"}
ACTIVITY_COLORS = {"Low": [52, 211, 153], "Medium": [56, 189, 248], "High": [251, 146, 60]}

@st.cache_resource
def load_cluster_model():
    import joblib
    # Load only trusted, locally trained project artifacts.
    model_dir = BASE_DIR / "models"
    return joblib.load(model_dir / "kmeans_model.pkl"), joblib.load(model_dir / "kmeans_scaler.pkl")


def predict_route_clusters(data):
    model, scaler = load_cluster_model()
    out = data[["route_id"] + CLUSTER_FEATURES].copy()
    out["route_id"] = out["route_id"].astype(str)
    out["cluster"] = model.predict(scaler.transform(out[CLUSTER_FEATURES]))
    out["activity"] = out["cluster"].map(ACTIVITY_LABELS)
    if out["activity"].isna().any():
        raise ValueError("Unexpected cluster IDs; check the saved model and label mapping.")
    return out


@st.cache_resource
def load_passenger_model():
    import joblib
    # Load only the trusted model trained by this project.
    saved = joblib.load(BASE_DIR / "models" / "tuned_xgboost_model.pkl")
    return saved["model"], float(saved["threshold"]), list(saved["features"])


def predict_passenger_status(result, built_in=False):
    model, threshold, features = load_passenger_model()
    out = result["hourly_profile"].copy()
    out["route_id"] = out["route_id"].astype(str)
    if built_in:
        scope = load_csv("passenger_scope_review.csv")
        if scope is None:
            raise ValueError("Passenger scope review report is missing.")
        eligible = scope.loc[scope["passenger_scope"] == "Included", "route_id"].astype(str)
    else:
        # Name-based screening for Bengaluru-format uploads; not agency verification.
        routes = result["routes"]
        excluded = pd.Series(False, index=routes.index)
        for col in ["route_short_name", "route_long_name"]:
            if col in routes.columns:
                excluded |= routes[col].astype(str).str.contains("KSRTC", case=False, regex=False)
        eligible = routes.loc[~excluded, "route_id"].astype(str)
    out = out[out["route_id"].isin(eligible)].copy()
    if out.empty:
        raise ValueError("No eligible route-hour records to predict.")
    out["model_score"] = model.predict_proba(out[features])[:, 1]
    out["predicted_status"] = out["model_score"].ge(threshold).map({True: "Overcrowded", False: "Balanced"})
    out["recommendation"] = out["predicted_status"].map({"Overcrowded": "Review increasing service frequency", "Balanced": "Monitor; low model score does not rule out crowding"})
    return out, threshold


def route_stop_points(result, trip_id):
    events = result["stop_times"].loc[result["stop_times"]["trip_id"] == trip_id, ["stop_id", "stop_sequence", "arrival_time"]]
    points = events.merge(result["stops"][["stop_id", "stop_name", "stop_lat", "stop_lon"]], on="stop_id", how="inner", validate="many_to_one")
    return points.sort_values("stop_sequence").reset_index(drop=True)




def show_google_route(points, activity, prediction_status=None):
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    if not api_key:
        st.warning("Google Maps key is not configured. Restart using the launch command with your Maps key.")
        return

    colors = {"Low": "#087F5B", "Medium": "#087BDB", "High": "#D95F02"}
    records = [
        {"lat": float(row.stop_lat), "lng": float(row.stop_lon),
         "name": str(row.stop_name), "sequence": int(row.stop_sequence),
         "arrival": str(row.arrival_time)}
        for row in points.itertuples(index=False)
    ]
    # Prevent uploaded stop names from terminating the HTML script element.
    color = {"Overcrowded": "#DC2626", "Balanced": "#087F5B"}.get(prediction_status, colors[activity])
    payload = json.dumps({"stops": records, "color": color}, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    script_url = "https://maps.googleapis.com/maps/api/js?" + urlencode({
        "key": api_key, "v": "weekly", "loading": "async", "callback": "initMap"
    })
    from html import escape
    template = r"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
html,body{margin:0;font:14px Arial,sans-serif;background:#0c1828;color:#d9effa}#map{width:100%;height:544px;border-radius:18px;overflow:hidden}#status{padding:10px 15px;line-height:1.4;background:#10273a;border-radius:10px;margin-bottom:8px;font-weight:600}.stop-info{color:#172033;line-height:1.5;max-width:240px}.stop-info strong{display:block;margin-bottom:4px}
</style></head><body>
<div id="status" role="status">Loading Google Maps...</div><div id="map" aria-label="Scheduled transit route map"></div>
<script>
const route = __PAYLOAD__;
const statusEl = document.getElementById('status');
function showError(message) { statusEl.textContent = message; }
window.gm_authFailure = () => showError('Google Maps authorization failed. Check your key, restrictions and demo quota.');
window.initMap = async function() {
  try {
    const {Map, Polyline, InfoWindow} = await google.maps.importLibrary('maps');
    const {AdvancedMarkerElement, PinElement} = await google.maps.importLibrary('marker');
    const {LatLngBounds} = await google.maps.importLibrary('core');
    const map = new Map(document.getElementById('map'), {
      center: {lat:12.9716,lng:77.5946}, zoom:12, mapId:'DEMO_MAP_ID',
      mapTypeControl:true, streetViewControl:false, fullscreenControl:true,
      zoomControl:true, gestureHandling:'cooperative'
    });
    const path = route.stops.map(p => ({lat:p.lat,lng:p.lng}));
    if(path.length > 1) new Polyline({map, path, strokeColor:route.color, strokeOpacity:0.95, strokeWeight:5, geodesic:false});
    const bounds = new LatLngBounds();
    const info = new InfoWindow();
    route.stops.forEach((stop,i) => {
      const position = path[i]; bounds.extend(position);
      const pin = new PinElement({background:route.color, borderColor:'#ffffff', glyphColor:'#ffffff', glyphText:String(i+1), scale:0.85});
      const marker = new AdvancedMarkerElement({map, position, title:stop.name});
      marker.append(pin);
      marker.addListener('click', () => {
        const content = document.createElement('div'); content.className='stop-info';
        const title = document.createElement('strong'); title.textContent=stop.name; content.append(title);
        const detail = document.createElement('div'); detail.textContent='Stop '+(i+1)+' | Sequence '+stop.sequence+' | Scheduled arrival '+stop.arrival; content.append(detail);
        info.setContent(content); info.open({map, anchor:marker});
      });
    });
    if(path.length === 1 || path.every(p=>p.lat===path[0].lat && p.lng===path[0].lng)) {map.setCenter(path[0]);map.setZoom(16);}
    else if(path.length) {map.fitBounds(bounds,50);google.maps.event.addListenerOnce(map,'idle',()=>{if(map.getZoom()>16)map.setZoom(16);});}
    statusEl.textContent = route.stops.length+' scheduled stops | Select a marker for stop details';
  } catch (err) { showError('Google Maps could not initialize. Check your internet connection and Maps API configuration.'); console.error(err); }
};
</script>
<script async src="__SCRIPT_URL__" onerror="showError('Unable to load Google Maps. Check your internet connection.')"></script>
</body></html>"""
    html = template.replace("__SCRIPT_URL__", escape(script_url, quote=True)).replace("__PAYLOAD__", payload)
    components.html(html, height=595, scrolling=False)

# Navigation — original page labels are preserved to retain all routing logic.
NAV_ITEMS = ["Overview", "Data Upload", "Route Map & Clusters", "AI Predictions", "Route Suggestions", "Optimization Comparison"]
NAV_ICONS = {
    "Overview": "◈", "Data Upload": "↥", "Route Map & Clusters": "⌖",
    "AI Predictions": "✦", "Route Suggestions": "⇄", "Optimization Comparison": "▥",
}
with st.sidebar:
    sidebar_brand()
    sidebar_user()
    sidebar_label("WORKSPACE")
    page = st.radio("WORKSPACE", NAV_ITEMS, key="rr_navigation",
                    format_func=lambda name: name)
    st.divider()
    sidebar_source("gtfs_data" in st.session_state)
    st.divider()
    if st.button("↪  Sign out", width="stretch"):
        st.session_state.clear()
        st.rerun()

# Overview
if page == "Overview":
    show_hero("Transit Intelligence Dashboard",
              "One intelligent workspace to explore Bengaluru service patterns, model insights and planning scenarios.",
              eyebrow="OPERATIONS CENTER · BENGALURU",
              tags=("4,434 GTFS routes", "Machine-learning insights", "Interactive planning"))
    result = st.session_state.get("gtfs_data")
    if result is not None:
        st.subheader("Uploaded GTFS - Network Overview")
        show_summary(result["summary"])
        st.subheader("Hourly Transit Activity")
        show_hourly(result)
        st.info("The saved Bengaluru model and optimization reports below are separate from your uploaded dataset. Open Route Map & Clusters for activity predictions on the uploaded dataset.")
    else:
        st.subheader("Bengaluru - Network Overview")
        baseline = load_csv("baseline_metrics.csv")
        if baseline is None:
            st.warning("Baseline metrics file not found.")
        else:
            m = baseline.set_index("metric")["baseline_value"]
            labels = [("Total Routes", "total_routes"), ("Scheduled Trips", "total_scheduled_trips"), ("Scheduled Stop Events", "total_stop_events"), ("High Activity", "high_activity_routes"), ("Medium Activity", "medium_activity_routes"), ("Low Activity", "low_activity_routes")]
            for start in (0, 3):
                for col, (label, key) in zip(st.columns(3), labels[start:start+3]):
                    with col:
                        metric_card(label, f"{int(m[key]):,}")

    st.divider()
    section_label("Passenger scenario snapshot")
    st.subheader("Saved Bengaluru Passenger Optimization")
    passenger = load_csv("passenger_optimization_comparison.csv")
    if passenger is not None:
        p = passenger.set_index("metric")
        c1, c2, c3 = st.columns(3)
        with c1:
            metric_card("Estimated Daily Journeys", f"{p.loc['estimated_passenger_journeys', 'baseline']:,.0f}")
        before = int(p.loc["overcrowded_records", "baseline"])
        after = int(p.loc["overcrowded_records", "optimized"])
        with c2:
            metric_card("Simulated Overcrowded Records", f"{before} to {after}")
        with c3:
            metric_card("Additional Active Trip Slots", f"{p.loc['active_trip_slots', 'change']:,.0f}")
    else:
        st.warning("Passenger comparison report not found.")
    st.caption("Historical ridership estimates and simulated capacity scenarios, not measured occupancy. Trip slots are not additional bus counts.")
    st.markdown("""<div class="rr-insight">
       <strong>Planning insight · Simulation, not live operations</strong>
       <p>The saved Bengaluru scenario illustrates how additional scheduled service availability could reduce
       <em>estimated</em> passenger pressure. Actual deployments need timetable, fleet and passenger validation.</p>
    </div>""", unsafe_allow_html=True)
    section_label("Your analytics toolkit")
    st.subheader("Machine Learning Models")
    model_cards([
        ("K-Means", "Groups routes by scheduled service activity.", "layers", True),
        ("DBSCAN", "Exploratory outlier analysis.", "activity", False),
        ("Random Forest", "Classification baseline using simulated labels.", "cpu", False),
        ("XGBoost", "Selected classifier trained on simulated route-hour pressure labels.", "zap", True),
    ])
    st.markdown("### Quick navigation")
    x, y, z = st.columns(3)
    # on_click callbacks run before the sidebar radio widget is created on rerun.
    x.button("⌖  Open Route Map", width="stretch",
             on_click=lambda: st.session_state.update(rr_navigation="Route Map & Clusters"))
    y.button("✦  View AI Predictions", width="stretch",
             on_click=lambda: st.session_state.update(rr_navigation="AI Predictions"))
    z.button("▥  Compare Optimization", width="stretch",
             on_click=lambda: st.session_state.update(rr_navigation="Optimization Comparison"))

# Functional GTFS upload
elif page == "Data Upload":
    show_hero("Connect your transit data",
              "Upload a GTFS schedule and check the data before preparing network and hourly activity profiles.",
              eyebrow="DATA MANAGEMENT", tags=("5 GTFS source files", "Schema validation", "Feature engineering"))
    steps(["Upload", "Validate", "Generate profiles"], 3 if "gtfs_data" in st.session_state else 1)
    st.write("Required files: " + ", ".join(REQUIRED_FILES))
    uploaded = st.file_uploader("Select GTFS files", type=["txt", "csv"], accept_multiple_files=True)
    if uploaded:
        files = {file.name: file for file in uploaded}
        missing = [name for name in REQUIRED_FILES if name not in files]
        duplicate_names = len(files) != len(uploaded)
        st.subheader("File Checklist")
        chip_grid([(name, name in files, "Ready for validation" if name in files else "Missing") for name in REQUIRED_FILES])
        if duplicate_names:
            st.error("Duplicate filenames detected.")
        with st.expander("Preview uploaded files"):
            for file in uploaded:
                st.write(file.name)
                try:
                    file.seek(0)
                    st.dataframe(pd.read_csv(file, nrows=10, dtype=str), width="stretch")
                except Exception as exc:
                    st.error(f"Could not preview file: {exc}")
        if st.button("Process GTFS Dataset", type="primary", width="stretch", disabled=bool(missing or duplicate_names)):
            st.session_state.pop("gtfs_data", None)
            try:
                with st.spinner("Validating and processing GTFS data..."):
                    st.session_state["gtfs_data"] = process_gtfs(files)
                st.session_state["gtfs_processed_notice"] = True
                st.rerun()
            except Exception as exc:
                st.error(f"Processing failed: {exc}")
    else:
        st.info("Select all five files from your data/processed folder to test the dashboard.")

    if st.session_state.pop("gtfs_processed_notice", False):
        st.success("GTFS dataset processed successfully!")
    result = st.session_state.get("gtfs_data")
    if result is not None:
        st.divider()
        st.subheader("Processed Dataset Overview")
        st.caption("Last successfully processed upload in this session. Selecting different files does not change these results until processing succeeds.")
        show_summary(result["summary"])
        st.subheader("Hourly Transit Activity")
        show_hourly(result)
        if st.button("Clear Processed Dataset"):
            st.session_state.pop("gtfs_data", None)
            st.rerun()

# Interactive route map and K-Means activity clusters
elif page == "Route Map & Clusters":
    show_hero(
        "Explore every route",
        "See scheduled trips and stop sequences on the map, then switch between activity clusters and AI predictions.",
        eyebrow="GEOSPATIAL INTELLIGENCE",
        tags=()
    )
    result = st.session_state.get("gtfs_data")
    if result is None:
        try:
            with st.spinner("Loading Bengaluru transit network..."):
                result = load_builtin_gtfs()
        except Exception as exc:
            st.error(f"Unable to load built-in GTFS: {exc}")
            st.info("Process your five GTFS files on the Data Upload page first.")
            st.stop()

    try:
        clusters = predict_route_clusters(result["clustering_data"])
    except Exception as exc:
        st.error(f"Unable to generate route clusters: {exc}")
        st.stop()

    st.subheader("Scheduled Activity Clusters")
    groups = ["Low", "Medium", "High"]
    counts = clusters["activity"].value_counts()
    for col, group in zip(st.columns(3), groups):
        with col:
            metric_card(f"{group} Activity", f"{counts.get(group, 0):,}")
    map_tab, cluster_tab = st.tabs(["Google Maps Route Explorer", "Cluster Analysis"])

    with map_tab:
        st.subheader("Explore a bus route")
        mode = st.radio("Map colour mode", ["Scheduled Activity", "AI Prediction"], horizontal=True,
                        key="map_colour_mode", help="K-Means groups scheduled service activity, not passenger demand. AI predictions use simulated labels, not live crowding. Models were trained for Bengaluru; other uploads are exploratory.")
        if mode == "Scheduled Activity":
            legend([("Low activity", "#087F5B"), ("Medium activity", "#087BDB"), ("High activity", "#D95F02")])
        else:
            legend([("Predicted balanced (simulation)", "#087F5B"), ("Predicted overcrowded (simulation)", "#DC2626")])
        activity = st.selectbox("Filter by scheduled activity", ["All"] + groups)
        route_options = clusters if activity == "All" else clusters[clusters["activity"] == activity]
        # Routes without scheduled trips have no path to display.
        route_options = route_options[route_options["trip_count"] > 0]
        route_meta = result["routes"].drop_duplicates("route_id").set_index("route_id")
        def route_label(rid):
            if rid not in route_meta.index:
                return f"Route ID {rid}"
            row = route_meta.loc[rid]
            short = str(row.get("route_short_name", "")).strip() if pd.notna(row.get("route_short_name")) else ""
            long = str(row.get("route_long_name", "")).strip() if pd.notna(row.get("route_long_name")) else ""
            name = " | ".join(dict.fromkeys(v for v in (short, long) if v))
            return f"{name} | ID {rid}" if name else f"Route ID {rid}"

        search = st.text_input("Search bus route", placeholder="Bus number, route name or ID...",
                               key="map_route_search")
        search_words = search.casefold().split()
        labels = {rid: route_label(rid) for rid in route_options["route_id"].drop_duplicates()}
        matching_ids = [rid for rid, label in labels.items()
                        if all(word in label.casefold() for word in search_words)]
        if search_words:
            matching_ids.sort(key=lambda rid: labels[rid].casefold())
        if not matching_ids:
            st.info("No scheduled routes match. Try another search or choose All activity levels.")
        else:
            selected = st.selectbox("Select bus route", matching_ids, format_func=labels.__getitem__)
            trip_options = result["trips"].loc[result["trips"]["route_id"] == selected].copy()
            # Select an actual trip to avoid combining different route variants.
            trip_meta = trip_options.set_index("trip_id")
            def trip_label(tid):
                row = trip_meta.loc[tid]
                headsign = str(row.get("trip_headsign", "")).strip()
                direction = str(row.get("direction_id", "")).strip()
                return " | ".join(v for v in [f"Trip {tid}", headsign, f"Direction {direction}" if direction else ""] if v)
            trip_id = st.selectbox("Select scheduled trip / direction", trip_options["trip_id"].tolist(), format_func=trip_label,
                                   help="The map connects scheduled GTFS stops in order, not exact road geometry or live bus positions. Google Maps requires internet and a valid API key.")
            points = route_stop_points(result, trip_id)
            selected_row = clusters.loc[clusters["route_id"] == selected].iloc[0]
            c1, c2, c3 = st.columns(3)
            with c1:
                metric_card("Scheduled trips on route", f'{int(selected_row["trip_count"]):,}')
            with c2:
                metric_card("Stops on selected trip", len(points))
            with c3:
                metric_card("Activity cluster", selected_row["activity"])
            if points.empty:
                st.warning("No valid stop coordinates for this trip.")
            else:
                prediction_status = None
                can_show = True
                if mode == "AI Prediction":
                    try:
                        predictions, threshold = predict_passenger_status(result, built_in="gtfs_data" not in st.session_state)
                        route_predictions = predictions[predictions["route_id"] == selected]
                        if route_predictions.empty:
                            st.info("No eligible passenger predictions for this route. Switch to Scheduled Activity to view it.")
                            can_show = False
                        else:
                            hour = st.selectbox("Prediction service hour", sorted(route_predictions["hour"].unique().tolist()), format_func=lambda h: f"{h:02d}:00", key="map_prediction_hour",
                                                help="Simulated route-hour prediction, not a measurement for this trip or individual stops.")
                            pred = route_predictions.loc[route_predictions["hour"] == hour].iloc[0]
                            prediction_status = pred["predicted_status"]
                            a, b, c = st.columns(3)
                            with a:
                                metric_card("Predicted status", prediction_status)
                            with b:
                                metric_card("Model score", f'{pred["model_score"]:.3f}')
                            with c:
                                metric_card("Decision threshold", f"{threshold:.2f}")
                            st.info(pred["recommendation"])
                    except Exception as exc:
                        st.error(f"Unable to generate predictions: {exc}")
                        can_show = False
                if can_show:
                    show_google_route(points, selected_row["activity"], prediction_status)

    with cluster_tab:
        st.subheader("Route activity distribution")
        bar_chart(counts.reindex(groups, fill_value=0).rename("Routes"), colors=ACTIVITY_HEX, color_by_x=True)
        st.subheader("Activity feature comparison")
        scatter_chart(clusters, x="trip_count", y="total_stop_events", color="activity", colors=ACTIVITY_HEX, x_label="Scheduled trips", y_label="Scheduled stop events")


# AI predictions from the trained XGBoost model
elif page == "AI Predictions":
    show_hero("Understand passenger pressure",
              "Explore route-hour predictions and find where scheduled service may not match estimated demand.",
              eyebrow="PREDICTIVE INTELLIGENCE", tags=("Tuned XGBoost", "Balanced vs overcrowded", "Simulated labels"))
    result = st.session_state.get("gtfs_data")
    built_in = result is None
    st.warning("Predictions are based on simulated training labels, not measured passenger counts or live crowding. The model was trained for Bengaluru; other feeds are exploratory only.")
    try:
        if built_in:
            with st.spinner("Loading Bengaluru transit data..."):
                result = load_builtin_gtfs()
        with st.spinner("Generating XGBoost predictions..."):
            predictions, threshold = predict_passenger_status(result, built_in=built_in)
    except Exception as exc:
        st.error(f"Prediction failed: {exc}")
        st.stop()
    st.caption("KSRTC-named routes are excluded using the saved Bengaluru scope or a name-based screen for uploads. No historical passenger totals are assigned to new uploads.")
    counts = predictions["predicted_status"].value_counts()
    a, b, c, d = st.columns(4)
    with a:
        metric_card("Route-hour records", f"{len(predictions):,}")
    with b:
        metric_card("Predicted balanced", f'{counts.get("Balanced", 0):,}')
    with c:
        metric_card("Predicted overcrowded", f'{counts.get("Overcrowded", 0):,}')
    with d:
        metric_card("Decision threshold", f"{threshold:.2f}")
    meta = result["routes"].set_index("route_id")
    def prediction_route_label(rid):
        row = meta.loc[rid]
        return " | ".join(v for v in [rid, str(row.get("route_short_name", "")).strip(), str(row.get("route_long_name", "")).strip()] if v)
    st.subheader("Explore and filter predictions", help="Data source: " + ("Built-in Bengaluru GTFS. Full-feed predictions include training and held-out routes." if built_in else "Last processed GTFS upload.") + " These counts are predictions, not validation metrics.")
    a, b, c = st.columns(3)
    route = a.selectbox("Route", [None] + sorted(predictions["route_id"].unique().tolist()), format_func=lambda rid: "All routes" if rid is None else prediction_route_label(rid))
    hour = b.selectbox("Service hour", [None] + sorted(predictions["hour"].unique().tolist()), format_func=lambda h: "All hours" if h is None else f"{h:02d}:00")
    status = c.selectbox("Predicted status", ["All", "Balanced", "Overcrowded"])
    filtered = predictions.copy()
    if route is not None:
        filtered = filtered[filtered["route_id"] == route]
    if hour is not None:
        filtered = filtered[filtered["hour"] == hour]
    if status != "All":
        filtered = filtered[filtered["predicted_status"] == status]
    filtered = filtered.sort_values("model_score", ascending=False)
    st.caption(f"Showing {len(filtered):,} matching route-hour records. Scores are model outputs, not calibrated probabilities.")
    if not filtered.empty:
        if len(filtered) == 1:
            row = filtered.iloc[0]
            st.info(f'{row["predicted_status"]} | Score: {row["model_score"]:.3f} | {row["recommendation"]}')
        # One chart, built from the current route, hour and status filters.
        # Independent count scales keep the smaller overcrowded series readable.
        visible_statuses = ["Balanced", "Overcrowded"] if status == "All" else [status]
        hourly_counts = (filtered.groupby(["hour", "predicted_status"]).size()
                         .unstack(fill_value=0)
                         .reindex(columns=visible_statuses, fill_value=0)
                         .sort_index())
        st.subheader("Hourly prediction comparison")
        if alt is not None:
            try:
                chart_rows = hourly_counts.rename_axis("hour").reset_index().melt(
                    id_vars="hour", var_name="status", value_name="route_hours")
                chart_rows["service_hour"] = chart_rows["hour"].map(lambda h: f"{int(h):02d}:00")
                hour_order = [f"{int(h):02d}:00" for h in hourly_counts.index]
                lanes = []
                for label in visible_statuses:
                    lane_data = chart_rows.loc[chart_rows["status"] == label].copy()
                    total = int(lane_data["route_hours"].sum())
                    color = STATUS_HEX[label]
                    lane = alt.Chart(lane_data).mark_bar(
                        cornerRadiusTopLeft=5, cornerRadiusTopRight=5,
                        size=30 if len(hour_order) == 1 else 18,
                    ).encode(
                        x=alt.X("service_hour:O", title="Service hour", sort=hour_order,
                                axis=alt.Axis(labelAngle=0, grid=False)),
                        y=alt.Y("route_hours:Q", title="Predicted route-hours",
                                scale=alt.Scale(zero=True, domainMin=0, domainMax=max(1, int(lane_data["route_hours"].max()))),
                                axis=alt.Axis(tickMinStep=1, format=",d")),
                        color=alt.value(color),
                        tooltip=[alt.Tooltip("service_hour:O", title="Service hour"),
                                 alt.Tooltip("status:N", title="Prediction"),
                                 alt.Tooltip("route_hours:Q", title="Route-hours", format=",d")],
                    ).properties(
                        height=155 if len(visible_statuses) == 2 else 270,
                        width="container",
                        title=alt.TitleParams(text=f"{label} · {total:,} route-hours", anchor="start",
                                              color=color, fontSize=15, fontWeight=600),
                    )
                    lanes.append(lane)
                # A single visualization with shared hours, separate labelled count axes.
                chart = (alt.vconcat(*lanes, spacing=22).resolve_scale(x="shared", y="independent")
                         if len(lanes) > 1 else lanes[0])
                chart = (chart.configure(background="transparent")
                         .configure_view(strokeWidth=0)
                         .configure_axis(labelColor="#94A3B8", titleColor="#A9B8CF",
                                         gridColor="rgba(148,163,184,0.14)",
                                         domainColor="rgba(148,163,184,0.3)",
                                         tickColor="rgba(148,163,184,0.3)",
                                         labelFontSize=11, titleFontSize=12))
                _show(chart)
                if len(lanes) > 1:
                    st.caption("Separate count scales; hover over bars for exact values.")
            except Exception:
                bar_chart(hourly_counts, colors=STATUS_HEX, x_label="Service hour",
                          y_label="Predicted route-hour records", stacked=False)
        else:
            bar_chart(hourly_counts, colors=STATUS_HEX, x_label="Service hour",
                      y_label="Predicted route-hour records", stacked=False)
    else:
        st.info("No records match the selected filters.")


# Route suggestions — searchable, planner-friendly view of saved Bengaluru analysis
elif page == "Route Suggestions":
    show_hero("Actionable route recommendations",
              "Find a bus route and review its scheduled-service recommendation.",
              eyebrow="PLANNER WORKSPACE")
    st.caption("Saved Bengaluru scheduled-activity recommendations, not results of a new upload.")
    suggestions = load_csv("route_optimization_suggestions.csv")
    required = {"route_id", "trip_count", "activity_level", "optimization_suggestion"}
    if suggestions is None:
        st.warning("Route suggestions report not found.")
    elif suggestions.empty or not required.issubset(suggestions.columns):
        st.warning("The saved route suggestions report is empty or missing required columns.")
    else:
        suggestions = suggestions.copy()
        suggestions["route_id"] = suggestions["route_id"].astype(str)
        activity_labels = {"low scheduled activity": "Low", "medium scheduled activity": "Medium",
                           "high scheduled activity": "High", "low": "Low", "medium": "Medium", "high": "High"}
        suggestions["display_activity"] = (suggestions["activity_level"].astype(str)
            .str.strip().str.casefold().map(activity_labels).fillna("Unknown"))
        suggestion_counts = suggestions["display_activity"].value_counts()
        if suggestion_counts.get("Unknown", 0):
            st.caption(f"{suggestion_counts['Unknown']:,} records have an unrecognized activity label.")

        # Read only route names from the built-in GTFS, not an unrelated active upload.
        # Keep the report's original recommendations and model outputs unchanged.
        names = {}
        try:
            route_names = pd.read_csv(BASE_DIR / "data" / "processed" / "routes.txt",
                                      dtype=str, keep_default_na=False,
                                      usecols=lambda c: c in {"route_id", "route_short_name", "route_long_name"})
            for record in route_names.drop_duplicates("route_id").to_dict("records"):
                rid = str(record["route_id"])
                short = str(record.get("route_short_name", "")).strip()
                long = str(record.get("route_long_name", "")).strip()
                names[rid] = " | ".join(dict.fromkeys(v for v in (short, long) if v))
        except (OSError, ValueError, KeyError, pd.errors.ParserError):
            st.caption("Route names are unavailable; you can still search by route ID.")

        st.subheader("Find a bus route")
        activities = ["All", "Low", "Medium", "High"]
        if suggestion_counts.get("Unknown", 0):
            activities.append("Unknown")
        selected_activity = st.selectbox("Filter by scheduled activity", activities, key="suggestion_activity")
        available = suggestions if selected_activity == "All" else suggestions[suggestions["display_activity"] == selected_activity]
        route_ids = available["route_id"].drop_duplicates().tolist()
        def suggestion_route_label(rid):
            name = names.get(rid, "")
            return f"{name} | ID {rid}" if name else f"Route ID {rid}"
        route_ids.sort(key=lambda rid: suggestion_route_label(rid).casefold())
        st.caption(f"{len(route_ids):,} matching routes. Type a bus number, route name or route ID in the search box.")
        if not route_ids:
            st.info("No routes match this activity filter.")
        else:
            selected_route = st.selectbox("Search / select bus route", route_ids, index=None,
                placeholder="Type a bus number, route name or ID...", format_func=suggestion_route_label,
                key=f"suggestion_route_{selected_activity}")
            if selected_route is None:
                st.info("Select a route to see its recommended action.")
            else:
                chosen = available.loc[available["route_id"] == selected_route].iloc[0]
                activity = chosen["display_activity"]
                with panel("route_recommendation"):
                    render(f'<div class="map-title">{escape(names.get(selected_route) or f"Route {selected_route}")}</div>')
                    st.caption("Saved Bengaluru route recommendation")
                    trip_count = pd.to_numeric(chosen["trip_count"], errors="coerce")
                    trip_text = f"{int(trip_count):,}" if pd.notna(trip_count) and np.isfinite(trip_count) else "Unavailable"
                    kpi_row([
                        dict(label="Route ID", value=selected_route, icon="route", accent="cyan"),
                        dict(label="Scheduled trips", value=trip_text, icon="clock", accent="cyan"),
                        dict(label="Activity level", value=activity, icon="activity",
                             accent={"Low": "green", "Medium": "blue", "High": "amber"}.get(activity, "cyan")),
                    ], cols=3)
                    st.subheader("Recommended action")
                    recommendation = chosen["optimization_suggestion"]
                    recommendation = str(recommendation) if pd.notna(recommendation) else "No saved recommendation available."
                    callout(recommendation, kind="warn" if activity in ("Low", "High") else "info")
                    st.caption("Scheduled activity is not passenger demand. Review actual ridership, service coverage and fleet feasibility before changing a schedule.")


# Interactive route optimization scenarios -- saved Bengaluru simulation only
elif page == "Optimization Comparison":
    show_hero("Design better service scenarios",
              "Test service changes and see how estimated passenger pressure could improve.",
              eyebrow="SCENARIO LAB · OPERATIONS PLANNING",
              tags=("Before / After", "Interactive controls", "Capacity simulation"))
    st.warning(
        "Scenario-based planning, NOT live occupancy or a validated service recommendation. "
        "Passenger journeys are estimated from historical ridership; bus capacity is assumed."
    )
    if "gtfs_data" in st.session_state:
        st.info(
            "An uploaded GTFS feed is active for route exploration. This optimization page uses "
            "the SAVED Bengaluru passenger simulation only; it does not estimate demand for your upload."
        )

    data_path = REPORT_DIR / "passenger_optimization_results.csv"
    if not data_path.is_file():
        st.error("Saved passenger optimization records not found in reports/.")
        st.stop()

    @st.cache_data(show_spinner=False)
    def get_optimization_input():
        cols = ["route_id", "hour", "estimated_hourly_passengers", "hourly_trip_count"]
        frame = pd.read_csv(data_path, usecols=cols, dtype={"route_id": str})
        values = frame[["estimated_hourly_passengers", "hourly_trip_count"]]
        if frame.empty or values.isna().any().any() or (values < 0).any().any():
            raise ValueError("Invalid or missing passenger estimate / trip count.")
        if (frame["hourly_trip_count"] < 1).any():
            raise ValueError("Hourly trip counts must be positive.")
        return frame

    try:
        inputs = get_optimization_input()
    except Exception as exc:
        st.error(f"Could not prepare optimization data: {exc}")
        st.stop()

    st.subheader("1. Choose your simulation settings")
    c1, c2, c3 = st.columns(3)
    capacity = c1.slider(
        "Assumed passengers per trip slot", min_value=30,
        max_value=100, value=60, step=5,
        help="Scenario capacity, not a verified bus fleet specification."
    )
    target = c2.slider(
        "Target passenger pressure (%)", min_value=60,
        max_value=100, value=100, step=5,
        help="Maximum estimated journeys per trip slot as a percentage of assumed capacity."
    )
    limit = c3.selectbox(
        "Maximum extra slots per route-hour", ["Unlimited", 0, 1, 2, 3, 5, 10],
        help="Limit additional service per route-hour to explore a more constrained scenario."
    )

    st.caption("Both results use the same assumptions. A trip slot is a service-availability estimate, not a separate bus or departure. Overcrowded means estimated pressure above 100%.")

    # Original route-hour passenger estimates are held constant in this what-if simulation.
    scenario = inputs.copy()
    journeys = scenario["estimated_hourly_passengers"].astype(float)
    base_slots = scenario["hourly_trip_count"].astype(int)
    required_slots = np.ceil(journeys / (capacity * target / 100)).astype(int)
    desired_slots = np.maximum(base_slots, required_slots)
    if limit == "Unlimited":
        selected_slots = desired_slots
    else:
        selected_slots = np.minimum(desired_slots, base_slots + int(limit))

    scenario["baseline_slots"] = base_slots
    scenario["optimized_slots"] = selected_slots
    scenario["additional_slots"] = selected_slots - base_slots
    scenario["baseline_pressure_pct"] = journeys / base_slots / capacity * 100
    scenario["optimized_pressure_pct"] = journeys / selected_slots / capacity * 100
    scenario["baseline_status"] = np.where(scenario["baseline_pressure_pct"] > 100, "Overcrowded", "Balanced")
    scenario["optimized_status"] = np.where(scenario["optimized_pressure_pct"] > 100, "Overcrowded", "Balanced")
    scenario["target_unmet"] = scenario["optimized_pressure_pct"] > target + 1e-9
    scenario["recommendation"] = np.where(
        scenario["additional_slots"] > 0,
        "Review feasibility of additional service slots",
        "Maintain and monitor service"
    )

    before_over = int((scenario["baseline_status"] == "Overcrowded").sum())
    after_over = int((scenario["optimized_status"] == "Overcrowded").sum())
    added = int(scenario["additional_slots"].sum())
    affected = int(scenario.loc[scenario["additional_slots"] > 0, "route_id"].nunique())
    unmet = int(scenario["target_unmet"].sum())
    st.subheader("2. See the network-wide impact")
    kpi_row([
        dict(label="Simulated overcrowded route-hours", value=f"{before_over:,} to {after_over:,}", accent="rose", icon="alert"),
        dict(label="Extra trip slots", value=f"{added:,}", accent="cyan", icon="bus"),
        dict(label="Routes with extra slots", value=f"{affected:,}", accent="blue", icon="route"),
        dict(label="Route-hours still above target", value=f"{unmet:,}", accent="amber", icon="target"),
    ], cols=2)
    if unmet:
        st.info(f"{unmet:,} route-hours remain above the selected target. The current settings do not meet the target everywhere.")
    else:
        st.info("All route-hours meet the selected pressure target in this simulation.")

    st.subheader("Before vs after optimization")
    graph = pd.DataFrame({"Route-hours": [before_over, after_over]}, index=["Before", "After"])
    bar_chart(graph, x_label="Simulation stage", y_label="Overcrowded route-hours",
              colors={"Before": "#FB7185", "After": "#34D399"}, color_by_x=True, height=260)
    kpi_row([
        dict(label="Total active trip slots", value=f"{base_slots.sum():,} to {selected_slots.sum():,}", icon="bus", accent="cyan"),
        dict(label="Mean estimated pressure", value=f"{scenario['baseline_pressure_pct'].mean():.2f}% to {scenario['optimized_pressure_pct'].mean():.2f}%", icon="activity", accent="teal"),
        dict(label="Maximum estimated pressure", value=f"{scenario['baseline_pressure_pct'].max():.2f}% to {scenario['optimized_pressure_pct'].max():.2f}%", icon="gauge", accent="purple"),
    ], cols=1)
    st.caption(f"Estimated passenger journeys: {journeys.sum():,.0f} (unchanged). Balanced route-hours: {len(scenario)-before_over:,} before, {len(scenario)-after_over:,} after.")

    hourly = scenario.groupby("hour")[
        ["baseline_pressure_pct", "optimized_pressure_pct"]
    ].mean().rename(columns={
        "baseline_pressure_pct": "Before optimization",
        "optimized_pressure_pct": "After optimization"
    })
    st.subheader("Estimated passenger pressure by hour")
    line_chart(hourly, x_label="GTFS service hour", y_label="Mean pressure (%)", colors=["#FB7185", "#34D399"])

    st.subheader("3. Find a bus route and service hour")
    # This simulation always uses the saved Bengaluru reports, not uploaded route metadata.
    names = {}
    try:
        route_names = pd.read_csv(BASE_DIR / "data" / "processed" / "routes.txt", dtype=str,
                                  keep_default_na=False,
                                  usecols=lambda c: c in {"route_id", "route_short_name", "route_long_name"})
        for record in route_names.drop_duplicates("route_id").to_dict("records"):
            rid = str(record["route_id"])
            short = str(record.get("route_short_name", "")).strip()
            long = str(record.get("route_long_name", "")).strip()
            names[rid] = " | ".join(dict.fromkeys(v for v in (short, long) if v))
    except (OSError, ValueError, KeyError, pd.errors.ParserError):
        st.caption("Route names are unavailable; search by route ID instead.")

    def optimization_route_label(rid):
        name = names.get(rid, "")
        return f"{name} | ID {rid}" if name else f"Route ID {rid}"

    changed_only = st.checkbox("Show only route-hours with suggested extra slots", value=True, key="opt_changed_only")
    filtered = scenario[scenario["additional_slots"] > 0] if changed_only else scenario
    route_ids = sorted(filtered["route_id"].unique().tolist(), key=lambda rid: optimization_route_label(rid).casefold())
    st.caption(f"{len(route_ids):,} matching routes and {len(filtered):,} route-hour records.")
    if not route_ids:
        st.info("No route-hours have additional slots under these settings. Uncheck the filter to explore all routes, including any route-hours still above target.")
    else:
        chosen_route = st.selectbox("Search / select bus route", route_ids, index=None,
                                    format_func=optimization_route_label,
                                    placeholder="Type a bus number, route name or ID...", key="opt_route_search")
        if chosen_route is None:
            st.info("Select a route to compare its service before and after optimization.")
        else:
            route_rows = filtered.loc[filtered["route_id"] == chosen_route].sort_values("hour")
            hours = sorted(route_rows["hour"].unique().tolist())
            chosen_hour = st.selectbox("Select service hour", hours, format_func=lambda h: f"{int(h):02d}:00", key="opt_service_hour")
            row = route_rows.loc[route_rows["hour"] == chosen_hour].iloc[0]
            extra = int(row["additional_slots"])
            with panel("optimization_route_detail"):
                render(f'<div class="map-title">{escape(optimization_route_label(chosen_route))}</div>')
                st.caption(f"Service hour {int(chosen_hour):02d}:00 | Estimated passenger journeys: {row['estimated_hourly_passengers']:,.1f}")
                kpi_row([
                    dict(label="Trip slots before", value=f"{int(row['baseline_slots']):,}", icon="bus", accent="cyan"),
                    dict(label="Trip slots after", value=f"{int(row['optimized_slots']):,}", icon="bus", accent="teal"),
                    dict(label="Extra trip slots", value=f"{extra:,}", icon="route", accent="amber"),
                ], cols=3)
                kpi_row([
                    dict(label="Estimated pressure before", value=f"{row['baseline_pressure_pct']:.2f}%", icon="gauge", accent="rose"),
                    dict(label="Estimated pressure after", value=f"{row['optimized_pressure_pct']:.2f}%", icon="gauge", accent="rose" if row['optimized_status'] == 'Overcrowded' else "teal"),
                ], cols=2)
                st.write(f"Simulated status: {row['baseline_status']} → {row['optimized_status']}")
                st.subheader("Recommended action")
                if extra:
                    message = f"Review feasibility of {extra} additional trip slot{'s' if extra != 1 else ''} for this route-hour."
                elif bool(row["target_unmet"]):
                    message = "No additional slots are assigned under the current settings. Review service limits and capacity; the target remains unmet."
                else:
                    message = "Maintain and monitor service under the selected assumptions."
                if extra and bool(row["target_unmet"]):
                    message += " The selected pressure target remains unmet even with these extra slots."
                callout(message, kind="warn" if extra or bool(row["target_unmet"]) else "info")
                st.caption(f"Selected pressure target: {target}%. Check actual ridership and fleet feasibility before changing service.")

    st.caption(
        "Simulation limitation: historical passenger estimates, constant demand, no verified "
        "on-board crowding, no fleet/driver/cost or operating feasibility constraints. "
        "Unlimited added slots make elimination of proxy overcrowding true by construction."
    )

st.markdown("""<div class="rr-footer">
  <span><strong style="color:#C9EAF7">RouteRanker AI</strong></span>
</div>""", unsafe_allow_html=True)

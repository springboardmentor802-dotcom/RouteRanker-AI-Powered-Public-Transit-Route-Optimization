"""
ui_helpers.py - design-only helpers for RouteRanker AI.

Nothing in this file reads data, runs a model or checks a login.
It only turns values that app.py already calculated into nice-looking
HTML cards, badges and charts.
"""
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

try:  # Altair is installed together with Streamlit.
    import altair as alt
except Exception:  # pragma: no cover - falls back to Streamlit's own charts
    alt = None

BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "assets" / "style.css"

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
    if CSS_PATH.is_file():
        css = CSS_PATH.read_text(encoding="utf-8")
        css = "\n".join(line for line in css.splitlines() if line.strip())
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    else:
        st.warning("assets/style.css was not found, so the default Streamlit style is shown.")


def panel(name):
    """A glass-style card container. Falls back to a bordered box on old Streamlit."""
    try:
        return st.container(key=f"panel_{name}")
    except TypeError:
        return st.container(border=True)


# ----------------------------------------------------------------- badges
BADGES = {
    "scheduled": ("Scheduled \u00b7 GTFS", "cyan"),
    "estimated": ("Estimated data", "amber"),
    "simulated": ("Simulated scenario", "purple"),
    "model": ("AI model output", "teal"),
    "saved": ("Saved report", "slate"),
    "realtime": ("Real-time feed: not connected", "slate"),
}


def badge(kind, label=None):
    text, colour = BADGES.get(kind, (kind, "slate"))
    return f'<span class="badge b-{colour}">{escape(label or text)}</span>'


# ------------------------------------------------------------ page blocks
def page_header(eyebrow, title, subtitle, badges=()):
    chips = "".join(badge(b) for b in badges)
    render(
        f'<div class="page-hero"><div class="hero-text">'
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
            f'<div class="kpi a-{it.get("accent", "cyan")}" style="animation-delay:{i * 60}ms">'
            f'<div class="kpi-top"><span class="kpi-label">{escape(str(it["label"]))}</span>'
            f'<span class="kpi-icon">{icon(it.get("icon", "activity"), 20)}</span></div>'
            f'<div class="kpi-value">{escape(str(it["value"]))}</div>{foot_html}</div>'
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


def data_legend():
    rows = [
        ("scheduled", "Timetable data from GTFS files. It shows what is planned, not where buses are right now."),
        ("estimated", "Passenger journeys derived from historical ridership estimates, not live counts."),
        ("simulated", "What-if scenarios built on assumed bus capacity and service-slot rules."),
        ("model", "XGBoost scores trained on simulated labels. Scores are not calibrated probabilities."),
        ("realtime", "No live vehicle positions or occupancy are connected anywhere in this app."),
    ]
    items = "".join(
        f'<div class="trust-item">{badge(k)}<p>{escape(t)}</p></div>' for k, t in rows
    )
    render(f'<div class="trust-grid">{items}</div>')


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


def sidebar_trust():
    chips = "".join(f'<div class="trust-row">{badge(k)}</div>' for k in ("scheduled", "estimated", "simulated", "model", "realtime"))
    render(f'<div class="sb-trust">{chips}</div>')


def sidebar_user():
    render(
        '<div class="sb-user"><div class="avatar">A</div>'
        '<div><div class="sb-user-name">Administrator</div>'
        '<div class="sb-user-role">Secure session</div></div></div>'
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
        '<div class="login-title">Welcome back</div>'
        '<div class="login-sub">Sign in to access your transit analytics workspace.</div></div>'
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
            layers.insert(0, base.mark_area(opacity=0.12, interpolate="monotone"))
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

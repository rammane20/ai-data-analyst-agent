"""AI Data Analyst Agent - Monochrome Black & White Analytics Frontend.

Run locally:  streamlit run frontend/streamlit_app.py
On Railway:   BACKEND_URL is injected automatically from env vars.
"""
from __future__ import annotations

import base64
import csv
import html as _html
import io
import json
import os
from pathlib import Path

import requests
import streamlit as st

BACKEND_DEFAULT = os.getenv("BACKEND_URL", "http://localhost:8000").strip().rstrip("/")
AUTHOR = "Suyash Mauli Mane"
ASSETS_DIR = Path(__file__).resolve().parent / "assets"

st.set_page_config(
    page_title="AI Data Analyst · Read-Only MongoDB",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def _load_image_data_uri(filename: str) -> str:
    """Return a base64 JPEG data URI for bundled monochrome assets."""
    path = ASSETS_DIR / filename
    if not path.is_file():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


HERO_BANNER_URI = _load_image_data_uri("hero_banner.jpg")
SHIELD_URI = _load_image_data_uri("security_shield.jpg")

# ------------------------------------------------------------------ Pure Monochrome Design System
MONOCHROME_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {{
  --bg: #000000;
  --surface: #080808;
  --surface-hover: #121212;
  --border: rgba(255, 255, 255, 0.14);
  --border-strong: rgba(255, 255, 255, 0.34);
  --text: #ffffff;
  --muted: #a3a3a3;
  --dim: #737373;
}}

/* Global pure black background & crisp white text */
html, body, [class*="css"] {{
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  color: #ffffff;
}}
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {{
  background-color: #000000 !important;
  color: #ffffff !important;
}}
code, pre, .mono {{
  font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace !important;
}}

/* Clean header / chrome */
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{ background: #000000 !important; border-bottom: 1px solid rgba(255,255,255,0.06); }}

.block-container {{
  padding-top: 1.4rem;
  padding-bottom: 5rem;
  max-width: 1220px;
}}

/* Pure black sidebar */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {{
  background-color: #000000 !important;
  border-right: 1px solid var(--border);
}}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] div {{
  color: #ffffff;
}}

/* Text contrast enforcement */
h1, h2, h3, h4, h5, h6, p, li, label, span {{
  color: #ffffff;
}}

/* Hero Banner with Nano Banana Monochrome Art */
.hero-banner {{
  position: relative;
  overflow: hidden;
  border-radius: 16px;
  border: 1px solid var(--border);
  background-color: #000000;
  padding: 2.1rem 1.8rem;
  margin-bottom: 1.15rem;
  min-height: 176px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.1rem;
}}
.hero-bg-img {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: right center;
  opacity: 0.56;
  pointer-events: none;
  mix-blend-mode: lighten;
}}
.hero-scrim {{
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, rgba(0,0,0,0.92) 0%, rgba(0,0,0,0.62) 48%, rgba(0,0,0,0.28) 100%);
  pointer-events: none;
}}
.hero-content {{
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1rem;
}}
.hero-title {{
  margin: 0;
  font-size: 2rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: #ffffff;
  line-height: 1.1;
}}
.hero-sub {{
  margin: 0.45rem 0 0 0;
  font-size: 0.92rem;
  color: #d4d4d4;
  max-width: 580px;
}}
.pill-row {{
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}}
.pill {{
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.28rem 0.72rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 500;
  background: rgba(0, 0, 0, 0.75);
  border: 1px solid var(--border-strong);
  color: #ffffff;
  white-space: nowrap;
}}
.pill-muted {{
  border-color: var(--border);
  color: #d4d4d4;
}}
.dot {{
  width: 7px; height: 7px; border-radius: 50%; display: inline-block;
}}
.dot-online {{ background: #ffffff; box-shadow: 0 0 8px rgba(255,255,255,0.9); }}
.dot-offline {{ background: #525252; border: 1px solid #a3a3a3; }}

/* KPI Strip */
.kpi-grid {{
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.85rem;
  margin-bottom: 1.35rem;
}}
@media (max-width: 820px) {{
  .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}
.kpi-card {{
  padding: 0.95rem 1.1rem;
  border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--border);
}}
.kpi-label {{
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
}}
.kpi-value {{
  margin-top: 0.3rem;
  font-size: 1.5rem;
  font-weight: 700;
  color: #ffffff;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
}}
.kpi-hint {{
  margin-top: 0.16rem;
  font-size: 0.73rem;
  color: var(--dim);
}}

/* Security Feature Strip (Empty State) */
.security-card {{
  display: flex;
  align-items: center;
  gap: 1.25rem;
  padding: 1.15rem 1.3rem;
  margin: 0.4rem auto 1.3rem auto;
  max-width: 780px;
  border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--border);
}}
.security-img {{
  width: 76px;
  height: 76px;
  border-radius: 12px;
  object-fit: cover;
  flex-shrink: 0;
  mix-blend-mode: lighten;
}}
.security-title {{
  font-size: 0.98rem;
  font-weight: 600;
  color: #ffffff;
  margin: 0 0 0.25rem 0;
}}
.security-desc {{
  font-size: 0.84rem;
  color: var(--muted);
  margin: 0;
  line-height: 1.48;
}}

/* Welcome headline */
.welcome-box {{
  text-align: center;
  padding: 0.6rem 1rem 0.4rem 1rem;
}}
.welcome-title {{
  font-size: 1.55rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: #ffffff;
  margin-bottom: 0.35rem;
}}
.welcome-sub {{
  color: var(--muted);
  font-size: 0.9rem;
  max-width: 600px;
  margin: 0 auto 0.9rem auto;
}}

/* Answer Card */
.answer-card {{
  padding: 1rem 1.15rem;
  margin-bottom: 0.75rem;
  border-radius: 12px;
  background: #080808;
  border: 1px solid var(--border-strong);
  border-left: 3px solid #ffffff;
  font-size: 0.98rem;
  line-height: 1.55;
  color: #ffffff;
}}
.answer-card-err {{
  border-style: dashed;
  border-left: 3px solid #a3a3a3;
}}

/* Telemetry Strip */
.meta-strip {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-top: 0.5rem;
  margin-bottom: 0.35rem;
}}
.meta-chip {{
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  padding: 0.22rem 0.58rem;
  border-radius: 8px;
  background: #080808;
  border: 1px solid var(--border);
  color: #e5e5e5;
}}

/* Monochrome Data Table */
.table-wrap {{
  overflow-x: auto;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: #000000;
}}
.pro-table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 0.86rem;
}}
.pro-table thead th {{
  text-align: left;
  padding: 0.68rem 0.9rem;
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #a3a3a3;
  background: #0a0a0a;
  border-bottom: 1px solid var(--border-strong);
}}
.pro-table tbody td {{
  padding: 0.62rem 0.9rem;
  color: #ffffff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}}
.pro-table tbody tr:last-child td {{ border-bottom: none; }}
.pro-table tbody tr:hover {{ background: #121212; }}
.num-col {{
  text-align: right !important;
  font-variant-numeric: tabular-nums;
  font-family: 'JetBrains Mono', monospace;
}}

/* Trace Timeline */
.trace-item {{
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.68rem 0.82rem;
  margin-bottom: 0.45rem;
  border-radius: 10px;
  background: #080808;
  border: 1px solid var(--border);
}}
.trace-badge {{
  min-width: 28px;
  height: 24px;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.72rem;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
}}
.trace-ok {{ background: #ffffff; color: #000000 !important; }}
.trace-fail {{ background: #1a1a1a; color: #ffffff !important; border: 1px solid #a3a3a3; }}
.trace-body {{ flex: 1; min-width: 0; }}
.trace-title {{ font-size: 0.84rem; font-weight: 600; color: #ffffff; }}
.trace-detail {{ font-size: 0.78rem; color: #a3a3a3; margin-top: 0.15rem; word-break: break-word; }}

/* Sidebar Schema Cards */
.sidebar-brand {{
  display: flex;
  align-items: center;
  gap: 0.72rem;
  margin-bottom: 0.9rem;
}}
.sidebar-shield {{
  width: 44px;
  height: 44px;
  border-radius: 10px;
  object-fit: cover;
  border: 1px solid var(--border);
  mix-blend-mode: lighten;
}}
.schema-card {{
  padding: 0.68rem 0.78rem;
  margin-bottom: 0.55rem;
  border-radius: 10px;
  background: #080808;
  border: 1px solid var(--border);
}}
.schema-head {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.82rem;
  font-weight: 600;
  color: #ffffff;
  margin-bottom: 0.35rem;
}}
.schema-count {{
  font-size: 0.7rem;
  font-family: 'JetBrains Mono', monospace;
  color: #000000 !important;
  background: #ffffff;
  padding: 0.1rem 0.45rem;
  border-radius: 999px;
  font-weight: 600;
}}
.field-chip {{
  display: inline-block;
  font-size: 0.67rem;
  font-family: 'JetBrains Mono', monospace;
  color: #d4d4d4;
  background: #121212;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 5px;
  padding: 0.08rem 0.36rem;
  margin: 0.12rem 0.14rem 0 0;
}}

/* Buttons */
div.stButton > button,
div.stDownloadButton > button {{
  border-radius: 10px !important;
  border: 1px solid var(--border) !important;
  background: #080808 !important;
  color: #ffffff !important;
  font-size: 0.84rem !important;
  font-weight: 500 !important;
  padding: 0.62rem 0.9rem !important;
  transition: all 0.15s ease !important;
  text-align: left !important;
}}
div.stButton > button:hover,
div.stDownloadButton > button:hover {{
  border-color: #ffffff !important;
  background: #161616 !important;
  color: #ffffff !important;
}}

/* Chat Messages */
div[data-testid="stChatMessage"] {{
  background: #060606 !important;
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 0.9rem 1.05rem;
  margin-bottom: 0.8rem;
}}

/* Code blocks */
pre, code {{
  background: #0a0a0a !important;
  color: #f5f5f5 !important;
}}
div[data-testid="stCode"] pre {{
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}}

/* Inputs & Chat bar */
div[data-testid="stChatInput"],
div[data-testid="stBottom"],
div[data-testid="stBottom"] > div {{
  background-color: #000000 !important;
}}
div[data-testid="stChatInput"] textarea,
input[type="text"] {{
  background-color: #0a0a0a !important;
  color: #ffffff !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: 12px !important;
}}

/* Expanders & Tabs */
div[data-testid="stExpander"] {{
  background: #060606 !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}}
button[data-baseweb="tab"] {{
  font-size: 0.82rem !important;
  font-weight: 600 !important;
  color: #a3a3a3 !important;
}}
button[data-baseweb="tab"][aria-selected="true"] {{
  color: #ffffff !important;
  border-bottom-color: #ffffff !important;
}}

/* Footer */
.app-footer {{
  text-align: center;
  font-size: 0.75rem;
  color: #737373;
  margin-top: 2.2rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
}}
</style>
"""
st.markdown(MONOCHROME_CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------ Data Helpers
STARTER_PROMPTS = [
    ("REVENUE", "Total revenue in 2026", "What was our total completed revenue in 2026?"),
    ("CATEGORIES", "Top product category", "Which product category generated the most revenue?"),
    ("CHANNELS", "AOV by sales channel", "What is the average order value by channel?"),
    ("CITIES", "Top ordering city", "Which city placed the most orders?"),
    ("TRENDS", "Monthly trend (2026)", "How did orders trend per month in 2026?"),
    ("PRODUCTS", "Top 5 products", "What are the top 5 products by revenue?"),
]


def _fetch_health(url: str) -> tuple[bool, dict | None, str]:
    try:
        resp = requests.get(f"{url}/api/health", timeout=4)
        resp.raise_for_status()
        return True, resp.json(), ""
    except requests.RequestException as exc:
        return False, None, str(exc)


def _fetch_schema(url: str) -> list[dict]:
    try:
        resp = requests.get(f"{url}/api/schema", timeout=5)
        resp.raise_for_status()
        return resp.json().get("collections", [])
    except requests.RequestException:
        return []


def ask_backend(url: str, question: str) -> dict | None:
    try:
        response = requests.post(f"{url}/api/query", json={"question": question}, timeout=120)
        if not response.ok:
            try:
                detail = response.json().get("detail", response.text[:200])
            except ValueError:
                detail = response.text[:200]
            st.error(f"Query failed (HTTP {response.status_code}): {detail}")
            return None
        return response.json()
    except requests.RequestException as exc:
        st.error(f"Query failed: {exc}")
        return None


def _is_numeric_col(rows: list[dict], key: str) -> bool:
    for r in rows[:15]:
        v = r.get(key)
        if v is not None:
            return isinstance(v, (int, float)) and not isinstance(v, bool)
    return False


def _format_cell(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value)


def _rows_to_html(rows: list[dict]) -> str:
    """Render result rows as an XSS-safe monochrome HTML table (no pyarrow/pandas)."""
    if not rows:
        return ""
    headers = list(rows[0].keys())
    numeric_cols = {h for h in headers if _is_numeric_col(rows, h)}

    head_cells = []
    for h in headers:
        cls = ' class="num-col"' if h in numeric_cols else ""
        head_cells.append(f"<th{cls}>{_html.escape(str(h))}</th>")

    body_rows = []
    for row in rows:
        tds = []
        for h in headers:
            cls = ' class="num-col"' if h in numeric_cols else ""
            tds.append(f"<td{cls}>{_html.escape(_format_cell(row.get(h)))}</td>")
        body_rows.append("<tr>" + "".join(tds) + "</tr>")

    return (
        '<div class="table-wrap"><table class="pro-table">'
        f"<thead><tr>{''.join(head_cells)}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table></div>"
    )


def _rows_to_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    headers = list(rows[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def render_chart(chart: dict) -> None:
    import plotly.express as px

    labels = chart.get("labels", [])
    values = chart.get("values", [])
    title = chart.get("title", "")
    chart_type = chart.get("type", "bar")
    mono_palette = ["#FFFFFF", "#E5E5E5", "#C4C4C4", "#A3A3A3", "#858585", "#6B6B6B", "#525252", "#3D3D3D"]

    if chart_type == "pie":
        fig = px.pie(names=labels, values=values, title=title, hole=0.5, color_discrete_sequence=mono_palette)
        fig.update_traces(textposition="inside", textinfo="percent+label", textfont=dict(color="#000000"))
    elif chart_type == "line":
        fig = px.line(
            x=labels, y=values, title=title, markers=True,
            labels={"x": "", "y": ""},
            color_discrete_sequence=["#FFFFFF"],
        )
        fig.update_traces(line=dict(width=2.5, color="#FFFFFF"), marker=dict(size=7, color="#000000", line=dict(width=2, color="#FFFFFF")))
    elif chart_type == "area":
        fig = px.area(
            x=labels, y=values, title=title,
            labels={"x": "", "y": ""},
            color_discrete_sequence=["#D4D4D4"],
        )
    else:
        fig = px.bar(
            x=labels, y=values, title=title,
            labels={"x": "", "y": ""},
            color=labels,
            color_discrete_sequence=mono_palette,
        )
        fig.update_layout(showlegend=False)
        fig.update_traces(marker_line_width=0)

    fig.update_layout(
        paper_bgcolor="#000000",
        plot_bgcolor="#050505",
        font=dict(family="Inter, sans-serif", color="#FFFFFF", size=12),
        title=dict(font=dict(size=14, color="#FFFFFF"), x=0.01),
        margin=dict(l=12, r=12, t=44, b=16),
        height=355,
        xaxis=dict(showgrid=False, linecolor="rgba(255,255,255,0.22)", tickfont=dict(color="#D4D4D4")),
        yaxis=dict(gridcolor="rgba(255,255,255,0.10)", zeroline=False, tickfont=dict(color="#D4D4D4")),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#FFFFFF")),
    )
    st.plotly_chart(fig, use_container_width=True, theme=None)


def render_result(result: dict, msg_idx: int) -> None:
    ok = bool(result.get("success", True))
    card_cls = "answer-card" if ok else "answer-card answer-card-err"
    answer_text = _html.escape(result.get("answer") or "(no answer)")
    st.markdown(f'<div class="{card_cls}">{answer_text}</div>', unsafe_allow_html=True)

    provider = _html.escape(str(result.get("provider", "?")))
    duration = int(result.get("duration_ms", 0))
    retries = int(result.get("retries", 0))
    blocked = int(result.get("malformed_blocked", 0))
    col_used = _html.escape(str(result.get("collection_used") or "-"))
    st.markdown(
        '<div class="meta-strip">'
        f'<span class="meta-chip">{duration} ms</span>'
        f'<span class="meta-chip">LLM: {provider}</span>'
        f'<span class="meta-chip">{blocked} blocked</span>'
        f'<span class="meta-chip">{retries} retries</span>'
        f'<span class="meta-chip">col: {col_used}</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    tab_viz, tab_pipe, tab_trace = st.tabs(["Data & Chart", "Validated Pipeline", "Agent Trace"])

    with tab_viz:
        table = result.get("table")
        chart = result.get("chart")
        has_table = isinstance(table, list) and len(table) > 0
        has_chart = bool(chart)

        if has_chart and has_table:
            c1, c2 = st.columns([1.25, 1], gap="medium")
            with c1:
                render_chart(chart)
            with c2:
                st.markdown(_rows_to_html(table), unsafe_allow_html=True)
                st.download_button(
                    "Download CSV",
                    data=_rows_to_csv(table),
                    file_name=f"analysis_{msg_idx}.csv",
                    mime="text/csv",
                    key=f"csv_{msg_idx}",
                )
        elif has_chart:
            render_chart(chart)
        elif has_table:
            st.markdown(_rows_to_html(table), unsafe_allow_html=True)
            st.download_button(
                "Download CSV",
                data=_rows_to_csv(table),
                file_name=f"analysis_{msg_idx}.csv",
                mime="text/csv",
                key=f"csv_{msg_idx}",
            )
        elif isinstance(table, list):
            st.info("Query executed safely and returned 0 matching rows.")
        else:
            st.caption("No tabular result returned for this message.")

    with tab_pipe:
        pipeline = result.get("pipeline_used")
        if pipeline:
            st.caption(
                f"Executed read-only against collection **`{result.get('collection_used') or '?'}`** "
                "(allowlist + nested validation + `$limit` + `maxTimeMS`)."
            )
            st.code(json.dumps(pipeline, indent=2), language="json")
        else:
            st.caption("No aggregation pipeline was executed for this response.")

    with tab_trace:
        steps = result.get("steps") or []
        if not steps:
            st.caption("No tool steps recorded.")
        for step in steps:
            badge_cls = "trace-ok" if step.get("ok") else "trace-fail"
            symbol = "✓" if step.get("ok") else "!"
            tool_name = _html.escape(str(step.get("tool", "?")))
            detail = _html.escape(str(step.get("detail", "")))
            step_no = _html.escape(str(step.get("step_no", "?")))
            args = step.get("args") or {}
            args_str = ", ".join(f"{k}={v}" for k, v in args.items())
            args_html = f'<div class="trace-detail mono">{_html.escape(args_str)}</div>' if args_str else ""
            st.markdown(
                f'<div class="trace-item">'
                f'<div class="trace-badge {badge_cls}">{step_no}{symbol}</div>'
                f'<div class="trace-body">'
                f'<div class="trace-title mono">{tool_name}</div>'
                f'<div class="trace-detail">{detail}</div>'
                f"{args_html}"
                f"</div></div>",
                unsafe_allow_html=True,
            )


# ------------------------------------------------------------------ Sidebar Cockpit
if "backend_url" not in st.session_state:
    st.session_state["backend_url"] = BACKEND_DEFAULT
if "messages" not in st.session_state:
    st.session_state["messages"] = []

with st.sidebar:
    shield_html = (
        f'<img src="{SHIELD_URI}" class="sidebar-shield" alt="Read-only database shield">'
        if SHIELD_URI
        else '<div style="font-size:1.5rem;">◈</div>'
    )
    st.markdown(
        f'<div class="sidebar-brand">{shield_html}'
        '<div><div style="font-weight:700;font-size:1rem;color:#ffffff;">Data Analyst</div>'
        '<div style="font-size:0.72rem;color:#a3a3a3;">Read-Only MongoDB Guard</div></div></div>',
        unsafe_allow_html=True,
    )

    with st.expander("Connection settings", expanded=False):
        raw_url = st.text_input("Backend API URL", value=st.session_state["backend_url"])
        cleaned_url = raw_url.strip().rstrip("/")
        if cleaned_url != st.session_state["backend_url"]:
            st.session_state["backend_url"] = cleaned_url
            st.session_state.pop("schema_cache", None)

    base_url = st.session_state["backend_url"]
    online, health, health_err = _fetch_health(base_url)

    if online and health:
        st.markdown(
            f'<div class="pill" style="width:100%;justify-content:center;padding:0.42rem 0.7rem;margin-bottom:0.8rem;">'
            f'<span class="dot dot-online"></span> API Online · v{_html.escape(str(health.get("version", "?")))}'
            f"</div>",
            unsafe_allow_html=True,
        )
        if "schema_cache" not in st.session_state:
            st.session_state["schema_cache"] = _fetch_schema(base_url)
    else:
        st.markdown(
            '<div class="pill pill-muted" style="width:100%;justify-content:center;padding:0.42rem 0.7rem;margin-bottom:0.5rem;">'
            '<span class="dot dot-offline"></span> Backend Offline'
            "</div>",
            unsafe_allow_html=True,
        )
        if health_err:
            st.caption(f"Error: {health_err[:120]}")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("+ New chat", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()
    with col_b:
        if st.button("↻ Refresh", use_container_width=True):
            st.session_state.pop("schema_cache", None)
            st.rerun()

    st.divider()
    st.markdown('<div class="kpi-label" style="margin-bottom:0.45rem;">Allowlisted Schema</div>', unsafe_allow_html=True)
    schema_cols = st.session_state.get("schema_cache") or []
    if schema_cols:
        for sc in schema_cols:
            name = _html.escape(str(sc.get("name", "?")))
            cnt = f"{int(sc.get('doc_count', 0)):,}"
            fields = [f for f in sc.get("fields", []) if f != "_id"][:8]
            chips = "".join(f'<span class="field-chip">{_html.escape(str(f))}</span>' for f in fields)
            st.markdown(
                f'<div class="schema-card">'
                f'<div class="schema-head"><span class="mono">{name}</span><span class="schema-count">{cnt}</span></div>'
                f"<div>{chips}</div></div>",
                unsafe_allow_html=True,
            )
    else:
        st.caption("Connect to backend to inspect schema.")

    with st.expander("Database maintenance", expanded=False):
        st.caption("Works on writable/demo DBs. Read-only DB users return HTTP 403 by design.")
        if online and st.button("Seed / reset sample data", use_container_width=True):
            try:
                resp = requests.post(f"{base_url}/api/seed", json={"confirm": True}, timeout=60)
                payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                if resp.ok:
                    counts = payload.get("seeded", {})
                    st.success(", ".join(f"{k}: {v:,}" for k, v in counts.items()))
                    st.session_state.pop("schema_cache", None)
                else:
                    st.error(payload.get("detail", f"Seed failed (HTTP {resp.status_code})"))
            except requests.RequestException as exc:
                st.error(f"Seed failed: {exc}")

# ------------------------------------------------------------------ Hero Banner (with Nano Banana art)
db_label = _html.escape(str((health or {}).get("db_mode", "offline")))
llm_label = _html.escape(str((health or {}).get("llm_provider", "—")))
dot_cls = "dot-online" if online else "dot-offline"
hero_img_html = (
    f'<img src="{HERO_BANNER_URI}" class="hero-bg-img" alt="Monochrome data analytics wave">'
    if HERO_BANNER_URI
    else ""
)

st.markdown(
    f'<div class="hero-banner">'
    f"{hero_img_html}"
    '<div class="hero-scrim"></div>'
    '<div class="hero-content">'
    '<div>'
    '<h1 class="hero-title">AI Data Analyst</h1>'
    '<p class="hero-sub">Ask plain-English questions over MongoDB with schema discovery, nested read-only pipeline guards, and full execution transparency.</p>'
    "</div></div>"
    '<div class="pill-row">'
    f'<span class="pill"><span class="dot {dot_cls}"></span>{db_label}</span>'
    f'<span class="pill pill-muted">LLM: {llm_label}</span>'
    '<span class="pill pill-muted">Read-Only Guard Active</span>'
    '<span class="pill pill-muted">Max 1 Retry</span>'
    "</div></div>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ Live KPI Strip
counts_map = {c["name"]: int(c.get("doc_count", 0)) for c in schema_cols}
st.markdown(
    '<div class="kpi-grid">'
    f'<div class="kpi-card"><div class="kpi-label">Orders</div><div class="kpi-value">{counts_map.get("orders", 0):,}</div><div class="kpi-hint">2024 – 2026 transactions</div></div>'
    f'<div class="kpi-card"><div class="kpi-label">Customers</div><div class="kpi-value">{counts_map.get("customers", 0):,}</div><div class="kpi-hint">Consumer · Corporate · SMB</div></div>'
    f'<div class="kpi-card"><div class="kpi-label">Products</div><div class="kpi-value">{counts_map.get("products", 0):,}</div><div class="kpi-hint">8 e-commerce categories</div></div>'
    '<div class="kpi-card"><div class="kpi-label">Safety Cap</div><div class="kpi-value">100 / 5s</div><div class="kpi-hint">Max rows · maxTimeMS</div></div>'
    "</div>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ Empty State & Security Visual
if not st.session_state["messages"]:
    shield_card_img = (
        f'<img src="{SHIELD_URI}" class="security-img" alt="Read-only database shield">'
        if SHIELD_URI
        else ""
    )
    st.markdown(
        '<div class="welcome-box">'
        '<div class="welcome-title">Ask your database anything.</div>'
        '<div class="welcome-sub">Every query is generated as JSON, recursively checked against our read-only stage allowlist, and returned with its exact validated pipeline.</div>'
        "</div>"
        f'<div class="security-card">{shield_card_img}'
        '<div><p class="security-title">Defense-in-Depth Query Protection</p>'
        '<p class="security-desc">Blocks <code>$out</code>, <code>$merge</code>, <code>$where</code>, <code>$function</code>, and <code>$accumulator</code> at every nesting depth. Allows <code>$lookup</code> / <code>$unionWith</code> only on allowlisted collections with enforced <code>$limit</code> and <code>maxTimeMS</code>.</p>'
        "</div></div>",
        unsafe_allow_html=True,
    )
    row1 = st.columns(3, gap="small")
    row2 = st.columns(3, gap="small")
    for idx, (tag, short, full_q) in enumerate(STARTER_PROMPTS):
        col = row1[idx] if idx < 3 else row2[idx - 3]
        with col:
            if st.button(f"{tag}  ·  {short}\n\n{full_q}", key=f"starter_{idx}", use_container_width=True):
                st.session_state["pending_question"] = full_q

# ------------------------------------------------------------------ Conversation History
for idx, message in enumerate(st.session_state["messages"]):
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            render_result(message["content"], msg_idx=idx)

# ------------------------------------------------------------------ Input & Execution
pending = st.session_state.pop("pending_question", None)
user_input = pending or st.chat_input("Ask about revenue, orders, cities, channels, or products…")

if user_input and online:
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        with st.spinner("Inspecting schema, validating pipeline & querying MongoDB…"):
            result = ask_backend(base_url, user_input)
        if result:
            msg_idx = len(st.session_state["messages"])
            st.session_state["messages"].append({"role": "assistant", "content": result})
            render_result(result, msg_idx=msg_idx)
elif user_input and not online:
    st.warning("Backend API is currently offline. Check Connection settings in the sidebar.")

st.markdown(
    f'<div class="app-footer">AI Data Analyst Agent · Pure Monochrome Edition · Built by {_html.escape(AUTHOR)}</div>',
    unsafe_allow_html=True,
)

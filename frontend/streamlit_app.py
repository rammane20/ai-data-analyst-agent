"""AI Data Analyst Agent - Premium Streamlit Analytics Cockpit.

Run locally:  streamlit run frontend/streamlit_app.py
On Railway:   BACKEND_URL is injected automatically from env vars.
"""
from __future__ import annotations

import csv
import html as _html
import io
import json
import os

import requests
import streamlit as st

BACKEND_DEFAULT = os.getenv("BACKEND_URL", "http://localhost:8000").strip().rstrip("/")
AUTHOR = "Suyash Mauli Mane"

st.set_page_config(
    page_title="AI Data Analyst · Read-Only MongoDB Copilot",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ Design System
PREMIUM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg: #070b14;
  --surface: rgba(15, 23, 42, 0.72);
  --surface-strong: rgba(17, 24, 39, 0.92);
  --border: rgba(148, 163, 184, 0.14);
  --border-accent: rgba(99, 102, 241, 0.42);
  --text: #f1f5f9;
  --muted: #94a3b8;
  --indigo: #6366f1;
  --cyan: #22d3ee;
  --emerald: #10b981;
  --amber: #f59e0b;
  --rose: #f43f5e;
}

/* Global canvas & typography */
html, body, [class*="css"] {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}
.stApp {
  background:
    radial-gradient(ellipse 80% 50% at 15% -10%, rgba(99, 102, 241, 0.16), transparent 60%),
    radial-gradient(ellipse 60% 45% at 90% 0%, rgba(34, 211, 238, 0.10), transparent 55%),
    var(--bg);
  color: var(--text);
}
code, pre, .mono {
  font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace !important;
}

/* Hide default chrome noise */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

/* Main container spacing */
.block-container {
  padding-top: 1.5rem;
  padding-bottom: 5rem;
  max-width: 1220px;
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(10, 15, 28, 0.98) 0%, rgba(7, 11, 20, 0.98) 100%);
  border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] .block-container {
  padding-top: 1.25rem;
}

/* Brand Header */
.hero-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 1.15rem 1.4rem;
  margin-bottom: 1.1rem;
  border-radius: 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  backdrop-filter: blur(14px);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
}
.hero-left { display: flex; align-items: center; gap: 0.95rem; }
.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  font-weight: 700;
  color: #ffffff;
  background: linear-gradient(135deg, var(--indigo) 0%, var(--cyan) 100%);
  box-shadow: 0 0 24px rgba(99, 102, 241, 0.35);
}
.hero-title {
  margin: 0;
  font-size: 1.32rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text);
}
.hero-sub {
  margin: 0.1rem 0 0 0;
  font-size: 0.84rem;
  color: var(--muted);
}
.pill-row { display: flex; flex-wrap: wrap; gap: 0.45rem; align-items: center; }
.pill {
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
  padding: 0.28rem 0.7rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 500;
  background: rgba(30, 41, 59, 0.75);
  border: 1px solid var(--border);
  color: #cbd5e1;
  white-space: nowrap;
}
.pill-ok { border-color: rgba(16, 185, 129, 0.38); color: #6ee7b7; background: rgba(16, 185, 129, 0.10); }
.pill-err { border-color: rgba(244, 63, 94, 0.38); color: #fda4af; background: rgba(244, 63, 94, 0.10); }
.pill-accent { border-color: rgba(99, 102, 241, 0.38); color: #c7d2fe; background: rgba(99, 102, 241, 0.12); }
.dot {
  width: 7px; height: 7px; border-radius: 50%; display: inline-block;
}
.dot-ok { background: var(--emerald); box-shadow: 0 0 8px var(--emerald); }
.dot-err { background: var(--rose); box-shadow: 0 0 8px var(--rose); }

/* KPI Strip */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.85rem;
  margin-bottom: 1.35rem;
}
@media (max-width: 820px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.kpi-card {
  padding: 0.9rem 1.05rem;
  border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--border);
  backdrop-filter: blur(10px);
}
.kpi-label {
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--muted);
}
.kpi-value {
  margin-top: 0.28rem;
  font-size: 1.45rem;
  font-weight: 700;
  color: var(--text);
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
}
.kpi-hint {
  margin-top: 0.15rem;
  font-size: 0.73rem;
  color: #64748b;
}

/* Answer Banner */
.answer-card {
  padding: 1rem 1.15rem;
  margin-bottom: 0.8rem;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.10), rgba(15, 23, 42, 0.85));
  border: 1px solid var(--border-accent);
  border-left: 3px solid var(--indigo);
  font-size: 0.98rem;
  line-height: 1.55;
  color: var(--text);
}
.answer-card-err {
  background: linear-gradient(135deg, rgba(244, 63, 94, 0.10), rgba(15, 23, 42, 0.85));
  border-color: rgba(244, 63, 94, 0.35);
  border-left: 3px solid var(--rose);
}

/* Telemetry Strip */
.meta-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-top: 0.55rem;
  margin-bottom: 0.35rem;
}
.meta-chip {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  padding: 0.22rem 0.58rem;
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.8);
  border: 1px solid var(--border);
  color: #cbd5e1;
}

/* Data Table */
.table-wrap {
  overflow-x: auto;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: rgba(10, 15, 28, 0.78);
}
.pro-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.86rem;
}
.pro-table thead th {
  text-align: left;
  padding: 0.68rem 0.9rem;
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #94a3b8;
  background: rgba(30, 41, 59, 0.55);
  border-bottom: 1px solid var(--border);
}
.pro-table tbody td {
  padding: 0.62rem 0.9rem;
  color: #e2e8f0;
  border-bottom: 1px solid rgba(148, 163, 184, 0.08);
}
.pro-table tbody tr:last-child td { border-bottom: none; }
.pro-table tbody tr:hover { background: rgba(99, 102, 241, 0.08); }
.num-col {
  text-align: right !important;
  font-variant-numeric: tabular-nums;
  font-family: 'JetBrains Mono', monospace;
}

/* Trace Timeline */
.trace-item {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.65rem 0.8rem;
  margin-bottom: 0.45rem;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.7);
  border: 1px solid var(--border);
}
.trace-badge {
  min-width: 24px;
  height: 24px;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.74rem;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
}
.trace-ok { background: rgba(16, 185, 129, 0.16); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.35); }
.trace-fail { background: rgba(244, 63, 94, 0.16); color: #fda4af; border: 1px solid rgba(244, 63, 94, 0.35); }
.trace-body { flex: 1; min-width: 0; }
.trace-title { font-size: 0.84rem; font-weight: 600; color: var(--text); }
.trace-detail { font-size: 0.78rem; color: var(--muted); margin-top: 0.15rem; word-break: break-word; }

/* Welcome Empty State */
.welcome-box {
  text-align: center;
  padding: 1.4rem 1rem 0.8rem 1rem;
}
.welcome-title {
  font-size: 1.55rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  background: linear-gradient(90deg, #f8fafc 0%, #a5b4fc 55%, #67e8f9 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-bottom: 0.35rem;
}
.welcome-sub {
  color: var(--muted);
  font-size: 0.92rem;
  max-width: 600px;
  margin: 0 auto 1.25rem auto;
}

/* Schema Pills in Sidebar */
.schema-card {
  padding: 0.65rem 0.75rem;
  margin-bottom: 0.55rem;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.65);
  border: 1px solid var(--border);
}
.schema-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.35rem;
}
.schema-count {
  font-size: 0.7rem;
  font-family: 'JetBrains Mono', monospace;
  color: #a5b4fc;
  background: rgba(99, 102, 241, 0.15);
  padding: 0.1rem 0.45rem;
  border-radius: 999px;
}
.field-chip {
  display: inline-block;
  font-size: 0.67rem;
  font-family: 'JetBrains Mono', monospace;
  color: #94a3b8;
  background: rgba(30, 41, 59, 0.7);
  border: 1px solid rgba(148, 163, 184, 0.12);
  border-radius: 5px;
  padding: 0.08rem 0.36rem;
  margin: 0.12rem 0.14rem 0 0;
}

/* Buttons polish */
div.stButton > button {
  border-radius: 11px !important;
  border: 1px solid var(--border) !important;
  background: rgba(15, 23, 42, 0.78) !important;
  color: #e2e8f0 !important;
  font-size: 0.84rem !important;
  font-weight: 500 !important;
  padding: 0.6rem 0.85rem !important;
  transition: all 0.16s ease !important;
  text-align: left !important;
}
div.stButton > button:hover {
  border-color: var(--border-accent) !important;
  background: rgba(99, 102, 241, 0.14) !important;
  color: #ffffff !important;
  transform: translateY(-1px);
}

/* Chat messages polish */
div[data-testid="stChatMessage"] {
  background: rgba(15, 23, 42, 0.46);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 0.85rem 1rem;
  margin-bottom: 0.8rem;
}

/* Tabs polish */
button[data-baseweb="tab"] {
  font-size: 0.82rem !important;
  font-weight: 600 !important;
  color: #94a3b8 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
  color: #e0e7ff !important;
}

/* Chat input bar */
div[data-testid="stChatInput"] textarea {
  border-radius: 12px !important;
}

.app-footer {
  text-align: center;
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 2rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
}
</style>
"""
st.markdown(PREMIUM_CSS, unsafe_allow_html=True)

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
    """Render result rows as an XSS-safe styled HTML table (no pyarrow/pandas needed)."""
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
    """Convert rows to CSV using stdlib only."""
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
    palette = ["#6366f1", "#22d3ee", "#818cf8", "#38bdf8", "#a78bfa", "#34d399", "#f472b6", "#fbbf24"]

    if chart_type == "pie":
        fig = px.pie(names=labels, values=values, title=title, hole=0.48, color_discrete_sequence=palette)
        fig.update_traces(textposition="inside", textinfo="percent+label")
    elif chart_type == "line":
        fig = px.line(
            x=labels, y=values, title=title, markers=True,
            labels={"x": "", "y": ""},
            color_discrete_sequence=["#22d3ee"],
        )
        fig.update_traces(line=dict(width=3), marker=dict(size=7, color="#6366f1", line=dict(width=1.5, color="#22d3ee")))
    elif chart_type == "area":
        fig = px.area(
            x=labels, y=values, title=title,
            labels={"x": "", "y": ""},
            color_discrete_sequence=["#6366f1"],
        )
    else:
        fig = px.bar(
            x=labels, y=values, title=title,
            labels={"x": "", "y": ""},
            color=labels,
            color_discrete_sequence=palette,
        )
        fig.update_layout(showlegend=False)
        fig.update_traces(marker_line_width=0)

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.35)",
        font=dict(family="Inter, sans-serif", color="#cbd5e1", size=12),
        title=dict(font=dict(size=14, color="#f1f5f9"), x=0.01),
        margin=dict(l=12, r=12, t=44, b=16),
        height=355,
        xaxis=dict(showgrid=False, linecolor="rgba(148,163,184,0.18)"),
        yaxis=dict(gridcolor="rgba(148,163,184,0.12)", zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#cbd5e1")),
    )
    st.plotly_chart(fig, use_container_width=True, theme=None)


def render_result(result: dict, msg_idx: int) -> None:
    ok = bool(result.get("success", True))
    card_cls = "answer-card" if ok else "answer-card answer-card-err"
    answer_text = _html.escape(result.get("answer") or "(no answer)")
    st.markdown(f'<div class="{card_cls}">{answer_text}</div>', unsafe_allow_html=True)

    # Telemetry strip
    provider = _html.escape(str(result.get("provider", "?")))
    duration = int(result.get("duration_ms", 0))
    retries = int(result.get("retries", 0))
    blocked = int(result.get("malformed_blocked", 0))
    col_used = _html.escape(str(result.get("collection_used") or "-"))
    st.markdown(
        '<div class="meta-strip">'
        f'<span class="meta-chip">⏱ {duration} ms</span>'
        f'<span class="meta-chip">◈ {provider}</span>'
        f'<span class="meta-chip">⛨ {blocked} blocked</span>'
        f'<span class="meta-chip">↻ {retries} retries</span>'
        f'<span class="meta-chip">◎ {col_used}</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    tab_viz, tab_pipe, tab_trace = st.tabs(["📊 Data & Chart", "🔍 Validated Pipeline", "🛠 Agent Trace"])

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
                    "⬇ Download CSV",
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
                "⬇ Download CSV",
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
            st.caption(f"Executed read-only against collection **`{result.get('collection_used') or '?'}`** (guarded with allowlist + `$limit` + `maxTimeMS`).")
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
                f'<div class="trace-badge {badge_cls}">{step_no}·{symbol}</div>'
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
    st.markdown(
        '<div style="display:flex;align-items:center;gap:0.65rem;margin-bottom:0.85rem;">'
        '<div class="brand-mark" style="width:34px;height:34px;font-size:1rem;border-radius:9px;">◈</div>'
        '<div><div style="font-weight:700;font-size:0.98rem;color:#f1f5f9;">Data Analyst</div>'
        '<div style="font-size:0.72rem;color:#94a3b8;">Read-Only MongoDB Copilot</div></div></div>',
        unsafe_allow_html=True,
    )

    with st.expander("⚙ Connection settings", expanded=False):
        raw_url = st.text_input("Backend API URL", value=st.session_state["backend_url"])
        cleaned_url = raw_url.strip().rstrip("/")
        if cleaned_url != st.session_state["backend_url"]:
            st.session_state["backend_url"] = cleaned_url
            st.session_state.pop("schema_cache", None)

    base_url = st.session_state["backend_url"]
    online, health, health_err = _fetch_health(base_url)

    if online and health:
        st.markdown(
            f'<div class="pill pill-ok" style="width:100%;justify-content:center;padding:0.42rem 0.7rem;margin-bottom:0.8rem;">'
            f'<span class="dot dot-ok"></span> API Online · v{_html.escape(str(health.get("version", "?")))}'
            f'</div>',
            unsafe_allow_html=True,
        )
        if "schema_cache" not in st.session_state:
            st.session_state["schema_cache"] = _fetch_schema(base_url)
    else:
        st.markdown(
            '<div class="pill pill-err" style="width:100%;justify-content:center;padding:0.42rem 0.7rem;margin-bottom:0.5rem;">'
            '<span class="dot dot-err"></span> Backend Offline'
            '</div>',
            unsafe_allow_html=True,
        )
        if health_err:
            st.caption(f"Error: {health_err[:120]}")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("＋ New chat", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()
    with col_b:
        if st.button("↻ Refresh DB", use_container_width=True):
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
                f'<div>{chips}</div></div>',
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

# ------------------------------------------------------------------ Hero Header
db_label = _html.escape(str((health or {}).get("db_mode", "offline")))
llm_label = _html.escape(str((health or {}).get("llm_provider", "—")))
status_pill = (
    f'<span class="pill pill-ok"><span class="dot dot-ok"></span>{db_label}</span>'
    if online
    else '<span class="pill pill-err"><span class="dot dot-err"></span>offline</span>'
)

st.markdown(
    '<div class="hero-header">'
    '<div class="hero-left">'
    '<div class="brand-mark">◈</div>'
    '<div>'
    '<h1 class="hero-title">AI Data Analyst</h1>'
    '<p class="hero-sub">Natural-language MongoDB intelligence with strict read-only pipeline guards</p>'
    '</div></div>'
    '<div class="pill-row">'
    f"{status_pill}"
    f'<span class="pill pill-accent">LLM: {llm_label}</span>'
    '<span class="pill">⛨ Read-Only Guard</span>'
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
    '<div class="kpi-card"><div class="kpi-label">Safety Cap</div><div class="kpi-value">100 / 5s</div><div class="kpi-hint">Max rows · maxTimeMS · 1 retry</div></div>'
    "</div>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ Welcome Prompt Grid
if not st.session_state["messages"]:
    st.markdown(
        '<div class="welcome-box">'
        '<div class="welcome-title">Ask your database anything.</div>'
        '<div class="welcome-sub">Every question produces a schema-grounded, validated read-only aggregation pipeline with visual charts, CSV export, and a full execution trace.</div>'
        "</div>",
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
    avatar = "🧑" if message["role"] == "user" else "◈"
    with st.chat_message(message["role"], avatar=avatar):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            render_result(message["content"], msg_idx=idx)

# ------------------------------------------------------------------ Input & Execution
pending = st.session_state.pop("pending_question", None)
user_input = pending or st.chat_input("Ask a question about revenue, orders, cities, channels, or products…")

if user_input and online:
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_input)
    with st.chat_message("assistant", avatar="◈"):
        with st.spinner("Inspecting schema, validating pipeline & querying MongoDB…"):
            result = ask_backend(base_url, user_input)
        if result:
            msg_idx = len(st.session_state["messages"])
            st.session_state["messages"].append({"role": "assistant", "content": result})
            render_result(result, msg_idx=msg_idx)
elif user_input and not online:
    st.warning("Backend API is currently offline. Check Connection settings in the sidebar.")

st.markdown(
    f'<div class="app-footer">AI Data Analyst Agent · Read-only MongoDB aggregation guard · Built by {_html.escape(AUTHOR)}</div>',
    unsafe_allow_html=True,
)

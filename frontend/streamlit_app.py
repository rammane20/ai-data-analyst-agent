"""AI Data Analyst Agent - Streamlit chat frontend.

Run:  streamlit run frontend/streamlit_app.py
Make sure the FastAPI backend is running on http://localhost:8000 first.
"""
from __future__ import annotations

import html as _html
import json
import os

import requests
import streamlit as st

BACKEND_DEFAULT = os.getenv("BACKEND_URL", "http://localhost:8000").strip().rstrip("/")
AUTHOR = "Suyash Mauli Mane"

st.set_page_config(page_title="AI Data Analyst Agent", page_icon="📊", layout="wide")
st.title("📊 AI Data Analyst Agent")
st.caption(
    f"Ask questions in plain English — the agent plans, writes and validates read-only "
    f"MongoDB aggregations. Built by **{AUTHOR}** (suyashmane97@gmail.com)"
)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("Connection")
    raw_url = st.text_input("Backend URL", value=st.session_state.get("backend_url", BACKEND_DEFAULT))
    base_url = raw_url.strip().rstrip("/")
    st.session_state["backend_url"] = base_url

    try:
        health_resp = requests.get(f"{base_url}/api/health", timeout=3)
        health_resp.raise_for_status()
        health = health_resp.json()
        st.success(f"Backend online · {health['version']}")
        st.caption(f"DB: {health['db_mode']}  |  LLM: {health['llm_provider']}")
        online = True
    except requests.RequestException as exc:
        st.error(f"Backend offline or unreachable ({exc}).\nStart it with: `uvicorn app.main:app --reload`")
        online = False

    st.divider()
    st.header("Demo data")
    st.caption(
        "Seeds demo data on writable/demo DBs. On read-only Docker MongoDB, "
        "run `python -m app.db.seed` with `MONGODB_SEED_URI` instead."
    )
    if online and st.button("Seed / reset demo data"):
        try:
            resp = requests.post(f"{base_url}/api/seed", json={"confirm": True}, timeout=60)
            payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            if resp.ok:
                counts = payload.get("seeded", {})
                st.success(", ".join(f"{k}: {v}" for k, v in counts.items()))
            else:
                st.error(payload.get("detail", f"Seed failed (HTTP {resp.status_code})"))
        except requests.RequestException as exc:
            st.error(f"Seed request failed: {exc}")

    st.divider()
    st.header("Try asking")
    examples = [
        "What was our total completed revenue in 2026?",
        "Which product category generated the most revenue?",
        "What is the average order value by channel?",
        "Which city placed the most orders?",
        "How did orders trend per month in 2026?",
        "What are the top 5 products by revenue?",
    ]
    for example in examples:
        if st.button(example, use_container_width=True):
            st.session_state["pending_question"] = example


# ------------------------------------------------------------------ helpers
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


def render_chart(chart: dict) -> None:
    import plotly.express as px

    labels = chart.get("labels", [])
    values = chart.get("values", [])
    title = chart.get("title", "")
    chart_type = chart.get("type", "bar")

    if chart_type == "pie":
        fig = px.pie(names=labels, values=values, title=title)
    elif chart_type == "line":
        fig = px.line(x=labels, y=values, title=title, markers=True, labels={"x": "label", "y": "value"})
    elif chart_type == "area":
        fig = px.area(x=labels, y=values, title=title, labels={"x": "label", "y": "value"})
    else:
        fig = px.bar(x=labels, y=values, title=title, labels={"x": "label", "y": "value"})
    fig.update_layout(margin=dict(l=10, r=10, t=45, b=10), height=380)
    st.plotly_chart(fig, use_container_width=True)


def _rows_to_html(rows: list[dict]) -> str:
    """Render result rows as an escaped HTML table (avoids heavy pyarrow dependency)."""
    if not rows:
        return ""
    headers = list(rows[0].keys())
    cell_css = 'style="padding:6px 10px;border-bottom:1px solid rgba(128,128,128,0.25);text-align:left"'
    esc = lambda v: _html.escape(str(v) if v is not None else "-")
    head = "".join(f"<th {cell_css}>{esc(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td {cell_css}>{esc(r.get(h))}</td>" for h in headers) + "</tr>"
        for r in rows
    )
    return (
        '<div style="overflow-x:auto">'
        '<table style="border-collapse:collapse;width:100%;font-size:0.9rem">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody>"
        "</table></div>"
    )


def render_result(result: dict) -> None:
    st.markdown(result.get("answer") or "_(no answer)_")

    table = result.get("table")
    if isinstance(table, list):
        if table:
            st.markdown(_rows_to_html(table), unsafe_allow_html=True)
        else:
            st.info("Query returned 0 rows.")

    if result.get("chart"):
        render_chart(result["chart"])

    if result.get("pipeline_used"):
        col_name = result.get("collection_used") or "?"
        with st.expander(f"🔍 Validated MongoDB pipeline (`{col_name}`)"):
            st.code(json.dumps(result["pipeline_used"], indent=2), language="json")

    meta = (
        f"`{result.get('provider', '?')}` · {result.get('duration_ms', 0)} ms · "
        f"{result.get('retries', 0)} retries · "
        f"{result.get('malformed_blocked', 0)} malformed pipelines blocked"
    )
    st.caption(meta)

    with st.expander("🛠 Agent steps"):
        for step in result.get("steps", []):
            icon = "✅" if step["ok"] else "❌"
            args = ", ".join(f"{k}={v}" for k, v in step["args"].items())
            st.markdown(f"**{step['step_no']}. {icon} `{step['tool']}`** — {step['detail']}")
            if args:
                st.code(args, language="text")


# ------------------------------------------------------------------ chat loop
if "messages" not in st.session_state:
    st.session_state["messages"] = []

for message in st.session_state["messages"]:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            render_result(message["content"])

pending = st.session_state.pop("pending_question", None)
user_input = pending or st.chat_input("Ask a question about the data…")
if user_input and online:
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        with st.spinner("Agent thinking…"):
            result = ask_backend(st.session_state["backend_url"], user_input)
        if result:
            st.session_state["messages"].append({"role": "assistant", "content": result})
            render_result(result)
elif user_input and not online:
    st.warning("Start the FastAPI backend first (see sidebar).")

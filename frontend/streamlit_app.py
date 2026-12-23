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
PIPELINE_FLOW_URI = _load_image_data_uri("pipeline_flow.jpg")
GROWTH_CHART_URI = _load_image_data_uri("growth_chart.jpg")
AI_CORE_URI = _load_image_data_uri("ai_core.jpg")

# ------------------------------------------------------------------ Monochrome Design System v2
MONOCHROME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --bg: #000000;
  --surface: #070707;
  --surface-elevated: #0d0d0d;
  --surface-hover: #141414;
  --border: rgba(255, 255, 255, 0.12);
  --border-mid: rgba(255, 255, 255, 0.22);
  --border-strong: rgba(255, 255, 255, 0.42);
  --text: #ffffff;
  --text-soft: #e5e5e5;
  --muted: #a3a3a3;
  --dim: #737373;
  --nav-h: 58px;
}

/* Smooth scrolling + subtle architectural scrollbar */
html {
  scroll-behavior: smooth;
}
::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: #000000; }
::-webkit-scrollbar-thumb { background: #262626; border-radius: 999px; }
::-webkit-scrollbar-thumb:hover { background: #404040; }

/* Pure black canvas with ultra-faint architectural grid */
html, body, [class*="css"] {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  color: var(--text);
}
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
  background-color: #000000 !important;
  background-image:
    linear-gradient(to right, rgba(255, 255, 255, 0.024) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.024) 1px, transparent 1px) !important;
  background-size: 56px 56px !important;
  color: var(--text) !important;
}
code, pre, .mono {
  font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace !important;
}

/* Hide Streamlit default footer/menu, keep sidebar toggle clickable inside top navbar */
#MainMenu { visibility: hidden !important; }
footer { visibility: hidden !important; }
[data-testid="stToolbarActions"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"] {
  display: none !important;
}
header[data-testid="stHeader"] {
  position: fixed !important;
  top: 0 !important;
  left: 0 !important;
  height: var(--nav-h) !important;
  width: 64px !important;
  background: transparent !important;
  z-index: 1000002 !important;
  display: flex !important;
  align-items: center !important;
  padding-left: 8px !important;
}
header[data-testid="stHeader"] button,
[data-testid="collapsedControl"] button,
[data-testid="stSidebarCollapseButton"] button {
  color: #ffffff !important;
  background: rgba(255, 255, 255, 0.06) !important;
  border: 1px solid rgba(255, 255, 255, 0.16) !important;
  border-radius: 8px !important;
}
header[data-testid="stHeader"] button:hover,
[data-testid="collapsedControl"] button:hover {
  background: rgba(255, 255, 255, 0.16) !important;
  border-color: #ffffff !important;
}

/* Fixed full-width top navbar */
.top-navbar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--nav-h);
  z-index: 1000000;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1.4rem 0 3.7rem;
  background: rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-bottom: 1px solid var(--border);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.65);
}
.nav-brand,
.nav-brand:hover,
.nav-brand:visited,
.nav-brand * {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  text-decoration: none !important;
  color: #ffffff !important;
}
.nav-brand span {
  display: inline !important;
  text-decoration: none !important;
}
.nav-logo {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  object-fit: cover;
  border: 1px solid rgba(255, 255, 255, 0.25);
  mix-blend-mode: lighten;
}
.nav-wordmark {
  font-size: 0.88rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: #ffffff;
}
.nav-sep {
  color: #525252;
  font-weight: 400;
  font-size: 0.9rem;
}
.nav-sub {
  font-size: 0.78rem;
  color: #a3a3a3;
  font-family: 'JetBrains Mono', monospace;
}
.nav-links {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}
@media (max-width: 820px) {
  .nav-links { display: none; }
}
.nav-link {
  text-decoration: none !important;
  color: #a3a3a3 !important;
  font-size: 0.8rem;
  font-weight: 500;
  padding: 0.36rem 0.72rem;
  border-radius: 8px;
  transition: all 0.16s ease;
  border: 1px solid transparent;
}
.nav-link:hover {
  color: #ffffff !important;
  background: rgba(255, 255, 255, 0.07);
  border-color: rgba(255, 255, 255, 0.12);
}
.nav-right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}
.nav-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
  padding: 0.24rem 0.62rem;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
  background: #0a0a0a;
  border: 1px solid var(--border-mid);
  color: #ffffff;
  white-space: nowrap;
}
.nav-pill-ghost {
  border-color: var(--border);
  color: #a3a3a3;
  font-weight: 500;
}

/* Main content pushed cleanly below fixed navbar */
.block-container {
  padding-top: calc(var(--nav-h) + 1.35rem) !important;
  padding-bottom: 5.5rem !important;
  max-width: 1200px !important;
}

/* Anchor scroll offsets so fixed navbar never hides section headers */
.anchor-target {
  scroll-margin-top: calc(var(--nav-h) + 18px);
}

/* Sidebar anchored cleanly below the fixed top navbar */
section[data-testid="stSidebar"] {
  top: var(--nav-h) !important;
  height: calc(100vh - var(--nav-h)) !important;
  background: #030303 !important;
  border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] > div {
  background: #030303 !important;
  padding-top: 1rem !important;
}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] div {
  color: #ffffff;
}
hr {
  border-color: rgba(255, 255, 255, 0.09) !important;
  margin: 0.9rem 0 !important;
}

/* General text contrast */
h1, h2, h3, h4, h5, h6, p, li, label, span {
  color: #ffffff;
}

/* Status dots */
.dot { width: 6px; height: 6px; border-radius: 50%; display: inline-block; }
.dot-online { background: #ffffff; box-shadow: 0 0 8px rgba(255, 255, 255, 0.95); }
.dot-offline { background: #404040; border: 1px solid #a3a3a3; }

/* Hero Banner */
.hero-banner {
  position: relative;
  overflow: hidden;
  border-radius: 18px;
  border: 1px solid var(--border-mid);
  background-color: #000000;
  padding: 2.3rem 2rem;
  margin-bottom: 1.2rem;
  min-height: 188px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.15rem;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.09), 0 18px 48px rgba(0, 0, 0, 0.7);
}
.hero-bg-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: right center;
  opacity: 0.62;
  pointer-events: none;
  mix-blend-mode: lighten;
}
.hero-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.72) 44%, rgba(0,0,0,0.22) 100%);
  pointer-events: none;
}
.hero-kicker {
  position: relative;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.68rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #a3a3a3;
  margin-bottom: 0.45rem;
}
.hero-content {
  position: relative;
  z-index: 2;
  max-width: 650px;
}
.hero-title {
  margin: 0;
  font-size: 2.25rem;
  font-weight: 700;
  letter-spacing: -0.035em;
  color: #ffffff;
  line-height: 1.08;
}
.hero-sub {
  margin: 0.55rem 0 0 0;
  font-size: 0.94rem;
  color: #d4d4d4;
  line-height: 1.55;
}
.pill-row {
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  align-items: center;
}
.pill {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.28rem 0.72rem;
  border-radius: 999px;
  font-size: 0.73rem;
  font-weight: 500;
  background: rgba(0, 0, 0, 0.8);
  border: 1px solid var(--border-mid);
  color: #ffffff;
  white-space: nowrap;
}
.pill-muted {
  border-color: var(--border);
  color: #d4d4d4;
}

/* KPI Strip */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.9rem;
  margin-bottom: 1.5rem;
}
@media (max-width: 820px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.kpi-card {
  position: relative;
  padding: 1.05rem 1.15rem;
  border-radius: 14px;
  background: linear-gradient(180deg, #0b0b0b 0%, #050505 100%);
  border: 1px solid var(--border);
  border-top: 1px solid rgba(255, 255, 255, 0.24);
  transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.2s ease;
}
.kpi-card:hover {
  transform: translateY(-2px);
  border-color: var(--border-strong);
}
.kpi-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.kpi-label {
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
}
.kpi-icon {
  font-size: 0.85rem;
  color: #737373;
  font-family: 'JetBrains Mono', monospace;
}
.kpi-value {
  margin-top: 0.42rem;
  font-size: 1.68rem;
  font-weight: 700;
  color: #ffffff;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.025em;
}
.kpi-hint {
  margin-top: 0.18rem;
  font-size: 0.72rem;
  color: var(--dim);
}

/* Section Label */
.section-eyebrow {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #a3a3a3;
  margin-bottom: 0.55rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.section-eyebrow::after {
  content: "";
  flex: 1;
  height: 1px;
  background: rgba(255, 255, 255, 0.1);
}

/* Architecture Pipeline Flow Card */
.flow-card {
  padding: 1.25rem 1.4rem 1.15rem 1.4rem;
  margin-bottom: 1.35rem;
  border-radius: 16px;
  background: #050505;
  border: 1px solid var(--border);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
}
.flow-img {
  width: 100%;
  max-height: 220px;
  object-fit: contain;
  display: block;
  margin: 0 auto 0.9rem auto;
  mix-blend-mode: lighten;
}
.flow-steps {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
  border-top: 1px solid rgba(255, 255, 255, 0.09);
  padding-top: 0.85rem;
}
@media (max-width: 720px) {
  .flow-steps { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.flow-step-num {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.66rem;
  letter-spacing: 0.12em;
  color: #737373;
}
.flow-step-title {
  font-size: 0.84rem;
  font-weight: 600;
  color: #ffffff;
  margin-top: 0.18rem;
}
.flow-step-desc {
  font-size: 0.74rem;
  color: #a3a3a3;
  margin-top: 0.15rem;
  line-height: 1.42;
}

/* 2-Column Visual Feature Showcase */
.showcase-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.95rem;
  margin-bottom: 1.4rem;
}
@media (max-width: 760px) {
  .showcase-grid { grid-template-columns: 1fr; }
}
.showcase-card {
  border-radius: 16px;
  background: linear-gradient(180deg, #0a0a0a 0%, #030303 100%);
  border: 1px solid var(--border);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.2s ease;
}
.showcase-card:hover {
  transform: translateY(-2px);
  border-color: var(--border-mid);
}
.showcase-media {
  background: #000000;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  height: 168px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}
.showcase-media img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  mix-blend-mode: lighten;
}
.showcase-media-contain img {
  object-fit: contain;
  padding: 0.65rem;
}
.showcase-body {
  padding: 1rem 1.15rem 1.1rem 1.15rem;
}
.showcase-kicker {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.65rem;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #a3a3a3;
}
.showcase-title {
  font-size: 1rem;
  font-weight: 600;
  color: #ffffff;
  margin: 0.25rem 0 0.28rem 0;
}
.showcase-desc {
  font-size: 0.81rem;
  color: #a3a3a3;
  margin: 0;
  line-height: 1.5;
}

/* Defense-in-Depth Security Card */
.security-card {
  display: flex;
  align-items: center;
  gap: 1.35rem;
  padding: 1.2rem 1.4rem;
  margin-bottom: 1.35rem;
  border-radius: 16px;
  background: linear-gradient(135deg, #0b0b0b 0%, #030303 100%);
  border: 1px solid var(--border);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
}
@media (max-width: 640px) {
  .security-card { flex-direction: column; align-items: flex-start; }
}
.security-img {
  width: 82px;
  height: 82px;
  border-radius: 12px;
  object-fit: cover;
  flex-shrink: 0;
  border: 1px solid rgba(255, 255, 255, 0.12);
  mix-blend-mode: lighten;
}
.security-title {
  font-size: 1rem;
  font-weight: 600;
  color: #ffffff;
  margin: 0 0 0.28rem 0;
  letter-spacing: -0.01em;
}
.security-desc {
  font-size: 0.84rem;
  color: #a3a3a3;
  margin: 0;
  line-height: 1.55;
}
.security-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-top: 0.55rem;
}
.sec-tag {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.67rem;
  padding: 0.14rem 0.48rem;
  border-radius: 6px;
  background: #121212;
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: #e5e5e5;
}

/* Answer Card */
.answer-card {
  padding: 1.05rem 1.25rem;
  margin-bottom: 0.75rem;
  border-radius: 12px;
  background: #0a0a0a;
  border: 1px solid var(--border-mid);
  border-left: 3px solid #ffffff;
  font-size: 0.98rem;
  line-height: 1.58;
  color: #ffffff;
}
.answer-card-err {
  border-style: dashed;
  border-left: 3px solid #a3a3a3;
}

/* Telemetry Strip */
.meta-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 0.42rem;
  margin-top: 0.45rem;
  margin-bottom: 0.4rem;
}
.meta-chip {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.71rem;
  padding: 0.22rem 0.58rem;
  border-radius: 999px;
  background: #080808;
  border: 1px solid var(--border);
  color: #d4d4d4;
}

/* Monochrome Data Table */
.table-wrap {
  overflow-x: auto;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: #000000;
}
.pro-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}
.pro-table thead th {
  text-align: left;
  padding: 0.7rem 0.92rem;
  font-size: 0.69rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #a3a3a3;
  background: #0a0a0a;
  border-bottom: 1px solid var(--border-mid);
}
.pro-table tbody td {
  padding: 0.62rem 0.92rem;
  color: #ffffff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}
.pro-table tbody tr:last-child td { border-bottom: none; }
.pro-table tbody tr:hover { background: #121212; }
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
  padding: 0.68rem 0.84rem;
  margin-bottom: 0.45rem;
  border-radius: 10px;
  background: #080808;
  border: 1px solid var(--border);
}
.trace-badge {
  min-width: 28px;
  height: 24px;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.72rem;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
}
.trace-ok { background: #ffffff; color: #000000 !important; }
.trace-fail { background: #171717; color: #ffffff !important; border: 1px solid #a3a3a3; }
.trace-body { flex: 1; min-width: 0; }
.trace-title { font-size: 0.83rem; font-weight: 600; color: #ffffff; }
.trace-detail { font-size: 0.77rem; color: #a3a3a3; margin-top: 0.16rem; word-break: break-word; }

/* Sidebar Brand & Schema Cards */
.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 0.72rem;
  padding-bottom: 0.85rem;
  margin-bottom: 0.85rem;
  border-bottom: 1px solid var(--border);
}
.sidebar-shield {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  object-fit: cover;
  border: 1px solid var(--border-mid);
  mix-blend-mode: lighten;
}
.schema-card {
  padding: 0.7rem 0.8rem;
  margin-bottom: 0.55rem;
  border-radius: 10px;
  background: #080808;
  border: 1px solid var(--border);
  transition: border-color 0.16s ease;
}
.schema-card:hover {
  border-color: var(--border-mid);
}
.schema-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.81rem;
  font-weight: 600;
  color: #ffffff;
  margin-bottom: 0.36rem;
}
.schema-count {
  font-size: 0.68rem;
  font-family: 'JetBrains Mono', monospace;
  color: #000000 !important;
  background: #ffffff;
  padding: 0.09rem 0.44rem;
  border-radius: 999px;
  font-weight: 600;
}
.field-chip {
  display: inline-block;
  font-size: 0.66rem;
  font-family: 'JetBrains Mono', monospace;
  color: #d4d4d4;
  background: #121212;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 5px;
  padding: 0.08rem 0.36rem;
  margin: 0.12rem 0.14rem 0 0;
}

/* Primary/Secondary Button Polish (works with and without help= tooltip wrapper) */
div.stButton button,
div.stDownloadButton button,
button[data-testid="stBaseButton-secondary"],
button[data-testid="stBaseButton-secondaryFormSubmit"] {
  border-radius: 12px !important;
  border: 1px solid var(--border-mid) !important;
  background-color: #080808 !important;
  color: #ffffff !important;
  font-size: 0.83rem !important;
  font-weight: 500 !important;
  padding: 0.72rem 0.95rem !important;
  min-height: 44px;
  height: auto !important;
  white-space: normal !important;
  line-height: 1.42 !important;
  transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1) !important;
  text-align: left !important;
}
div.stButton button p,
div.stButton button span,
div.stButton button div,
div.stDownloadButton button p,
div.stDownloadButton button span {
  color: #ffffff !important;
  white-space: normal !important;
  overflow: visible !important;
  text-overflow: clip !important;
  line-height: 1.42 !important;
  margin: 0 !important;
}
div.stButton button:hover,
div.stDownloadButton button:hover,
button[data-testid="stBaseButton-secondary"]:hover {
  border-color: #ffffff !important;
  background-color: #161616 !important;
  color: #ffffff !important;
  transform: translateY(-1px);
}
/* Primary button (type="primary") = crisp inverted white CTA */
div.stButton button[kind="primary"],
button[data-testid="stBaseButton-primary"] {
  background-color: #ffffff !important;
  color: #000000 !important;
  border-color: #ffffff !important;
  font-weight: 600 !important;
  text-align: center !important;
}
div.stButton button[kind="primary"] p,
div.stButton button[kind="primary"] span,
div.stButton button[kind="primary"] div,
button[data-testid="stBaseButton-primary"] p,
button[data-testid="stBaseButton-primary"] span {
  color: #000000 !important;
}
div.stButton button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover {
  background-color: #e5e5e5 !important;
  border-color: #e5e5e5 !important;
}

/* Monochrome Chat Avatars */
[data-testid="stChatMessageAvatarUser"] {
  background-color: #171717 !important;
  color: #ffffff !important;
  border: 1px solid rgba(255, 255, 255, 0.35) !important;
  border-radius: 9px !important;
}
[data-testid="stChatMessageAvatarUser"] svg {
  fill: #ffffff !important;
  color: #ffffff !important;
}
[data-testid="stChatMessageAvatarAssistant"] {
  background-color: #171717 !important;
  color: #ffffff !important;
  border: 1px solid rgba(255, 255, 255, 0.25) !important;
  border-radius: 9px !important;
}
[data-testid="stChatMessageAvatarAssistant"] svg {
  fill: #ffffff !important;
  color: #ffffff !important;
}

/* Chat Messages */
div[data-testid="stChatMessage"] {
  background: rgba(7, 7, 7, 0.92) !important;
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 0.95rem 1.1rem;
  margin-bottom: 0.85rem;
}

/* Code blocks */
pre, code {
  background: #0a0a0a !important;
  color: #f5f5f5 !important;
}
div[data-testid="stCode"] pre {
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}

/* Floating monochrome bottom chat input dock */
div[data-testid="stBottom"],
div[data-testid="stBottom"] > div,
div[data-testid="stBottomBlockContainer"] {
  background: linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.92) 38%, #000000 100%) !important;
}
div[data-testid="stChatInput"],
div[data-testid="stChatInput"] > div,
div[data-testid="stChatInput"] form,
div[data-testid="stChatInput"] [data-baseweb="textarea"],
div[data-testid="stChatInput"] [data-baseweb="base-input"] {
  background-color: #0a0a0a !important;
  color: #ffffff !important;
  border-color: transparent !important;
}
div[data-testid="stChatInput"] {
  border: 1px solid var(--border-mid) !important;
  border-radius: 14px !important;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.85);
}
div[data-testid="stChatInput"]:focus-within {
  border-color: #ffffff !important;
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.35), 0 10px 30px rgba(0, 0, 0, 0.85);
}
div[data-testid="stChatInput"] textarea {
  background-color: #0a0a0a !important;
  color: #ffffff !important;
  caret-color: #ffffff !important;
}
div[data-testid="stChatInput"] textarea::placeholder {
  color: #8a8a8a !important;
  opacity: 1 !important;
}
div[data-testid="stChatInputSubmitButton"] button,
button[data-testid="stChatInputSubmitButton"] {
  background-color: #ffffff !important;
  color: #000000 !important;
  border-radius: 9px !important;
}
div[data-testid="stChatInputSubmitButton"] button svg,
button[data-testid="stChatInputSubmitButton"] svg {
  fill: #000000 !important;
  color: #000000 !important;
}
input[type="text"] {
  background-color: #0a0a0a !important;
  color: #ffffff !important;
  border: 1px solid var(--border-mid) !important;
  border-radius: 10px !important;
}

/* Expanders & Tabs */
div[data-testid="stExpander"] {
  background: #060606 !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}
button[data-baseweb="tab"] {
  font-size: 0.82rem !important;
  font-weight: 600 !important;
  color: #737373 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
  color: #ffffff !important;
}
div[data-baseweb="tab-highlight"],
div[role="tablist"] [data-baseweb="tab-highlight"] {
  background-color: #ffffff !important;
  height: 2px !important;
}
[data-baseweb="tab-border"] {
  background-color: rgba(255, 255, 255, 0.12) !important;
}

/* Footer */
.app-footer {
  text-align: center;
  font-size: 0.74rem;
  color: #737373;
  margin-top: 2.4rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
  font-family: 'JetBrains Mono', monospace;
}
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
        fig = px.pie(names=labels, values=values, title=title, hole=0.52, color_discrete_sequence=mono_palette)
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
        margin=dict(l=52, r=18, t=48, b=72),
        height=370,
        xaxis=dict(
            showgrid=False,
            linecolor="rgba(255,255,255,0.22)",
            tickfont=dict(color="#D4D4D4", size=11),
            tickangle=-25,
            automargin=True,
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.10)",
            zeroline=False,
            tickfont=dict(color="#D4D4D4", size=11),
            automargin=True,
        ),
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


# ------------------------------------------------------------------ Session & Health Check
if "backend_url" not in st.session_state:
    st.session_state["backend_url"] = BACKEND_DEFAULT
if "messages" not in st.session_state:
    st.session_state["messages"] = []

base_url = st.session_state["backend_url"]
online, health, health_err = _fetch_health(base_url)
if online and health and "schema_cache" not in st.session_state:
    st.session_state["schema_cache"] = _fetch_schema(base_url)

version_str = _html.escape(str((health or {}).get("version", "1.0.0")))
db_label = _html.escape(str((health or {}).get("db_mode", "offline")))
llm_label = _html.escape(str((health or {}).get("llm_provider", "—")))
dot_cls = "dot-online" if online else "dot-offline"
status_text = "ONLINE" if online else "OFFLINE"

# ------------------------------------------------------------------ Fixed Top Navbar
nav_logo_html = (
    f'<img src="{SHIELD_URI}" class="nav-logo" alt="Data Analyst">'
    if SHIELD_URI
    else '<span style="font-size:1rem;">◈</span>'
)
st.markdown(
    f'<nav class="top-navbar">'
    f'<a href="#overview" class="nav-brand">'
    f"{nav_logo_html}"
    f'<span class="nav-wordmark">DATA ANALYST</span>'
    f'<span class="nav-sep">/</span>'
    f'<span class="nav-sub">workspace</span>'
    f"</a>"
    f'<div class="nav-links">'
    f'<a href="#overview" class="nav-link">Overview</a>'
    f'<a href="#metrics" class="nav-link">Metrics</a>'
    f'<a href="#architecture" class="nav-link">Architecture</a>'
    f'<a href="#security" class="nav-link">Security</a>'
    f'<a href="#queries" class="nav-link">Queries</a>'
    f"</div>"
    f'<div class="nav-right">'
    f'<span class="nav-pill"><span class="dot {dot_cls}"></span>{status_text}</span>'
    f'<span class="nav-pill nav-pill-ghost">LLM:{llm_label}</span>'
    f'<span class="nav-pill nav-pill-ghost">v{version_str}</span>'
    f"</div>"
    f"</nav>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ Sidebar Cockpit
with st.sidebar:
    shield_html = (
        f'<img src="{SHIELD_URI}" class="sidebar-shield" alt="Read-only database shield">'
        if SHIELD_URI
        else '<div style="font-size:1.4rem;">◈</div>'
    )
    st.markdown(
        f'<div class="sidebar-brand">{shield_html}'
        '<div><div style="font-weight:700;font-size:0.95rem;color:#ffffff;letter-spacing:-0.01em;">Data Analyst</div>'
        '<div style="font-size:0.7rem;color:#a3a3a3;font-family:JetBrains Mono,monospace;">READ-ONLY GUARD</div></div></div>',
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("+ New chat", type="primary", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()
    with col_b:
        if st.button("↻ Refresh", use_container_width=True):
            st.session_state.pop("schema_cache", None)
            st.rerun()

    with st.expander("Connection settings", expanded=False):
        raw_url = st.text_input("Backend API URL", value=st.session_state["backend_url"])
        cleaned_url = raw_url.strip().rstrip("/")
        if cleaned_url != st.session_state["backend_url"]:
            st.session_state["backend_url"] = cleaned_url
            st.session_state.pop("schema_cache", None)
            st.rerun()
        if not online and health_err:
            st.caption(f"Error: {health_err[:120]}")

    st.divider()
    st.markdown('<div class="kpi-label" style="margin-bottom:0.5rem;">Allowlisted Schema</div>', unsafe_allow_html=True)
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

# ------------------------------------------------------------------ Overview / Hero Banner
hero_img_html = (
    f'<img src="{HERO_BANNER_URI}" class="hero-bg-img" alt="Monochrome data analytics wave">'
    if HERO_BANNER_URI
    else ""
)

st.markdown(
    '<div id="overview" class="anchor-target"></div>'
    f'<div class="hero-banner">'
    f"{hero_img_html}"
    '<div class="hero-scrim"></div>'
    '<div class="hero-content">'
    '<div class="hero-kicker">◈ Read-Only MongoDB Intelligence</div>'
    '<h1 class="hero-title">AI Data Analyst</h1>'
    '<p class="hero-sub">Natural-language questions compiled into validated, timeout-bounded MongoDB aggregation pipelines — with live charts, CSV export, and full query auditability.</p>'
    "</div>"
    '<div class="pill-row">'
    f'<span class="pill"><span class="dot {dot_cls}"></span>{db_label}</span>'
    f'<span class="pill pill-muted">LLM: {llm_label}</span>'
    '<span class="pill pill-muted">Nested Guard Active</span>'
    '<span class="pill pill-muted">Max 1 Retry</span>'
    "</div></div>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ Live KPI Strip
counts_map = {c["name"]: int(c.get("doc_count", 0)) for c in schema_cols}
st.markdown(
    '<div id="metrics" class="anchor-target"></div>'
    '<div class="kpi-grid">'
    f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Orders</span><span class="kpi-icon">↗</span></div><div class="kpi-value">{counts_map.get("orders", 0):,}</div><div class="kpi-hint">2024 – 2026 transactions</div></div>'
    f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Customers</span><span class="kpi-icon">◎</span></div><div class="kpi-value">{counts_map.get("customers", 0):,}</div><div class="kpi-hint">Consumer · Corporate · SMB</div></div>'
    f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Products</span><span class="kpi-icon">◈</span></div><div class="kpi-value">{counts_map.get("products", 0):,}</div><div class="kpi-hint">8 e-commerce categories</div></div>'
    '<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Safety Cap</span><span class="kpi-icon">⛨</span></div><div class="kpi-value">100 / 5s</div><div class="kpi-hint">Max rows · maxTimeMS</div></div>'
    "</div>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ Security Card & Starter Prompts
if not st.session_state["messages"]:
    shield_card_img = (
        f'<img src="{SHIELD_URI}" class="security-img" alt="Read-only database shield">'
        if SHIELD_URI
        else ""
    )
    flow_img = (
        f'<img src="{PIPELINE_FLOW_URI}" class="flow-img" alt="4-stage AI analytics pipeline">'
        if PIPELINE_FLOW_URI
        else ""
    )
    core_img = (
        f'<img src="{AI_CORE_URI}" alt="AI reasoning core">'
        if AI_CORE_URI
        else ""
    )
    chart_img = (
        f'<img src="{GROWTH_CHART_URI}" alt="Monochrome wireframe growth chart">'
        if GROWTH_CHART_URI
        else ""
    )
    st.markdown(
        '<div id="architecture" class="anchor-target"></div>'
        '<div class="section-eyebrow">How It Works · 4-Stage Pipeline</div>'
        f'<div class="flow-card">{flow_img}'
        '<div class="flow-steps">'
        '<div><div class="flow-step-num">01 / INPUT</div><div class="flow-step-title">Plain-English Question</div><div class="flow-step-desc">Ask revenue, order, city, channel, or product questions.</div></div>'
        '<div><div class="flow-step-num">02 / DISCOVER</div><div class="flow-step-title">Schema Inspection</div><div class="flow-step-desc">Reads real field names & types from allowlisted collections.</div></div>'
        '<div><div class="flow-step-num">03 / PROTECT</div><div class="flow-step-title">Recursive Guard</div><div class="flow-step-desc">Validates every stage & nested pipeline, adds $limit & maxTimeMS.</div></div>'
        '<div><div class="flow-step-num">04 / DELIVER</div><div class="flow-step-title">Chart & Audit Trail</div><div class="flow-step-desc">Returns answer, table, CSV export, and exact pipeline_used.</div></div>'
        "</div></div>"
        '<div id="security" class="anchor-target"></div>'
        '<div class="section-eyebrow">Security Architecture</div>'
        f'<div class="security-card">{shield_card_img}'
        '<div><p class="security-title">Defense-in-Depth Query Protection</p>'
        '<p class="security-desc">Every LLM-generated JSON pipeline is recursively inspected before touching MongoDB. Unsafe operators are blocked at every nesting depth and bounded with strict execution limits.</p>'
        '<div class="security-tags">'
        '<span class="sec-tag">BLOCK: $out</span>'
        '<span class="sec-tag">BLOCK: $merge</span>'
        '<span class="sec-tag">BLOCK: $where</span>'
        '<span class="sec-tag">BLOCK: $function</span>'
        '<span class="sec-tag">BLOCK: $accumulator</span>'
        '<span class="sec-tag">ALLOWLIST: $lookup / $unionWith</span>'
        '<span class="sec-tag">maxTimeMS: 5000</span>'
        "</div></div></div>"
        '<div class="showcase-grid">'
        f'<div class="showcase-card"><div class="showcase-media showcase-media-contain">{core_img}</div>'
        '<div class="showcase-body"><div class="showcase-kicker">◈ Reasoning Core</div>'
        '<div class="showcase-title">Provider-Agnostic Planning</div>'
        '<p class="showcase-desc">Swap cleanly between deterministic mock, Google Gemini, or local Ollama via .env. Surfaces JSON parse errors and retries once on failure.</p></div></div>'
        f'<div class="showcase-card"><div class="showcase-media">{chart_img}</div>'
        '<div class="showcase-body"><div class="showcase-kicker">↗ Analytics Output</div>'
        '<div class="showcase-title">Live Visuals & Export</div>'
        '<p class="showcase-desc">High-contrast monochrome Plotly charts, tabular numeric tables with XSS escaping, one-click CSV download, and full MongoDB pipeline JSON.</p></div></div>'
        "</div>"
        '<div id="queries" class="anchor-target"></div>'
        '<div class="section-eyebrow">Quick Analytical Prompts</div>',
        unsafe_allow_html=True,
    )
    row1 = st.columns(3, gap="small")
    row2 = st.columns(3, gap="small")
    for idx, (tag, short, full_q) in enumerate(STARTER_PROMPTS):
        col = row1[idx] if idx < 3 else row2[idx - 3]
        with col:
            if st.button(f"{tag} · {short}", key=f"starter_{idx}", help=full_q, use_container_width=True):
                st.session_state["pending_question"] = full_q
else:
    st.markdown('<div id="queries" class="anchor-target"></div><div class="section-eyebrow">Conversation</div>', unsafe_allow_html=True)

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
            st.rerun()
elif user_input and not online:
    st.warning("Backend API is currently offline. Check Connection settings in the sidebar.")

st.markdown(
    f'<div class="app-footer">AI Data Analyst Agent · Fixed-Navbar Monochrome Edition · Built by {_html.escape(AUTHOR)}</div>',
    unsafe_allow_html=True,
)

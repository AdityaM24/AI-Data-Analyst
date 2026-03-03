"""
AI Data Analyst — Streamlit Frontend
Light Mode · White + Red Design
"""

from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(
  page_title="AI Data Analyst",
  
  layout="wide",
  initial_sidebar_state="expanded",
)

API_BASE = "http://127.0.0.1:8000"

# ── Design Tokens ──────────────────────────────────────────────────────────────
RED   = "#e63946"
RED_DARK = "#c1121f"
RED_LIGHT= "#fff0f0"
GRAY_50 = "#f8f9fa"
GRAY_100 = "#f1f3f5"
GRAY_200 = "#e9ecef"
GRAY_400 = "#adb5bd"
GRAY_600 = "#6c757d"
GRAY_800 = "#343a40"
WHITE  = "#ffffff"

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Reset ─────────────────────────────────────────── */
html, body, .stApp {{
  background: {GRAY_50} !important;
  font-family: 'Inter', sans-serif !important;
  color: {GRAY_800} !important;
}}
#MainMenu, footer, header, .stDeployButton,
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapseButton"] {{ display:none !important; }}
.block-container {{ padding:1.5rem 2.5rem 3rem !important; max-width:100% !important; }}

/* ── Sidebar ───────────────────────────────────────── */
[data-testid="stSidebar"] {{
  background:{WHITE} !important;
  border-right:1.5px solid {GRAY_200} !important;
  min-width:270px !important; max-width:290px !important;
  box-shadow:2px 0 12px rgba(0,0,0,0.04);
}}
[data-testid="stSidebar"]>div:first-child {{ padding-top:1.2rem; }}

/* ── Sidebar brand ─────────────────────────────────── */
.brand {{
  text-align:center;
  padding:0 0 1rem;
  border-bottom:1.5px solid {GRAY_200};
  margin-bottom:1rem;
}}
.brand-icon {{ font-size:2rem; margin-bottom:0.2rem; }}
.brand-name {{ font-size:1.05rem; font-weight:700; color:{RED}; letter-spacing:-0.5px; }}
.brand-sub {{ font-size:0.6rem; color:{GRAY_400}; letter-spacing:2px; text-transform:uppercase; margin-top:0.2rem; }}

/* ── Sidebar labels ────────────────────────────────── */
.sb-label {{
  font-size:0.62rem; font-weight:700; letter-spacing:2.5px;
  text-transform:uppercase; color:{GRAY_400};
  padding:0.4rem 0; border-bottom:1px solid {GRAY_200};
  margin:0.2rem 0 0.5rem;
}}

/* ── Sidebar buttons (quick Q + history) ───────────── */
.stButton>button {{
  background:{WHITE} !important;
  border:1.5px solid {GRAY_200} !important;
  border-radius:8px !important;
  color:{GRAY_800} !important;
  font-weight:500 !important;
  font-size:0.82rem !important;
  text-align:left !important;
  padding:0.45rem 0.8rem !important;
  transition:all 0.15s !important;
  box-shadow:none !important;
}}
.stButton>button:hover {{
  border-color:{RED} !important;
  color:{RED} !important;
  background:{RED_LIGHT} !important;
  transform:none !important;
}}

/* ── Analyse button override ───────────────────────── */
[data-testid="stFormSubmitButton"]>button,
button[kind="primary"] {{
  background:linear-gradient(135deg,{RED},{RED_DARK}) !important;
  border:none !important;
  color:{WHITE} !important;
  border-radius:10px !important;
  font-weight:700 !important;
  font-size:0.95rem !important;
  padding:0.6rem 2rem !important;
  box-shadow:0 4px 14px rgba(230,57,70,0.3) !important;
  letter-spacing:0.3px;
  transition:all 0.2s !important;
}}
button[kind="primary"]:hover {{
  box-shadow:0 6px 20px rgba(230,57,70,0.4) !important;
  transform:translateY(-1px) !important;
}}

/* ── Clear / download buttons ──────────────────────── */
.stDownloadButton>button {{
  background:{WHITE} !important;
  border:1.5px solid {GRAY_200} !important;
  color:{GRAY_600} !important;
  font-size:0.78rem !important;
}}

/* ── Hero ──────────────────────────────────────────── */
.hero {{
  text-align:center; padding:1.4rem 0 1rem;
  border-bottom:1.5px solid {GRAY_200};
  margin-bottom:1.5rem;
}}
.hero h1 {{
  font-size:2.4rem; font-weight:800; margin:0; letter-spacing:-1.5px;
  color:{RED};
}}
.hero .sub {{
  font-size:0.78rem; color:{GRAY_400};
  letter-spacing:3px; text-transform:uppercase; margin-top:0.4rem;
}}

/* ── Input ─────────────────────────────────────────── */
.stTextArea textarea {{
  background:{WHITE} !important;
  border:1.5px solid {GRAY_200} !important;
  border-radius:10px !important;
  color:{GRAY_800} !important;
  font-size:0.95rem !important;
  padding:0.85rem 1rem !important;
  box-shadow:0 1px 4px rgba(0,0,0,0.04) !important;
  transition:border-color 0.2s !important;
}}
.stTextArea textarea:focus {{
  border-color:{RED} !important;
  box-shadow:0 0 0 3px rgba(230,57,70,0.08) !important;
}}
.stTextArea label {{ color:{GRAY_600} !important; font-size:0.8rem !important; font-weight:500 !important; }}

/* ── Cards / containers ────────────────────────────── */
.card {{
  background:{WHITE};
  border:1.5px solid {GRAY_200};
  border-radius:12px;
  padding:1.2rem 1.4rem;
  margin-bottom:0.9rem;
  box-shadow:0 1px 6px rgba(0,0,0,0.04);
}}
.section-label {{
  font-size:0.65rem; font-weight:700;
  letter-spacing:2.5px; text-transform:uppercase;
  color:{GRAY_400}; margin-bottom:0.55rem;
}}

/* ── Badges ────────────────────────────────────────── */
.badge {{
  display:inline-block; padding:0.22rem 0.7rem;
  border-radius:20px; font-size:0.72rem; font-weight:600;
}}
.badge-ok   {{ background:#edf7ed; color:#2d6a2d; border:1px solid #b3ddb3; }}
.badge-row  {{ background:{RED_LIGHT}; color:{RED_DARK}; border:1px solid rgba(230,57,70,0.25); }}
.badge-cached {{ background:#fff8e1; color:#b36b00; border:1px solid #ffca28; }}

/* ── Summary box ───────────────────────────────────── */
.summary-box {{
  background:linear-gradient(135deg,{RED_LIGHT},{WHITE});
  border:1.5px solid rgba(230,57,70,0.18);
  border-left:4px solid {RED};
  border-radius:10px;
  padding:0.9rem 1.1rem;
  font-size:0.92rem; font-weight:500;
  color:{GRAY_800}; line-height:1.65; margin-bottom:0.5rem;
}}

/* ── Insight items ─────────────────────────────────── */
.insight-label {{
  font-size:0.65rem; font-weight:700;
  letter-spacing:2px; text-transform:uppercase;
  color:{RED}; margin:0.8rem 0 0.35rem;
}}
.insight-item {{
  display:flex; gap:0.55rem; align-items:flex-start;
  margin-bottom:0.4rem; font-size:0.86rem; line-height:1.55; color:{GRAY_800};
}}
.dot {{ min-width:5px; height:5px; border-radius:50%; margin-top:0.57rem; }}
.d-red {{ background:{RED}; }}
.d-orange {{ background:#f4845f; }}
.d-pink {{ background:#e07a9f; }}
.d-coral {{ background:#f77f6e; }}

/* ── SQL code block ────────────────────────────────── */
.stCodeBlock pre {{
  background:{GRAY_100} !important;
  border:1.5px solid {GRAY_200} !important;
  border-radius:10px !important;
  font-size:0.83rem !important;
  color:#c1121f !important;
}}

/* ── Metrics ───────────────────────────────────────── */
[data-testid="stMetric"] {{
  background:{WHITE}; border:1.5px solid {GRAY_200};
  border-radius:10px; padding:0.5rem 0.8rem;
  box-shadow:0 1px 4px rgba(0,0,0,0.04);
}}
[data-testid="stMetricValue"] {{ color:{RED} !important; font-size:1.1rem !important; font-weight:700 !important; }}
[data-testid="stMetricLabel"] {{ font-size:0.64rem !important; color:{GRAY_400} !important; }}

/* ── Expander ──────────────────────────────────────── */
.streamlit-expanderHeader {{
  background:{GRAY_50} !important; border:1.5px solid {GRAY_200} !important;
  border-radius:8px !important; font-size:0.82rem !important; color:{GRAY_600} !important;
}}

/* ── Dataframe ─────────────────────────────────────── */
[data-testid="stDataFrame"] {{ border-radius:10px; overflow:hidden; border:1.5px solid {GRAY_200}; }}

/* ── Toggle ────────────────────────────────────────── */
.stToggle>label {{ color:{GRAY_600} !important; font-size:0.82rem !important; }}

hr {{ border-color:{GRAY_200} !important; margin:0.5rem 0 !important; }}

/* ── Schema cols & history ─────────────────────────── */
.schema-col {{ font-size:0.72rem; color:{GRAY_600}; padding-left:0.6rem; line-height:1.8; }}
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────

def api_post(endpoint: str, data: dict) ->Optional[dict]:
  try:
    r = requests.post(f"{API_BASE}{endpoint}", json=data, timeout=60)
    if r.status_code == 200:
      return r.json()
    st.error(f"API error {r.status_code}: {r.json().get('detail', r.text)}")
  except requests.exceptions.ConnectionError:
    st.error("Cannot connect to API. Run: `uvicorn backend.api.main:app --reload`")
  except Exception as e:
    st.error(f"Request failed: {e}")
  return None


def api_get(endpoint: str) ->Optional[dict]:
  try:
    r = requests.get(f"{API_BASE}{endpoint}", timeout=10)
    if r.status_code == 200:
      return r.json()
  except Exception:
    pass
  return None


def build_chart(records: list, chart: dict) ->Optional[go.Figure]:
  if not records or chart.get("chart_type") == "none":
    return None
  df = pd.DataFrame(records)
  ct = chart.get("chart_type")
  x, y, c = chart.get("x_col"), chart.get("y_col"), chart.get("color_col")
  PAL = [RED, "#f4845f", "#e07a9f", "#f77f6e", "#c1121f", "#ff6b6b", "#d62839"]
  LAY = dict(
    paper_bgcolor=WHITE, plot_bgcolor=GRAY_50,
    font=dict(family="Inter", color=GRAY_800, size=12),
    margin=dict(l=50, r=20, t=50, b=50),
    xaxis=dict(gridcolor=GRAY_200, linecolor=GRAY_200, tickfont=dict(color=GRAY_600)),
    yaxis=dict(gridcolor=GRAY_200, linecolor=GRAY_200, tickfont=dict(color=GRAY_600)),
    title=dict(text=chart.get("title", ""), font=dict(size=15, color=RED), x=0.5, xanchor="center"),
  )
  try:
    if ct == "line":
      fig = px.line(df.sort_values(x) if x else df, x=x, y=y, color=c, markers=True, color_discrete_sequence=PAL)
      for t in fig.data:
        t.update(line=dict(width=2.5), fill="tozeroy", fillcolor="rgba(230,57,70,0.07)")
    elif ct == "bar":
      if len(df)>8 and y:
        fig = px.bar(df.sort_values(y, ascending=True), x=y, y=x, orientation="h", color=c, color_discrete_sequence=PAL)
      else:
        fig = px.bar(df, x=x, y=y, color=c, color_discrete_sequence=PAL)
      fig.update_traces(marker_line_width=0, opacity=0.9)
    elif ct == "histogram":
      fig = px.histogram(df, x=x, nbins=30, color_discrete_sequence=[RED])
      fig.update_traces(marker_line_color=WHITE, marker_line_width=1.5, opacity=0.88)
    elif ct == "scatter":
      fig = px.scatter(df, x=x, y=y, color=c, color_discrete_sequence=PAL)
      fig.update_traces(marker=dict(size=9, opacity=0.82))
    else:
      return None
    fig.update_layout(**LAY)
    return fig
  except Exception:
    return None


def render_insights(insights: dict, analyst_mode: bool):
  def _items(lst, dot_cls):
    for item in lst:
      st.markdown(
        f'<div class="insight-item"><div class="dot {dot_cls}"></div><span>{item}</span></div>',
        unsafe_allow_html=True,
      )

  if s := insights.get("summary"):
    st.markdown(f'<div class="summary-box">{s}</div>', unsafe_allow_html=True)
  if f := insights.get("key_findings"):
    st.markdown('<div class="insight-label">Key Findings</div>', unsafe_allow_html=True)
    _items(f, "d-red")
  if t := insights.get("trends"):
    st.markdown('<div class="insight-label">Trends</div>', unsafe_allow_html=True)
    _items(t, "d-orange")
  if analyst_mode:
    if b := insights.get("business_insights"):
      st.markdown('<div class="insight-label">Business Insights</div>', unsafe_allow_html=True)
      _items(b, "d-pink")
    if a := insights.get("recommended_actions"):
      st.markdown('<div class="insight-label">Actions</div>', unsafe_allow_html=True)
      _items(a, "d-coral")


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
  st.markdown(f"""
  <div class="brand">
    <div class="brand-icon"></div>
    <div class="brand-name">AI Data Analyst</div>
    <div class="brand-sub">Groq · LLaMA 3.3 70B</div>
  </div>
 """, unsafe_allow_html=True)

  analyst_mode = st.toggle(
   "Analyst Mode", value=False,
    help="Adds business insights and recommended actions to the report",
  )

  st.markdown('<div class="sb-label">Quick Questions</div>', unsafe_allow_html=True)

  QUICK_QS = [
   "Which category has the highest average rating?",
   "Top 10 most discounted products",
   "Average discount % by category",
   "Products with more than 10,000 reviews",
   "Show rating distribution across products",
   "Top 5 categories by product count",
   "Most expensive products by actual price",
   "Products with discount greater than 50%",
   "Average rating for Electronics products",
   "Which category has most reviews overall?",
  ]

  for q in QUICK_QS:
    if st.button(q, key=f"qq_{q}", use_container_width=True):
      st.session_state["qa_input"]     = q
      st.session_state["pending_question"] = q
      st.session_state["trigger_analyse"]  = True

  st.markdown("<hr>", unsafe_allow_html=True)

  # Schema
  st.markdown('<div class="sb-label">️ Schema</div>', unsafe_allow_html=True)
  schema_data = api_get("/api/schema")
  if schema_data and "tables"in schema_data:
    for tbl, info in schema_data["tables"].items():
      with st.expander(f"{tbl} ({info['row_count']:,} rows)"):
        for col in info["columns"]:
          st.markdown(f'<div class="schema-col">· {col}</div>', unsafe_allow_html=True)
  else:
    st.markdown(f'<div style="font-size:0.75rem;color:{GRAY_400};">Start the backend to view schema.</div>', unsafe_allow_html=True)

  st.markdown("<hr>", unsafe_allow_html=True)

  # History
  st.markdown('<div class="sb-label">History</div>', unsafe_allow_html=True)
  hist = api_get("/api/history")
  if hist and hist.get("count", 0)>0:
    for entry in reversed(hist["history"][-6:]):
      label = entry["question"]
      short = label[:40] + "…"if len(label)>40 else label
      if st.button(f"↩ {short}", key=f"h_{entry['turn']}", use_container_width=True):
        st.session_state["qa_input"]    = label
        st.session_state["pending_question"] = label
        st.session_state["trigger_analyse"] = True
    if st.button("Clear History", use_container_width=True):
      api_post("/api/clear_history", {})
      st.rerun()
  else:
    st.markdown(f'<div style="font-size:0.75rem;color:{GRAY_400};">No history yet.</div>', unsafe_allow_html=True)

  st.markdown("<hr>", unsafe_allow_html=True)

  # Author
  st.markdown(f"""
  <div style="background:{GRAY_50};border:1.5px solid {GRAY_200};border-radius:10px;
        padding:0.85rem;text-align:center;">
    <div style="font-size:0.88rem;font-weight:700;color:{RED};">Aditya Mahale</div>
    <div style="font-size:0.65rem;color:{GRAY_400};margin:0.2rem 0 0.5rem;">AI &amp; Data Engineer</div>
    <div style="display:flex;justify-content:center;gap:1.2rem;">
      <a href="mailto:adityamahale76@gmail.com"style="font-size:0.7rem;color:{GRAY_600};text-decoration:none;">Email</a>
      <a href="https://linkedin.com/in/adityam24"style="font-size:0.7rem;color:{GRAY_600};text-decoration:none;">in LinkedIn</a>
      <a href="https://github.com/AdityaM24"style="font-size:0.7rem;color:{GRAY_600};text-decoration:none;">⌥ GitHub</a>
    </div>
  </div>
 """, unsafe_allow_html=True)


# ── Main ───────────────────────────────────────────────────────────────────────

# Hero
st.markdown("""
<div class="hero">
  <h1>AI Data Analyst</h1>
  <div class="sub">Ask anything · Get SQL · See charts · Understand insights</div>
</div>
""", unsafe_allow_html=True)

# Input
_pending = st.session_state.pop("pending_question", None)
_default = _pending or st.session_state.get("qa_input", "")

question = st.text_area(
 "Ask your data a question:",
  value=_default,
  height=78,
  placeholder='e.g. "Which category has the highest average rating?"or "Top 10 most discounted products"',
  key="qa_input",
)

# Centred Analyse button
col_l, col_btn, col_r = st.columns([3, 2, 3])
with col_btn:
  analyse_clicked = st.button(
   "Analyse",
    type="primary",
    use_container_width=True,
    disabled=not bool(question and question.strip()),
  )

# Sidebar trigger
if st.session_state.pop("trigger_analyse", False):
  analyse_clicked = True
  question = _pending or st.session_state.get("qa_input", "")

# ── Run Analysis ───────────────────────────────────────────────────────────────
if analyse_clicked and question and question.strip():
  with st.spinner("Generating SQL and running analysis…"):
    result = api_post("/api/analyse", {
     "question":   question.strip(),
     "analyst_mode": analyst_mode,
     "use_cache":  True,
    })
  if result:
    st.session_state["last_result"] = result

# ── Results ────────────────────────────────────────────────────────────────────
result = st.session_state.get("last_result")

if result:
  row_count = result.get("row_count", 0)
  truncated = result.get("truncated", False)

  # Status
  badges = '<span class="badge badge-ok">Analysis Complete</span>'
  badges += f'<span class="badge badge-row">{row_count} rows{"*"if truncated else ""}</span>'
  if result.get("cached"):
    badges += ' <span class="badge badge-cached">Cached</span>'
  st.markdown(f'<div style="margin-bottom:1rem;">{badges}</div>', unsafe_allow_html=True)

  left, right = st.columns([1.05, 1], gap="large")

  with left:
    with st.expander("️ Generated SQL", expanded=True):
      st.code(result.get("sql", ""), language="sql")
      if r := result.get("reasoning"):
        st.markdown(f'<div style="font-size:0.7rem;color:{GRAY_400};margin-top:0.2rem;">{r}</div>', unsafe_allow_html=True)
      for w in result.get("warnings", []):
        st.warning(w)

    st.markdown('<div class="section-label">Query Results</div>', unsafe_allow_html=True)
    records = result.get("records", [])
    if records:
      df = pd.DataFrame(records)
      st.dataframe(df, use_container_width=True, height=260)
      m1, m2, m3, m4 = st.columns(4)
      m1.metric("Rows",   row_count)
      m2.metric("Columns",  len(df.columns))
      m3.metric("Truncated", "Yes"if truncated else "No")
      with m4:
        st.download_button(
         "⬇ Download CSV",
          data=df.to_csv(index=False),
          file_name="result.csv",
          mime="text/csv",
          use_container_width=True,
        )
    else:
      st.info("No data returned from this query.")

  with right:
    chart_cfg = result.get("chart", {})
    fig    = build_chart(records, chart_cfg)
    if fig:
      ct_label = chart_cfg.get("chart_type", "").upper()
      st.markdown(f'<div class="section-label">{ct_label} Chart</div>', unsafe_allow_html=True)
      st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
      if desc := chart_cfg.get("description"):
        st.markdown(f'<div style="font-size:0.7rem;color:{GRAY_400};">{desc}</div>', unsafe_allow_html=True)
    else:
      st.markdown(f"""
      <div style="height:230px;display:flex;align-items:center;justify-content:center;
         color:{GRAY_400};border:1.5px dashed {GRAY_200};border-radius:12px;
         font-size:0.85rem;background:{GRAY_50};">
        Not enough data for a chart
      </div>""", unsafe_allow_html=True)

  # Insights
  st.markdown("<hr>", unsafe_allow_html=True)
  st.markdown('<div class="section-label">Analyst Insights</div>', unsafe_allow_html=True)
  render_insights(result.get("insights", {}), analyst_mode)

  # Clear
  st.markdown("<br>", unsafe_allow_html=True)
  _, cc, _ = st.columns([3, 1.5, 3])
  with cc:
    if st.button("Clear Results", use_container_width=True):
      st.session_state.pop("last_result", None)
      st.session_state.pop("qa_input", None)
      st.rerun()

else:
  # Empty state
  st.markdown(f"""
  <div style="text-align:center;padding:4rem 2rem;">
    <div style="font-size:3.2rem;margin-bottom:0.8rem;"></div>
    <div style="font-size:1.1rem;font-weight:700;color:{RED};margin-bottom:0.5rem;">
      Ask any question about your data
    </div>
    <div style="font-size:0.85rem;color:{GRAY_400};max-width:420px;margin:0 auto;line-height:1.8;">
      The AI analyst generates SQL, runs the query,<br>creates a chart, and explains the findings.
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:0.5rem;justify-content:center;margin-top:2rem;">
      <span style="background:{WHITE};border:1.5px solid {GRAY_200};border-radius:20px;
         padding:0.3rem 0.85rem;font-size:0.75rem;color:{GRAY_600};">⭐ Ratings by category</span>
      <span style="background:{WHITE};border:1.5px solid {GRAY_200};border-radius:20px;
         padding:0.3rem 0.85rem;font-size:0.75rem;color:{GRAY_600};">Most discounted</span>
      <span style="background:{WHITE};border:1.5px solid {GRAY_200};border-radius:20px;
         padding:0.3rem 0.85rem;font-size:0.75rem;color:{GRAY_600};">Top categories</span>
      <span style="background:{WHITE};border:1.5px solid {GRAY_200};border-radius:20px;
         padding:0.3rem 0.85rem;font-size:0.75rem;color:{GRAY_600};">Most reviewed</span>
    </div>
  </div>
 """, unsafe_allow_html=True)

"""Visual theme and static HTML blocks (Apple-inspired, calm light UI)."""

from __future__ import annotations

CSS = """
:root {
  --bg: #f5f5f7;
  --surface: #ffffff;
  --ink: #1d1d1f;
  --muted: #6e6e73;
  --subtle: #86868b;
  --accent: #0071e3;
  --accent-hover: #0077ed;
  --border: rgba(0, 0, 0, 0.07);
}
html, body, .stApp {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text",
    "Helvetica Neue", "Segoe UI", Roboto, sans-serif;
  color: var(--ink);
}
.stApp {
  background:
    radial-gradient(1100px 520px at 50% -8%, rgba(41, 151, 255, 0.13), transparent 62%),
    radial-gradient(900px 500px at 92% 8%, rgba(118, 92, 255, 0.09), transparent 60%),
    var(--bg);
}
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer,
[data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {
  display: none !important;
}
.block-container, [data-testid="stMainBlockContainer"] {
  max-width: 1180px;
  margin: 0 auto;
  padding-top: 1.3rem;
  padding-bottom: 4rem;
}
h1, h2, h3, h4 { font-family: inherit; color: var(--ink); letter-spacing: -0.02em; }
a { color: var(--accent); }
h1 [data-testid="stHeaderActionElements"], h2 [data-testid="stHeaderActionElements"],
h3 [data-testid="stHeaderActionElements"], h4 [data-testid="stHeaderActionElements"] {
  display: none !important;
}

/* Brand + navigation */
.brand { display: flex; align-items: center; gap: 0.6rem; font-weight: 700; font-size: 1.12rem; letter-spacing: -0.025em; }
.brand svg { display: block; }
.stButton button {
  border-radius: 980px;
  border: 1px solid rgba(0, 0, 0, 0.1);
  background: rgba(255, 255, 255, 0.9);
  color: var(--ink);
  font-weight: 600;
  padding: 0.5rem 1.05rem;
  min-height: 2.45rem;
  transition: transform 0.15s ease, box-shadow 0.2s ease, background 0.2s ease, border-color 0.2s ease;
}
.stButton button:hover {
  border-color: rgba(0, 0, 0, 0.18);
  background: #ffffff;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.07);
  color: var(--ink);
}
.stButton button:active { transform: scale(0.98); }
button[data-testid="stBaseButton-primary"], .stButton button[kind="primary"] {
  background: var(--accent) !important;
  border-color: var(--accent) !important;
  color: #ffffff !important;
  box-shadow: 0 8px 20px rgba(0, 113, 227, 0.25);
}
button[data-testid="stBaseButton-primary"]:hover, .stButton button[kind="primary"]:hover {
  background: var(--accent-hover) !important;
  border-color: var(--accent-hover) !important;
  color: #ffffff !important;
  box-shadow: 0 10px 24px rgba(0, 113, 227, 0.32);
}
button[data-testid="stBaseButton-primary"]:focus:not(:active) { color: #ffffff; }

/* Hero */
.hero { text-align: center; padding: 3.1rem 0 0.4rem; }
.hero .eyebrow {
  display: inline-block;
  font-size: 0.76rem; font-weight: 650; letter-spacing: 0.14em; text-transform: uppercase;
  color: var(--accent); background: rgba(0, 113, 227, 0.08);
  border: 1px solid rgba(0, 113, 227, 0.14);
  padding: 0.4rem 0.9rem; border-radius: 999px; margin-bottom: 1.3rem;
}
.hero h1 {
  font-size: clamp(2.7rem, 6.2vw, 4.7rem);
  line-height: 1.04; letter-spacing: -0.045em; font-weight: 700;
  margin: 0 auto 1.15rem; max-width: 980px;
}
.hero h1 .grad {
  background: linear-gradient(90deg, #2997ff 0%, #5856d6 50%, #af52de 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero p.sub {
  font-size: clamp(1.05rem, 1.8vw, 1.28rem); line-height: 1.5;
  color: var(--muted); max-width: 780px; margin: 0 auto; font-weight: 400;
}

/* Provider strip */
.provider-block { text-align: center; margin-top: 3rem; }
.provider-block .caption { color: var(--subtle); font-size: 0.85rem; margin-bottom: 0.85rem; }
.provider-pills { display: flex; flex-wrap: wrap; gap: 0.55rem; justify-content: center; }
.provider-pill {
  background: rgba(255, 255, 255, 0.75); border: 1px solid var(--border);
  padding: 0.45rem 0.85rem; border-radius: 999px; font-size: 0.85rem;
  font-weight: 550; color: #3a3a3c; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
}

/* Feature cards */
.feature-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1.1rem; margin-top: 3rem;
}
.feature-card {
  background: rgba(255, 255, 255, 0.82);
  -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px);
  border: 1px solid rgba(0, 0, 0, 0.06); border-radius: 24px;
  padding: 1.6rem; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.04);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.feature-card:hover { transform: translateY(-3px); box-shadow: 0 16px 40px rgba(0, 0, 0, 0.07); }
.feature-icon {
  width: 2.6rem; height: 2.6rem; border-radius: 14px;
  background: linear-gradient(135deg, #e8f1ff, #f3edff); color: var(--accent);
  display: flex; align-items: center; justify-content: center; margin-bottom: 1rem;
}
.feature-card h3 { font-size: 1.08rem; font-weight: 650; margin: 0 0 0.45rem; }
.feature-card p { color: var(--muted); font-size: 0.95rem; line-height: 1.55; margin: 0; }

/* Flow panel */
.flow-panel {
  margin-top: 3rem; background: rgba(255, 255, 255, 0.86);
  border: 1px solid rgba(0, 0, 0, 0.06); border-radius: 28px;
  padding: 2rem; box-shadow: 0 14px 40px rgba(0, 0, 0, 0.05);
}
.flow-panel .kicker { color: var(--accent); font-size: 0.78rem; font-weight: 650; letter-spacing: 0.14em; text-transform: uppercase; }
.flow-panel h2 { font-size: clamp(1.7rem, 3vw, 2.3rem); letter-spacing: -0.03em; margin: 0.5rem 0 0.4rem; }
.flow-panel .lead { color: var(--muted); font-size: 1rem; margin: 0 0 1.6rem; max-width: 660px; }
.flow-rail { display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.8rem; }
.flow-rail.six { grid-template-columns: repeat(6, 1fr); }
.flow-step {
  position: relative; padding: 1rem; border-radius: 18px;
  background: #f5f5f7; border: 1px solid rgba(0, 0, 0, 0.04);
}
.flow-num {
  width: 1.75rem; height: 1.75rem; border-radius: 999px; background: var(--accent);
  color: #ffffff; font-size: 0.8rem; font-weight: 700;
  display: flex; align-items: center; justify-content: center; margin-bottom: 0.65rem;
}
.flow-step h4 { font-size: 0.92rem; margin: 0 0 0.3rem; font-weight: 650; }
.flow-step p { font-size: 0.82rem; line-height: 1.45; color: var(--muted); margin: 0; }

/* Dialog content */
.hiw-intro h3 { font-size: 1.5rem; margin: 0 0 0.4rem; letter-spacing: -0.03em; }
.hiw-intro p { color: var(--muted); margin: 0 0 1.1rem; line-height: 1.55; }
.hiw-chain { display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; margin: 0 0 0.9rem; }
.hiw-chip { background: #eef4ff; color: #0a4fd0; border-radius: 999px; padding: 0.4rem 0.75rem; font-size: 0.8rem; font-weight: 600; }
.hiw-arrow { color: #a1a1a6; font-size: 0.85rem; }
.hiw-branch-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0 0 1.2rem; }
.flow-pill { font-size: 0.76rem; font-weight: 600; padding: 0.3rem 0.65rem; border-radius: 999px; }
.flow-pill.good { color: #1a8f3a; background: rgba(52, 199, 89, 0.12); border: 1px solid rgba(52, 199, 89, 0.2); }
.flow-pill.warn { color: #a86300; background: rgba(255, 159, 10, 0.13); border: 1px solid rgba(255, 159, 10, 0.22); }
.timeline { display: flex; flex-direction: column; gap: 0.85rem; margin-bottom: 1.2rem; }
.tl-item {
  display: flex; gap: 0.9rem; align-items: flex-start; background: #f5f5f7;
  border: 1px solid rgba(0, 0, 0, 0.04); border-radius: 18px; padding: 0.95rem 1.05rem;
}
.tl-dot {
  flex: 0 0 auto; width: 1.9rem; height: 1.9rem; border-radius: 999px;
  background: var(--accent); color: #ffffff; font-weight: 700; font-size: 0.85rem;
  display: flex; align-items: center; justify-content: center;
}
.tl-body h4 { margin: 0 0 0.2rem; font-size: 0.98rem; font-weight: 650; }
.tl-body p { margin: 0; color: var(--muted); font-size: 0.88rem; line-height: 1.5; }
.tl-foot { color: var(--subtle); font-size: 0.82rem; line-height: 1.5; }

/* Page headers and stats */
.page-head { margin: 1.2rem 0 1.4rem; }
.page-head .eyebrow { color: var(--accent); font-size: 0.78rem; font-weight: 650; letter-spacing: 0.14em; text-transform: uppercase; }
.page-head h1 { font-size: clamp(2rem, 4vw, 2.8rem); letter-spacing: -0.035em; margin: 0.35rem 0; }
.page-head p { color: var(--muted); font-size: 1.02rem; max-width: 780px; margin: 0; line-height: 1.5; }
.stat-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; margin: 1.1rem 0 1.2rem; }
.stat-card {
  background: rgba(255, 255, 255, 0.85); border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 20px; padding: 1.1rem 1.2rem; box-shadow: 0 8px 22px rgba(0, 0, 0, 0.035);
}
.stat-label { color: var(--subtle); font-size: 0.74rem; font-weight: 650; letter-spacing: 0.08em; text-transform: uppercase; }
.stat-value { font-size: 1.35rem; font-weight: 700; letter-spacing: -0.03em; margin-top: 0.3rem; word-break: break-word; }
.stat-sub { color: var(--muted); font-size: 0.82rem; margin-top: 0.15rem; word-break: break-word; }

/* Cards, badges and lists */
.card {
  background: rgba(255, 255, 255, 0.85); border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 20px; padding: 1.05rem 1.2rem; margin-bottom: 0.8rem;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.03);
}
.card h4 { margin: 0 0 0.35rem; font-size: 0.98rem; font-weight: 650; }
.card p { margin: 0 0 0.3rem; color: #3a3a3c; font-size: 0.9rem; line-height: 1.55; }
.card p:last-child { margin-bottom: 0; }
.card .muted { color: var(--subtle); font-size: 0.84rem; }
.pattern-card {
  background: rgba(255, 255, 255, 0.88); border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 20px; padding: 1rem 1.2rem; margin: 0.7rem 0 0.4rem;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.03);
}
.pattern-card .pc-head { display: flex; align-items: center; gap: 0.55rem; flex-wrap: wrap; margin-bottom: 0.3rem; }
.pattern-card h4 { margin: 0; font-size: 1rem; font-weight: 650; }
.pattern-card p { margin: 0; color: var(--muted); font-size: 0.9rem; line-height: 1.5; }
.pid {
  display: inline-block; background: var(--accent); color: #ffffff; border-radius: 999px;
  padding: 0.14rem 0.55rem; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.02em;
  vertical-align: middle;
}
.badge { display: inline-block; padding: 0.22rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 650; white-space: nowrap; }
.badge.ok, .badge.low { background: rgba(52, 199, 89, 0.12); color: #1a8f3a; }
.badge.warn, .badge.medium { background: rgba(255, 159, 10, 0.14); color: #b26a00; }
.badge.high { background: rgba(255, 59, 48, 0.10); color: #c4271e; }
.badge.kind { background: #eef2f7; color: #4a5568; }
.info-list { margin: 0.2rem 0 0.6rem; padding-left: 1.15rem; }
.info-list li { color: #3a3a3c; font-size: 0.9rem; line-height: 1.55; margin-bottom: 0.25rem; }
.info-text { color: #3a3a3c; font-size: 0.92rem; line-height: 1.6; margin: 0.2rem 0 0.6rem; }
.muted-text { color: var(--subtle); font-size: 0.86rem; }
.section-title { font-size: 1.15rem; font-weight: 700; letter-spacing: -0.02em; margin: 1.1rem 0 0.6rem; }
.chip-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0.35rem 0 0.75rem; }
.hint-chip {
  display: inline-block; background: #eef4ff; color: #0a4fd0; border-radius: 999px;
  padding: 0.3rem 0.68rem; font-size: 0.8rem; font-weight: 600;
}

/* Diagnosis summary panel inside the app */
.triage-panel {
  background: rgba(255, 255, 255, 0.88); border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 24px; padding: 1.4rem 1.5rem; margin: 0.9rem 0 1.2rem;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.04);
}
.triage-panel .tp-kicker { color: var(--accent); font-size: 0.72rem; font-weight: 650; letter-spacing: 0.13em; text-transform: uppercase; }
.triage-panel h3 { font-size: 1.3rem; margin: 0.3rem 0 0.35rem; letter-spacing: -0.025em; }
.triage-panel .tp-desc { color: var(--muted); font-size: 0.92rem; line-height: 1.55; margin: 0 0 0.7rem; }
.tp-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem; margin-top: 0.9rem; }
.tp-col h4 { margin: 0 0 0.4rem; font-size: 0.92rem; font-weight: 650; }
.tp-col ul, .tp-col ol { margin: 0; padding-left: 1.15rem; }
.tp-col li { color: #3a3a3c; font-size: 0.86rem; line-height: 1.5; margin-bottom: 0.3rem; }
.tp-fix { background: #f5f5f7; border: 1px solid rgba(0, 0, 0, 0.04); border-radius: 16px; padding: 0.85rem 1rem; }
.tp-fix li { margin-bottom: 0.45rem; }
.pre-block {
  background: #f5f5f7; border: 1px solid rgba(0, 0, 0, 0.05); border-radius: 14px;
  padding: 0.85rem 1rem; font-size: 0.84rem; line-height: 1.55; white-space: pre-wrap;
  overflow-wrap: anywhere; color: #3a3a3c; margin: 0.3rem 0 0.75rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.saved-note { color: var(--muted); font-size: 0.9rem; line-height: 1.5; }

/* Report history rows */
.report-title { font-weight: 650; font-size: 1.02rem; letter-spacing: -0.01em; word-break: break-word; }
.doc-meta { color: var(--subtle); font-size: 0.82rem; margin-top: 0.2rem; word-break: break-word; }

/* Empty state / footer */
.empty-card {
  text-align: center; background: rgba(255, 255, 255, 0.82);
  border: 1px dashed rgba(0, 0, 0, 0.14); border-radius: 24px;
  padding: 2.2rem 1.5rem; margin: 1.1rem 0;
}
.empty-card h3 { margin: 0 0 0.4rem; font-size: 1.2rem; }
.empty-card p { margin: 0 auto; color: var(--muted); max-width: 560px; line-height: 1.55; }
.app-footer { text-align: center; color: var(--subtle); font-size: 0.82rem; margin-top: 3rem; line-height: 1.6; }

/* Streamlit widget polish */
div[data-baseweb="input"], div[data-baseweb="base-input"] { border-radius: 12px; }
div[data-baseweb="select"] > div { border-radius: 12px; }
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: rgba(255, 255, 255, 0.84);
  border: 1px solid rgba(0, 0, 0, 0.06) !important;
  border-radius: 22px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.035);
}
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stExpander"] details {
  border-radius: 14px; background: rgba(255, 255, 255, 0.72); border: 1px solid rgba(0, 0, 0, 0.06);
}
[data-testid="stStatusWidget"] { border-radius: 14px; }
.stTabs [data-baseweb="tab-list"] {
  gap: 0.35rem; background: rgba(0, 0, 0, 0.045); padding: 0.32rem; border-radius: 14px;
}
.stTabs [data-baseweb="tab"] { border-radius: 10px; padding: 0.5rem 0.95rem; font-weight: 600; height: auto; }
.stTabs [aria-selected="true"] { background: #ffffff; box-shadow: 0 1px 6px rgba(0, 0, 0, 0.08); }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
div[role="dialog"] { border-radius: 24px; }

@media (max-width: 900px) {
  .flow-rail, .flow-rail.six { grid-template-columns: 1fr 1fr; }
  .hero { padding-top: 2rem; }
  .stat-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tp-grid { grid-template-columns: 1fr; }
}
@media (max-width: 560px) {
  .flow-rail, .flow-rail.six { grid-template-columns: 1fr; }
  .stat-grid { grid-template-columns: 1fr; }
}
"""

BRAND_HTML = """
<div class="brand">
  <svg width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <defs>
      <linearGradient id="faultline-gradient" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
        <stop stop-color="#2997FF"/><stop offset="1" stop-color="#6E5BFF"/>
      </linearGradient>
    </defs>
    <rect width="32" height="32" rx="9" fill="url(#faultline-gradient)"/>
    <path d="M6.5 17.5h5l2.4-7 3.2 11 2.4-6h6" stroke="white" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
  <span>Faultline</span>
</div>
"""

HERO_HTML = """
<section class="hero">
  <div class="eyebrow">RAG failure clinic · 12 patterns · Structural fixes</div>
  <h1>Find the fault line<br><span class="grad">in your RAG stack.</span></h1>
  <p class="sub">Describe what went wrong in plain words. Faultline maps the failure to a reusable pattern, explains the reasoning and proposes a minimal structural fix — with a report you can download and save.</p>
</section>
"""

PROVIDER_STRIP_HTML = """
<div class="provider-block">
  <div class="caption">Works with the model providers you already use. One key is enough; change it at any time in Settings.</div>
  <div class="provider-pills">
    <span class="provider-pill">OpenAI</span>
    <span class="provider-pill">Anthropic Claude</span>
    <span class="provider-pill">Google Gemini</span>
    <span class="provider-pill">OpenRouter</span>
    <span class="provider-pill">Groq</span>
    <span class="provider-pill">Mistral</span>
    <span class="provider-pill">DeepSeek</span>
    <span class="provider-pill">xAI</span>
    <span class="provider-pill">Together</span>
    <span class="provider-pill">Ollama</span>
    <span class="provider-pill">Custom URL</span>
  </div>
</div>
"""

FEATURES_HTML = """
<div class="feature-grid">
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5.5h16v13H4z"/><path d="M4 10h16M9 10v8.5"/></svg>
    </div>
    <h3>12 reusable patterns</h3>
    <p>From retrieval hallucination and chunk boundaries to secrets drift and multi-tenant interference. Every diagnosis must pick a primary id from P01 to P12.</p>
  </div>
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5M8 11h6M11 8v6"/></svg>
    </div>
    <h3>Local pattern hints</h3>
    <p>A deterministic keyword matcher scans your description for pattern hints before the model sees the case. Hints support the diagnosis; they are not the answer.</p>
  </div>
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a4.5 4.5 0 0 0-6.4 6.4l-4.6 4.6a1.8 1.8 0 0 0 2.6 2.6l4.6-4.6a4.5 4.5 0 0 0 6.4-6.4l-2.7 2.7-2.1-.5-.5-2.1z"/></svg>
    </div>
    <h3>Minimal structural fix</h3>
    <p>Concrete changes to retrieval, indexing, routing, evaluation, tooling or infrastructure. Plus verification steps that show the fix works.</p>
  </div>
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="m9.5 14 1.8 1.8 3.7-4"/></svg>
    </div>
    <h3>Report and history</h3>
    <p>Download an HTML report, a Markdown summary or the JSON data. Completed diagnoses are saved to your library for later review.</p>
  </div>
</div>
"""

FLOW_SECTION_HTML = """
<div class="flow-panel">
  <div class="kicker">The clinic loop</div>
  <h2>From a vague symptom to a structural fix.</h2>
  <p class="lead">Six steps. One model provider key is enough to start. Every completed diagnosis is saved so you can compare incidents later.</p>
  <div class="flow-rail six">
    <div class="flow-step">
      <div class="flow-num">1</div>
      <h4>Failure input</h4>
      <p>Describe the failure and add logs, a prompt or an example answer.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">2</div>
      <h4>Pattern hints</h4>
      <p>A local keyword matcher points to likely patterns as hints.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">3</div>
      <h4>Diagnosis Agent</h4>
      <p>Maps the case to a primary pattern, candidates and confidence.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">4</div>
      <h4>Structural fix</h4>
      <p>Minimal changes and verification steps for the chosen pattern.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">5</div>
      <h4>Report export</h4>
      <p>Assembles the HTML report, Markdown summary and JSON data.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">6</div>
      <h4>Saved history</h4>
      <p>Each diagnosis is saved to the Reports library.</p>
    </div>
  </div>
</div>
"""

HOW_IT_WORKS_HTML = """
<div class="hiw-intro">
  <h3>From a failure report to a structural fix.</h3>
  <p>Faultline is a small clinic for LLM and RAG failures. It matches your case to a reusable pattern, explains why, and proposes a minimal fix you can verify. It also tells you what information is missing.</p>
</div>
<div class="hiw-chain">
  <span class="hiw-chip">Failure description</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Local hints</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Diagnosis Agent</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Pattern P01–P12</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Structural fix</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Report</span>
</div>
<div class="hiw-branch-row">
  <span class="flow-pill good">Valid JSON → report built and saved to Reports</span>
  <span class="flow-pill warn">Invalid JSON or unknown id → one retry with a correction note</span>
  <span class="flow-pill warn">Model call fails → clear error, nothing saved</span>
  <span class="flow-pill warn">Hints disagree with the agent → review note in the report</span>
</div>
<div class="timeline">
  <div class="tl-item">
    <div class="tl-dot">1</div>
    <div class="tl-body">
      <h4>Describe the failure</h4>
      <p>Write what went wrong in your own words. Add logs, a prompt, the retrieved context or the bad answer if you have them. Three examples show hallucination, a startup race and a missing production secret.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">2</div>
    <div class="tl-body">
      <h4>Local pattern hints</h4>
      <p>A deterministic keyword matcher scans the description against the keywords of all 12 patterns. It returns up to three hints with the matched words. These hints help the Diagnosis Agent; they are not a diagnosis on their own.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">3</div>
    <div class="tl-body">
      <h4>Diagnosis Agent</h4>
      <p>Your chosen model receives the pattern catalogue and your case. It must return JSON with one primary pattern from P01 to P12, up to two secondary candidates, a confidence level, a severity level, short reasoning, a minimal structural fix, verification steps and missing information. If the reply is not valid JSON or the pattern id is unknown, the app asks once more with a correction note.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">4</div>
    <div class="tl-body">
      <h4>Structural fix and verification</h4>
      <p>The agent proposes concrete actions about retrieval, indexing, routing, evaluation, tooling or infrastructure. Generic advice such as "use a better model" is not accepted. If local hints point to a different pattern than the agent chose, the report adds a note so you can review the reasoning.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">5</div>
    <div class="tl-body">
      <h4>Report Builder</h4>
      <p>The Report Builder is deterministic: it does not call a model. It assembles the HTML report, the Markdown summary and the JSON data from the diagnosis and the pattern library.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">6</div>
    <div class="tl-body">
      <h4>Saved library and downloads</h4>
      <p>A completed diagnosis is saved to SQLite or PostgreSQL with its HTML and Markdown reports. Open the Reports page to review, download or delete it later. If the model call fails, the app shows a clear error and saves nothing.</p>
    </div>
  </div>
</div>
<div class="tl-foot">Bring your own provider: OpenRouter, OpenAI, Anthropic Claude, Google Gemini, Groq, Mistral, DeepSeek, xAI, Together, Ollama or a custom OpenAI-compatible URL. Faultline output is an LLM-assisted hypothesis, not an authoritative root-cause determination. Validate it against traces, logs and reproducible tests.</div>
"""

FOOTER_HTML = """
<div class="app-footer">Faultline · RAG Failure Diagnostics Clinic · 12 patterns · Structural fixes · Reports you can keep</div>
"""

import streamlit as st
import pandas as pd
import pdfplumber
import anthropic
import io
import json
from datetime import datetime

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Doc Analyst",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Simple password gate ─────────────────────────────────────────────────────

def check_password() -> bool:
    """Blocks the app until the correct password is entered.
    Password is read from st.secrets['APP_PASSWORD'] — never hardcoded."""

    def password_entered():
        if st.session_state.get("password_input") == st.secrets.get("APP_PASSWORD", ""):
            st.session_state["password_correct"] = True
            del st.session_state["password_input"]
        else:
            st.session_state["password_correct"] = False

    if st.session_state.get("password_correct", False):
        return True

    st.text_input(
        "Password", type="password", on_change=password_entered, key="password_input"
    )
    if "password_correct" in st.session_state and not st.session_state["password_correct"]:
        st.error("Onjuist wachtwoord.")
    return False


if not check_password():
    st.stop()

# ── Styles ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
    background-color: #0e0e10;
    color: #e0e0e0;
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 900px; }

/* Title block */
.title-block {
    border-left: 3px solid #6ee7b7;
    padding-left: 1.2rem;
    margin-bottom: 2.5rem;
}
.title-block h1 {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.6rem;
    font-weight: 500;
    color: #f5f5f5;
    margin: 0;
    letter-spacing: -0.02em;
}
.title-block p {
    color: #888;
    font-size: 0.85rem;
    margin: 0.3rem 0 0 0;
    font-weight: 300;
}

/* Upload zone */
.upload-hint {
    color: #555;
    font-size: 0.8rem;
    font-family: 'IBM Plex Mono', monospace;
    margin-top: 0.4rem;
}

/* Analysis card */
.analysis-card {
    background: #16161a;
    border: 1px solid #2a2a2e;
    border-radius: 4px;
    padding: 1.4rem 1.6rem;
    margin: 1.2rem 0;
}
.analysis-card .label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    color: #6ee7b7;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 0.6rem;
}
.analysis-card .content {
    color: #d0d0d0;
    font-size: 0.9rem;
    line-height: 1.6;
    white-space: pre-wrap;
}

/* Stat grid */
.stat-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 0.8rem;
    margin: 1rem 0;
}
.stat-item {
    background: #16161a;
    border: 1px solid #2a2a2e;
    border-radius: 4px;
    padding: 0.9rem 1rem;
}
.stat-item .stat-value {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.4rem;
    font-weight: 500;
    color: #6ee7b7;
}
.stat-item .stat-label {
    font-size: 0.75rem;
    color: #666;
    margin-top: 0.2rem;
}

/* Chat */
.chat-msg {
    margin: 0.8rem 0;
    padding: 0.8rem 1rem;
    border-radius: 4px;
    font-size: 0.88rem;
    line-height: 1.6;
}
.chat-msg.user {
    background: #1a1a24;
    border-left: 2px solid #6ee7b7;
    color: #d0d0d0;
}
.chat-msg.assistant {
    background: #16161a;
    border-left: 2px solid #2a2a2e;
    color: #c0c0c0;
}
.chat-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    color: #555;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.3rem;
}

/* Divider */
.section-divider {
    border: none;
    border-top: 1px solid #1e1e22;
    margin: 2rem 0;
}

/* Streamlit widget overrides */
.stTextInput > div > div > input {
    background: #16161a !important;
    border: 1px solid #2a2a2e !important;
    border-radius: 4px !important;
    color: #e0e0e0 !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
}
.stButton > button {
    background: transparent !important;
    border: 1px solid #6ee7b7 !important;
    color: #6ee7b7 !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.8rem !important;
    letter-spacing: 0.05em !important;
    border-radius: 4px !important;
    padding: 0.4rem 1.2rem !important;
}
.stButton > button:hover {
    background: #6ee7b7 !important;
    color: #0e0e10 !important;
}
.stFileUploader {
    background: #16161a !important;
    border: 1px dashed #2a2a2e !important;
    border-radius: 4px !important;
}
</style>
""", unsafe_allow_html=True)

# ── Helpers ──────────────────────────────────────────────────────────────────

def get_client():
    api_key = st.secrets.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        st.error("ANTHROPIC_API_KEY niet gevonden in secrets.")
        st.stop()
    return anthropic.Anthropic(api_key=api_key)


def extract_csv_excel(file) -> tuple[pd.DataFrame, dict]:
    """Parse CSV or Excel, return df + basic stats."""
    name = file.name.lower()
    if name.endswith(".csv"):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    stats = {
        "rows": len(df),
        "columns": len(df.columns),
        "numeric_columns": len(numeric_cols),
        "missing_cells": int(df.isnull().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
    }

    col_summary = {}
    for col in numeric_cols[:8]:  # cap at 8 cols
        s = df[col].dropna()
        col_summary[col] = {
            "min": round(float(s.min()), 3),
            "max": round(float(s.max()), 3),
            "mean": round(float(s.mean()), 3),
            "std": round(float(s.std()), 3),
            "nulls": int(df[col].isnull().sum()),
        }

    return df, {"overview": stats, "columns": col_summary, "col_names": df.columns.tolist()}


def extract_pdf(file) -> tuple[str, dict]:
    """Extract text + basic stats from PDF."""
    with pdfplumber.open(file) as pdf:
        pages = []
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        full_text = "\n\n".join(pages)
        stats = {
            "pages": len(pdf.pages),
            "pages_with_text": len(pages),
            "total_chars": len(full_text),
            "word_count": len(full_text.split()),
        }
    return full_text, stats


def build_context(file_type: str, extracted) -> str:
    """Build a compact context string for the LLM."""
    if file_type == "tabular":
        df, meta = extracted
        sample = df.head(5).to_string(index=False)
        return f"""FILE TYPE: Tabular (CSV/Excel)
OVERVIEW: {json.dumps(meta['overview'])}
COLUMN NAMES: {meta['col_names']}
COLUMN STATS (numeric): {json.dumps(meta['columns'], indent=2)}
SAMPLE (first 5 rows):
{sample}"""
    else:
        text, stats = extracted
        return f"""FILE TYPE: PDF document
STATS: {json.dumps(stats)}
CONTENT (first 3000 chars):
{text[:3000]}"""


def auto_analyse(client, context: str) -> str:
    """First-pass automatic analysis — no user question needed."""
    prompt = f"""You are a sharp data analyst. A user just uploaded a document. Without being asked anything, give a concise but insightful first analysis.

Structure your response as:
1. What this document appears to be (1-2 sentences)
2. Key findings or patterns (3-5 bullet points, be specific with numbers where possible)
3. One thing that stands out or warrants attention

Be direct. No fluff. Use plain language.

DOCUMENT CONTEXT:
{context}"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def chat_response(client, context: str, history: list, user_msg: str) -> str:
    """Answer a follow-up question about the document."""
    system = f"""You are a data analyst assistant. The user has uploaded a document. Answer their questions based on the document context below. Be concise and specific. If you can't answer from the context, say so clearly.

Only answer questions that relate to the uploaded document or its contents. If a question is unrelated to the document, decline briefly and redirect the user to ask something about the document.

DOCUMENT CONTEXT:
{context}"""

    messages = []
    for turn in history:
        messages.append({"role": "user", "content": turn["user"]})
        messages.append({"role": "assistant", "content": turn["assistant"]})
    messages.append({"role": "user", "content": user_msg})

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        system=system,
        messages=messages,
    )
    return response.content[0].text


# ── UI ───────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="title-block">
    <h1>◈ Doc Analyst</h1>
    <p>Upload a CSV, Excel, or PDF — get instant analysis and a chat interface to ask follow-up questions.</p>
</div>
""", unsafe_allow_html=True)

uploaded = st.file_uploader(
    "Drop a file",
    type=["csv", "xlsx", "xls", "pdf"],
    label_visibility="collapsed",
)
st.markdown('<p class="upload-hint">supported: .csv · .xlsx · .xls · .pdf</p>', unsafe_allow_html=True)

if uploaded:
    client = get_client()

    # ── Parse ────────────────────────────────────────────────────────────────
    with st.spinner("Reading file…"):
        name = uploaded.name.lower()
        if name.endswith(".pdf"):
            file_type = "pdf"
            extracted = extract_pdf(uploaded)
            _, stats = extracted
        else:
            file_type = "tabular"
            extracted = extract_csv_excel(uploaded)
            df, meta = extracted
            stats = meta["overview"]

        context = build_context(file_type, extracted)

    # ── Stats strip ──────────────────────────────────────────────────────────
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    if file_type == "tabular":
        cols = st.columns(5)
        labels = ["rows", "columns", "numeric cols", "missing cells", "duplicate rows"]
        keys = ["rows", "columns", "numeric_columns", "missing_cells", "duplicate_rows"]
        for col, label, key in zip(cols, labels, keys):
            col.markdown(f"""
<div class="stat-item">
    <div class="stat-value">{stats[key]:,}</div>
    <div class="stat-label">{label}</div>
</div>""", unsafe_allow_html=True)
    else:
        _, pdf_stats = extracted
        cols = st.columns(4)
        items = [
            ("pages", "pages"),
            ("pages_with_text", "pages with text"),
            ("word_count", "words"),
            ("total_chars", "characters"),
        ]
        for col, (key, label) in zip(cols, items):
            col.markdown(f"""
<div class="stat-item">
    <div class="stat-value">{pdf_stats[key]:,}</div>
    <div class="stat-label">{label}</div>
</div>""", unsafe_allow_html=True)

    # ── Auto analysis ────────────────────────────────────────────────────────
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    if "analysis" not in st.session_state or st.session_state.get("last_file") != uploaded.name:
        with st.spinner("Analysing…"):
            analysis = auto_analyse(client, context)
            st.session_state["analysis"] = analysis
            st.session_state["last_file"] = uploaded.name
            st.session_state["context"] = context
            st.session_state["chat_history"] = []

    st.markdown("""
<div class="analysis-card">
    <div class="label">◈ Initial analysis</div>
</div>
""", unsafe_allow_html=True)
    st.markdown(st.session_state['analysis'])

    # ── Data preview (tabular only) ──────────────────────────────────────────
    if file_type == "tabular":
        with st.expander("Data preview (first 20 rows)"):
            st.dataframe(df.head(20), use_container_width=True)

    # ── Chat ─────────────────────────────────────────────────────────────────
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
    st.markdown('<p style="font-family: IBM Plex Mono, monospace; font-size: 0.7rem; color: #6ee7b7; letter-spacing: 0.08em; text-transform: uppercase;">Ask a follow-up question</p>', unsafe_allow_html=True)

    # Show history — render assistant markdown properly
    for turn in st.session_state.get("chat_history", []):
        st.markdown(f"""
<div class="chat-msg user">
    <div class="chat-label">You</div>
    {turn['user']}
</div>
""", unsafe_allow_html=True)
        st.markdown(f'<div class="chat-label" style="margin-top:0.8rem;">Analysis</div>', unsafe_allow_html=True)
        st.markdown(turn['assistant'])

    # Input with clear-on-submit pattern
    if "input_key" not in st.session_state:
        st.session_state["input_key"] = 0

    user_input = st.text_input(
        "Question",
        placeholder="e.g. Which column has the most missing values? / Summarise section 2.",
        label_visibility="collapsed",
        key=f"chat_input_{st.session_state['input_key']}",
    )

    if st.button("Ask") and user_input.strip():
        with st.spinner("Thinking…"):
            answer = chat_response(
                client,
                st.session_state["context"],
                st.session_state.get("chat_history", []),
                user_input,
            )
            st.session_state["chat_history"].append({"user": user_input, "assistant": answer})
            st.session_state["input_key"] += 1
            st.rerun()

else:
    st.markdown("""
<div style="margin-top: 3rem; color: #333; font-family: IBM Plex Mono, monospace; font-size: 0.8rem;">
    — no file loaded —
</div>
""", unsafe_allow_html=True)

# app.py — Support Diagnoser
#
# A focused internal tool for diagnosing common API issues before they
# become support tickets. Built for support engineering teams.
#
# Flow:
#   1. User fills out a short structured form (no chat UI)
#   2. Deterministic rules layer produces a diagnosis (diagnosis_rules.py)
#   3. Optional AI enhancement layer sharpens the wording (utils.py)
#   4. Output renders in clearly separated, labeled sections

import streamlit as st

from diagnosis_rules import diagnose
from utils import enhance_diagnosis

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Support Diagnoser",
    page_icon="🔧",
    layout="centered",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
# Minimal styling — clean section labels, slightly tighter spacing

st.markdown(
    """
    <style>
    .section-label {
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #888;
        margin-bottom: 4px;
        margin-top: 24px;
    }
    .section-content {
        font-size: 0.95rem;
        line-height: 1.6;
        margin-top: 4px;
    }
    .fix-step {
        padding: 6px 0;
        border-bottom: 1px solid #f0f0f0;
        font-size: 0.95rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Header ────────────────────────────────────────────────────────────────────

st.title("Support Diagnoser")
st.markdown("**Diagnose issues before contacting support**")
st.divider()

# ── Example scenarios ─────────────────────────────────────────────────────────
# Hardcoded examples to demonstrate the tool's coverage

with st.expander("Example scenarios"):
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**Missing API key**")
        st.caption("Action: Authenticate\nError: Unauthorized\nCode: 401\nTried: nothing yet")
    with col2:
        st.markdown("**Wrong endpoint**")
        st.caption("Action: Send a request\nError: Not found\nCode: 404\nTried: checked the URL")
    with col3:
        st.markdown("**Expired token**")
        st.caption("Action: Authenticate\nError: Forbidden\nCode: 403\nTried: re-generated key")

st.divider()

# ── Input form ────────────────────────────────────────────────────────────────

with st.form("diagnosis_form"):
    action = st.selectbox(
        "What are you trying to do?",
        options=["Send a request", "Authenticate", "Webhook", "Other"],
    )

    error_text = st.text_input(
        "What error are you seeing?",
        placeholder='e.g. "Invalid authentication credentials" or "connection timeout"',
    )

    status_code_str = st.selectbox(
        "Status code",
        options=["None", "400", "401", "403", "404", "500"],
    )

    already_tried = st.text_input(
        "What have you already tried?",
        placeholder='e.g. "Checked the API key, re-generated token, tested in Postman"',
    )

    use_ai = st.checkbox(
        "Enhance with AI  (requires OPENAI_API_KEY env variable)",
        value=False,
    )

    submitted = st.form_submit_button(
        "Run Diagnosis",
        type="primary",
        use_container_width=True,
    )

# ── Diagnosis output ──────────────────────────────────────────────────────────

if submitted:
    if not error_text.strip():
        st.warning("Describe the error you're seeing to run a diagnosis.")
        st.stop()

    status_code = int(status_code_str) if status_code_str != "None" else None

    with st.spinner("Running diagnosis..."):
        # Step 1: rules-based diagnosis — always runs, always deterministic
        diagnosis = diagnose(action, error_text, status_code, already_tried)

        # Step 2: optional AI enhancement — improves wording, keeps structure
        if use_ai:
            diagnosis = enhance_diagnosis(diagnosis, action, error_text, already_tried)

    # ── Render structured output ──────────────────────────────────────────────
    # Output is sectioned like a written support response, not a chat reply.

    st.divider()

    # Likely Cause
    st.markdown('<p class="section-label">Likely Cause</p>', unsafe_allow_html=True)
    st.info(diagnosis["likely_cause"], icon="🔍")

    # How to Fix
    st.markdown('<p class="section-label">How to Fix</p>', unsafe_allow_html=True)
    for i, step in enumerate(diagnosis["how_to_fix"], 1):
        st.markdown(f"**{i}.** {step}")

    # Why This Happens
    st.markdown('<p class="section-label">Why This Happens</p>', unsafe_allow_html=True)
    st.markdown(
        f'<p class="section-content">{diagnosis["why_this_happens"]}</p>',
        unsafe_allow_html=True,
    )

    # Try Next If This Fails
    st.markdown('<p class="section-label">Try Next If This Fails</p>', unsafe_allow_html=True)
    st.markdown(
        f'<p class="section-content">{diagnosis["try_next"]}</p>',
        unsafe_allow_html=True,
    )

    # Prevent This Next Time
    st.markdown('<p class="section-label">Prevent This Next Time</p>', unsafe_allow_html=True)
    st.markdown(
        f'<p class="section-content">{diagnosis["prevent"]}</p>',
        unsafe_allow_html=True,
    )

    st.divider()
    st.caption(
        "Still stuck? Collect your full request headers, response body, and a timestamp "
        "before contacting support — it will cut resolution time significantly."
    )

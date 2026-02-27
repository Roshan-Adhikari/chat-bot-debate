"""
app.py - Streamlit Debate Agent application.
Two AI agents (PRO and CON) debate capital punishment using RAG.
"""

import os
import re
import io
import time
import streamlit as st
from pathlib import Path

# ---------------------------------------------------------------------------
# Project root & file paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "My Agent"
# Fallback: if PDFs are in the project root directly, use ROOT
if not DATA_DIR.exists():
    DATA_DIR = ROOT
API_FILE = DATA_DIR / "API.txt"
PRO_PDF = DATA_DIR / "Capital Punishment is a must.pdf"
CON_PDF = DATA_DIR / "Capital Punishment must be abolished.pdf"

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Debate Agent — Capital Punishment",
    page_icon="⚖️",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700&family=DM+Sans:wght@400;500;600&family=DM+Mono:wght@400;500&display=swap');

/* ---- Global ---- */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: #1a1a1a;
}
.stApp {
    background-color: #f8f7f4;
}

/* ---- Headings ---- */
h1, h2, h3 {
    font-family: 'Playfair Display', serif !important;
    color: #1a1a1a;
}

/* ---- Sidebar ---- */
section[data-testid="stSidebar"] {
    background-color: #ffffff;
    box-shadow: 2px 0 12px rgba(0,0,0,0.06);
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-family: 'Playfair Display', serif !important;
    color: #1a1a1a !important;
}
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stSlider label,
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stNumberInput label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] div {
    color: #1a1a1a !important;
}

/* ---- Chat bubbles ---- */
.pro-bubble {
    background: #e8edf4;
    border-left: 4px solid #0f1f3d;
    border-radius: 0 12px 12px 0;
    padding: 18px 22px;
    margin: 12px 15% 12px 0;
    position: relative;
    font-family: 'DM Sans', sans-serif;
    line-height: 1.6;
    color: #1a1a1a !important;
}
.con-bubble {
    background: #f5e6e6;
    border-left: 4px solid #6b1a1a;
    border-radius: 0 12px 12px 0;
    padding: 18px 22px;
    margin: 12px 0 12px 15%;
    position: relative;
    font-family: 'DM Sans', sans-serif;
    line-height: 1.6;
    color: #1a1a1a !important;
}

/* ---- Initials badge ---- */
.badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 32px;
    border-radius: 50%;
    font-family: 'DM Mono', monospace;
    font-weight: 600;
    font-size: 14px;
    color: #fff;
    margin-right: 10px;
    flex-shrink: 0;
}
.badge-pro { background: #0f1f3d; }
.badge-con { background: #6b1a1a; }

.bubble-header {
    display: flex;
    align-items: center;
    margin-bottom: 10px;
    font-family: 'Playfair Display', serif;
    font-weight: 600;
    font-size: 15px;
    color: #1a1a1a !important;
}

/* ---- Evidence tag ---- */
.evidence-tag {
    font-family: 'DM Mono', monospace;
    font-size: 13px;
    font-weight: 500;
}

/* ---- Round badge ---- */
.round-badge {
    display: inline-block;
    background: #0f1f3d;
    color: #fff;
    font-family: 'DM Mono', monospace;
    font-size: 14px;
    padding: 6px 18px;
    border-radius: 20px;
    margin-bottom: 18px;
}

/* ---- Moderator card ---- */
.moderator-card {
    background: #ffffff;
    border: 2px solid #d4c8a8;
    border-radius: 12px;
    padding: 24px 28px;
    margin: 30px 0;
    box-shadow: 0 2px 12px rgba(0,0,0,0.07);
    font-family: 'DM Sans', sans-serif;
    line-height: 1.7;
    color: #1a1a1a !important;
}
.moderator-card h3 {
    font-family: 'Playfair Display', serif !important;
    color: #1a1a1a;
    margin-bottom: 12px;
}

/* ---- Error card ---- */
.error-card {
    background: #fff0f0;
    border: 2px solid #c0392b;
    border-radius: 12px;
    padding: 24px 28px;
    margin: 30px auto;
    max-width: 600px;
    text-align: center;
    font-family: 'DM Sans', sans-serif;
}
.error-card h3 {
    color: #c0392b;
    font-family: 'Playfair Display', serif !important;
}

/* ---- Buttons ---- */
.stButton > button {
    font-family: 'DM Sans', sans-serif;
    font-weight: 600;
    border-radius: 8px;
    padding: 8px 24px;
    border: none;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}

/* ---- User bubble ---- */
.user-bubble {
    background: #eef7ee;
    border-left: 4px solid #2e7d32;
    border-radius: 0 12px 12px 0;
    padding: 18px 22px;
    margin: 12px 0 12px 0;
    position: relative;
    font-family: 'DM Sans', sans-serif;
    line-height: 1.6;
    color: #1a1a1a !important;
}
.badge-user { background: #2e7d32; }

/* ---- Email success card ---- */
.email-success {
    background: #e8f5e9;
    border: 2px solid #2e7d32;
    border-radius: 12px;
    padding: 16px 22px;
    margin: 12px 0;
    text-align: center;
    font-family: 'DM Sans', sans-serif;
    color: #1a1a1a !important;
}
.email-error {
    background: #fff0f0;
    border: 2px solid #c0392b;
    border-radius: 12px;
    padding: 16px 22px;
    margin: 12px 0;
    text-align: center;
    font-family: 'DM Sans', sans-serif;
    color: #1a1a1a !important;
}

/* Hide default streamlit elements */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}

/* ---- Red download button ---- */
[data-testid="stDownloadButton"] > button {
    background-color: #c0392b !important;
    color: #ffffff !important;
    font-family: 'DM Sans', sans-serif;
    font-weight: 600;
    border: none !important;
    border-radius: 8px;
    padding: 10px 28px;
    font-size: 15px;
    transition: all 0.2s ease;
}
[data-testid="stDownloadButton"] > button:hover {
    background-color: #a93226 !important;
    color: #ffffff !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(192,57,43,0.35);
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# File validation
# ---------------------------------------------------------------------------

def check_files():
    """Check that all required files exist. Return list of error messages."""
    errors = []
    if not API_FILE.exists():
        errors.append("**API.txt** is missing from the project root. Please add your OpenAI API key file.")
    if not PRO_PDF.exists():
        errors.append("**\"Capital Punishment is a must.pdf\"** is missing from the project root.")
    if not CON_PDF.exists():
        errors.append("**\"Capital Punishment must be abolished.pdf\"** is missing from the project root.")
    return errors


errors = check_files()
if errors:
    for err in errors:
        st.markdown(f"""
        <div class="error-card">
            <h3>⚠ Missing File</h3>
            <p>{err}</p>
        </div>
        """, unsafe_allow_html=True)
    st.stop()

# Read API key
API_KEY = API_FILE.read_text(encoding="utf-8").strip()
if not API_KEY:
    st.markdown("""
    <div class="error-card">
        <h3>⚠ Empty API Key</h3>
        <p><b>API.txt</b> exists but is empty. Please add your OpenAI API key.</p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

if "debate_history" not in st.session_state:
    st.session_state.debate_history = []          # list of {"speaker", "content", "role"}
if "current_round" not in st.session_state:
    st.session_state.current_round = 1
if "current_turn" not in st.session_state:
    st.session_state.current_turn = "PRO"         # who speaks next
if "debate_started" not in st.session_state:
    st.session_state.debate_started = False
if "debate_finished" not in st.session_state:
    st.session_state.debate_finished = False
if "moderator_summary" not in st.session_state:
    st.session_state.moderator_summary = ""
if "agents_initialized" not in st.session_state:
    st.session_state.agents_initialized = False
if "auto_running" not in st.session_state:
    st.session_state.auto_running = False

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## ⚖️ Debate Settings")
    st.markdown("---")

    # 1. Number of rounds (FIRST control)
    num_rounds = st.slider("Number of Rounds", min_value=1, max_value=10, value=3, key="num_rounds")

    st.markdown("---")

    # 2. Mode
    mode = st.selectbox("Debate Mode", ["Manual", "Automatic"], key="mode")

    # 3. Hardness
    hardness = st.selectbox("Hardness", ["Low", "Medium", "High"], index=1, key="hardness")

    # 4. Role (only in Manual mode)
    if mode == "Manual":
        role = st.selectbox("Your Role", ["Observer", "PRO", "CON"], key="user_role")
    else:
        role = "Observer"

    st.markdown("---")

    # RAG settings (collapsible)
    with st.expander("⚙️ RAG Settings"):
        chunk_size = st.number_input("Chunk Size", min_value=100, max_value=2000, value=400, step=50)
        overlap = st.number_input("Overlap", min_value=0, max_value=500, value=80, step=10)
        top_k = st.number_input("Top-K Chunks", min_value=1, max_value=20, value=5, step=1)

    st.markdown("---")

    # Email settings (collapsible)
    with st.expander("📧 Email Settings"):
        sender_email = st.text_input("Sender Gmail", value="roshanadhikari14@gmail.com", key="sender_email")
        sender_password = st.text_input("Gmail App Password", type="password", value="uzyo ophv gamv ppyp", key="sender_password")
        recipient_email = st.text_input("Recipient Email", value="dhiraj.kadam@masaischool.com", key="recipient_email")
        st.caption("[How to get a Gmail App Password →](https://support.google.com/mail/answer/185833)")

    st.markdown("---")

    # Reset button
    if st.button("🔄 Reset Debate", use_container_width=True):
        for key in ["debate_history", "current_round", "current_turn", "debate_started",
                     "debate_finished", "moderator_summary", "agents_initialized",
                     "pro_agent", "con_agent", "auto_running", "email_sent", "email_message"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()


# ---------------------------------------------------------------------------
# Agent initialization
# ---------------------------------------------------------------------------

def init_agents():
    """Initialize PRO and CON agents (runs once, cached in session state)."""
    if not st.session_state.agents_initialized:
        from agents import DebateAgent
        with st.spinner("Initializing agents — extracting and embedding PDFs..."):
            st.session_state.pro_agent = DebateAgent(
                role="PRO",
                pdf_path=str(PRO_PDF),
                api_key=API_KEY,
                chunk_size=int(chunk_size),
                overlap=int(overlap),
                top_k=int(top_k),
            )
            st.session_state.con_agent = DebateAgent(
                role="CON",
                pdf_path=str(CON_PDF),
                api_key=API_KEY,
                chunk_size=int(chunk_size),
                overlap=int(overlap),
                top_k=int(top_k),
            )
        st.session_state.agents_initialized = True


# ---------------------------------------------------------------------------
# Helper: get last opponent message
# ---------------------------------------------------------------------------

def get_last_opponent_msg(speaker: str) -> str:
    """Get the most recent message from the other side."""
    target = "CON" if speaker == "PRO" else "PRO"
    for turn in reversed(st.session_state.debate_history):
        if turn["speaker"] == target or (turn["speaker"] == "USER" and speaker != turn.get("acting_as", "")):
            return turn["content"]
    return ""


# ---------------------------------------------------------------------------
# Helper: generate agent turn
# ---------------------------------------------------------------------------

def generate_agent_turn(speaker: str):
    """Generate a response for the given agent (PRO or CON)."""
    agent = st.session_state.pro_agent if speaker == "PRO" else st.session_state.con_agent
    opponent_msg = get_last_opponent_msg(speaker)

    # Build conversation in OpenAI message format
    conv = []
    for t in st.session_state.debate_history:
        if t["speaker"] == speaker:
            conv.append({"role": "assistant", "content": t["content"]})
        else:
            conv.append({"role": "user", "content": t["content"]})

    response = agent.generate_response(conv, opponent_msg, hardness)

    st.session_state.debate_history.append({
        "speaker": speaker,
        "content": response,
        "role": "assistant",
    })

    # Advance turn
    if speaker == "PRO":
        st.session_state.current_turn = "CON"
    else:
        st.session_state.current_turn = "PRO"
        st.session_state.current_round += 1

    # Check if debate is finished
    if st.session_state.current_round > num_rounds:
        st.session_state.debate_finished = True


# ---------------------------------------------------------------------------
# Helper: render chat history
# ---------------------------------------------------------------------------

def render_chat():
    """Render the debate chat history."""
    for turn in st.session_state.debate_history:
        speaker = turn["speaker"]
        content = turn["content"]

        # Convert markdown bold to HTML and handle line breaks
        content_html = content
        content_html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', content_html)
        content_html = content_html.replace("\n", "<br>")

        if speaker == "PRO":
            st.markdown(f"""
            <div class="pro-bubble">
                <div class="bubble-header">
                    <span class="badge badge-pro">A</span> PRO
                </div>
                {content_html}
            </div>
            """, unsafe_allow_html=True)
        elif speaker == "CON":
            st.markdown(f"""
            <div class="con-bubble">
                <div class="bubble-header">
                    <span class="badge badge-con">B</span> CON
                </div>
                {content_html}
            </div>
            """, unsafe_allow_html=True)
        elif speaker == "USER":
            acting = turn.get("acting_as", "USER")
            st.markdown(f"""
            <div class="user-bubble">
                <div class="bubble-header">
                    <span class="badge badge-user">U</span> You ({acting})
                </div>
                {content_html}
            </div>
            """, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Main UI
# ---------------------------------------------------------------------------

st.markdown("<h1 style='text-align:center; font-family: Playfair Display, serif;'>⚖️ Capital Punishment Debate</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center; font-family: DM Sans, sans-serif; color: #666; margin-bottom: 30px;'>A structured AI debate powered by RAG and agent rule files</p>", unsafe_allow_html=True)

# Round counter
if st.session_state.debate_started and not st.session_state.debate_finished:
    display_round = min(st.session_state.current_round, num_rounds)
    st.markdown(f'<div style="text-align:center;"><span class="round-badge">Round {display_round} of {num_rounds}</span></div>', unsafe_allow_html=True)
elif st.session_state.debate_finished:
    st.markdown(f'<div style="text-align:center;"><span class="round-badge">Debate Complete — {num_rounds} Rounds</span></div>', unsafe_allow_html=True)

# Render existing chat
render_chat()

# ---------------------------------------------------------------------------
# Moderator summary (after final round)
# ---------------------------------------------------------------------------

if st.session_state.debate_finished and not st.session_state.moderator_summary:
    from agents import generate_moderator_summary
    with st.spinner("Generating moderator summary..."):
        summary = generate_moderator_summary(st.session_state.debate_history, API_KEY)
        st.session_state.moderator_summary = summary
    st.rerun()

if st.session_state.moderator_summary:
    st.markdown(f"""
    <div class="moderator-card">
        <h3>⚖️ Moderator Summary</h3>
        <p>{st.session_state.moderator_summary}</p>
    </div>
    """, unsafe_allow_html=True)

    # ---- Download summary as .docx ----
    def generate_docx(history, summary_text):
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()

        # Title
        title = doc.add_heading('Capital Punishment Debate — Summary', level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in title.runs:
            run.font.color.rgb = RGBColor(0x0F, 0x1F, 0x3D)

        doc.add_paragraph('')  # spacer

        # Debate transcript
        doc.add_heading('Debate Transcript', level=1)
        for turn in history:
            speaker = turn['speaker']
            content = turn['content']
            label = speaker if speaker != 'USER' else f"USER (as {turn.get('acting_as', 'Unknown')})"

            p = doc.add_paragraph()
            runner = p.add_run(f'[{label}]')
            runner.bold = True
            if speaker == 'PRO':
                runner.font.color.rgb = RGBColor(0x0F, 0x1F, 0x3D)
            elif speaker == 'CON':
                runner.font.color.rgb = RGBColor(0x6B, 0x1A, 0x1A)
            else:
                runner.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32)

            p.add_run(f'\n{content}')
            p.paragraph_format.space_after = Pt(10)

        doc.add_paragraph('')  # spacer

        # Moderator summary
        doc.add_heading('Moderator Summary', level=1)
        summary_para = doc.add_paragraph(summary_text)
        summary_para.paragraph_format.space_before = Pt(6)

        # Save to bytes buffer
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        return buf

    docx_buf = generate_docx(st.session_state.debate_history, st.session_state.moderator_summary)

    # ---- Email sending function ----
    def send_email(docx_bytes, sender, password, recipient):
        """Send debate summary via Gmail SMTP."""
        import smtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.base import MIMEBase
        from email.mime.text import MIMEText
        from email import encoders

        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = recipient
        msg['Subject'] = 'Capital Punishment Debate - Summary Report'

        body = (
            "Dear Recipient,\n\n"
            "Please find attached the summary of the Capital Punishment Debate "
            "conducted by the AI Debate Agent.\n\n"
            "The document contains the full debate transcript and a neutral "
            "moderator summary.\n\n"
            "Best regards,\nDebate Agent"
        )
        msg.attach(MIMEText(body, 'plain'))

        attachment = MIMEBase('application', 'vnd.openxmlformats-officedocument.wordprocessingml.document')
        attachment.set_payload(docx_bytes)
        encoders.encode_base64(attachment)
        attachment.add_header('Content-Disposition', 'attachment', filename='Debate_Summary.docx')
        msg.attach(attachment)

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, recipient, msg.as_string())
        server.quit()

    # ---- Initialize email state ----
    if "email_sent" not in st.session_state:
        st.session_state.email_sent = False
    if "email_message" not in st.session_state:
        st.session_state.email_message = ""

    # ---- Combined buttons ----
    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            label="📥 Download Summary (.docx)",
            data=docx_buf,
            file_name="Debate_Summary.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
        )

    with col2:
        email_ready = bool(sender_email and sender_password and recipient_email)
        btn_label = "📧 Download & Send Email" if email_ready else "📧 Configure Email in Sidebar"
        if st.button(btn_label, use_container_width=True, disabled=(st.session_state.email_sent or not email_ready)):
            docx_bytes_for_email = generate_docx(
                st.session_state.debate_history,
                st.session_state.moderator_summary
            ).read()
            try:
                send_email(docx_bytes_for_email, sender_email, sender_password, recipient_email)
                st.session_state.email_sent = True
                st.session_state.email_message = f"✅ Email sent successfully to {recipient_email}!"
                st.rerun()
            except Exception as e:
                st.session_state.email_sent = False
                st.session_state.email_message = f"❌ Failed to send email: {str(e)}"
                st.rerun()

    # Show email status
    if st.session_state.email_message:
        if "✅" in st.session_state.email_message:
            st.markdown(f'<div class="email-success">{st.session_state.email_message}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="email-error"><p>{st.session_state.email_message}</p></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Debate controls
# ---------------------------------------------------------------------------

if not st.session_state.debate_finished:

    # ---- AUTOMATIC MODE ----
    if mode == "Automatic":
        if not st.session_state.debate_started:
            if st.button("▶ Start Automatic Debate", use_container_width=True):
                init_agents()
                st.session_state.debate_started = True
                st.session_state.auto_running = True
                st.rerun()

        if st.session_state.auto_running and st.session_state.debate_started:
            # Run turns one at a time with reruns for UI updates
            if not st.session_state.debate_finished:
                current_speaker = st.session_state.current_turn
                with st.spinner(f"Generating {current_speaker} response..."):
                    generate_agent_turn(current_speaker)
                if not st.session_state.debate_finished:
                    st.rerun()
                else:
                    st.session_state.auto_running = False
                    st.rerun()

    # ---- MANUAL MODE ----
    elif mode == "Manual":
        if not st.session_state.debate_started:
            if st.button("▶ Start Debate", use_container_width=True):
                init_agents()
                st.session_state.debate_started = True
                st.rerun()

        elif st.session_state.debate_started:
            current_speaker = st.session_state.current_turn

            if role == "Observer":
                # Observer: just clicks a button for each turn
                btn_label = f"Generate {current_speaker} Turn"
                btn_color = "PRO" if current_speaker == "PRO" else "CON"
                if st.button(f"▶ {btn_label}", use_container_width=True):
                    with st.spinner(f"Generating {current_speaker} response..."):
                        generate_agent_turn(current_speaker)
                    st.rerun()

            elif role == current_speaker:
                # User's turn — show text input
                st.markdown(f"**Your turn as {role}:**")
                user_input = st.text_area("Type your argument:", key="user_input_field", height=120)
                if st.button("📤 Submit Argument", use_container_width=True):
                    if user_input.strip():
                        st.session_state.debate_history.append({
                            "speaker": "USER",
                            "acting_as": role,
                            "content": user_input.strip(),
                            "role": "user",
                        })
                        # Advance turn
                        if current_speaker == "PRO":
                            st.session_state.current_turn = "CON"
                        else:
                            st.session_state.current_turn = "PRO"
                            st.session_state.current_round += 1
                        if st.session_state.current_round > num_rounds:
                            st.session_state.debate_finished = True
                        st.rerun()

            else:
                # AI's turn — show generate button
                ai_speaker = current_speaker
                if st.button(f"▶ Generate {ai_speaker} Response", use_container_width=True):
                    with st.spinner(f"Generating {ai_speaker} response..."):
                        generate_agent_turn(ai_speaker)
                    st.rerun()

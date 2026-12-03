import re
from html.parser import HTMLParser

import requests
import streamlit as st


BASE_URL = "http://127.0.0.1:8000"
REQUEST_TIMEOUT = 120


class ChatHTMLToMarkdown(HTMLParser):
    """Turn HTML-formatted model output into readable Markdown text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.preformatted = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"br", "hr"}:
            self.parts.append("\n")
        elif tag in {"p", "div", "section", "ul", "ol", "table", "tr"}:
            self.parts.append("\n\n")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag in {"strong", "b"}:
            self.parts.append("**")
        elif tag in {"em", "i"}:
            self.parts.append("*")
        elif tag == "blockquote":
            self.parts.append("\n> ")
        elif tag == "pre":
            self.preformatted += 1
            self.parts.append("\n```\n")
        elif tag == "code" and not self.preformatted:
            self.parts.append("`")
        elif tag == "td":
            self.parts.append(" | ")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_endtag(self, tag):
        if tag in {"p", "div", "section", "li", "tr", "blockquote"}:
            self.parts.append("\n")
        elif tag in {"strong", "b"}:
            self.parts.append("**")
        elif tag in {"em", "i"}:
            self.parts.append("*")
        elif tag == "pre":
            self.preformatted = max(0, self.preformatted - 1)
            self.parts.append("\n```\n")
        elif tag == "code" and not self.preformatted:
            self.parts.append("`")

    def get_markdown(self):
        text = "".join(self.parts)
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def clean_chat_answer(answer: str) -> str:
    parser = ChatHTMLToMarkdown()
    parser.feed(answer)
    parser.close()
    return parser.get_markdown()

st.set_page_config(
    page_title="JobDecode AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
      :root { --ink:#18253b; --muted:#66758b; --line:#e7edf5; --blue:#4968f2; --violet:#8055df; }
      html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
      .stApp { background:linear-gradient(145deg,#f7f9ff 0%,#f7f7fc 46%,#f4f8ff 100%); color:var(--ink); }
      h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:var(--ink); }
      h1 { font-size:2.55rem !important; font-weight:800 !important; }
      [data-testid="stSidebar"] { background:linear-gradient(180deg,#17233c 0%,#202d4b 100%); }
      [data-testid="stSidebar"] * { color:#f4f6ff; }
      [data-testid="stSidebar"] [data-testid="stMetric"] { background:#ffffff12; border:1px solid #ffffff20; border-radius:14px; padding:12px 14px; }
      [data-testid="stSidebar"] [data-testid="stMetricLabel"] { color:#c4cce0; }
      [data-testid="stSidebar"] [data-testid="stMetricValue"] { color:#fff; }
      .hero { padding:1.7rem 2rem; border:1px solid #e5eaff; border-radius:24px; background:radial-gradient(circle at 88% 0%,#dfe4ff 0,transparent 32%),linear-gradient(115deg,#fff 0%,#f4f6ff 58%,#f7f4ff 100%); box-shadow:0 14px 40px #2638680b; margin:.2rem 0 1.25rem; }
      .eyebrow { color:#5b62c9; text-transform:uppercase; letter-spacing:.13em; font-size:.73rem; font-weight:800; margin-bottom:.35rem; }
      .hero-copy { color:#63718a; font-size:1.02rem; margin:.2rem 0 0; }
      .step-card { padding:1rem 1.05rem; border-radius:16px; border:1px solid var(--line); background:#fff; min-height:105px; box-shadow:0 8px 22px #26386808; }
      .step-kicker { color:#7786a0; font-size:.75rem; text-transform:uppercase; letter-spacing:.1em; font-weight:700; }
      .step-title { color:#243451; font-weight:700; font-size:1rem; margin-top:.28rem; }
      .step-status { color:#6a7890; font-size:.84rem; margin-top:.12rem; }
      div[data-testid="stTabs"] button { border-radius:11px 11px 0 0; font-weight:650; }
      div.stButton > button { border-radius:11px; border:1px solid #dfe5f1; font-weight:650; transition:all .15s ease; }
      div.stButton > button:hover { border-color:#8495ff; color:#3d55d8; box-shadow:0 5px 16px #5268e51a; }
      div.stButton > button[kind="primary"] { background:linear-gradient(100deg,#4968f2,#795be7); border:0; color:white; }
      div[data-testid="stChatMessage"] { border:1px solid #e9edf5; border-radius:16px; background:#fff; padding:.35rem .65rem; box-shadow:0 5px 18px #26386808; }
      div[data-testid="stChatInput"] { border-radius:16px; }
      .small-note { color:#7a879a; font-size:.84rem; }
      .stAlert { border-radius:13px; }
      footer { visibility:hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


def post_api(path: str, **kwargs):
    try:
        return requests.post(
            f"{BASE_URL}{path}", timeout=REQUEST_TIMEOUT, **kwargs
        ), None
    except requests.RequestException as exc:
        return None, f"Could not reach the JobDecode API: {exc}"


def response_error(response, fallback: str) -> str:
    try:
        data = response.json()
        detail = data.get("detail") or data.get("error")
        if detail:
            return str(detail)
    except (ValueError, AttributeError):
        pass
    body = (getattr(response, "text", "") or "").strip()
    return body[:600] if body else fallback


def show_step(number: str, title: str, detail: str, complete: bool):
    status = "✓ Ready" if complete else "○ To do"
    st.markdown(
        f'<div class="step-card"><div class="step-kicker">Step {number}</div>'
        f'<div class="step-title">{title}</div>'
        f'<div class="step-status">{status} · {detail}</div></div>',
        unsafe_allow_html=True,
    )


for key, default in (
    ("messages", []),
    ("jd_uploaded", False),
    ("resume_uploaded", False),
    ("analysis_done", False),
    ("analysis_text", ""),
):
    if key not in st.session_state:
        st.session_state[key] = default

# Preserve chat history when a browser session reloads from the previous UI format.
if st.session_state.messages and isinstance(st.session_state.messages[0], (tuple, list)):
    st.session_state.messages = [
        {
            "role": "user" if sender == "You" else "assistant",
            "content": content,
        }
        for sender, content in st.session_state.messages
    ]


with st.sidebar:
    st.markdown("## 🚀 JobDecode AI")
    st.caption("Your job search, decoded.")
    st.divider()
    st.markdown("### Your workspace")
    st.metric("Job description", "Ready" if st.session_state.jd_uploaded else "Missing")
    st.metric("Resume", "Ready" if st.session_state.resume_uploaded else "Missing")
    st.metric("Analysis", "Complete" if st.session_state.analysis_done else "Not started")
    st.divider()
    st.caption("Upload a role and resume to get a tailored match. The chat can also help with general career questions.")


st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Your AI career co-pilot</div>
      <h1 style="margin:0">Make your next move with clarity.</h1>
      <p class="hero-copy">Compare your resume with a role, uncover gaps, and get useful answers along the way.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

step_cols = st.columns(3)
with step_cols[0]:
    show_step("01", "Add a job description", "PDF or pasted text", st.session_state.jd_uploaded)
with step_cols[1]:
    show_step("02", "Add your resume", "PDF upload", st.session_state.resume_uploaded)
with step_cols[2]:
    show_step("03", "Get your match", "Skills and next steps", st.session_state.analysis_done)

st.write("")
tab_jd, tab_resume, tab_analysis, tab_chat = st.tabs(
    ["🧭 Job description", "📄 Your resume", "✨ Match analysis", "💬 Career chat"]
)


with tab_jd:
    st.subheader("Start with the role")
    st.write("Give JobDecode the full description so it can compare the right skills and responsibilities.")
    source = st.radio("Choose a source", ["Paste text", "Upload PDF"], horizontal=True, key="jd_source")
    if source == "Paste text":
        jd_text = st.text_area(
            "Job description",
            placeholder="Paste the complete job description here…",
            height=240,
            label_visibility="collapsed",
        )
        if st.button("Save job description", type="primary", icon="🧭"):
            if not jd_text.strip():
                st.warning("Paste a job description first.")
            else:
                with st.spinner("Reading the role and indexing its requirements…"):
                    response, error = post_api("/ingest", json={"text": jd_text})
                if error:
                    st.error(error)
                elif response.ok:
                    data = response.json()
                    if data.get("error"):
                        st.error(data["error"])
                    else:
                        st.session_state.jd_uploaded = True
                        st.success(data.get("message", "Job description saved."))
                else:
                    st.error(response_error(response, "Could not save the job description."))
    else:
        jd_file = st.file_uploader("Choose a job description PDF", type=["pdf"], key="jd_pdf")
        if st.button("Upload job description", type="primary", icon="📤"):
            if not jd_file:
                st.warning("Choose a PDF first.")
            else:
                files = {"file": (jd_file.name, jd_file.getvalue(), "application/pdf")}
                with st.spinner("Reading the role and indexing its requirements…"):
                    response, error = post_api("/upload-job-description", files=files)
                if error:
                    st.error(error)
                elif response.ok:
                    st.session_state.jd_uploaded = True
                    st.success(response.json().get("message", "Job description uploaded."))
                else:
                    st.error(response_error(response, "Could not upload the job description."))


with tab_resume:
    st.subheader("Add your resume")
    st.write("Upload a PDF to compare your experience with the role and ask questions about your fit.")
    resume_file = st.file_uploader("Choose your resume PDF", type=["pdf"], key="resume_pdf")
    if st.button("Upload resume", type="primary", icon="📄"):
        if not resume_file:
            st.warning("Choose a PDF first.")
        else:
            files = {"file": (resume_file.name, resume_file.getvalue(), "application/pdf")}
            with st.spinner("Extracting your resume…"):
                response, error = post_api("/upload-resume", files=files)
            if error:
                st.error(error)
            elif response.ok:
                st.session_state.resume_uploaded = True
                st.success(response.json().get("message", "Resume uploaded."))
            else:
                st.error(response_error(response, "Could not upload the resume."))


with tab_analysis:
    st.subheader("Your role match")
    st.write("See where your experience aligns and what to strengthen before you apply.")
    if not st.session_state.jd_uploaded or not st.session_state.resume_uploaded:
        st.info("Add both a job description and a resume to create your tailored analysis.")
    if st.button("Analyze my resume", type="primary", icon="✨"):
        with st.spinner("Comparing your experience with the role…"):
            response, error = post_api("/analyze-resume")
        if error:
            st.error(error)
        elif response.ok:
            data = response.json()
            if data.get("analysis"):
                st.session_state.analysis_done = True
                st.session_state.analysis_text = data["analysis"]
            elif data.get("error"):
                st.error(data["error"])
            else:
                st.error("The API returned an unexpected response.")
        else:
            st.error(response_error(response, "Analysis failed. Check that both files are uploaded."))
    if st.session_state.analysis_text:
        st.markdown("---")
        st.markdown(st.session_state.analysis_text)


with tab_chat:
    st.subheader("Ask away")
    st.write("Get answers about the job, your resume, interviews, applications, or career planning.")

    suggestions = [
        "What skills matter most for this role?",
        "What should I highlight in my resume?",
        "How can I prepare for the interview?",
    ]
    chosen_prompt = None
    suggestion_cols = st.columns(len(suggestions))
    for col, suggestion in zip(suggestion_cols, suggestions):
        with col:
            if st.button(suggestion, key=f"suggest_{suggestion}"):
                chosen_prompt = suggestion

    if not st.session_state.messages:
        with st.chat_message("assistant", avatar="✨"):
            st.markdown("Hi! I can answer questions about your uploaded job description and resume, plus general career questions. What would you like to know?")

    for message in st.session_state.messages:
        with st.chat_message(message["role"], avatar="✨" if message["role"] == "assistant" else "🧑‍💼"):
            content = message["content"]
            if message["role"] == "assistant":
                content = clean_chat_answer(content)
            st.markdown(content)

    typed_prompt = st.chat_input(
        "Type a question and press Enter…",
        key="career_chat_input",
    )
    question = (typed_prompt or chosen_prompt or "").strip()
    if question:
        previous_turns = st.session_state.messages[-10:]
        response, error = post_api(
            "/chat",
            json={"prompt": question, "history": previous_turns},
        )
        st.session_state.messages.append({"role": "user", "content": question})
        if error:
            answer = error
        elif response.ok:
            answer = response.json().get("answer", "I couldn’t create an answer. Please try again.")
        else:
            answer = response_error(response, "I couldn’t get an answer from the API. Please try again.")
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

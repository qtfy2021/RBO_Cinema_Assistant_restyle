"""Streamlit entry point: a compact RBO Cinema Guide chat, sized to sit in a popup."""
import os

import streamlit as st

import service
import chat_storage

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="centered",
                   initial_sidebar_state="collapsed")

api_key = os.environ.get("ZHIPU_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("ZHIPU_API_KEY")
    except FileNotFoundError:
        api_key = None

# ---- Session state
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = chat_storage.create_session()
if "history" not in st.session_state:
    saved = chat_storage.load_session(st.session_state.current_session_id)
    st.session_state.history = saved["messages"] if saved else []
if "trace" not in st.session_state:
    st.session_state.trace = []

# ---- Look and feel: black and white, sharp corners, serif headings, red accent (as on rbo.org.uk)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:wght@400;500;600&display=swap');
:root{--ink:#000;--paper:#fff;--grey:#f2f1ef;--line:#d6d3d0;--red:#c8102e;
      --serif:'Lora',Georgia,'Times New Roman',serif;--sans:'Inter',Helvetica,Arial,sans-serif}

/* Remove Streamlit chrome so it reads as a small panel, not an app */
#MainMenu,footer,header[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{display:none !important}

.stApp{background:var(--paper)}
html,body,.stApp,[class*="css"]{font-family:var(--sans);color:var(--ink)}

/* Panel width: well under half of a desktop screen */
[data-testid="stMainBlockContainer"],.block-container{
  max-width:440px !important;padding:0 0 6rem 0 !important;gap:0 !important}
[data-testid="stBottomBlockContainer"]{
  max-width:440px !important;padding:.75rem 1.1rem 1rem !important;background:var(--paper)}
[data-testid="stBottom"]>div{background:var(--paper)}

/* Header bar */
.rbo-bar{background:var(--ink);color:#fff;padding:1rem 1.1rem .9rem;margin:0}
.rbo-bar h1{font:500 1.35rem/1.2 var(--serif);margin:0;padding:0;color:#fff;letter-spacing:0}
.rbo-bar p{font:400 .78rem/1.4 var(--sans);margin:.3rem 0 0;color:#cfcac6}

/* Intro */
.rbo-intro{padding:1.1rem 1.1rem .4rem}
.rbo-intro p{font:400 1rem/1.6 var(--serif);margin:0 0 .9rem}
.rbo-intro a{display:inline-block;font:600 .82rem/1 var(--sans);color:var(--ink) !important;
  text-decoration:none !important;border:1px solid var(--ink);padding:.65rem .9rem;border-radius:0}
.rbo-intro a:hover{background:var(--ink);color:#fff !important}
.rbo-rule{border:0;border-top:1px solid var(--line);margin:.6rem 1.1rem 0}

/* Section label + new-chat button row */
.rbo-label{font:600 .8rem/1 var(--sans);margin:0;padding:.55rem 0 0 1.1rem}
div[data-testid="stHorizontalBlock"]{align-items:center;padding:0 1.1rem 0 0;gap:.5rem}
.stButton>button{font:500 .75rem/1 var(--sans);background:var(--paper);color:var(--ink);
  border:1px solid var(--ink);border-radius:0;padding:.45rem .7rem;min-height:0;float:right}
.stButton>button:hover,.stButton>button:focus{background:var(--ink);color:#fff;border-color:var(--ink)}

/* Message list */
[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"]){
  border:0 !important;padding:0 .6rem 0 1.1rem}
[data-testid="stChatMessage"]{background:var(--grey);border-radius:0;padding:.7rem .85rem;
  margin:.45rem 0;border-left:3px solid var(--ink)}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){
  background:var(--ink);border-left:3px solid var(--red)}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) *{color:#fff !important}
[data-testid^="stChatMessageAvatar"]{display:none}
[data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{
  font:400 .92rem/1.55 var(--sans);margin:0 0 .4rem}
[data-testid="stChatMessage"] a{color:var(--ink);text-decoration:none;border-bottom:1px solid var(--red)}
[data-testid="stChatMessage"] a:hover{color:var(--red)}

/* Input */
[data-testid="stChatInput"]{border:1px solid var(--ink);border-radius:0;background:var(--paper);box-shadow:none}
[data-testid="stChatInput"] textarea{font:400 .92rem/1.4 var(--sans);color:var(--ink)}
[data-testid="stChatInput"]:focus-within{border-color:var(--red);box-shadow:none}
[data-testid="stChatInput"] button{background:var(--ink);color:#fff;border-radius:0}
[data-testid="stChatInput"] button:hover{background:var(--red)}
[data-testid="stAlert"]{border-radius:0;margin:.6rem 1.1rem}
</style>
""", unsafe_allow_html=True)

# ---- Header and intro (kept from the campaign copy)
st.markdown("""
<div class="rbo-bar">
  <h1>RBO Cinema Guide</h1>
  <p>Christmas in cinemas · University campaign prototype</p>
</div>
<div class="rbo-intro">
  <p>New to ballet? In <strong>The Nutcracker</strong>, a Christmas present comes to life.
  Clara's journey from her family party to the Kingdom of Sweets is easy to follow through the dancing.</p>
  <a href="https://cinemas.rbo.org.uk/?title=the-nutcracker" target="_blank" rel="noopener">
    Find The Nutcracker in cinemas</a>
</div>
<hr class="rbo-rule">
""", unsafe_allow_html=True)

label_col, button_col = st.columns([3, 2])
label_col.markdown('<p class="rbo-label">Ask the cinema guide</p>', unsafe_allow_html=True)
if button_col.button("New conversation"):
    st.session_state.current_session_id = chat_storage.create_session()
    st.session_state.history = []
    st.session_state.trace = []
    st.rerun()

if not api_key:
    st.info("Free-text chat needs a configured GLM key (ZHIPU_API_KEY).")

# ---- Messages scroll inside a fixed-height box so the panel stays small
box = st.container(height=330, border=False)
with box:
    if not st.session_state.history:
        st.markdown("Tell me what you enjoy, who's coming, and when and where you'd like to go.")
    for message in st.session_state.history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

prompt = st.chat_input("e.g. Two of us in London this Sunday afternoon. We love fairy tales.",
                       disabled=not api_key)
if prompt:
    st.session_state.history.append({"role": "user", "content": prompt})
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    with box:
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.spinner("Checking the guide…"):
            reply, trace = service.run_chat(st.session_state.history, api_key)
    st.session_state.history.append({"role": "assistant", "content": reply})
    st.session_state.trace = trace
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    st.rerun()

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
st.markdown('<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">', unsafe_allow_html=True)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:wght@400;500;600&display=swap');
:root{--ink:#000;--paper:#fff;--grey:#f2f1ef;--line:#d6d3d0;--red:#c8102e;
      --serif:'Lora',Georgia,'Times New Roman',serif;--sans:'Inter',Helvetica,Arial,sans-serif}

#MainMenu,footer,header[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{display:none !important}

html,body{height:100%;margin:0;padding:0}

@keyframes rbo-overlay-in{from{opacity:0}to{opacity:1}}
@keyframes rbo-popup-in{
  from{opacity:0;transform:translateY(30px) scale(0.92)}
  to{opacity:1;transform:translateY(0) scale(1)}
}
@keyframes rbo-bar-slide{
  from{transform:translateY(-100%);opacity:0}
  to{transform:translateY(0);opacity:1}
}
@keyframes rbo-fade-up{
  from{opacity:0;transform:translateY(14px)}
  to{opacity:1;transform:translateY(0)}
}
@keyframes rbo-shake{
  0%,100%{transform:translateX(0)}
  25%{transform:translateX(-4px)}
  75%{transform:translateX(4px)}
}

.stApp{
  background:rgba(20,18,16,0.55) !important;
  display:flex !important;align-items:flex-start !important;justify-content:center !important;
  padding:3vh 1rem 1rem !important;min-height:100vh !important;
  backdrop-filter:blur(3px);
  -webkit-backdrop-filter:blur(3px);
  animation:rbo-overlay-in .4s ease both;
}

[data-testid="stMainBlockContainer"],.block-container{
  max-width:460px !important;width:460px !important;
  padding:0 !important;gap:0 !important;
  background:var(--paper) !important;
  border-radius:14px !important;
  box-shadow:0 16px 56px rgba(0,0,0,0.4),0 4px 12px rgba(0,0,0,0.2) !important;
  overflow:hidden !important;
  border:1px solid rgba(0,0,0,0.08) !important;
  animation:rbo-popup-in .4s cubic-bezier(0.34,1.56,0.64,1) both;
}
[data-testid="stBottomBlockContainer"]{
  max-width:460px !important;width:460px !important;
  padding:.75rem 1.2rem 1rem !important;background:var(--paper) !important;
  border-radius:0 0 14px 14px !important;
}
[data-testid="stBottom"]>div{background:var(--paper)}

/* ---- Tablet (521px–820px): slightly wider popup, reduced padding ---- */
@media (max-width:820px) and (min-width:521px){
  .stApp{padding:2vh .5rem 1rem !important}
  [data-testid="stMainBlockContainer"],.block-container{
    max-width:420px !important;width:420px !important}
  [data-testid="stBottomBlockContainer"]{
    max-width:420px !important;width:420px !important}
  .rbo-bar h1{font-size:1.2rem}
  .rbo-bar p{font-size:.72rem}
  .rbo-intro p{font-size:.95rem}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.9rem}
}

/* ---- Mobile (≤520px): full-screen, no popup, no animation ---- */
@media (max-width:520px){
  .stApp{padding:0 !important;align-items:stretch !important;background:var(--paper) !important;animation:none !important}
  [data-testid="stMainBlockContainer"],.block-container{
    max-width:100% !important;width:100% !important;
    border-radius:0 !important;border:0 !important;
    box-shadow:none !important;min-height:100vh !important;animation:none !important}
  [data-testid="stBottomBlockContainer"]{
    max-width:100% !important;width:100% !important;
    border-radius:0 !important;padding:.6rem .9rem .8rem !important}
  .rbo-bar{padding:.7rem .9rem .65rem;animation:none !important}
  .rbo-bar h1{font-size:1.15rem}
  .rbo-bar p{font-size:.7rem}
  .rbo-intro{padding:.8rem .9rem .3rem;animation:none !important}
  .rbo-intro p{font-size:.92rem}
  .rbo-intro a{padding:.55rem .8rem;font-size:.78rem}
  .rbo-rule{margin:.5rem .9rem 0;animation:none !important}
  .rbo-label{padding:.45rem 0 0 .9rem;animation:none !important}
  div[data-testid="stHorizontalBlock"]{padding:0 .9rem 0 0}
  .stButton>button{padding:.4rem .6rem;font-size:.72rem}
  [data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"]){
    padding:0 .4rem 0 .9rem;max-height:50vh}
  [data-testid="stChatMessage"]{padding:.6rem .75rem;margin:.35rem 0}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.88rem}
  [data-testid="stChatInput"]{padding:.2rem .5rem !important;border-radius:8px}
  [data-testid="stChatInput"] textarea{font-size:.88rem;max-height:70px !important}
  [data-testid="stChatInput"] button{min-width:30px !important;min-height:28px !important;width:30px !important;height:28px !important}
  [data-testid="stChatInput"] button svg{width:14px !important;height:14px !important}
  [data-testid="stAlert"]{margin:.5rem .9rem}
}

/* ---- Large desktop (≥1200px): wider popup, more breathing room ---- */
@media (min-width:1200px){
  .stApp{padding:4vh 1rem 1rem !important}
  [data-testid="stMainBlockContainer"],.block-container{
    max-width:560px !important;width:560px !important;
    box-shadow:0 20px 64px rgba(0,0,0,0.45),0 6px 16px rgba(0,0,0,0.25) !important}
  [data-testid="stBottomBlockContainer"]{
    max-width:560px !important;width:560px !important}
  .rbo-bar h1{font-size:1.4rem}
  .rbo-bar p{font-size:.8rem}
  .rbo-intro p{font-size:1.05rem}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.95rem}
  [data-testid="stChatInput"]{padding:.35rem .8rem !important;border-radius:12px}
  [data-testid="stChatInput"] textarea{font-size:.95rem;max-height:90px !important}
  [data-testid="stChatInput"] button{min-width:42px !important;min-height:38px !important;width:42px !important;height:38px !important}
  [data-testid="stChatInput"] button svg{width:22px !important;height:22px !important}
}

.rbo-bar{
  background:var(--ink);color:#fff;
  padding:.9rem 1.2rem .85rem;margin:0;
  display:flex;align-items:center;justify-content:space-between;
  position:relative;
  animation:rbo-bar-slide .45s cubic-bezier(0.22,1,0.36,1) .05s both;
}
.rbo-bar .rbo-bar-text{flex:1}
.rbo-bar h1{font:500 1.3rem/1.2 var(--serif);margin:0;padding:0;color:#fff;letter-spacing:0}
.rbo-bar p{font:400 .75rem/1.4 var(--sans);margin:.25rem 0 0;color:#cfcac6}

.rbo-intro{padding:1.1rem 1.2rem .4rem;animation:rbo-fade-up .45s ease .2s both}
.rbo-intro p{font:400 1rem/1.6 var(--serif);margin:0 0 .9rem}
.rbo-intro a{display:inline-block;font:600 .82rem/1 var(--sans);color:var(--ink) !important;
  text-decoration:none !important;border:1px solid var(--ink);padding:.65rem .9rem;border-radius:8px;
  transition:all .2s ease}
.rbo-intro a:hover{background:var(--ink);color:#fff !important}
.rbo-rule{border:0;border-top:1px solid var(--line);margin:.6rem 1.2rem 0;animation:rbo-fade-up .45s ease .28s both}

.rbo-label{font:600 .8rem/1 var(--sans);margin:0;padding:.55rem 0 0 1.2rem;animation:rbo-fade-up .45s ease .35s both}
div[data-testid="stHorizontalBlock"]{align-items:center;padding:0 1.2rem 0 0;gap:.5rem}
.stButton>button{font:500 .75rem/1 var(--sans);background:var(--paper);color:var(--ink);
  border:1px solid var(--ink);border-radius:8px;padding:.45rem .7rem;min-height:0;float:right;
  transition:all .2s ease}
.stButton>button:hover,.stButton>button:focus{background:var(--ink);color:#fff;border-color:var(--ink)}

[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"]){
  border:0 !important;padding:0 .6rem 0 1.2rem}
[data-testid="stChatMessage"]{background:var(--grey);border-radius:10px;padding:.7rem .85rem;
  margin:.45rem 0;border-left:3px solid var(--ink)}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){
  background:var(--ink);border-left:3px solid var(--red);border-radius:10px}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) *{color:#fff !important}
[data-testid^="stChatMessageAvatar"]{display:none}
[data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{
  font:400 .92rem/1.55 var(--sans);margin:0 0 .4rem}
[data-testid="stChatMessage"] a{color:var(--ink);text-decoration:none;border-bottom:1px solid var(--red)}
[data-testid="stChatMessage"] a:hover{color:var(--red)}

[data-testid="stChatInput"]{border:1px solid var(--ink);border-radius:10px;background:var(--paper);box-shadow:none;padding:.3rem .7rem !important}
[data-testid="stChatInput"] textarea{font:400 .92rem/1.3 var(--sans);color:var(--ink);max-height:80px !important}
[data-testid="stChatInput"]:focus-within{border-color:var(--red);box-shadow:none}
[data-testid="stChatInput"] button{background:var(--ink);color:#fff;border-radius:8px;min-width:36px !important;min-height:32px !important;width:36px !important;height:32px !important}
[data-testid="stChatInput"] button svg{width:18px !important;height:18px !important}
[data-testid="stChatInput"] button:hover{background:var(--red)}
[data-testid="stAlert"]{border-radius:10px;margin:.6rem 1.2rem}

[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"]){
  max-height:340px;overflow-y:auto;scrollbar-width:thin;
  scrollbar-color:var(--line) transparent}
[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"])::-webkit-scrollbar{
  width:4px}
[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"])::-webkit-scrollbar-thumb{
  background:var(--line);border-radius:2px}
</style>
""", unsafe_allow_html=True)

# ---- Header and intro (kept from the campaign copy)
st.markdown("""
<div class="rbo-bar">
  <div class="rbo-bar-text">
    <h1>RBO Cinema Guide</h1>
    <p>Christmas in cinemas · University campaign prototype</p>
  </div>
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

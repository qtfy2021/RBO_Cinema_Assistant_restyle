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
# viewport meta is injected into <head> via JS below (body-level viewport meta is ignored by mobile browsers; zoom lock removed)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:wght@400;500;600&display=swap');
:root{--ink:#000;--paper:#fff;--grey:#f2f1ef;--line:#d6d3d0;--red:#c8102e;--popup-w:460px;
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

.stApp{
  background:rgba(20,18,16,0.55) !important;
  padding:0 !important;min-height:100vh !important;
  backdrop-filter:blur(3px);
  -webkit-backdrop-filter:blur(3px);
  animation:rbo-overlay-in .4s ease both;
}
[data-testid="stMain"]{
  padding:0 0 90px 0 !important;margin:0 !important;
}
[data-testid="stMainBlockContainer"],.block-container{
  max-width:var(--popup-w) !important;width:var(--popup-w) !important;
  min-height:auto !important;
  margin:auto !important;
  padding:0 !important;gap:0 !important;
  background:var(--paper) !important;
  border-radius:14px !important;
  box-shadow:0 16px 56px rgba(0,0,0,0.4),0 4px 12px rgba(0,0,0,0.2) !important;
  overflow:hidden !important;
  border:1px solid rgba(0,0,0,0.08) !important;
  animation:rbo-popup-in .4s cubic-bezier(0.34,1.56,0.64,1) both;
}
[data-testid="stBottomBlockContainer"]{
  max-width:var(--popup-w) !important;width:var(--popup-w) !important;
  padding:.4rem 1.2rem .6rem !important;background:var(--paper) !important;
  border-radius:0 0 14px 14px !important;
}
[data-testid="stBottom"]>div{background:var(--paper)}

/* ---- Tablet (521px–820px): slightly wider popup, reduced padding ---- */
@media (max-width:820px) and (min-width:521px){
  :root{--popup-w:420px}
  .stApp{padding:2vh .5rem 1rem !important}
  .rbo-bar h1{font-size:1.2rem}
  .rbo-bar p{font-size:.72rem}
  .rbo-intro p{font-size:.95rem}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.9rem}
}

/* ---- Mobile (≤520px): floating popup style ---- */
@media (max-width:520px){
  .stApp{padding:2vh .5rem 1rem !important;align-items:center !important;background:rgba(20,18,16,0.55) !important;animation:rbo-overlay-in .4s ease both !important;backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px)}
  [data-testid="stMainBlockContainer"],.block-container{
    max-width:100% !important;width:100% !important;
    border-radius:12px !important;border:1px solid rgba(0,0,0,0.08) !important;
    box-shadow:0 12px 40px rgba(0,0,0,0.35),0 4px 10px rgba(0,0,0,0.18) !important;
    min-height:auto !important;animation:rbo-popup-in .4s cubic-bezier(0.34,1.56,0.64,1) both !important}
  [data-testid="stBottomBlockContainer"]{
    max-width:100% !important;width:100% !important;
    border-radius:0 0 12px 12px !important;padding:.4rem .9rem .6rem !important}
  .rbo-bar{padding:.7rem .9rem .65rem;animation:none !important}
  .rbo-bar h1{font-size:1.15rem}
  .rbo-bar p{font-size:.7rem}
  .rbo-intro{padding:.8rem .9rem .3rem;animation:none !important}
  .rbo-intro p{font-size:.92rem}
  .rbo-intro a{padding:.55rem .8rem;font-size:.78rem}
  .rbo-rule{margin:.5rem .9rem 0;animation:none !important}
  .rbo-label{padding:.45rem 0 0 .9rem;animation:none !important;font-size:.72rem}
  div[data-testid="stHorizontalBlock"]{
    display:flex !important;flex-direction:column !important;
    align-items:stretch !important;gap:.3rem !important;
    padding:0 .9rem !important;
  }
  div[data-testid="stHorizontalBlock"] > div{
    width:100% !important;max-width:100% !important;flex:0 0 100% !important;
  }
  .stButton{display:flex !important;justify-content:stretch !important}
  .stButton>button{padding:.6rem .8rem;font-size:.85rem;float:none !important;width:100% !important;min-height:44px !important}
  [data-testid="stChatMessage"]{padding:.6rem .75rem;margin:.35rem .9rem !important}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.88rem}
  [data-testid="stChatInput"]{padding:.1rem .5rem !important;border-radius:8px}
  [data-testid="stChatInput"] textarea{font-size:.85rem;max-height:52px !important;min-height:44px !important;height:44px !important}
  [data-testid="stChatInput"] button{height:44px !important;min-height:44px !important;width:44px !important;min-width:44px !important}
  [data-testid="stAlert"]{margin:.5rem .9rem}
}

/* ---- Large desktop (≥1200px): wider popup, more breathing room ---- */
@media (min-width:1200px){
  :root{--popup-w:560px}
  .stApp{padding:4vh 1rem 1rem !important}
  [data-testid="stMainBlockContainer"],.block-container{
    box-shadow:0 20px 64px rgba(0,0,0,0.45),0 6px 16px rgba(0,0,0,0.25) !important}
  .rbo-bar h1{font-size:1.4rem}
  .rbo-bar p{font-size:.8rem}
  .rbo-intro p{font-size:1.05rem}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.95rem}
  [data-testid="stChatInput"]{padding:.25rem .8rem !important;border-radius:12px}
  [data-testid="stChatInput"] textarea{font-size:.95rem;max-height:55px !important;min-height:36px !important}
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
.stButton{display:flex;justify-content:flex-end}
.stButton>button{font:500 .75rem/1 var(--sans);background:var(--paper);color:var(--ink);
  border:1px solid var(--ink);border-radius:8px;padding:.45rem .7rem;min-height:0;
  transition:all .2s ease}
.stButton>button:hover,.stButton>button:focus{background:var(--ink);color:#fff;border-color:var(--ink)}

[data-testid="stChatMessage"]{
  background:linear-gradient(135deg,#f5f4f2,#eceae7);
  border-radius:12px;padding:.75rem .9rem;
  margin:.5rem 1.2rem !important;
  border-left:3px solid var(--red);
  width:auto !important;
  box-shadow:0 2px 8px rgba(0,0,0,0.08),0 1px 3px rgba(0,0,0,0.04);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){
  background:linear-gradient(135deg,#1a1a1a,#000);
  border-left:3px solid var(--red);border-radius:12px;
  box-shadow:0 3px 12px rgba(0,0,0,0.25),0 1px 4px rgba(200,16,46,0.15);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) *{color:#fff !important}
[data-testid^="stChatMessageAvatar"]{display:none}
[data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{
  font:400 .92rem/1.55 var(--sans);margin:0 0 .4rem}
[data-testid="stChatMessage"] a{color:var(--ink);text-decoration:none;border-bottom:1px solid var(--red)}
[data-testid="stChatMessage"] a:hover{color:var(--red)}

[data-testid="stChatInput"]{border:1px solid var(--ink);border-radius:10px;background:var(--paper);box-shadow:none;padding:.1rem .5rem !important}
[data-testid="stChatInput"] > div{align-items:center !important;gap:.4rem !important}
[data-testid="stChatInput"] textarea{font:400 .92rem/1.3 var(--sans);color:var(--ink);max-height:50px !important;min-height:36px !important;height:36px !important;resize:none !important}
[data-testid="stChatInput"] button{background:var(--ink);color:#fff;border-radius:8px;height:34px !important;min-height:34px !important;width:34px !important;min-width:34px !important;padding:0 !important;display:flex !important;align-items:center !important;justify-content:center !important}
[data-testid="stChatInput"] button:hover{background:var(--red)}
[data-testid="stAlert"]{border-radius:10px;margin:.6rem 1.2rem}

.rbo-chat-scroll{
  border:0 !important;overflow:auto !important;
  scrollbar-width:thin;scrollbar-color:var(--line) transparent}
.rbo-chat-scroll::-webkit-scrollbar{width:4px}
.rbo-chat-scroll::-webkit-scrollbar-thumb{background:var(--line);border-radius:2px}
.rbo-chat-scroll > [data-testid="stVerticalBlock"]{
  padding:.8rem 0 1.5rem 0 !important}
.rbo-chat-scroll [data-testid="stMarkdown"]{
  padding:0 1.2rem !important;margin:0 !important}
.rbo-chat-scroll [data-testid="stMarkdown"] p{
  padding:0 !important;margin:0 !important}
</style>
<script>
(function(){
  /* P0-2: viewport 必须位于 head; P1-5: 去掉 user-scalable/maximum-scale 缩放锁定 */
  (function injectHead(){
    var head=document.head||document.getElementsByTagName("head")[0];
    if(!head)return;
    var v=document.querySelector("meta[name='viewport']");
    if(!v){v=document.createElement("meta");v.setAttribute("name","viewport");head.appendChild(v);}
    v.setAttribute("content","width=device-width,initial-scale=1");
    /* P2-8: 预连接字体源，降低弱网下的布局抖动(CLS) */
    ["https://fonts.googleapis.com","https://fonts.gstatic.com"].forEach(function(href){
      if(document.querySelector("link[rel='preconnect'][href='"+href+"']"))return;
      var l=document.createElement("link");l.rel="preconnect";l.href=href;
      l.crossOrigin="anonymous";head.appendChild(l);
    });
  })();

  /* P0-3/P1-6: 居中下推仅在宽屏执行; 窄屏清除历史内联偏移，交给 CSS 媒体查询排版 */
  function centerPanel(){
    var bottom=document.querySelector("[data-testid='stBottomBlockContainer']");
    var panel=document.querySelector("[data-testid='stMainBlockContainer']");
    if(!bottom||!panel)return;
    if(window.innerWidth>520){
      var avail=window.innerHeight-bottom.offsetHeight;
      var mt=Math.max(20,(avail-panel.offsetHeight)/2);
      panel.style.setProperty("position","relative","important");
      panel.style.setProperty("top",mt+"px","important");
    }else{
      panel.style.removeProperty("top");
      panel.style.removeProperty("position");
    }
  }

  function sizeInput(){
    document.querySelectorAll("[data-testid='stChatInput'] textarea").forEach(function(t){
      t.setAttribute("rows","1");
    });
  }

  function markScroll(){
    document.querySelectorAll(".rbo-chat-marker").forEach(function(m){
      var w=m.closest("[data-testid='stVerticalBlockBorderWrapper']");
      if(w)w.classList.add("rbo-chat-scroll");
    });
  }

  /* P1-6: 仅在新增消息时滚到底一次，去掉 500ms 永久轮询 */
  function scrollToBottom(){
    document.querySelectorAll(".rbo-chat-scroll").forEach(function(w){
      w.scrollTop=w.scrollHeight;
    });
  }

  function applyAll(){centerPanel();sizeInput();}

  function init(){
    markScroll();applyAll();scrollToBottom();
    var target=document.querySelector("[data-testid='stAppViewContainer']")||document.body;
    if(window.MutationObserver){
      var mo=new MutationObserver(function(){markScroll();scrollToBottom();});
      mo.observe(target,{childList:true,subtree:true});
    }else{
      setInterval(function(){markScroll();scrollToBottom();},800);
    }
    /* 移动专项-键盘适配: 软键盘弹出/收起时重算定位，避免遮挡与跳动 */
    document.addEventListener("focusin",function(e){
      if(e.target&&e.target.matches&&e.target.matches("[data-testid='stChatInput'] textarea"))applyAll();
    });
    document.addEventListener("focusout",function(e){
      if(e.target&&e.target.matches&&e.target.matches("[data-testid='stChatInput'] textarea"))applyAll();
    });
  }

  if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",init);}else{init();}
  window.addEventListener("resize",applyAll);
  setTimeout(applyAll,100);setTimeout(applyAll,300);
})();
</script>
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
prompt = st.chat_input("e.g. Two of us in London this Sunday afternoon. We love fairy tales.",
                       disabled=not api_key)

if prompt:
    st.session_state.history.append({"role": "user", "content": prompt})
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)

if not st.session_state.history:
    st.session_state.history = []

if not st.session_state.history:
    st.markdown('<div style="padding:.5rem 1.2rem">Tell me what you enjoy, who\'s coming, and when and where you\'d like to go.</div>', unsafe_allow_html=True)

box = st.container(height=330, border=False)
with box:
    st.markdown('<div class="rbo-chat-marker" style="display:none"></div>', unsafe_allow_html=True)
    for message in st.session_state.history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

if prompt:
    with st.spinner("Checking the guide…"):
        reply, trace = service.run_chat(st.session_state.history, api_key)
    st.session_state.history.append({"role": "assistant", "content": reply})
    st.session_state.trace = trace
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    st.rerun()

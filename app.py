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
:root{--ink:#000;--paper:#fff;--grey:#f2f1ef;--line:#d6d3d0;--red:#c8102e;--popup-w:460px;--bottom-h:160px;
      --serif:'Lora',Georgia,'Times New Roman',serif;--sans:'Inter',Helvetica,Arial,sans-serif}
#MainMenu,footer,header[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{display:none !important}
html,body{height:100%;margin:0;padding:0}
@keyframes rbo-fade-in{from{opacity:0}to{opacity:1}}
.stApp{
  background:rgba(20,18,16,0.55) !important;
  min-height:100vh !important;padding:0 !important;
  animation:rbo-fade-in .35s ease both;
}
[data-testid="stMain"]{
  display:block !important;min-height:100vh !important;margin:0 !important;
  padding:clamp(20px,5vh,64px) 1rem calc(var(--bottom-h) + env(safe-area-inset-bottom)) !important;
  box-sizing:border-box !important;overflow:visible !important;
}
[data-testid="stMainBlockContainer"],.block-container{
  max-width:var(--popup-w) !important;width:var(--popup-w) !important;
  min-height:auto !important;
  margin:0 auto !important;
  padding:0 !important;gap:0 !important;
  background:var(--paper) !important;
  border-radius:14px !important;
  box-shadow:0 16px 56px rgba(0,0,0,0.4),0 4px 12px rgba(0,0,0,0.2) !important;
  overflow:visible !important;padding-bottom:1.2rem !important;
  border:1px solid rgba(0,0,0,0.08) !important;
  animation:rbo-fade-in .4s ease both;
}
[data-testid="stBottomBlockContainer"]{
  max-width:var(--popup-w) !important;width:var(--popup-w) !important;
  margin:0 auto !important;
  padding:.4rem 1.2rem calc(.6rem + env(safe-area-inset-bottom)) !important;background:var(--paper) !important;
  border-radius:14px !important;border:1px solid rgba(0,0,0,0.08) !important;
}
[data-testid="stBottom"]{z-index:50 !important}
[data-testid="stBottom"]>div{background:var(--paper)}

/* ---- Tablet (521px‑820px) ---- */
@media (max-width:820px) and (min-width:521px){
  :root{--popup-w:420px;--bottom-h:150px}
  .rbo-bar h1{font-size:1.2rem}
  .rbo-bar p{font-size:.72rem}
  .rbo-intro p{font-size:.95rem}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.9rem}
}

/* ---- Mobile (max 520px) ---- */
@media (max-width:520px){
  :root{--bottom-h:148px}
  [data-testid="stMain"]{padding:clamp(16px,4vh,40px) .5rem calc(var(--bottom-h) + env(safe-area-inset-bottom)) !important}
  [data-testid="stMainBlockContainer"],.block-container{
    max-width:92% !important;width:92% !important;
    border-radius:12px !important;border:1px solid rgba(0,0,0,0.08) !important;
    box-shadow:0 12px 40px rgba(0,0,0,0.35),0 4px 10px rgba(0,0,0,0.18) !important;
    min-height:auto !important
  }
  [data-testid="stBottomBlockContainer"]{
    max-width:92% !important;width:92% !important;
    border-radius:0 0 12px 12px !important;padding:.4rem .9rem calc(.6rem + env(safe-area-inset-bottom)) !important;
  }
  .rbo-bar{padding:.7rem .9rem .65rem}
  .rbo-bar h1{font-size:1.15rem}
  .rbo-bar p{font-size:.7rem}
  .rbo-intro{padding:.8rem .9rem .3rem}
  .rbo-intro p{font-size:.92rem}
  .rbo-intro a{padding:.55rem .8rem;font-size:.78rem}
  .rbo-rule{margin:.5rem .9rem 0}
  .rbo-label{padding:.45rem 0 0 .9rem;font-size:.72rem}
  div[data-testid="stHorizontalBlock"]{
    display:flex !important;flex-direction:column !important;
    align-items:stretch !important;gap:.6rem !important;
    padding:0 .9rem !important;
  }
  div[data-testid="stHorizontalBlock"] > div{
    width:100% !important;max-width:100% !important;flex:0 0 100% !important;
  }
  .stButton{display:flex !important;justify-content:flex-end !important}
  .stButton>button{padding:.6rem .8rem;font-size:.85rem;width:100% !important;min-height:44px !important}
  [data-testid="stChatMessage"]{padding:.6rem .75rem;margin:.35rem .5rem !important}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.88rem}
  [data-testid="stChatInput"] textarea{font-size:.85rem;min-height:44px !important;max-height:120px !important;line-height:1.45 !important}
  [data-testid="stChatInput"] button{height:44px !important;min-height:44px !important;width:44px !important;min-width:44px !important}
  [data-testid="stAlert"]{margin:.5rem .9rem}
}

/* ---- Large desktop (min 1200px) ---- */
@media (min-width:1200px){
  :root{--popup-w:560px;--bottom-h:160px}
  [data-testid="stMainBlockContainer"],.block-container{
    box-shadow:0 20px 64px rgba(0,0,0,0.45),0 6px 16px rgba(0,0,0,0.25) !important
  }
  .rbo-bar h1{font-size:1.4rem}
  .rbo-bar p{font-size:.8rem}
  .rbo-intro p{font-size:1.05rem}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:.95rem}
  [data-testid="stChatInput"] textarea{font-size:.95rem}
}

.rbo-bar{
  background:var(--ink);color:#fff;
  padding:.9rem 1.2rem .85rem;margin:0;
  display:flex;align-items:center;justify-content:space-between;
  position:relative;
  animation:rbo-fade-in .4s ease .05s both;
}
.rbo-bar .rbo-bar-text{flex:1;min-width:0}
.rbo-bar h1{font:500 1.3rem/1.25 var(--serif);margin:0;padding:0;color:#fff;letter-spacing:0}
.rbo-bar p{font:400 .75rem/1.4 var(--sans);margin:.25rem 0 0;color:#cfcac6}
.rbo-intro{padding:1.1rem 1.2rem .4rem;animation:rbo-fade-in .4s ease .15s both}
.rbo-intro p{font:400 1rem/1.5 var(--serif);margin:0 0 .8rem}
.rbo-intro a{display:inline-block;font:600 .82rem/1 var(--sans);color:var(--ink) !important;
  text-decoration:none !important;border:1px solid var(--ink);padding:.65rem .9rem;border-radius:8px;
  transition:all .2s ease}
.rbo-intro a:hover{background:var(--ink);color:#fff !important}
.rbo-rule{border:0;border-top:1px solid var(--line);margin:.6rem 1.2rem 0;animation:rbo-fade-in .4s ease .2s both}
.rbo-label{font:600 .8rem/1.4 var(--sans);margin:0;padding:.55rem 0 0 1.2rem;animation:rbo-fade-in .4s ease .25s both}
div[data-testid="stHorizontalBlock"]{align-items:center;padding:0 1.2rem 0 0;gap:.5rem}
.stButton{display:flex;justify-content:flex-end}
.stButton>button{font:500 .75rem/1 var(--sans);background:var(--paper);color:var(--ink);
  border:1px solid var(--ink);border-radius:8px;padding:.45rem .7rem;min-height:0;
  float:none !important;transition:all .2s ease}
.stButton>button:hover,.stButton>button:focus{background:var(--ink);color:#fff;border-color:var(--ink)}

/* 消息气泡 */
[data-testid="stChatMessage"]{
  background:linear-gradient(135deg,#f5f4f2,#eceae7);
  border-radius:12px;padding:.6rem .85rem;
  margin:.35rem .7rem !important;
  border-left:3px solid var(--red);
  width:auto !important;position:static !important;
  box-shadow:0 2px 8px rgba(0,0,0,0.08),0 1px 3px rgba(0,0,0,0.04);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){
  background:linear-gradient(135deg,#fdf2f0,#f7e6e2);
  border-left:3px solid var(--red);border-radius:12px;
  box-shadow:0 2px 8px rgba(200,16,46,0.12),0 1px 3px rgba(0,0,0,0.05);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) *{color:#1a1a1a !important}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) a{color:var(--red) !important}
[data-testid^="stChatMessageAvatar"]{display:none}
[data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{
  font:400 .92rem/1.55 var(--sans);margin:0 0 .4rem
}
[data-testid="stChatMessage"] a{color:var(--ink);text-decoration:none;border-bottom:1px solid var(--red)}
[data-testid="stChatMessage"] a:hover{color:var(--red)}

/* 输入区 */
[data-testid="stChatInput"]{border:1px solid var(--ink) !important;border-radius:10px;background:var(--paper) !important;box-shadow:none !important;padding:.25rem .5rem !important}
[data-testid="stChatInput"]:focus-within{border-color:var(--red) !important;background:var(--paper) !important}
[data-testid="stChatInput"] > div{align-items:flex-end !important;gap:.4rem !important;background:transparent !important;border:none !important}
[data-testid="stChatInput"] textarea{
  font:400 .92rem/1.3 var(--sans);color:var(--ink) !important;
  background:transparent !important;border:none !important;outline:none !important;box-shadow:none !important;
  height:auto !important;min-height:44px !important;max-height:120px !important;line-height:1.45 !important;
  flex:1 1 auto !important;resize:none !important;padding:.45rem .3rem !important
}
[data-testid="stChatInput"]:focus-within textarea,[data-testid="stChatInput"] textarea:focus{background:transparent !important;box-shadow:none !important}
[data-testid="stChatInput"] button{background:var(--ink) !important;color:#fff;border-radius:8px;height:34px !important;min-height:34px !important;width:34px !important;min-width:34px !important;padding:0 !important;display:flex !important;align-items:center !important;justify-content:center !important;flex:0 0 auto !important}
[data-testid="stChatInput"] button:hover{background:var(--red) !important}
[data-testid="stAlert"]{border-radius:10px;margin:.6rem 1.2rem}

/* ===== 滚动样式【JS动态挂载，默认不开启】===== */
.rbo-chat-scroll{
  overflow-y:auto !important;
  overflow-x:hidden !important;
  scrollbar-width:thin;
  scrollbar-color:var(--line) transparent;
  padding:0.4rem 0 !important;
}
.rbo-chat-scroll::-webkit-scrollbar{width:6px}
.rbo-chat-scroll::-webkit-scrollbar-thumb{background:var(--line);border-radius:3px}

/* 空态提示，默认可见，不受滚动影响 */
.rbo-empty{
  font:400 .9rem/1.5 var(--sans);
  color:#8a8580;
  padding:1.4rem 1rem !important;
  margin:0 !important;
  position:relative;
  z-index:2;
}

/* border容器默认禁止裁切 */
[data-testid="stVerticalBlockBorderWrapper"]{
  border-radius:12px !important;
  padding:0 !important;
  overflow:visible !important;
}
[data-testid="stVerticalBlockBorderWrapper"] > div{
  padding:0 !important;
}
</style>
<script>
(function(){
  /* viewport meta */
  (function injectHead(){
    var head=document.head||document.getElementsByTagName("head")[0];
    if(!head)return;
    var v=document.querySelector("meta[name='viewport']");
    if(!v){v=document.createElement("meta");v.setAttribute("name","viewport");head.appendChild(v);}
    v.setAttribute("content","width=device-width,initial-scale=1");
    ["https://fonts.googleapis.com","https://fonts.gstatic.com"].forEach(function(href){
      if(document.querySelector("link[rel='preconnect'][href='"+href+"']"))return;
      var l=document.createElement("link");l.rel="preconnect";l.href=href;
      l.crossOrigin="anonymous";head.appendChild(l);
    });
  })();

  function clearLegacyOffset(){
    var panel=document.querySelector("[data-testid='stMainBlockContainer']");
    if(!panel)return;
    panel.style.removeProperty("top");
    panel.style.removeProperty("position");
  }

  function sizeInput(){
    document.querySelectorAll("[data-testid='stChatInput'] textarea").forEach(function(t){
      t.setAttribute("rows","1");
    });
  }

  // 获取聊天边框容器
  function getChatBoxWrapper(){
    return document.querySelector('[data-testid="stVerticalBlockBorderWrapper"]');
  }

  // 核心：有消息则开启滚动，无消息关闭滚动
  function updateScrollMode(){
    var wrapper = getChatBoxWrapper();
    if(!wrapper) return;
    var hasMsg = document.querySelector('[data-testid="stChatMessage"]');
    if(hasMsg){
      // 有聊天消息：开启滚动，设置最大高度
      wrapper.classList.add("rbo-chat-scroll");
      if(window.innerWidth <= 520){
        wrapper.style.maxHeight = "38vh";
      }else{
        wrapper.style.maxHeight = "46vh";
      }
    }else{
      // 空会话：移除滚动，取消maxHeight，恢复普通盒子
      wrapper.classList.remove("rbo-chat-scroll");
      wrapper.style.maxHeight = "";
      wrapper.style.overflowY = "";
    }
  }

  // **只有当存在聊天消息，才滚动到底部，空会话完全不滚动！**
  function safeScrollBottom(){
    var hasMsg = document.querySelector('[data-testid="stChatMessage"]');
    if(!hasMsg) return;
    var wrapper = getChatBoxWrapper();
    if(wrapper){
      wrapper.scrollTop = wrapper.scrollHeight;
    }
  }

  function applyAll(){
    clearLegacyOffset();
    sizeInput();
    updateScrollMode();
  }

  function init(){
    applyAll();
    safeScrollBottom();
    var target=document.querySelector("[data-testid='stAppViewContainer']")||document.body;
    if(window.MutationObserver){
      var mo=new MutationObserver(function(){
        updateScrollMode();
        safeScrollBottom();
      });
      mo.observe(target,{childList:true,subtree:true});
    }
    window.addEventListener("resize",applyAll);
    setTimeout(applyAll,120);
  }
  if(document.readyState==="loading"){
    document.addEventListener("DOMContentLoaded",init);
  }else{
    init();
  }
})();
</script>
""", unsafe_allow_html=True)

# ---- Header and intro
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
    st.info("Free‑text chat needs a configured GLM key (ZHIPU_API_KEY).")

# ---- Input + persistence
prompt = st.chat_input("e.g. Two of us in London this Sunday afternoon. We love fairy tales.",
                       disabled=not api_key)
if prompt:
    st.session_state.history.append({"role": "user", "content": prompt})
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)

# ---- Messages
box = st.container(border=True)
new_reply = None
new_trace = None
with box:
    if not st.session_state.history:
        st.markdown('<p class="rbo-empty">Tell me what you enjoy, who\'s coming, and when and where you\'d like to go.</p>', unsafe_allow_html=True)
    for message in st.session_state.history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    if prompt:
        with st.spinner("Checking the guide…"):
            new_reply, new_trace = service.run_chat(st.session_state.history, api_key)

if new_reply is not None:
    st.session_state.history.append({"role": "assistant", "content": new_reply})
    st.session_state.trace = new_trace
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    st.rerun()

import streamlit as st
import requests, json, os, uuid, datetime

API_URL = "http://172.18.0.2:30080/chat"
HISTORY_FILE = "chat_history.json"

st.set_page_config(page_title="SRE Agent", page_icon="🤖", layout="wide")

# --- Hide Deploy button + Streamlit menu ---
st.markdown("""
<style>
[data-testid="stToolbar"] {visibility: hidden !important;}
[data-testid="stDecoration"] {visibility: hidden !important;}
[data-testid="stStatusWidget"] {visibility: hidden !important;}
#MainMenu {visibility: hidden !important;}
header {visibility: hidden !important;}
footer {visibility: hidden !important;}
.stAppDeployButton {display: none !important;}
</style>
""", unsafe_allow_html=True)

# --- Storage ---
def load_chats():
    if not os.path.exists(HISTORY_FILE):
        return {}
    try:
        with open(HISTORY_FILE) as f:
            data = json.load(f)
        # Migrate old format: list of {question, answer} -> single chat
        if isinstance(data, list):
            if not data:
                return {}
            msgs = []
            for item in data:
                msgs.append({"role": "user", "content": item.get("question","")})
                msgs.append({"role": "assistant", "content": item.get("answer","")})
            return {"chat-1": {"title": "Old History", "created": "2026-12-16", "messages": msgs}}
        return data
    except:
        return {}

def save_chats():
    with open(HISTORY_FILE, "w") as f:
        json.dump(st.session_state.chats, f, indent=2)

if "chats" not in st.session_state:
    st.session_state.chats = load_chats()
if "current_chat" not in st.session_state:
    # Resume last chat, don't create new one on refresh
    if st.session_state.chats:
        st.session_state.current_chat = list(st.session_state.chats.keys())[-1]
    else:
        cid = str(uuid.uuid4())[:8]
        st.session_state.chats[cid] = {"title": "New Chat", "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "messages": []}
        st.session_state.current_chat = cid
        save_chats()
if "renaming" not in st.session_state:
    st.session_state.renaming = None

# --- Sidebar ---
with st.sidebar:
    st.title("🤖 SRE Agent")
    st.caption("Cluster-wide troubleshooting")

    if st.button("➕ New Chat", use_container_width=True, type="primary"):
        cid = str(uuid.uuid4())[:8]
        st.session_state.chats[cid] = {"title": "New Chat", "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "messages": []}
        st.session_state.current_chat = cid
        st.session_state.renaming = None
        save_chats()
        st.rerun()

    search = st.text_input("🔍 Search chats", placeholder="Search...")
    st.divider()
    st.subheader("History")

    # Show newest first
    for cid in reversed(list(st.session_state.chats.keys())):
        chat = st.session_state.chats[cid]
        title = chat.get("title", "New Chat")
        count = len(chat.get("messages", []))
        if search and search.lower() not in title.lower() and search.lower() not in str(chat.get("messages")).lower():
            continue
        is_active = (cid == st.session_state.current_chat)
        label = f"{'▶ ' if is_active else ''}{title} ({count//2} msgs)"
        col1, col2 = st.columns([4, 1])
        with col1:
            if st.button(label, key=f"select-{cid}", use_container_width=True, type="primary" if is_active else "secondary"):
                st.session_state.current_chat = cid
                st.session_state.renaming = None
                st.rerun()
        with col2:
            if st.button("⋮", key=f"menu-{cid}"):
                st.session_state.renaming = cid if st.session_state.renaming != cid else None
                st.rerun()

        # Rename / Delete / Export menu
        if st.session_state.renaming == cid:
            new_title = st.text_input("Rename", value=title, key=f"rename-{cid}", label_visibility="collapsed")
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("✅", key=f"save-{cid}"):
                    st.session_state.chats[cid]["title"] = new_title.strip() or title
                    st.session_state.renaming = None
                    save_chats()
                    st.rerun()
            with c2:
                if st.button("🗑️", key=f"del-{cid}"):
                    del st.session_state.chats[cid]
                    if not st.session_state.chats:
                        nid = str(uuid.uuid4())[:8]
                        st.session_state.chats[nid] = {"title": "New Chat", "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "messages": []}
                        st.session_state.current_chat = nid
                    else:
                        st.session_state.current_chat = list(st.session_state.chats.keys())[-1]
                    st.session_state.renaming = None
                    save_chats()
                    st.rerun()
            with c3:
                # Export single chat
                export = "\n\n".join([f"{m['role'].upper()}: {m['content']}" for m in chat.get("messages", [])])
                st.download_button("⬇️", data=export, file_name=f"{title}.txt", mime="text/plain", key=f"exp-{cid}")

    st.divider()
    st.caption("💡 Try: Is my cluster healthy? / Why is crash-pod crashing? / Show services with 0 endpoints")

# --- Main Chat ---
current = st.session_state.chats.get(st.session_state.current_chat)
if not current:
    st.session_state.current_chat = list(st.session_state.chats.keys())[0]
    current = st.session_state.chats[st.session_state.current_chat]

st.title(current.get("title", "New Chat"))
st.caption(f"Created: {current.get('created','')} | {len(current.get('messages',[]))//2} questions | All 11 namespaces visible")

# Show messages in THIS chat only
for msg in current.get("messages", []):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Input - stays in same chat until New Chat
if prompt := st.chat_input("Why is crash-pod crashing?"):
    # Auto-rename New Chat from first question
    if current.get("title") == "New Chat" and len(current.get("messages", [])) == 0:
        current["title"] = prompt[:40] + ("..." if len(prompt) > 40 else "")
    current["messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Checking cluster..."):
            try:
                r = requests.post(API_URL, json={"question": prompt}, timeout=120)
                answer = r.json().get("answer", "No answer")
            except Exception as e:
                answer = f"Error connecting to agent: {e}"
            st.markdown(answer)
    current["messages"].append({"role": "assistant", "content": answer})
    save_chats()
    st.rerun()

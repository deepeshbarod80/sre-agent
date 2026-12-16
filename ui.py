import streamlit as st
import requests
import json
import os
from datetime import datetime

st.set_page_config(page_title="AI SRE Agent", page_icon="🤖")
st.title("🤖 AI SRE Agent")
st.caption("Ask about your Kubernetes pods - it checks real cluster data")

HISTORY_FILE = "chat_history.json"

# Load history
if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE) as f:
        history = json.load(f)
else:
    history = []

# Sidebar - past chats
with st.sidebar:
    st.header("� history")
    if st.button("Clear History"):
        history = []
        open(HISTORY_FILE, "w").write("[]")
        st.rerun()
    for h in reversed(history[-20:]):
        with st.expander(f"{h['time']} - {h['question'][:40]}"):
            st.write(h['answer'][:500])

# Show chat
for h in history:
    with st.chat_message("user"):
        st.write(h['question'])
    with st.chat_message("assistant"):
        st.write(h['answer'])

# Input
q = st.chat_input("Why is crash-pod crashing?")
if q:
    with st.chat_message("user"):
        st.write(q)
    with st.spinner("Agent is checking pods, logs, events..."):
        try:
            r = requests.post("http://172.18.0.2:30080/chat", json={"question": q}, timeout=120)
            ans = r.json().get("answer", "No answer")
        except Exception as e:
            ans = f"Error: {e}. Is port-forward running? Run: kubectl port-forward deploy/sre-agent 8000:8000"
    with st.chat_message("assistant"):
        st.write(ans)
    # Save for future
    history.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "question": q, "answer": ans})
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)

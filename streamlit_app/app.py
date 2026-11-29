import os
import requests
import streamlit as st

st.set_page_config(page_title="AI Support Desk", page_icon="💬", layout="wide")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")

if "token" not in st.session_state: st.session_state.token = ""
if "session_id" not in st.session_state: st.session_state.session_id = None
if "messages" not in st.session_state: st.session_state.messages = []

def api(method, path, **kwargs):
    headers = kwargs.pop("headers", {})
    if st.session_state.token: headers["Authorization"] = f"Bearer {st.session_state.token}"
    return requests.request(method, f"{API_URL}{path}", headers=headers, timeout=120, **kwargs)

st.title("💬 Multi-Agent AI Support Desk")
st.caption("LangGraph · Groq · RAG · Persistent conversations")

if not st.session_state.token:
    mode = st.radio("Account", ["Login", "Register"], horizontal=True)
    with st.form("auth_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button(mode, type="primary")
    if submitted:
        try:
            if mode == "Register":
                response = api("POST", "/auth/register", json={"email": email, "password": password})
                response.raise_for_status()
            response = api("POST", "/auth/login", json={"email": email, "password": password})
            response.raise_for_status()
            st.session_state.token = response.json()["access_token"]
            st.rerun()
        except requests.RequestException as exc:
            st.error(getattr(exc.response, "text", str(exc)))
    st.stop()

with st.sidebar:
    st.subheader("Your workspace")
    if st.button("＋ New conversation", use_container_width=True):
        st.session_state.session_id = None
        st.session_state.messages = []
        st.rerun()
    try:
        conversations = api("GET", "/sessions").json().get("conversations", [])
        for conv in conversations:
            label = (conv.get("last_message") or "New conversation")[:35]
            if st.button(label, key=conv["id"], use_container_width=True):
                data = api("GET", f"/sessions/{conv['id']}").json()
                st.session_state.session_id = conv["id"]
                st.session_state.messages = data["messages"]
                st.rerun()
    except requests.RequestException:
        st.warning("Could not load saved conversations")
    if st.button("Log out", use_container_width=True):
        st.session_state.token = ""
        st.session_state.session_id = None
        st.session_state.messages = []
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message("user" if msg["role"] == "user" else "assistant"):
        st.markdown(msg["content"])
        if msg.get("agent"):
            st.caption(f"Agent: {msg['agent']} · Sources: {', '.join(msg.get('sources', [])) or 'none'}")

prompt = st.chat_input("Describe your issue...")
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Routing to the right support agent..."):
            try:
                payload = {"message": prompt}
                if st.session_state.session_id: payload["session_id"] = st.session_state.session_id
                response = api("POST", "/chat", json=payload)
                response.raise_for_status()
                data = response.json()
                st.session_state.session_id = data["session_id"]
                st.markdown(data["answer"])
                st.caption(f"Agent: {data['agent']} · Sources: {', '.join(data['sources']) or 'none'}")
                with st.expander("Retrieval verification"):
                    st.json(data.get("retrieval", {}))
                st.session_state.messages = api("GET", f"/sessions/{st.session_state.session_id}").json()["messages"]
            except requests.RequestException as exc:
                st.error(getattr(exc.response, "text", str(exc)))

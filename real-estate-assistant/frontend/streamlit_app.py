import os
import uuid
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
AUTH0_DOMAIN = os.getenv("AUTH0_DOMAIN", "")
AUTH0_CLIENT_ID = os.getenv("AUTH0_CLIENT_ID", "")
AUTH0_CLIENT_SECRET = os.getenv("AUTH0_CLIENT_SECRET", "")
AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE", "")
REDIRECT_URI = os.getenv("STREAMLIT_REDIRECT_URI", "http://localhost:8501")
AUTH_ENABLED = os.getenv("AUTH_ENABLED", "true").lower() == "true"

st.set_page_config(page_title="Real Estate Assistant", page_icon="🏠", layout="wide")


# ---------------------------------------------------------------------------
# Auth0 helpers (Authorization Code flow)
# ---------------------------------------------------------------------------
def get_authorize_url() -> str:
    return (
        f"https://{AUTH0_DOMAIN}/authorize"
        f"?response_type=code"
        f"&client_id={AUTH0_CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&scope=openid%20profile%20email"
        f"&audience={AUTH0_AUDIENCE}"
    )


def exchange_code_for_token(code: str) -> dict:
    resp = requests.post(
        f"https://{AUTH0_DOMAIN}/oauth/token",
        json={
            "grant_type": "authorization_code",
            "client_id": AUTH0_CLIENT_ID,
            "client_secret": AUTH0_CLIENT_SECRET,
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def get_userinfo(access_token: str) -> dict:
    resp = requests.get(
        f"https://{AUTH0_DOMAIN}/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def handle_auth():
    st.session_state.setdefault("access_token", None)
    st.session_state.setdefault("user_info", None)

    if not AUTH_ENABLED:
        return  # local/dev mode — skip login entirely

    code = st.query_params.get("code")

    if code and not st.session_state.access_token:
        try:
            tokens = exchange_code_for_token(code)
            st.session_state.access_token = tokens.get("access_token")
            st.session_state.user_info = get_userinfo(st.session_state.access_token)
            st.query_params.clear()
        except Exception as e:
            st.error(f"Login failed: {e}")

    if not st.session_state.access_token:
        st.title("🏠 Real Estate Assistant")
        st.write("Please log in to continue.")
        st.link_button("Log in with Auth0", get_authorize_url())
        st.stop()


# ---------------------------------------------------------------------------
# Backend helpers
# ---------------------------------------------------------------------------
def _auth_headers() -> dict:
    token = st.session_state.get("access_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def call_chat(session_id: str, message: str) -> dict:
    resp = requests.post(
        f"{BACKEND_URL}/chat",
        json={"session_id": session_id, "message": message},
        headers=_auth_headers(),
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def get_session_state(session_id: str) -> dict:
    resp = requests.get(f"{BACKEND_URL}/session/{session_id}", headers=_auth_headers(), timeout=10)
    resp.raise_for_status()
    return resp.json()


def reset_session(session_id: str):
    requests.delete(f"{BACKEND_URL}/session/{session_id}", headers=_auth_headers(), timeout=10)


def render_property_cards(properties: list):
    if not properties:
        return
    cols = st.columns(min(3, len(properties)) or 1)
    for i, p in enumerate(properties):
        with cols[i % len(cols)]:
            with st.container(border=True):
                st.markdown(f"**{p.get('title', 'Property')}**")
                st.write(f"💰 ${p.get('price', 0):,}")
                st.write(f"🛏️ {p.get('bhk', '-')} · {p.get('sqft', '-')} sqft")
                st.write(f"📍 {p.get('locality', '')}, {p.get('city', '')}")
                if p.get("pros"):
                    st.write("✅ " + ", ".join(p["pros"]))
                if p.get("cons"):
                    st.write("⚠️ " + ", ".join(p["cons"]))


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------
handle_auth()

st.session_state.setdefault("session_id", str(uuid.uuid4()))
st.session_state.setdefault("messages", [])

with st.sidebar:
    st.title("🏠 Real Estate Assistant")
    if st.session_state.get("user_info"):
        st.success(f"Logged in as {st.session_state.user_info.get('email', 'user')}")
    st.caption(f"Session: `{st.session_state.session_id[:8]}`")

    if st.button("🔄 New session"):
        reset_session(st.session_state.session_id)
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("📋 Session memory")
    try:
        state = get_session_state(st.session_state.session_id)
        st.json(
            {
                "budget": state.get("budget"),
                "preferred_localities": state.get("preferred_localities"),
                "commute": state.get("commute"),
                "family_size": state.get("family_size"),
                "must_have_amenities": state.get("must_have_amenities"),
                "liked_homes": state.get("liked_homes"),
                "rejected_homes": state.get("rejected_homes"),
            }
        )
    except Exception:
        st.caption("No session data yet — start chatting!")

    if AUTH_ENABLED and st.session_state.get("access_token"):
        st.divider()
        if st.button("🚪 Log out"):
            st.session_state.access_token = None
            st.session_state.user_info = None
            st.rerun()

st.title("Find your next home 🏡")
st.caption("Tell me your budget, city, family size, commute needs, and must-haves.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        render_property_cards(msg.get("properties", []))

prompt = st.chat_input("e.g. I have a budget of $400k for a family home near good schools in Austin")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                result = call_chat(st.session_state.session_id, prompt)
                reply = result.get("reply", "Sorry, I couldn't process that.")
                properties = result.get("properties", [])
            except Exception as e:
                reply = f"⚠️ Error talking to backend: {e}"
                properties = []
        st.markdown(reply)
        render_property_cards(properties)

    st.session_state.messages.append({"role": "assistant", "content": reply, "properties": properties})

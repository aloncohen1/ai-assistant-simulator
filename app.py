"""Step 1: Streamlit chat UI + sidebar event simulator.

Event-injection logic is deliberately deferred to Step 2 — for now, simulated
events just accumulate in `pending_events` so we can see them pile up.
"""

import os
import time
import uuid

import streamlit as st
from openai import OpenAI

MODEL = "gpt-4o-mini"
SYSTEM_PROMPT = (
    "You are an AI Executive Assistant. Be concise and helpful. "
    "Help the user manage their schedule, communications, and tasks."
)


def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error("OPENAI_API_KEY is not set. Export it before running streamlit.")
        st.stop()
    return OpenAI(api_key=api_key)


def init_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_events" not in st.session_state:
        st.session_state.pending_events = []


def simulate_email() -> None:
    st.session_state.pending_events.append(
        {
            "id": str(uuid.uuid4()),
            "type": "email",
            "ts": time.time(),
            "subject": "Meeting canceled: Q2 Planning Sync",
            "from": "jane@example.com",
            "body": "Hi — I need to cancel our Q2 planning sync today. Let's reschedule next week.",
        }
    )


def render_sidebar() -> None:
    with st.sidebar:
        st.header("Async Event Simulator")
        st.button("Simulate Incoming Email", on_click=simulate_email, use_container_width=True)

        st.divider()
        st.subheader(f"Pending events ({len(st.session_state.pending_events)})")
        if not st.session_state.pending_events:
            st.caption("No pending events.")
        else:
            for ev in st.session_state.pending_events:
                with st.expander(f"{ev['type']} — {ev.get('subject', ev['id'][:8])}"):
                    st.json(ev)
            if st.button("Clear pending", use_container_width=True):
                st.session_state.pending_events = []
                st.rerun()


def render_history() -> None:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


def stream_assistant_reply(client: OpenAI) -> str:
    payload = [{"role": "system", "content": SYSTEM_PROMPT}, *st.session_state.messages]
    stream = client.chat.completions.create(model=MODEL, messages=payload, stream=True)
    with st.chat_message("assistant"):
        placeholder = st.empty()
        chunks: list[str] = []
        for event in stream:
            delta = event.choices[0].delta.content or ""
            if delta:
                chunks.append(delta)
                placeholder.markdown("".join(chunks))
        reply = "".join(chunks)
        placeholder.markdown(reply)
    return reply


def main() -> None:
    st.set_page_config(page_title="AI Assistant Simulator", page_icon="🤖")
    st.title("AI Executive Assistant — Simulator")
    st.caption("Step 1: chat + async event queue. Injection logic comes in Step 2.")

    init_state()
    client = get_client()
    render_sidebar()
    render_history()

    user_input = st.chat_input("Message your assistant…")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        reply = stream_assistant_reply(client)
        st.session_state.messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()

import sys
import os

# Allow imports from the project root when running via `streamlit run ui/streamlit_app.py`
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from langgraph.types import Command

from agents.supervisor import supervisor_agent

st.set_page_config(page_title="Personal Assistant", page_icon="🗂️", layout="centered")
st.title("🗂️ Personal Assistant")
st.caption("Powered by a supervisor agent with calendar and email subagents")

# --- Session state setup ---
if "thread_id" not in st.session_state:
    st.session_state.thread_id = "streamlit-session"
if "history" not in st.session_state:
    st.session_state.history = []          # list of {"role": "user"/"assistant", "content": str}
if "pending_interrupts" not in st.session_state:
    st.session_state.pending_interrupts = None

CONFIG = {"configurable": {"thread_id": st.session_state.thread_id}}


def render_history():
    for msg in st.session_state.history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

def run_supervisor(payload):
    """Stream the supervisor's response and collect any interrupts."""
    text_parts = []
    stream = supervisor_agent.stream_events(payload, CONFIG, version="v3")

    with st.chat_message("assistant"):
        placeholder = st.empty()
        for kind, item in stream.interleave("messages", "tool_calls"):
            if kind == "messages":
                for token in item.text:          # ← iterate, don't join the object directly
                    text_parts.append(token)
                placeholder.markdown("".join(text_parts))
            elif kind == "tool_calls":
                st.caption(f"🔧 Calling `{item.tool_name}`")

    final_text = "".join(text_parts)
    if final_text:
        st.session_state.history.append({"role": "assistant", "content": final_text})

    if stream.interrupted:
        st.session_state.pending_interrupts = list(stream.interrupts)
    else:
        st.session_state.pending_interrupts = None


def render_interrupts():
    """Show approve / edit / reject controls for each pending interrupt."""
    st.warning("This action needs your approval before it goes through.")
    decisions = {}

    for interrupt_ in st.session_state.pending_interrupts:
        for request in interrupt_.value["action_requests"]:
            with st.expander(request["description"], expanded=True):
                st.json(request["args"])

                choice = st.radio(
                    "Decision",
                    ["Approve", "Edit", "Reject"],
                    key=f"choice_{interrupt_.id}",
                    horizontal=True,
                )

                if choice == "Edit":
                    edited_args = {}
                    for key, value in request["args"].items():
                        edited_args[key] = st.text_input(
                            key, value=str(value), key=f"edit_{interrupt_.id}_{key}"
                        )
                    decisions[interrupt_.id] = {
                        "decisions": [{
                            "type": "edit",
                            "edited_action": {**request, "args": edited_args},
                        }]
                    }
                elif choice == "Reject":
                    decisions[interrupt_.id] = {"decisions": [{"type": "reject"}]}
                else:
                    decisions[interrupt_.id] = {"decisions": [{"type": "approve"}]}

    if st.button("Submit decisions", type="primary"):
        st.session_state.pending_interrupts = None
        run_supervisor(Command(resume=decisions))
        st.rerun()


# --- Main UI ---
render_history()

if st.session_state.pending_interrupts:
    render_interrupts()
else:
    query = st.chat_input("Ask me to schedule something or send an email...")
    if query:
        st.session_state.history.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.markdown(query)

        run_supervisor({"messages": [{"role": "user", "content": query}]})
        st.rerun()
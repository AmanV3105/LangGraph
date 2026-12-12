
import streamlit as st
from backend import chatbot, get_all_threads
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    AIMessageChunk,
    ToolMessage,
)
import uuid


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="centered",
)


# --------------------------------------------------
# THREAD MANAGEMENT
# --------------------------------------------------

def generate_thread_id():
    return str(uuid.uuid4())


def insert_chat_thread(thread_id):
    thread_id = str(thread_id)

    if thread_id not in st.session_state.chat_threads:
        st.session_state.chat_threads.append(thread_id)


def reset_chat():
    new_thread_id = generate_thread_id()

    st.session_state.thread_id = new_thread_id
    insert_chat_thread(new_thread_id)


def load_messages(thread_id):
    try:
        state = chatbot.get_state(
            config={
                "configurable": {
                    "thread_id": str(thread_id)
                }
            }
        )

        return state.values.get("messages", [])

    except Exception:
        return []


# --------------------------------------------------
# MESSAGE FORMATTING
# --------------------------------------------------

def content_to_text(content):
    """Convert LangChain message content into displayable text."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []

        for item in content:
            if isinstance(item, str):
                parts.append(item)

            elif isinstance(item, dict):
                if item.get("type") == "text":
                    parts.append(item.get("text", ""))

                elif "text" in item:
                    parts.append(item["text"])

        return "\n".join(parts)

    return str(content) if content is not None else ""


def get_display_messages(thread_id):
    """
    Get only user and assistant messages.
    Tool messages and empty tool-call messages are not displayed.
    """

    messages = load_messages(thread_id)
    display_messages = []

    for msg in messages:

        if isinstance(msg, HumanMessage):
            content = content_to_text(msg.content)

            display_messages.append({
                "role": "user",
                "content": content,
            })

        elif isinstance(msg, AIMessage):
            content = content_to_text(msg.content)

            if content.strip():
                display_messages.append({
                    "role": "assistant",
                    "content": content,
                })

    return display_messages


def get_chat_title(thread_id):

    messages = load_messages(thread_id)

    for msg in messages:

        if isinstance(msg, HumanMessage):
            title = content_to_text(msg.content)
            title = " ".join(title.split())

            return title[:30] + ("..." if len(title) > 30 else "")

    return "🆕 New Chat"


# --------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------

if "chat_threads" not in st.session_state:

    existing_threads = get_all_threads() or []

    st.session_state.chat_threads = [
        str(thread_id) for thread_id in existing_threads
    ]


if "thread_id" not in st.session_state:
    st.session_state.thread_id = generate_thread_id()


insert_chat_thread(st.session_state.thread_id)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.title("🤖 AI Chatbot")

    if st.button(
        "＋ New Chat",
        use_container_width=True,
        key="new_chat_button",
    ):
        reset_chat()
        st.rerun()

    st.divider()

    st.subheader("Your Conversations")

    # Display existing conversations.
    for thread_id in reversed(st.session_state.chat_threads):

        chat_title = get_chat_title(thread_id)

        is_active = thread_id == st.session_state.thread_id

        if st.button(
            chat_title,
            key=f"chat_{thread_id}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):

            if thread_id != st.session_state.thread_id:

                # Change the active conversation.
                st.session_state.thread_id = thread_id

                # Reload the UI from LangGraph checkpoint.
                st.rerun()

    st.divider()
    st.caption("Powered by LangGraph")


# --------------------------------------------------
# MAIN UI
# --------------------------------------------------

st.title("AI Assistant")
st.caption("How can I help you today?")


# --------------------------------------------------
# LOAD CURRENT CONVERSATION
# --------------------------------------------------

current_thread_id = st.session_state.thread_id

messages = get_display_messages(current_thread_id)


# Display conversation history.
for message in messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# --------------------------------------------------
# LANGGRAPH CONFIGURATION
# --------------------------------------------------

CONFIG = {
    "configurable": {
        "thread_id": current_thread_id
    },
    "metadata": {
        "thread_id": current_thread_id
    },
    "run_name": "chatbot_run",
}


# --------------------------------------------------
# CHAT INPUT
# --------------------------------------------------

if prompt := st.chat_input("Type your message here..."):

    # Display user message immediately.
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate assistant response.
    with st.chat_message("assistant"):

        response_placeholder = st.empty()
        ai_message = ""

        try:

            with st.status(
                "🤔 Thinking...",
                expanded=True,
            ) as status:

                used_tools = set()

                for message_chunk, metadata in chatbot.stream(
                    {
                        "messages": [
                            HumanMessage(content=prompt)
                        ]
                    },
                    config=CONFIG,
                    stream_mode="messages",
                ):

                    # ----------------------------------
                    # AI MESSAGE / AI MESSAGE CHUNK
                    # ----------------------------------

                    if isinstance(
                        message_chunk,
                        (AIMessage, AIMessageChunk),
                    ):

                        # Detect tool calls.
                        tool_calls = (
                            getattr(message_chunk, "tool_calls", []) or []
                        )

                        tool_call_chunks = (
                            getattr(message_chunk, "tool_call_chunks", []) or []
                        )

                        for tool_call in tool_calls + tool_call_chunks:

                            tool_name = (
                                tool_call.get("name")
                                if isinstance(tool_call, dict)
                                else None
                            )

                            if tool_name and tool_name not in used_tools:

                                used_tools.add(tool_name)

                                status.update(
                                    label=f"🔧 Calling Tool: {tool_name}",
                                    state="running",
                                    expanded=True,
                                )

                        # Stream assistant response.
                        content = content_to_text(
                            message_chunk.content
                        )

                        if content:

                            status.update(
                                label="💬 AI is generating response...",
                                state="running",
                                expanded=True,
                            )

                            ai_message += content

                            response_placeholder.markdown(
                                ai_message
                            )

                    # ----------------------------------
                    # TOOL MESSAGE
                    # ----------------------------------

                    elif isinstance(message_chunk, ToolMessage):

                        status.update(
                            label=f"✅ Tool Finished: {message_chunk.name}",
                            state="running",
                            expanded=True,
                        )

                # ----------------------------------
                # RESPONSE COMPLETED
                # ----------------------------------

                status.update(
                    label="✔ Response Complete",
                    state="complete",
                    expanded=False,
                )

        except Exception as e:

            response_placeholder.error(
                f"Error: {str(e)}"
            )

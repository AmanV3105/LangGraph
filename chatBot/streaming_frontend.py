
import streamlit as st
from backend import chatbot
from langchain_core.messages import HumanMessage

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="centered"
)

# SESSION STATE
if "messages" not in st.session_state:
    st.session_state.messages = []

# SIDEBAR
with st.sidebar:
    st.title("🤖 AI Chatbot")

    if st.button("＋ New Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption("Powered by LangGraph")

# MAIN UI
st.title("AI Assistant")
st.caption("How can I help you today?")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Type your message here..."):

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    # Show spinner while backend executes
    with st.chat_message("assistant"):
            try:
                ai_message = st.write_stream(
                    message_chunk.content for message_chunk, metadata in chatbot.stream(
                        {
                            "messages": [HumanMessage(content=prompt)]
                        },
                        config={
                            "configurable": {
                            "thread_id": "thread_id-1"
                            }
                        },
                        stream_mode='messages'
                    ))

            except Exception as e:
                response = f"Error: {str(e)}"
            st.markdown(ai_message)

    st.session_state.messages.append({
        "role": "assistant",
        "content": ai_message
    })

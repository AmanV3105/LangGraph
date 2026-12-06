
import streamlit as st
from backend import chatbot
from langchain_core.messages import HumanMessage
import uuid

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="centered"
)

def generate_thread_id():
    thread_id = uuid.uuid4()
    return thread_id

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    insert_chat_thread(st.session_state['thread_id'])
    st.session_state['messages'] = []

def insert_chat_thread(thread_id):
    if thread_id not in st.session_state['chat_thread']:
        st.session_state['chat_thread'].append(thread_id)

def load_messages(thread_id):
    return chatbot.get_state(config={'configurable' : {'thread_id' : thread_id}}).values.get("messages", [])

def get_chat_title(thread_id):
    messages = load_messages(thread_id)

    if not messages:
        return "🆕 New Chat"

    for msg in messages:
        if isinstance(msg, HumanMessage):
            title = msg.content.strip().replace("\n", " ")
            return title[:30] + ("..." if len(title) > 30 else "")

    return "🆕 New Chat"

# SESSION STATE
if "messages" not in st.session_state:
    st.session_state.messages = []

if "thread_id" not in st.session_state:
    st.session_state.thread_id = generate_thread_id()

if "chat_thread" not in st.session_state:
    st.session_state['chat_thread'] = []


insert_chat_thread(st.session_state['thread_id'])

# SIDEBAR
with st.sidebar:
    st.title("🤖 AI Chatbot")
    for thread_id in st.session_state['chat_thread']:
        if st.sidebar.button(get_chat_title(thread_id)):
            st.session_state['thread_id'] = thread_id
            result = load_messages(thread_id)
            temp_messages = []
            for msg in result:
                if (isinstance(msg, HumanMessage)):
                    role = 'user'
                else:
                    role = 'assistant'
                temp_messages.append({'role' : role, 'content' : msg.content})
            st.session_state['messages'] = temp_messages

    if st.button("＋ New Chat", use_container_width=True):
        reset_chat()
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


CONFIG = {
            "configurable": {
            "thread_id": st.session_state['thread_id']
            }
        }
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
                        config=CONFIG,
                        stream_mode='messages'
                    ))

            except Exception as e:
                response = f"Error: {str(e)}"
            st.markdown(ai_message)

    st.session_state.messages.append({
        "role": "assistant",
        "content": ai_message
    })

from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.checkpoint.memory import InMemorySaver
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from pydantic import BaseModel, Field
from typing import TypedDict, Literal, Annotated
from dotenv import load_dotenv

load_dotenv()
class ChatBotState(TypedDict):
  messages : Annotated[list[BaseMessage], add_messages]

llm = ChatGroq(model='qwen/qwen3.8-27b')

def chat_node(state: ChatBotState):
  response = llm.invoke(state['messages'])
  return {'messages' : [response]}


checkpointer = InMemorySaver()
graph = StateGraph(ChatBotState)
graph.add_node('chat_node', chat_node)
graph.add_edge(START, 'chat_node')
graph.add_edge('chat_node', END)

chatbot = graph.compile(checkpointer=checkpointer)

# thread_id = '1'
# while True :
#   user_input = input('Type Here : ')
#   print('User : ', user_input)
#   if user_input.strip().lower() in ['exit', 'bye', 'stop'] :
#     break
#   config = {'configurable' : {'thread_id' : thread_id}}
#   response = chatbot.invoke({'messages' : [HumanMessage(content = user_input)]}, config=config)['messages'][-1].content
#   print('Bot : ', response)


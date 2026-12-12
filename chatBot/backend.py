from langgraph.graph import StateGraph, START, END, add_messages
# from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from pydantic import BaseModel, Field
from typing import TypedDict, Literal, Annotated
from dotenv import load_dotenv
import sqlite3
from langchain_core.tools import tool
import os
from langchain_community.tools import DuckDuckGoSearchResults
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()
class ChatBotState(TypedDict):
  messages : Annotated[list[BaseMessage], add_messages]

llm = ChatGroq(model='qwen/qwen3.8-27b')

conn = sqlite3.connect('chatbot.db', check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

# Tools
duckduckgo_search = DuckDuckGoSearchResults(region = 'us-en')

@tool
def calculator(first_num : float, second_num : float, operation : str) -> dict:
    """ 
    A simple calculator tool that performs basic arithmetic operations based on operation : add/subtratct/multiply/divide.
    """
    if (operation == 'add'):
        result = first_num + second_num
    elif (operation == 'subtract'):
        result = first_num - second_num
    elif (operation == 'multiply'):
        result = first_num * second_num
    elif (operation == 'divide'):
        result = first_num / second_num
    return {'first_num' : first_num, 'second_num' : second_num, 'operation' : operation, 'result' : result}

@tool
def stockCalculator(symbol : str) -> dict:
    """
    A simple stock calculator tool that fetches the current stock price for a given symbol.
    """
    import requests
    api_key = os.environ.get('STOCK_API_KEY')
    response = requests.get(f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={api_key}')
    return response.json()


tools = [duckduckgo_search, calculator, stockCalculator]
llm_with_tools = llm.bind_tools(tools)


def chat_node(state: ChatBotState):
  response = llm_with_tools.invoke(state['messages'])
  return {'messages' : [response]}

tool_node = ToolNode(tools)

graph = StateGraph(ChatBotState)
graph.add_node('chat_node', chat_node)
graph.add_node('tools', tool_node)
graph.add_edge(START, 'chat_node')
graph.add_conditional_edges('chat_node', tools_condition)
graph.add_edge('tools', 'chat_node')

chatbot = graph.compile(checkpointer=checkpointer)

# print(checkpointer.list(None))  

def get_all_threads():
  all_threads = set()
  for checkpoint in checkpointer.list(None):
    all_threads.add(checkpoint.config['configurable']['thread_id'])
  return list(all_threads)


# response = chatbot.invoke({'messages' : [HumanMessage(content = 'which city we was talking about')]}, config={'configurable' : {'thread_id' : 'thread-1'}})
# print(response)

# thread_id = '1'
# while True :
#   user_input = input('Type Here : ')
#   print('User : ', user_input)
#   if user_input.strip().lower() in ['exit', 'bye', 'stop'] :
#     break
#   config = {'configurable' : {'thread_id' : thread_id}}
#   response = chatbot.invoke({'messages' : [HumanMessage(content = user_input)]}, config=config)['messages'][-1].content
#   print('Bot : ', response)


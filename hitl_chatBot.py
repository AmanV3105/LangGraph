from langgraph.graph import StateGraph, START, END, add_messages
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from typing import TypedDict
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage, AIMessage
from pydantic import BaseModel, Field
from typing import TypedDict, Literal, Annotated
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool

import os

load_dotenv()

model = ChatGroq(model='qwen/qwen3.8-27b')

@tool
def stockCalculator(symbol : str) -> dict:
    """
    A simple stock calculator tool that fetches the current stock price for a given symbol.
    """
    import requests
    api_key = os.environ.get('STOCK_API_KEY')
    response = requests.get(f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={api_key}')
    return response.json()

@tool 
def purchaseStock(symbol : str, quantity : int):
    """Puchase a shares of stock given symbol and quantity"""
    decision = interrupt(f"Should i buy {quantity} shares of {symbol}? \n (Yes/No)")
    if isinstance(decision, str) and decision.lower() == 'yes':
        return {f"{quantity} shares of {symbol} are purchased"}
    else:
        return {f"Transaction is cancelled"}
    
    
tools = [stockCalculator, purchaseStock]
model_with_tools = model.bind_tools(tools)

class ChatState(TypedDict):
    messages : Annotated[list[BaseMessage], add_messages]
    
def chat_node(state: ChatState):
    res = model_with_tools.invoke(state['messages'])
    return {'messages' : [res]}

tool_node = ToolNode(tools)

graph = StateGraph(ChatState)
graph.add_node('chat_node', chat_node)
graph.add_node('tools', tool_node)
graph.add_edge(START, 'chat_node')
graph.add_conditional_edges('chat_node', tools_condition)
graph.add_edge('tools', 'chat_node')
graph.add_edge('chat_node', END)

checkpointer = MemorySaver()
workflow = graph.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    thread_id = 'demo_id'
    while True : 
        user_input = input("User : ")
        if user_input.lower().strip() in {'exit', 'quit', 'bye'} :
            print("Assisstant : GoodBye") 
            break
        
        state = {"messages" : [HumanMessage(content = user_input)]}
        res = workflow.invoke(state, config={'configurable' : {'thread_id' : thread_id}})
        interrupts = res.get('__interrupt__', [])
        if interrupts : 
            print(f"HITL : {interrupts[0].value}")
            decision = input("Your Decision : ").lower().strip()
            res = workflow.invoke(Command(resume = decision), config={'configurable' : {'thread_id' : thread_id}})
            
        print(f"Assisstant : {res['messages'][-1].content}")
            
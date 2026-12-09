# usage: python -I reuse.py ; deux invocations consécutives sur le même thread avec le MÊME run_id (configurable).
import uuid
from importlib.metadata import version
from langchain_core.messages import AIMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver
n = {"appels": 0}
def bot(s): n["appels"] += 1; return {"messages": [AIMessage("ok", id=f"ai-{len(s['messages'])}")]}
g = StateGraph(MessagesState); g.add_node("bot", bot); g.add_edge(START, "bot"); g.add_edge("bot", END)
app = g.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "t", "run_id": "11111111-2222-3333-4444-555555555555"}}
app.invoke({"messages": [{"role": "user", "content": "a"}]}, cfg)
o = app.invoke({"messages": [{"role": "user", "content": "b"}]}, cfg)
print("langgraph", version("langgraph"), "| appels du noeud:", n["appels"], "| messages:", [(m.type, m.content) for m in o["messages"]])

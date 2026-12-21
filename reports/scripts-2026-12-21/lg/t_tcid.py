# A/B : ToolNode met-il l'id de l'appel d'outil dans config['metadata']['lc_tool_call_id'] ? Et un sous-graphe lancé par l'outil l'hérite-t-il dans ses checkpoints ?
import importlib.metadata as md
from typing import TypedDict
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import ToolNode
print("langgraph-prebuilt", md.version("langgraph-prebuilt"), "/ langgraph", md.version("langgraph"))
saver = InMemorySaver()
class S(TypedDict):
    x: int
def step(s): return {"x": s["x"] + 1}
sub = StateGraph(S).add_node("step", step).add_edge(START, "step").add_edge("step", END).compile(checkpointer=saver)
vu = {}
@tool
def lance(n: int, config: RunnableConfig) -> str:
    """Lance un sous-graphe."""
    md_ = config.get("metadata", {})
    vu[n] = md_.get("lc_tool_call_id", "ABSENT")
    sub.invoke({"x": n}, {"configurable": {"thread_id": f"sub-{n}"}})
    return "ok"
from langgraph.graph import MessagesState
node = StateGraph(MessagesState).add_node("tools", ToolNode([lance])).add_edge(START, "tools").add_edge("tools", END).compile(checkpointer=saver)
msg = AIMessage(content="", tool_calls=[{"name":"lance","args":{"n":1},"id":"call_A"},{"name":"lance","args":{"n":2},"id":"call_B"}])
out = node.invoke({"messages": [msg]}, {"configurable": {"thread_id": "parent"}})
print("ToolMessages:", [(m.tool_call_id, m.content) for m in out["messages"] if m.type == "tool"])
print("lc_tool_call_id vu par l'outil:", vu)
for n in (1, 2):
    cps = list(saver.list({"configurable": {"thread_id": f"sub-{n}"}}))
    print(f"checkpoints sous-graphe {n}: {len(cps)}, lc_tool_call_id = {sorted({str(c.metadata.get('lc_tool_call_id','ABSENT')) for c in cps})}")
pcs = list(saver.list({"configurable": {"thread_id": "parent"}}))
print(f"checkpoints parent: {len(pcs)}, lc_tool_call_id = {sorted({str(c.metadata.get('lc_tool_call_id','ABSENT')) for c in pcs})}")
# Hors ToolNode : appel direct de l'outil
vu.clear(); lance.invoke({"n": 3}); print("appel direct hors ToolNode:", vu)

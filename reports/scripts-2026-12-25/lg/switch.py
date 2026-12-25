# usage: python -I switch.py <canal_avant> <canal_après> — un thread écrit avec un canal, relu/poursuivi avec un autre
# canaux : add (add_messages), tr (TranscriptChannel), delta (DeltaChannel)
import sys, functools, warnings
from typing import Annotated, TypedDict
from importlib.metadata import version
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.channels.transcript import TranscriptChannel
from langgraph.channels.delta import DeltaChannel
warnings.simplefilter("ignore")
def batch(state, writes):
    return functools.reduce(add_messages, writes, state or [])
def make(kind, saver):
    ann = {"add": add_messages, "tr": TranscriptChannel(list), "delta": DeltaChannel(batch, list)}[kind]
    class S(TypedDict):
        messages: Annotated[list, ann]
    def node(s):
        return {"messages": [AIMessage(f"réponse {len(s['messages'])}")]}
    g = StateGraph(S); g.add_node("n", node); g.add_edge(START, "n"); g.add_edge("n", END)
    return g.compile(checkpointer=saver)
a, b = sys.argv[1], sys.argv[2]
saver = InMemorySaver(); cfg = {"configurable": {"thread_id": "t"}}
g1 = make(a, saver); g1.invoke({"messages": [HumanMessage("bonjour")]}, cfg)
g1.invoke({"messages": [HumanMessage("et ensuite")]}, cfg)
n1 = len(g1.get_state(cfg).values.get("messages", []))
g2 = make(b, saver)
try:
    lu = g2.get_state(cfg).values.get("messages", [])
    r = g2.invoke({"messages": [HumanMessage("encore")]}, cfg)
    apres = [m.content for m in r["messages"]]
    res = f"relus={len(lu)} ; après 1 tour={len(apres)} {apres}"
except Exception as e:
    res = f"LEVE {type(e).__name__}: {str(e)[:150]}"
print(f"langgraph {version('langgraph')} / checkpoint {version('langgraph-checkpoint')} {a}→{b}: écrits={n1} ; {res}")

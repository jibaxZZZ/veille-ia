# usage: python -I ids.py
# MessagesState + add_messages, checkpointer mémoire. Entrées sans id (dict, tuple, chaîne) ; run_id UUID fixe dans configurable.
import uuid, logging
from importlib.metadata import version
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver
logging.basicConfig(level=logging.WARNING, format="LOG %(levelname)s %(name)s: %(message)s")
def bot(s): return {"messages": [AIMessage("ok", id=f"ai-{len(s['messages'])}")]}
g = StateGraph(MessagesState); g.add_node("bot", bot); g.add_edge(START, "bot"); g.add_edge("bot", END)
app = g.compile(checkpointer=InMemorySaver())
R1 = uuid.UUID("11111111-2222-3333-4444-555555555555"); R2 = uuid.UUID("66666666-7777-8888-9999-000000000000")
att = lambda r, i: str(uuid.uuid5(r, f"input:messages:{i}"))
print("langgraph", version("langgraph"), "langchain-core", version("langchain-core"))
print("0) HumanMessage('x').id a la construction:", HumanMessage("x").id)
hum = lambda o: [(m.content, m.id) for m in o["messages"] if m.type == "human"]
c = lambda t, r: {"configurable": {"thread_id": t, "run_id": str(r)}}
o = app.invoke({"messages": [{"role": "user", "content": "a"}, ("user", "b")]}, c("t1", R1))
print("1) dict + tuple sans id:", hum(o), "| = uuid5 attendu:", [i for _, i in hum(o)] == [att(R1, 0), att(R1, 1)])
o = app.invoke({"messages": [{"role": "user", "content": "a"}]}, c("t2", R1))
print("2) meme run_id, autre thread, id identique au 1):", hum(o)[0][1] == att(R1, 0))
o = app.invoke({"messages": [{"role": "user", "content": "c"}]}, c("t1", R2))
print("3) 2e tour t1, nouveau run_id:", hum(o))
o = app.invoke({"messages": [{"role": "user", "content": "d"}]}, c("t1", R1))
print("4) 3e tour t1, run_id R1 reutilise:", hum(o))
o = app.invoke({"messages": [{"role": "user", "content": "e"}]}, c("t5", "pas-un-uuid"))
print("5) run_id non UUID:", hum(o))
o = app.invoke({"messages": [{"role": "user", "content": "f"}]}, {"configurable": {"thread_id": "t6"}, "run_id": R1})
print("6) run_id de trace (config['run_id']) seulement:", hum(o), "| derive:", hum(o)[0][1] == att(R1, 0))

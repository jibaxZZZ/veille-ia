# usage: python -I hang.py <max_concurrency> <stream_mode|subgraphs>
# Graphe START -> a -> b, chaque nœud écrit un événement custom. Le stream sync tourne dans un thread démon, abandon après 10 s.
import sys, threading, time
from typing import TypedDict
from importlib.metadata import version
from langgraph.graph import StateGraph, START, END
from langgraph.config import get_stream_writer
mc, how = int(sys.argv[1]), sys.argv[2]
class S(TypedDict):
    x: int
def mk(n):
    def f(s):
        get_stream_writer()({"noeud": n}); return {"x": s["x"] + 1}
    return f
g = StateGraph(S); g.add_node("a", mk("a")); g.add_node("b", mk("b")); g.add_edge(START, "a"); g.add_edge("a", "b"); g.add_edge("b", END)
app = g.compile()
res = {}
def run():
    kw = {"subgraphs": True, "stream_mode": "updates"} if how == "subgraphs" else {"stream_mode": how}
    res["out"] = list(app.stream({"x": 0}, {"max_concurrency": mc}, **kw))
t0 = time.time(); th = threading.Thread(target=run, daemon=True); th.start(); th.join(10)
etat = "BLOQUE (>10 s, abandon)" if th.is_alive() else f"termine en {time.time()-t0:.2f}s, {len(res['out'])} evenements"
print(f"langgraph {version('langgraph')} | stream sync max_concurrency={mc} {how}: {etat}")

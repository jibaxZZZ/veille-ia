# usage: python -I conc.py <max_concurrency> <mode: stream|invoke>
# Graphe : START -> 3 nœuds parallèles (chacun dort 1 s) -> fin. Mesure la durée et le pic de nœuds simultanés.
import sys, time, threading, operator
from typing import Annotated, TypedDict
import langgraph; from importlib.metadata import version
from langgraph.graph import StateGraph, START, END
mc, mode = int(sys.argv[1]), sys.argv[2]
lock = threading.Lock(); cur = {"n": 0, "pic": 0}
class S(TypedDict):
    log: Annotated[list, operator.add]
def mk(name):
    def f(s):
        with lock: cur["n"] += 1; cur["pic"] = max(cur["pic"], cur["n"])
        time.sleep(1)
        with lock: cur["n"] -= 1
        return {"log": [name]}
    return f
g = StateGraph(S)
for n in "abc": g.add_node(n, mk(n)); g.add_edge(START, n); g.add_edge(n, END)
app = g.compile()
t = time.time(); cfg = {"max_concurrency": mc}
if mode == "stream": out = list(app.stream({"log": []}, cfg, stream_mode="updates"))
else: out = app.invoke({"log": []}, cfg)
print(f"langgraph {version('langgraph')} | mode={mode} max_concurrency={mc} | duree={time.time()-t:.2f}s | pic simultane={cur['pic']}")

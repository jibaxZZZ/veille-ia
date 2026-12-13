# usage: python -I savefail.py <async|sync> <durability> — chaîne de 6 nœuds, la 2e sauvegarde de checkpoint échoue
import asyncio, sys, time
from importlib.metadata import version
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
mode, dur = sys.argv[1], sys.argv[2]
effets=[]; puts=[0]
class Panne(InMemorySaver):
    def _maybe_fail(self):
        puts[0]+=1
        if puts[0]==2: raise RuntimeError("disque plein (simulé)")
    def put(self, *a, **k):
        self._maybe_fail(); return super().put(*a, **k)
    async def aput(self, *a, **k):
        await asyncio.sleep(0.01); self._maybe_fail(); return await super().aput(*a, **k)
class S(TypedDict):
    n: int
def mk(i):
    async def anode(s):
        await asyncio.sleep(0.05); effets.append(i); return {"n": s["n"]+1}
    def node(s):
        time.sleep(0.05); effets.append(i); return {"n": s["n"]+1}
    return anode if mode=="async" else node
g=StateGraph(S); prev=START
for i in range(1,7): g.add_node(f"n{i}", mk(i)); g.add_edge(prev, f"n{i}"); prev=f"n{i}"
g.add_edge(prev, END); app=g.compile(checkpointer=Panne())
cfg={"configurable":{"thread_id":"t"}}
print("langgraph",version("langgraph"),mode,"durability="+dur)
try:
    r = asyncio.run(app.ainvoke({"n":0},cfg,durability=dur)) if mode=="async" else app.invoke({"n":0},cfg,durability=dur)
    print("résultat:",r)
except Exception as e:
    print("exception:",type(e).__name__,e)
print("nœuds exécutés (effets de bord):",effets,"; appels put/aput:",puts[0])

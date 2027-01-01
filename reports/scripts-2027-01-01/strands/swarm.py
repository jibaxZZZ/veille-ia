"""strands : fuite du contexte partagé d'un Swarm d'un appel à l'autre (#7630).
Modèle factice local (sous-classe de Model) : aucun appel réseau.
Appel 1 : A passe la main à B avec context={"note": "RUN1-SECRET"} ; B répond.
Appels 2 et 3 : A répond sans passer la main. On regarde swarm.shared_context et ce que A reçoit.
Usage : python -I swarm.py [grow]   (grow : chaque appel passe la main avec une clé différente)
"""
import json, sys, importlib.metadata as m
from strands import Agent
from strands.models.model import Model
from strands.multiagent import Swarm

GROW = sys.argv[1:] == ["grow"]
seen = []  # (agent, texte complet des messages reçus)

class Fake(Model):
    def __init__(self, name): self.name = name; self.cfg = {"model_id": name}
    def update_config(self, **kw): self.cfg.update(kw)
    def get_config(self): return self.cfg
    async def structured_output(self, *a, **k):
        raise NotImplementedError
        yield
    async def stream(self, messages, tool_specs=None, system_prompt=None, **kw):
        blob = json.dumps(messages, default=str, ensure_ascii=False)
        seen.append((self.name, blob))
        last = messages[-1]["content"]
        got_tool_result = any("toolResult" in c for c in last)
        yield {"messageStart": {"role": "assistant"}}
        if self.name == "A" and not got_tool_result and (GROW or ("HANDOFF" in blob and "RUN1-TASK" in blob)):
            yield {"contentBlockStart": {"start": {"toolUse": {"name": "handoff_to_agent", "toolUseId": "t1"}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(
                {"agent_name": "B", "message": "à toi", "context": {"note": "RUN1-SECRET"} if not GROW else {f"k{len(seen)}": "x" * 50}})}}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
        else:
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": {"text": f"réponse de {self.name}"}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "end_turn"}}
        yield {"metadata": {"usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2}, "metrics": {"latencyMs": 1}}}

a = Agent(name="A", model=Fake("A"), callback_handler=None)
b = Agent(name="B", model=Fake("B"), callback_handler=None)
sw = Swarm([a, b], entry_point=a)
print("strands-agents", m.version("strands-agents"))
for i, task in enumerate(["RUN1-TASK HANDOFF", "RUN2-TASK", "RUN3-TASK"], 1):
    start = len(seen)
    r = sw(task)
    nodes = [n.node_id for n in r.node_history]
    shared = [name for name, blob in seen[start:] if "Shared knowledge from previous agents" in blob]
    leak = [name for name, blob in seen[start:] if "RUN1-SECRET" in blob]
    print(f"appel {i}: statut={r.status.value if hasattr(r.status,'value') else r.status} noeuds={nodes} "
          f"shared_context={sw.shared_context.context} | RUN1-SECRET dans le prompt de: {leak or 'personne'} | bloc Shared knowledge chez: {shared or 'personne'}")

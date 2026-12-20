# usage: CASE=A|B|C|D python -I t_pai.py — pydantic-ai-harness Permissions : règle 'deny' avec args, faux modèle FunctionModel
import os, sys
from pathlib import Path
from importlib.metadata import version
from pydantic_ai import Agent, DeferredToolRequests
from pydantic_ai.messages import ModelResponse, ToolCallPart, TextPart, ToolReturnPart, RetryPromptPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_harness.permissions import Permissions, PermissionRule
CASE = os.environ["CASE"]
ran = []
spec = {  # rule args, type of the tool parameter, call args
    "A": ({"env": "prod*"}, str, {"env": "prod-eu"}),
    "B": ({"enviro": "prod*"}, str, {"env": "prod-eu"}),       # nom d'argument erroné dans la règle
    "C": ({"target": "prod*"}, Path, {"target": "prod/x"}),    # paramètre typé Path
    "D": ({"count": "1*"}, int, {"count": 12}),                # paramètre typé int
    "E": ({"target": "prod*"}, Path, {"target": "staging/x"}), # Path hors motif (témoin)
    "F": ({"enviro": "prod*"}, str, {"env": "staging"}),       # nom erroné, valeur hors motif
}
rule_args, T, call = spec[CASE]
name = list(call)[0]
seen = []
def fn(messages, info):
    if len(messages) == 1:
        return ModelResponse(parts=[ToolCallPart("deploy", call, tool_call_id="t1")])
    for m in messages[-1].parts:
        if isinstance(m, (ToolReturnPart, RetryPromptPart)): seen.append(str(m.content)[:90])
    return ModelResponse(parts=[TextPart("fin")])
print(f"pydantic-ai {version('pydantic-ai-slim')} / harness {version('pydantic-ai-harness')} — cas {CASE} : deny tools=['deploy'] args={rule_args} ; deploy({name}: {T.__name__}) appelé avec {call}")
try:
    rule = PermissionRule("deny", tools=["deploy"], args=rule_args, reason="interdit en prod")
    agent = Agent(FunctionModel(fn), capabilities=[Permissions("full", rules=[rule])], output_type=[str, DeferredToolRequests])
    def deploy(**kw) -> str:
        ran.append(kw); return "déployé"
    deploy.__annotations__ = {name: T, "return": str}
    import inspect
    deploy.__signature__ = inspect.Signature([inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=T)], return_annotation=str)
    agent.tool_plain(deploy)
    r = agent.run_sync("go")
    print(f"   outil exécuté={bool(ran)} ; résultat vu par le modèle={seen} ; sortie={type(r.output).__name__}")
except Exception as e:
    print(f"   LEVE {type(e).__name__}: {str(e)[:260]}")

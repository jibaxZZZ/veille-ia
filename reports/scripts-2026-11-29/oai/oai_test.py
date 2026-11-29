# usage: python -I oai_test.py <conc> [lent] ; conc = 0 (parallèle, défaut SDK) ou N (max_function_tool_concurrency=N)
# Faux modèle local (aucun appel réseau) : 1er tour -> 4 appels de l'outil `effet` ; chaque outil dort 0,2 s puis note un effet de bord.
# lent : ajoute un 2e garde-fou dont l'annulation prend 0,6 s.
# Garde-fou d'entrée en parallèle (run_in_parallel=True, défaut) qui déclenche son tripwire après 0,3 s.
import asyncio, sys, time, importlib.metadata as md
from agents import (Agent, Runner, RunConfig, function_tool, input_guardrail, GuardrailFunctionOutput,
                    InputGuardrailTripwireTriggered, ModelResponse, Usage)
from agents.models.interface import Model
from agents.run_config import ToolExecutionConfig
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText
print("openai-agents", md.version("openai-agents"))
T0 = time.monotonic(); LOG = []
def t(): return f"{time.monotonic()-T0:.2f}s"
class Fake(Model):
    def __init__(self): self.n = 0
    async def get_response(self, *a, **kw):
        self.n += 1
        if self.n == 1:
            out = [ResponseFunctionToolCall(type="function_call", call_id=f"c{i}", name="effet", arguments=f'{{"i": {i}}}', id=f"fc{i}", status="completed") for i in range(4)]
        else:
            out = [ResponseOutputMessage(type="message", id="m1", role="assistant", status="completed",
                   content=[ResponseOutputText(type="output_text", text="FIN", annotations=[])])]
        return ModelResponse(output=out, usage=Usage(), response_id=f"r{self.n}")
    def stream_response(self, *a, **kw): raise NotImplementedError
@function_tool
async def effet(i: int) -> str:
    """Effet de bord simulé."""
    LOG.append(f"début {i} @{t()}")
    await asyncio.sleep(0.2)
    LOG.append(f"EFFET {i} écrit @{t()}")
    return f"ok {i}"
@input_guardrail
async def garde(ctx, agent, inp):
    await asyncio.sleep(0.3); LOG.append(f"tripwire @{t()}")
    return GuardrailFunctionOutput(output_info="refus", tripwire_triggered=True)
@input_guardrail
async def garde_lente(ctx, agent, inp):
    # 2e garde-fou : vérification longue ; à l'annulation, nettoyage de 0,6 s (ex. fermeture d'un client)
    try:
        await asyncio.sleep(5); return GuardrailFunctionOutput(output_info="ok", tripwire_triggered=False)
    except asyncio.CancelledError:
        LOG.append(f"garde_lente annulée @{t()}, nettoyage 0,6 s"); await asyncio.sleep(0.6); raise
async def main():
    conc = int(sys.argv[1]) or None
    agent = Agent(name="a", model=Fake(), tools=[effet], input_guardrails=[garde] + ([garde_lente] if "lent" in sys.argv else []))
    cfg = RunConfig(tracing_disabled=True, tool_execution=ToolExecutionConfig(max_function_tool_concurrency=conc) if conc else None)
    try:
        r = await Runner.run(agent, "fais", run_config=cfg); print("  run terminé :", r.final_output)
    except InputGuardrailTripwireTriggered as e:
        print(f"  InputGuardrailTripwireTriggered @{t()}")
    await asyncio.sleep(1.0)   # laisse finir d'éventuelles tâches orphelines
    for l in LOG: print("  ", l)
    print("  effets écrits :", sum(l.startswith("EFFET") for l in LOG), "/ 4")
asyncio.run(main())

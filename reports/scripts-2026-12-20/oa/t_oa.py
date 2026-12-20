# usage: MODE=env|val python -I t_oa.py  — openai-agents : drapeaux de caviardage et erreurs de validation d'outil
import os, sys, io, logging, asyncio, traceback
from importlib.metadata import version
mode = os.environ.get("MODE")
if mode == "env":
    from agents import _debug
    v = os.environ.get("OPENAI_AGENTS_DONT_LOG_TOOL_DATA", "<absente>")
    print(f"openai-agents {version('openai-agents')} TOOL_DATA={v!r:10} -> DONT_LOG_TOOL_DATA={_debug.DONT_LOG_TOOL_DATA} DONT_LOG_MODEL_DATA={_debug.DONT_LOG_MODEL_DATA}")
    sys.exit(0)
buf = io.StringIO(); h = logging.StreamHandler(buf); lg = logging.getLogger("openai.agents"); lg.setLevel(logging.DEBUG); lg.addHandler(h)
from agents import Agent, Runner, function_tool, set_tracing_disabled, Usage
from agents.models.interface import Model
from agents.items import ModelResponse
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText
set_tracing_disabled(True)
ARGS = os.environ["ARGS"]
class Fake(Model):
    n = 0
    async def get_response(self, *a, **k):
        Fake.n += 1
        if Fake.n == 1:
            out = [ResponseFunctionToolCall(type="function_call", call_id="c1", name="calc", arguments=ARGS, id="fc1", status="completed")]
        else:
            out = [ResponseOutputMessage(id="m1", type="message", role="assistant", status="completed", content=[ResponseOutputText(type="output_text", text="fin", annotations=[])])]
        return ModelResponse(output=out, usage=Usage(), response_id=None)
    def stream_response(self, *a, **k): raise NotImplementedError
@(function_tool(failure_error_function=None) if os.environ.get("RAISE") else function_tool)
def calc(x: int) -> str:
    "Calcule."
    return "ok"
a = Agent(name="a", instructions="i", tools=[calc], model=Fake())
res = "?"; exc_txt = ""
try:
    r = asyncio.run(Runner.run(a, "q"))
    res = f"terminé, sortie={r.final_output!r}"
    # ce que le modèle reçoit comme résultat d'outil
    outs = [str(getattr(i, "output", "")) for i in r.new_items if type(i).__name__ == "ToolCallOutputItem"]
    exc_txt = " | ".join(outs)
    res += f" ; résultat d'outil renvoyé au modèle={outs[0][:110]!r}" if outs else ""
except Exception as e:
    exc_txt = "".join(traceback.format_exception(e))
    res = f"LEVE {type(e).__name__}: {str(e)[:110]}"
    # ce qu'un outil de suivi d'erreurs (Sentry…) verrait : chaîne __cause__/__context__ et variables locales des frames
    chain, seen, cur, nloc, nfr = [], set(), e, 0, 0
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur)); chain.append(type(cur).__name__)
        tb = cur.__traceback__
        while tb is not None:
            nfr += 1
            k = sum(repr(v).count("SECRET") for v in tb.tb_frame.f_locals.values() if isinstance(v, (str, bytes, dict, list)) or hasattr(v, "errors"))
            nloc += k
            if k and os.environ.get("WHERE"): print("   frame avec SECRET:", tb.tb_frame.f_code.co_filename.split("/")[-1], tb.tb_frame.f_code.co_name)
            tb = tb.tb_next
        cur = cur.__cause__ or cur.__context__
    res += f"\n   chaîne={'<-'.join(chain)} frames={nfr} ; 'SECRET' dans les variables locales des frames={nloc}"
logs = buf.getvalue()
print(f"openai-agents {version('openai-agents')} TOOL_DATA={os.environ.get('OPENAI_AGENTS_DONT_LOG_TOOL_DATA','<absente>')} ARGS={ARGS!r}")
print("  ", res)
print(f"   'SECRET' dans les logs DEBUG={logs.count('SECRET')} ; dans l'exception/traceback complet ou résultat d'outil={exc_txt.count('SECRET')}")

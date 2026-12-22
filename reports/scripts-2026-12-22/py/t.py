# usage: python -I t.py <runner|parse|titles> ; base_url = faux serveur 127.0.0.1:18991
import sys, anthropic, pydantic, typing
from anthropic import beta_tool
c = anthropic.Anthropic(api_key="fausse-cle-test", base_url="http://127.0.0.1:18991", max_retries=0)
cas = sys.argv[1]; print("anthropic", anthropic.__version__, "cas", cas)
if cas == "types":
    from anthropic.types import StopReason, Model
    print("schema_enforcement_failed dans StopReason:", "schema_enforcement_failed" in typing.get_args(StopReason))
    print("claude-opus-5-6 dans Model:", any("claude-opus-5-6" in typing.get_args(a) for a in typing.get_args(Model) if typing.get_args(a)))
if cas == "runner":
    appels = []
    @beta_tool
    def add(a: int, b: int) -> str:
        """Additionne a et b."""
        appels.append((a, b)); return str(a + b)
    r = c.beta.messages.tool_runner(model="claude-opus-5-6", max_tokens=100, tools=[add], messages=[{"role": "user", "content": "2+3"}])
    msgs = list(r)
    print("tours:", len(msgs), "stop_reasons:", [m.stop_reason for m in msgs], "outil exécuté:", appels)
if cas == "parse":
    class O(pydantic.BaseModel): ok: bool
    try:
        m = c.messages.parse(model="claude-opus-5-6", max_tokens=100, output_format=O, messages=[{"role": "user", "content": "x"}])
        print("stop_reason:", m.stop_reason, "parsed_output:", m.parsed_output)
    except Exception as e:
        print("EXCEPTION", type(e).__name__, str(e)[:300])
if cas == "titles":
    try:
        m = c.beta.messages.create(model="claude-opus-5-6", max_tokens=100, thinking={"type": "adaptive", "display": "titles"}, messages=[{"role": "user", "content": "x"}])
        print("stop_reason:", m.stop_reason)
    except Exception as e:
        print("EXCEPTION", type(e).__name__, str(e)[:300])

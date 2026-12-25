# usage: python -I fmt.py <format|none> — type d'entrée vu par un input guardrail initial, run() et run_streamed()
import sys, asyncio
sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
from importlib.metadata import version
from agents import Agent, Runner, RunConfig, input_guardrail, GuardrailFunctionOutput, set_tracing_disabled
from common import Fake
set_tracing_disabled(True)
fmt = None if sys.argv[1] == "none" else sys.argv[1]
seen = []
@input_guardrail
async def g(ctx, agent, inp):
    seen.append(type(inp).__name__ + ("" if isinstance(inp, str) else f"[{inp[0].get('role')}:{inp[0].get('content')!r}]"))
    return GuardrailFunctionOutput(output_info=None, tripwire_triggered=False)
async def main():
    kw = {} if fmt is None else {"input_guardrail_input_format": fmt}
    try:
        rc = RunConfig(**kw)
    except Exception as e:
        print(f"openai-agents {version('openai-agents')} format={sys.argv[1]!r}: RunConfig LEVE {type(e).__name__}: {e}"); return
    for mode in ("run", "run_streamed"):
        seen.clear()
        for where in ("agent", "runconfig"):
            a = Agent(name="a", instructions="i", model=Fake(), input_guardrails=[g] if where == "agent" else [])
            cfg = RunConfig(**kw, input_guardrails=[g] if where == "runconfig" else None)
            if mode == "run":
                r = await Runner.run(a, "bonjour", run_config=cfg)
            else:
                r = Runner.run_streamed(a, "bonjour", run_config=cfg)
                async for _ in r.stream_events(): pass
        print(f"openai-agents {version('openai-agents')} format={sys.argv[1]!r} {mode:12}: guardrail agent={seen[0]} ; guardrail RunConfig={seen[1]} ; final={r.final_output!r}")
asyncio.run(main())

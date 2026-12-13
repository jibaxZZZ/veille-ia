# usage: python -I ansi_test.py — caractères de contrôle (ESC, BEL, C1) dans str(RunResult) et str(RunErrorDetails)
import asyncio, re
from importlib.metadata import version
from openai import AsyncOpenAI
from agents import Agent, Runner, function_tool, OpenAIChatCompletionsModel, set_tracing_disabled, MaxTurnsExceeded
set_tracing_disabled(True)
def ctrl(s): return len(re.findall(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]",s))
NOM="agent\x1b]0;titre-pirate\x07\x1b[2J\x9b31m"
@function_tool
def lookup(q: str) -> str:
    "x"
    return "ok"
async def main():
    client=AsyncOpenAI(api_key="fausse-cle-test",base_url="http://127.0.0.1:18996/v1",max_retries=0)
    print("openai-agents",version("openai-agents"))
    r=await Runner.run(Agent(name="a",model=OpenAIChatCompletionsModel(model="m-ansi",openai_client=client)),"x")
    s=str(r); print("1) sortie finale à contrôles : bruts dans final_output =",ctrl(r.final_output),"; dans str(RunResult) =",ctrl(s))
    r=await Runner.run(Agent(name=NOM,model=OpenAIChatCompletionsModel(model="m-ansi",openai_client=client)),"x")
    s=str(r); print("2) nom d'agent à contrôles, str(RunResult) : bruts =",ctrl(s)); print("   ",ascii(s.splitlines()[1]))
    try:
        await Runner.run(Agent(name=NOM,tools=[lookup],model=OpenAIChatCompletionsModel(model="m-loop",openai_client=client)),"x",max_turns=1)
    except MaxTurnsExceeded as e:
        d=str(e.run_data); print("3) MaxTurnsExceeded, str(e.run_data) : bruts =",ctrl(d)); print("   ",ascii(d.splitlines()[1]))
        print("   str(e) :",ascii(str(e))[:90], "bruts =",ctrl(str(e)))
asyncio.run(main())

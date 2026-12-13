# usage: OPENAI_AGENTS_DONT_LOG_MODEL_DATA=.. OPENAI_AGENTS_DONT_LOG_TOOL_DATA=.. python -I logs_test.py — compte les données d'outil dans les logs DEBUG
import logging, io, asyncio, os
from importlib.metadata import version
buf=io.StringIO(); h=logging.StreamHandler(buf); lg=logging.getLogger("openai.agents"); lg.setLevel(logging.DEBUG); lg.addHandler(h)
from openai import AsyncOpenAI
from agents import Agent, Runner, function_tool, OpenAIChatCompletionsModel, set_tracing_disabled
set_tracing_disabled(True)
@function_tool
def lookup(q: str) -> str:
    "Cherche q."
    return "RESULTAT-OUTIL-SECRET-42"
client=AsyncOpenAI(api_key="fausse-cle-test",base_url="http://127.0.0.1:18996/v1",max_retries=0)
a=Agent(name="a",instructions="x",tools=[lookup],model=OpenAIChatCompletionsModel(model="m-tool",openai_client=client))
r=asyncio.run(Runner.run(a,"question-utilisateur-9"))
t=buf.getvalue()
print("openai-agents",version("openai-agents"),"MODEL_DATA flag=",os.environ.get("OPENAI_AGENTS_DONT_LOG_MODEL_DATA"),"TOOL_DATA flag=",os.environ.get("OPENAI_AGENTS_DONT_LOG_TOOL_DATA"))
print("sortie finale:",r.final_output)
for s in ["RESULTAT-OUTIL-SECRET-42","ARG-OUTIL-7","question-utilisateur-9","réponse finale"]:
    print(f"  {s:26} apparitions dans les logs DEBUG = {t.count(s)}")
print("  lignes 'Calling LLM' sans données =",t.count("Calling LLM\n"),"; 'LLM resp:' =",t.count("LLM resp:"))

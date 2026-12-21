# usage: CASE=<cas> python -I t_cam.py  (lancé depuis un dossier projet contenant CLAUDE.md)
import os, sys, warnings, asyncio
from pydantic_ai import Agent
from pydantic_ai.models.claude_agent import ClaudeAgentModel
from pydantic_ai.providers.claude_agent import ClaudeAgentProvider
case = os.environ.get("CASE", "base")
cli = os.environ.get("CLI")  # chemin du wrapper, ou absent (CLI embarqué)
prov = ClaudeAgentProvider(cli_path=cli, cwd=os.getcwd()) if cli else ClaudeAgentProvider(cwd=os.getcwd())
settings = {}
if case == "settings":
    settings = {"temperature": 0.1, "anthropic_metadata": {"user_id": "u1"}}
if case == "keep":
    settings = {"claude_agent_keep_transcripts": True}
if os.environ.get("CFG"):
    settings["claude_agent_config_dir"] = os.environ["CFG"]
model = ClaudeAgentModel("claude-sonnet-5-5", provider=prov)
agent = Agent(model, instructions="INSTR-PYDANTIC : additionne avec l'outil.")
calls = []
@agent.tool_plain
def add(a: int, b: int) -> int:
    calls.append((a, b)); return a + b
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    try:
        r = agent.run_sync("Combien font 2+3 ? MARQ", model_settings=settings or None)
        print(f"cas={case} sortie={r.output!r} appels_outil_python={calls}")
    except Exception as e:
        print(f"cas={case} EXCEPTION {type(e).__name__}: {str(e)[:300]}")
    for x in w:
        if "pydantic_ai" in str(x.filename) or x.category.__name__ == "UnsupportedSettingWarning":
            print(f"avertissement {x.category.__name__}: {str(x.message)[:200]}")

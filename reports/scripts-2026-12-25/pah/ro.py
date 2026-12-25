# usage: python -I ro.py <read_only_patterns|protected_patterns> — un agent (FunctionModel) tente d'écrire a.lock puis ok.txt
import sys, asyncio, tempfile, os, json, warnings
from importlib.metadata import version
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, ToolCallPart, TextPart, ToolReturnPart, RetryPromptPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_harness.file_system import FileSystem
warnings.simplefilter("ignore")
kw = sys.argv[1]; tmp = tempfile.mkdtemp()
def fm(messages, info):
    n = sum(1 for m in messages if m.kind == "response")
    if n == 0:
        return ModelResponse(parts=[ToolCallPart("write_file", {"path": "a.lock", "content": "x"}, tool_call_id="c1"),
                                    ToolCallPart("write_file", {"path": "ok.txt", "content": "y"}, tool_call_id="c2")])
    return ModelResponse(parts=[TextPart("fin")])
try:
    fs = FileSystem(working_dir=tmp, **{kw: ["*.lock"]})
except TypeError as e:
    print(f"pydantic-ai-harness {version('pydantic-ai-harness')} {kw}: TypeError à la construction: {e}"); sys.exit(0)
agent = Agent(FunctionModel(fm), capabilities=[fs])
r = agent.run_sync("écris")
rets = []
for m in r.all_messages():
    for p in m.parts:
        if isinstance(p, (ToolReturnPart, RetryPromptPart)) and getattr(p, "tool_call_id", "") in ("c1", "c2"):
            rets.append(f"{p.tool_call_id}:{type(p).__name__}:{str(p.content)[:80]!r}")
print(f"pydantic-ai-harness {version('pydantic-ai-harness')} {kw}: fichiers créés={sorted(os.listdir(tmp))} ; final={r.output!r}")
for x in rets: print("   ", x)

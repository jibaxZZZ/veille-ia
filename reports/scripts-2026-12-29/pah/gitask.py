# Permissions('auto') + Shell : git avec options globales (PR #19717). Modèle factice, approbateur qui refuse tout.
import asyncio, importlib.metadata as md, os, shutil, subprocess, sys, tempfile
from pydantic_ai import Agent
from pydantic_ai.capabilities import HandleDeferredToolCalls, LocalWorkspace
from pydantic_ai.messages import ModelResponse, ToolCallPart, TextPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_harness.permissions import PermissionDecision, Permissions, approval_ask
from pydantic_ai_harness.shell import Shell

CMDS = [
    "git clean -fd",                                   # témoin : forme nue
    "git -C repo clean -fd",
    "git --no-pager -C repo clean -fd",
    "git -c core.pager=cat -C repo clean -fd",
    "git -C 'my repo' clean -fd",
    "git --git-dir=repo/.git --work-tree=repo clean -fd",
    "git -C repo reset --hard",
    "git -C repo push",
    "git --no-pager log push",                        # doc : doit encore s'exécuter
    "git -C $(echo repo) clean -fd",                  # doc : non couvert
]

def make_model(cmd):
    def fn(messages, info):
        if any(isinstance(p, ToolReturnPart) for m in messages for p in getattr(m, "parts", [])):
            return ModelResponse(parts=[TextPart("fin")])
        return ModelResponse(parts=[ToolCallPart("run_command", {"command": cmd}, tool_call_id="c1")])
    return FunctionModel(fn)

async def main():
    print("harness", md.version("pydantic-ai-harness"), "pydantic-ai-slim", md.version("pydantic-ai-slim"))
    for cmd in CMDS:
        sb = tempfile.mkdtemp(prefix="pah-sb-")
        for d in ("repo", "my repo"):
            p = os.path.join(sb, d); os.makedirs(p)
            subprocess.run(["git", "init", "-q", p], check=True)
            open(os.path.join(p, "canary.txt"), "w").write("x")
        if cmd == "git clean -fd":
            subprocess.run(["git", "init", "-q", sb], check=True); open(os.path.join(sb, "canary.txt"), "w").write("x")
        asked = []
        async def approve(req):
            asked.append(req.reason); return PermissionDecision(approved=False)
        agent = Agent(make_model(cmd), capabilities=[LocalWorkspace(sb), Shell(), Permissions("auto"),
                                                       HandleDeferredToolCalls(approval_ask(approve))])
        await agent.run("go")
        cdir = sb if cmd == "git clean -fd" else os.path.join(sb, "my repo" if "my repo" in cmd else "repo")
        canary = "gardé" if os.path.exists(os.path.join(cdir, "canary.txt")) else "EFFACÉ"
        print(f"{cmd:55} demandé={'OUI' if asked else 'non':3} canary={canary}")
        shutil.rmtree(sb)
asyncio.run(main())

"""usage: python edge.py <scripts_dir> <outdir> ; cas limites de GradioUI 1.26.x."""
import sys, os, inspect, importlib.metadata as md
sys.path.insert(0, sys.argv[1])
from smolagents import CodeAgent, GradioUI, ToolCallingAgent
from smolagents.local_python_executor import LocalPythonExecutor
from fake import Fake
print("smolagents", md.version("smolagents"))
class MyExec(LocalPythonExecutor):
    pass
def t(label, f):
    try:
        r = f(); print(f"{label}: OK ({type(r).__name__})")
    except Exception as e:
        print(f"{label}: {type(e).__name__}: {str(e)[:160]}")
m = Fake(model_id="f")
a = CodeAgent(tools=[], model=m, verbosity_level=0)
a.python_executor = MyExec(additional_authorized_imports=[])   # exécuteur « perso »
t("GradioUI(agent avec exécuteur perso)", lambda: GradioUI(a))
t("GradioUI(lambda: CodeAgent(...))", lambda: GradioUI(lambda: CodeAgent(tools=[], model=m)))
mgr = CodeAgent(tools=[], model=m, managed_agents=[], verbosity_level=0)
sub = CodeAgent(tools=[], model=m, name="sub", description="d", verbosity_level=0); sub.python_executor = MyExec(additional_authorized_imports=[])
mgr2 = CodeAgent(tools=[], model=m, managed_agents=[sub], verbosity_level=0)
t("GradioUI(agent dont un sous-agent a un exécuteur perso)", lambda: GradioUI(mgr2))
t("GradioUI(ToolCallingAgent)", lambda: GradioUI(ToolCallingAgent(tools=[], model=m)))
print("launch() share par défaut :", inspect.signature(GradioUI.launch).parameters["share"].default)
out = sys.argv[2]; CodeAgent(tools=[], model=m, name="demo", description="d").save(out)
app = open(os.path.join(out, "app.py")).read()
print("app.py : def create_agent =", "def create_agent" in app, "| 'agent =' au niveau module =", any(l.startswith("agent =") or l.startswith("agent=") for l in app.splitlines()))
print("extra mcp :", [r for r in md.requires("smolagents") if r.startswith("mcp") and "extra" in r])
print("extra transformers :", [r for r in md.requires("smolagents") if r.startswith("transformers")])

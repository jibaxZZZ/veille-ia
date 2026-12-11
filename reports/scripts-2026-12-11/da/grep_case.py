# usage: python -I grep_case.py <dossier_donnees>
# Appelle FilesystemBackend.grep (rg ou repli Python selon PATH) et StateBackend-like via le tool du middleware.
import sys, inspect, importlib.metadata as md
from deepagents.backends.filesystem import FilesystemBackend
d = sys.argv[1]
print("deepagents", md.version("deepagents"))
be = FilesystemBackend(root_dir=d, virtual_mode=True)
print("signature grep:", "ignore_case" in inspect.signature(FilesystemBackend.grep).parameters)
def show(label, **kw):
    try:
        r = be.grep(kw.pop("pattern"), "/", **kw)
        print(f"{label}: erreur={r.error!r} lignes={[m['text'] for m in (r.matches or [])]}")
    except Exception as e:
        print(f"{label}: EXCEPTION {type(e).__name__}: {str(e)[:150]}")
show("'todo' sensible", pattern="todo")
show("'todo' ignore_case", pattern="todo", ignore_case=True)
show("'a.b' ignore_case (littéral, pas regex)", pattern="a.b", ignore_case=True)
show("'axb' ignore_case", pattern="axb", ignore_case=True)
show("'été' ignore_case (non ASCII)", pattern="été", ignore_case=True)
# Outil grep exposé au modèle par le middleware
from deepagents.middleware.filesystem import FilesystemMiddleware
from langchain.tools import ToolRuntime
def rt(): return ToolRuntime(state={"messages": []}, context=None, config={}, stream_writer=lambda x: None, tool_call_id="call_1", store=None)
mw = FilesystemMiddleware(backend=be)
t = [t for t in mw.tools if t.name == "grep"][0]
print("schema outil grep: champs =", sorted(t.args_schema.model_fields))
try:
    out = t.func(pattern="TODO", path="/", output_mode="content", ignore_case=True, runtime=rt()) if "ignore_case" in t.args_schema.model_fields else t.func(pattern="TODO", path="/", output_mode="content", runtime=rt())
    print("outil grep (func) TODO ignore_case=True si le schema le propose, sinon sans ->", repr(out)[:300])
except Exception as e:
    print("outil grep (func) TODO ignore_case=True si le schema le propose, sinon sans -> EXCEPTION", type(e).__name__, str(e)[:200])
# Backend écrit avant l'option : grep sans ignore_case
class Ancien(FilesystemBackend):
    def grep(self, pattern, path=None, glob=None, *, max_count=None):
        return super().grep(pattern, path, glob, max_count=max_count)
mw2 = FilesystemMiddleware(backend=Ancien(root_dir=d, virtual_mode=True))
t2 = [t for t in mw2.tools if t.name == "grep"][0]
print("backend ancien: champs =", sorted(t2.args_schema.model_fields))
try:
    out = t2.func(pattern="todo", path="/", output_mode="content", ignore_case=True, runtime=rt())
    print("backend ancien, outil (func) todo ignore_case=True ->", repr(out)[:300])
except Exception as e:
    print("backend ancien -> EXCEPTION", type(e).__name__, str(e)[:200])

# usage: python -I rf_test.py <src> <données> ; appelle directement les outils read_file / search_files de Hermes (backend local), sans modèle ni réseau.
# Les fichiers lus (~/.ssh/id_test, mcp-tokens/srv.json) sont des faux créés dans le HOME jetable du test.
import sys, json
sys.path.insert(0, sys.argv[1]); D = sys.argv[2]
from tools.file_tools import read_file_tool, search_tool
def show(label, out):
    try: d = json.loads(out)
    except Exception: print(f"  {label}: (non JSON) {out[:200]!r}"); return
    keep = {k: d[k] for k in ("error", "content", "total_lines", "entries", "listing", "complete", "truncated") if k in d}
    if not keep: keep = {k: (str(v)[:80]) for k, v in d.items()}
    print(f"  {label}:", " ".join(json.dumps(keep, ensure_ascii=False).split())[:330])
show("offset=-3 (10 lignes)", read_file_tool(f"{D}/dix.txt", offset=-3))
show("offset=-50 (10 lignes)", read_file_tool(f"{D}/dix.txt", offset=-50))
show("offset=-3 limit=1", read_file_tool(f"{D}/dix.txt", offset=-3, limit=1))
show("répertoire projet/", read_file_tool(f"{D}/projet"))
show("répertoire ~/.ssh (HOME jetable)", read_file_tool("~/.ssh"))
show("search 'MARQUEUR' dans projet/", search_tool("MARQUEUR", target="content", path=f"{D}/projet"))
import os; H = os.environ["HERMES_HOME"]   # HOME jetable du test, pas celui de la machine
show("répertoire $HERMES_HOME/mcp-tokens", read_file_tool(f"{H}/mcp-tokens"))
show("fichier $HERMES_HOME/mcp-tokens/srv.json", read_file_tool(f"{H}/mcp-tokens/srv.json"))
show("fichier ~/.ssh/id_test (faux)", read_file_tool("~/.ssh/id_test"))

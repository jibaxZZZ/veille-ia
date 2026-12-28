# deepagents : glob sans permission, fichiers à point en tête (changement annoncé dans la docstring 0.7.58)
import tempfile, os, importlib.metadata as md
from pathlib import Path
import deepagents
from deepagents.backends.filesystem import FilesystemBackend
print("deepagents", deepagents.__version__, "| wcmatch", md.version("wcmatch"))
root = Path(tempfile.mkdtemp(prefix="dg-", dir=os.getcwd()))
for p in [".env", "prod.env", ".venv/pyvenv.cfg", ".github/workflows/ci.yml", "src/.hidden.py", "src/a.py"]:
    f = root / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("x\n")
bk = FilesystemBackend(root_dir=str(root), virtual_mode=True)
for pat in ["*.env", ".*env", "*.venv/pyvenv.cfg", "*.yml", "**/*.yml", "*.py", "/**/"]:
    r = bk.glob(pat, "/")
    files = sorted((m["path"] if isinstance(m, dict) else m.path) for m in (r.matches or [])) if hasattr(r, "matches") else sorted(m["path"] for m in (r["matches"] or []))
    print(f"glob {pat!r:22} -> {files}")

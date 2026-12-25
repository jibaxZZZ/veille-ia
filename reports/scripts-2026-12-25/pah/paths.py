# usage: python -I paths.py — anciens chemins 0.x de pydantic-ai-harness : avertissement (0.83) ou erreur (1.0) ?
import warnings, importlib, tempfile
from importlib.metadata import version
warnings.simplefilter("always")
print(f"pydantic-ai-harness {version('pydantic-ai-harness')} / pydantic-ai {version('pydantic-ai')}")
def essai(label, fn):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            fn(); res = "OK"
        except Exception as e:
            res = f"{type(e).__name__}: {str(e)[:120]}"
    dw = [x for x in w if "Deprecation" in type(x.message).__name__ or "Deprecation" in x.category.__name__]
    print(f"  {label:58} → {res}" + (f" ; {dw[0].category.__name__}: {str(dw[0].message)[:90]}" if dw else ""))
tmp = tempfile.mkdtemp()
essai("import pydantic_ai_harness.filesystem", lambda: importlib.import_module("pydantic_ai_harness.filesystem"))
essai("from pydantic_ai_harness import CurrentTime", lambda: getattr(importlib.import_module("pydantic_ai_harness"), "CurrentTime"))
essai("from pydantic_ai_harness import DockerSandbox", lambda: getattr(importlib.import_module("pydantic_ai_harness"), "DockerSandbox"))
essai("from pydantic_ai_harness.compaction import SlidingWindow", lambda: getattr(importlib.import_module("pydantic_ai_harness.compaction"), "SlidingWindow"))
def peers():
    from pydantic_ai_harness.peers import PeerConnection  # noqa
essai("from pydantic_ai_harness.peers import PeerConnection", peers)
from pydantic_ai_harness.file_system import FileSystem
essai("FileSystem(working_dir=tmp, protected_patterns=['*.lock'])", lambda: FileSystem(working_dir=tmp, protected_patterns=["*.lock"]))
essai("FileSystem(working_dir=tmp, cwd=tmp)", lambda: FileSystem(working_dir=tmp, cwd=tmp))
essai("FileSystem(working_dir=tmp, read_only_patterns=['*.lock'])", lambda: FileSystem(working_dir=tmp, read_only_patterns=["*.lock"]))

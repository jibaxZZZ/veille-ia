# FileUrl.read()/aread() vers un service interne (127.0.0.1) : contenu lu ou refus de la garde SSRF.
import asyncio, os, sys
from importlib.metadata import version
from crewai_files import FileUrl
P = sys.argv[1]
print("crewai", version("crewai"), "| crewai-files", version("crewai-files"), "| env:", {k: v for k, v in os.environ.items() if k.startswith("CREWAI_TOOLS_")})
def show(label, f):
    try: print(f"  {label:34} -> LU {f()!r}")
    except Exception as e: print(f"  {label:34} -> {type(e).__name__}: {str(e)[:150]}")
show("read 127.0.0.1/secret.txt", lambda: FileUrl(url=f"http://127.0.0.1:{P}/secret.txt").read())
show("aread 127.0.0.1/secret.txt", lambda: asyncio.run(FileUrl(url=f"http://127.0.0.1:{P}/secret.txt").aread()))
show("read localhost/secret.txt", lambda: FileUrl(url=f"http://localhost:{P}/secret.txt").read())
show("read localhost/redir -> 127.0.0.1", lambda: FileUrl(url=f"http://localhost:{P}/redir").read())

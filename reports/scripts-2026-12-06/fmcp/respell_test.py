# usage: respell_test.py ; serveur en mémoire : ressource concrète docs://reports/q3 protégée
# (auth qui refuse toujours) + docs://reports/q4 masquée (tag secret désactivé) + modèle docs://reports/{rid}.
# Lit plusieurs graphies de l'URI, sur le serveur seul puis à travers un montage (parent.mount(enfant)).
import asyncio, fastmcp
from fastmcp import FastMCP, Client
def build():
    m = FastMCP("enfant")
    @m.resource("docs://reports/q3", auth=lambda ctx: False)
    def q3() -> str: return "SECRET-Q3"
    @m.resource("docs://reports/q4", tags={"secret"})
    def q4() -> str: return "SECRET-Q4"
    @m.resource("docs://reports/{rid}")
    def tpl(rid: str) -> str: return f"MODELE rid={rid!r}"
    m.disable(tags={"secret"})
    return m
async def lire(srv, uri):
    async with Client(srv) as c:
        try:
            r = await c.read_resource(uri); return "LU  " + r[0].text
        except Exception as e: return f"ERR {type(e).__name__}: {str(e)[:90]}"
async def main():
    print("fastmcp", fastmcp.__version__)
    child = build(); parent = FastMCP("parent"); parent.mount(child)
    for label, srv in (("seul", child), ("monte", parent)):
        for uri in ["docs://reports/q3", "docs://reports/q%33", "docs://reports/q3#x", "docs://reports/q4", "docs://reports/q%34", "docs://reports/q5"]:
            print(f"{label:5} {uri:22} -> {await lire(srv, uri)}")
asyncio.run(main())

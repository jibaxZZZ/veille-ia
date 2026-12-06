# usage: respell_public.py ; serveur seul : ressource concrète publique docs://reports/q6 + modèle docs://reports/{rid}.
import asyncio, fastmcp
from fastmcp import FastMCP, Client
m = FastMCP("seul")
@m.resource("docs://reports/q6")
def q6() -> str: return "CONCRETE-Q6"
@m.resource("docs://reports/{rid}")
def tpl(rid: str) -> str: return f"MODELE rid={rid!r}"
async def main():
    print("fastmcp", fastmcp.__version__)
    async with Client(m) as c:
        for uri in ["docs://reports/q6", "docs://reports/q%36", "docs://reports/q6#x"]:
            r = await c.read_resource(uri); print(f"{uri:22} -> {r[0].text}")
asyncio.run(main())

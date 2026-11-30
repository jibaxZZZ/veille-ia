# Lifespan qui garde un task group anyio ouvert pendant le yield (#6864) : arrêt propre ou crash ?
import asyncio, sys, logging, anyio, fastmcp
from contextlib import asynccontextmanager
from fastmcp import FastMCP, Client
logging.disable(logging.CRITICAL)
print("fastmcp", fastmcp.__version__, "| mode:", sys.argv[1])
NETTOYE = []
@asynccontextmanager
async def lifespan(server):
    async with anyio.create_task_group() as tg:
        tg.start_soon(anyio.sleep_forever)
        try:
            yield {"pret": True}
        finally:
            try:
                await anyio.sleep(0.05)
            except BaseException as e:
                print("  exception dans le nettoyage :", type(e).__name__); raise
            NETTOYE.append("ok")
            tg.cancel_scope.cancel()
mcp = FastMCP("lt", lifespan=lifespan)
@mcp.tool
def ping() -> str: return "pong"
async def main():
    if sys.argv[1] == "client":
        async with Client(mcp) as c:
            print("  appel ping ->", (await c.call_tool("ping")).data)
    else:  # annulation pendant que le serveur tourne (équivalent Ctrl-C)
        async def run():
            async with Client(mcp) as c:
                await c.call_tool("ping"); await anyio.sleep(10)
        with anyio.move_on_after(0.5):
            await run()
        print("  annulé après 0,5 s")
try:
    asyncio.run(main()); print("  arrêt : OK | nettoyage du lifespan exécuté :", NETTOYE == ["ok"])
except BaseException as e:
    msg = str(e).splitlines()[0] if str(e) else ""
    subs = getattr(e, "exceptions", None)
    if subs: msg += " | " + "; ".join(f"{type(x).__name__}: {str(x)[:110]}" for x in subs)
    print("  arrêt : EXCEPTION", type(e).__name__, msg[:300]); print("  nettoyage du lifespan exécuté :", NETTOYE == ["ok"]); sys.exit(1)

# Témoin : lifespan SANS task group, nettoyage asynchrone, client annulé après 0,5 s (équivalent Ctrl-C).
import asyncio, logging, anyio, fastmcp
from contextlib import asynccontextmanager
from fastmcp import FastMCP, Client
logging.disable(logging.CRITICAL)
print("fastmcp", fastmcp.__version__, "| lifespan simple, annulation")
NETTOYE = []
@asynccontextmanager
async def lifespan(server):
    try:
        yield {}
    finally:
        await anyio.sleep(0.05); NETTOYE.append("ok")
mcp = FastMCP("lp", lifespan=lifespan)
@mcp.tool
def ping() -> str: return "pong"
async def main():
    with anyio.move_on_after(0.5):
        async with Client(mcp) as c:
            await c.call_tool("ping"); await anyio.sleep(10)
asyncio.run(main()); print("  nettoyage du lifespan exécuté :", NETTOYE == ["ok"])

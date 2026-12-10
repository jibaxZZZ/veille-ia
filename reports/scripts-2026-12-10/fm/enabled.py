# Outil déclaré avec le décorateur autonome fastmcp.tools.tool(enabled=False), ajouté par add_tool ;
# liste puis appel en mémoire.
import asyncio, fastmcp
from fastmcp import FastMCP, Client
from fastmcp.tools import tool
@tool(enabled=False)
def cache() -> str:
    return "OUTIL-DESACTIVE-EXECUTE"
mcp = FastMCP("s"); mcp.add_tool(cache)
async def main():
    async with Client(mcp) as c:
        print("fastmcp", fastmcp.__version__, "| outils listés:", [t.name for t in await c.list_tools()])
        try:
            r = await c.call_tool("cache", {}); print("appel:", r.content[0].text)
        except Exception as e:
            print("appel refusé:", type(e).__name__, str(e)[:150])
asyncio.run(main())

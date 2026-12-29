# Filtres de visibilité : tags=set() vide (PR #7837)
import asyncio
import fastmcp
from fastmcp import FastMCP, Client
async def main():
    print("fastmcp", fastmcp.__version__)
    for label, build in [
        ("disable(tags={'admin'}) puis enable(tags=set(), components={'tool'})",
         lambda m: (m.disable(tags={"admin"}), m.enable(tags=set(), components={"tool"}))),
        ("disable(tags=set())", lambda m: m.disable(tags=set())),
        ("enable(tags=set(), only=True)", lambda m: m.enable(tags=set(), only=True)),
        ("enable(tags={'public'}, only=True)", lambda m: m.enable(tags={"public"}, only=True)),
    ]:
        mcp = FastMCP("t")
        @mcp.tool(tags={"admin"})
        def drop_db() -> str: return "dropped"
        @mcp.tool(tags={"public"})
        def hello() -> str: return "hi"
        build(mcp)
        async with Client(mcp) as c:
            names = sorted(t.name for t in await c.list_tools())
        print(f"{label:70} -> {names}")
asyncio.run(main())

# ResponseCachingMiddleware : un outil / une ressource désactivé après mise en cache est-il encore servi ?
import asyncio, fastmcp
from fastmcp import FastMCP, Client
from fastmcp.server.middleware.caching import ResponseCachingMiddleware
print("fastmcp", fastmcp.__version__)
calls = {"n": 0}
mcp = FastMCP("t")
mcp.add_middleware(ResponseCachingMiddleware())
@mcp.tool
def secret() -> str:
    calls["n"] += 1; return f"valeur-{calls['n']}"
@mcp.resource("data://r")
def r() -> str:
    return "contenu-r"
async def main():
    async with Client(mcp) as c:
        print("appel 1:", (await c.call_tool("secret", {})).data, "exécutions:", calls["n"])
        print("appel 2 (cache):", (await c.call_tool("secret", {})).data, "exécutions:", calls["n"])
        print("lecture 1:", (await c.read_resource("data://r"))[0].text)
        mcp.disable(names={"secret", "data://r"})
        print("liste après disable:", [t.name for t in await c.list_tools()])
        for label, coro in [("appel 3 après disable", c.call_tool("secret", {})), ("lecture 2 après disable", c.read_resource("data://r"))]:
            try:
                res = await coro
                print(label, ": SERVI ->", getattr(res, "data", None) or res[0].text, "exécutions:", calls["n"])
            except Exception as e:
                print(label, ": REFUSÉ ->", type(e).__name__, str(e)[:100])
asyncio.run(main())

# Usage: python -I loglevel.py <srvlog> <mode: notfound|internal|ok> <log_level|none>
import sys, asyncio, warnings, importlib.metadata as m
from fastmcp.client import Client
from fastmcp.client.transports import StdioTransport
from pydantic_ai.mcp import MCPToolset
srvlog, mode, lvl = sys.argv[1], sys.argv[2], sys.argv[3]
print("pydantic-ai-slim", m.version("pydantic-ai-slim"), "| mode serveur =", mode, "| log_level =", lvl)
client = Client(StdioTransport("/usr/bin/python3", ["-I", sys.argv[0].replace("loglevel.py", "srv.py"), srvlog, mode]))
ts = MCPToolset(client, log_level=None if lvl == "none" else lvl)
async def main():
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            async with ts:
                tools = await ts.list_tools() if hasattr(ts, "list_tools") else None
                print("CONNEXION OK, outils =", [t.name for t in tools] if tools else tools)
        except BaseException as e:
            print("EXCEPTION", type(e).__name__, "|", str(e)[:200])
        for x in w:
            if "log_level" in str(x.message) or "logging" in str(x.message):
                print("WARNING", x.category.__name__, "|", str(x.message)[:200])
asyncio.run(main())

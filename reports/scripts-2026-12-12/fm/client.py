# usage: python client.py <url> ; quickstart client FastMCP : list_tools + call_tool ping.
import asyncio, sys
from fastmcp import Client
async def main():
    async with Client(sys.argv[1]) as c:
        print("outils:", [t.name for t in await c.list_tools()]); print("ping ->", (await c.call_tool("ping", {})).data)
asyncio.run(main())

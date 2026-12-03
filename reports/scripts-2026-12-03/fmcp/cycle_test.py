# usage: python -I cycle_test.py
# A monte B, puis B tente de monter A (cycle). Quickstart : un outil dans B, listé et appelé via A.
# Puis : le cycle est-il refusé ? Sinon, list_tools sur A boucle-t-il ? (délai de garde 10 s)
import asyncio, sys, fastmcp
from fastmcp import FastMCP, Client
print("fastmcp", fastmcp.__version__)
A, B = FastMCP("A"), FastMCP("B")
@B.tool
def hello(name: str) -> str: return f"bonjour {name}"
A.mount(B, "b")
async def lst(srv, label):
    try:
        async with Client(srv) as c:
            tools = await asyncio.wait_for(c.list_tools(), 10)
            print(f"  {label}: list_tools -> {[t.name for t in tools]}")
            if any(t.name == "b_hello" for t in tools):
                r = await asyncio.wait_for(c.call_tool("b_hello", {"name": "Jibaxe"}), 10); print(f"  {label}: call b_hello -> {r.data!r}")
    except asyncio.TimeoutError: print(f"  {label}: DÉLAI DÉPASSÉ (10 s)")
    except RecursionError as e: print(f"  {label}: RecursionError")
    except Exception as e: print(f"  {label}: {type(e).__name__}: {str(e)[:150]}")
asyncio.run(lst(A, "avant cycle, A"))
try:
    B.mount(A, "a"); print("B.mount(A) : ACCEPTÉ")
except ValueError as e: print("B.mount(A) : ValueError :", str(e)[:200])
asyncio.run(lst(A, "après tentative, A")); asyncio.run(lst(B, "après tentative, B"))
# auto-montage direct
try: A.mount(A, "self"); print("A.mount(A) : ACCEPTÉ")
except ValueError as e: print("A.mount(A) : ValueError :", str(e)[:200])

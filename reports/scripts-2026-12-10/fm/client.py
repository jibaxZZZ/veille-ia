# Appelle whoami via le proxy avec le jeton client donné (ou aucun) et affiche ce que le backend a reçu.
import sys, asyncio
from fastmcp import Client
async def main(url, tok):
    try:
        async with Client(url, auth=tok or None) as c:
            r = await c.call_tool("whoami", {})
            print("backend a recu Authorization =", r.content[0].text)
    except Exception as e:
        print("client erreur:", type(e).__name__, str(e)[:200])
asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""))

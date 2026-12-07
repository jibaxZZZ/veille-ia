# usage: stream_test.py <port> <mode> <async|sync> <timeout: nombre|none|absent>
# Streame une réponse ChatAnthropic depuis le faux serveur, max_retries=0, affiche durée et issue.
import sys, time, asyncio, logging
logging.basicConfig(level=logging.WARNING, format="LOG %(levelname)s %(name)s: %(message)s")
import langchain_anthropic
from langchain_anthropic import ChatAnthropic
port, mode, kind, to = sys.argv[1:5]
kw = {}
if to != "absent": kw["stream_chunk_timeout"] = None if to == "none" else float(to)
try:
    m = ChatAnthropic(model="claude-test", api_key="fausse-cle-test", base_url=f"http://127.0.0.1:{port}/{mode}", max_retries=0, **kw)
except Exception as e:
    print("construction:", type(e).__name__, str(e)[:200]); sys.exit(0)
print("langchain_anthropic", langchain_anthropic.__version__, "stream_chunk_timeout =", getattr(m, "stream_chunk_timeout", "attribut absent"))
t0 = time.monotonic(); text = ""
try:
    if kind == "async":
        async def go():
            s = ""
            async for c in m.astream("bonjour"): s += c.text if hasattr(c, "text") and isinstance(c.text, str) else str(c.content)
            return s
        text = asyncio.run(go())
    else:
        for c in m.stream("bonjour"): text += str(c.content)
    print(f"OK apres {time.monotonic()-t0:.1f}s texte={text!r}")
except Exception as e:
    print(f"ERREUR apres {time.monotonic()-t0:.1f}s: {type(e).__module__}.{type(e).__name__}: {str(e)[:200]}")

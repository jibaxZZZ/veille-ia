"""usage: python msgs_api.py <port> <reqs.jsonl> ; système blanc via l'interface /v1/messages de litellm (async ; annoncé comme non corrigé)."""
import sys, json, asyncio, importlib.metadata as md, litellm
port, reqs = sys.argv[1], sys.argv[2]
open(reqs, "w").close()
async def main():
    try:
        await litellm.anthropic.messages.acreate(model="anthropic/claude-opus-5-6", api_base=f"http://127.0.0.1:{port}", api_key="fake-key", max_tokens=100,
                                                 system=" ", messages=[{"role": "user", "content": "salut"}]); return "200"
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[-90:]}"
res = asyncio.run(main())
sent = [json.loads(l) for l in open(reqs)]
print(md.version("litellm"), "anthropic.messages.acreate system ' ' ->", res, "| requêtes:", len(sent), "| system envoyé:", repr(sent[-1].get("system")) if sent else "-")

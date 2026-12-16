# usage: python -I oapi.py [slashes]  — outil OpenAPI vers un faux backend httpx (MockTransport), on consigne l'URL envoyée.
import asyncio, sys, json, httpx2 as httpx, fastmcp
import logging; logging.disable(logging.CRITICAL)  # masque les tracebacks du serveur
from fastmcp import FastMCP, Client
spec = {"openapi": "3.0.3", "info": {"title": "t", "version": "1"}, "servers": [{"url": "http://backend.local"}],
 "paths": {
  "/projects/{pid}/files": {"get": {"operationId": "get_files", "parameters": [{"name": "pid", "in": "path", "required": True, "schema": {"type": "string"}}],
     "responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {"type": "object"}}}}}}},
  "/search": {"get": {"operationId": "search", "parameters": [
     {"name": "filter", "in": "query", "style": "form", "explode": True, "schema": {"type": "object", "properties": {"color": {"type": "string"}}, "additionalProperties": False}},
     {"name": "limit", "in": "query", "schema": {"type": "integer"}}],
     "responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {"type": "object"}}}}}}},
  "/search2": {"get": {"operationId": "search_open", "parameters": [
     {"name": "filter", "in": "query", "style": "form", "explode": True, "schema": {"type": "object", "properties": {"color": {"type": "string"}}}},
     {"name": "limit", "in": "query", "schema": {"type": "integer"}}],
     "responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {"type": "object"}}}}}}}}}
sent = []
def handler(req):
    sent.append(str(req.url)); return httpx.Response(200, json={"ok": True})
async def main():
    kw = {"allow_path_slashes": True} if "slashes" in sys.argv else {}
    http = httpx.AsyncClient(base_url="http://backend.local", transport=httpx.MockTransport(handler), params={"tenant": "pinned"})
    try:
        mcp = FastMCP.from_openapi(openapi_spec=spec, client=http, **kw)
    except TypeError as e:
        print("from_openapi refuse les options", kw, "->", e); return
    print("fastmcp", fastmcp.__version__, "| options", kw)
    cases = [("get_files", {"pid": "42"}), ("get_files", {"pid": "group/sub/proj"}), ("get_files", {"pid": "a%2Fb"}), ("get_files", {"pid": "../admin"}),
             ("search", {"filter": {"color": "red"}}), ("search", {"filter": {"color": "red", "extra": "x"}}),
             ("search", {"filter": {"color": "red", "limit": "9999"}}), ("search", {"filter": {"tenant": "evil"}}),
             ("search_open", {"filter": {"color": "red", "extra": "x"}}), ("search_open", {"filter": {"limit": "9999"}, "limit": 5}), ("search_open", {"filter": {"tenant": "evil"}})]
    async with Client(mcp) as c:
        for name, args in cases:
            n = len(sent)
            try:
                r = await c.call_tool(name, args, raise_on_error=False)
                txt = (r.content[0].text if r.content else "")[:110].replace("\n", " ")
                status = f"is_error={r.is_error} {txt!r}"
            except Exception as e:
                status = f"EXCEPTION {type(e).__name__}: {str(e)[:110]!r}"
            print(f"{name} {json.dumps(args)} -> {status} | URL backend: {sent[n:] or 'aucune requete'}")
asyncio.run(main())

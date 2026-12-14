# Usage: python -I finish.py <scenario>
# scenarios: trunc_stream, trunc_astream, trunc_invoke_streaming, full_stream, trunc_optout, trunc_baseurl
import sys, json, asyncio, httpx2 as httpx
from langchain_anthropic import ChatAnthropic
import importlib.metadata as m
scen = sys.argv[1]
calls = {"n": 0, "urls": []}
def sse(ev, data): return f"event: {ev}\ndata: {json.dumps(data)}\n\n"
def body(full):
    s = sse("message_start", {"type":"message_start","message":{"id":"msg_1","type":"message","role":"assistant","model":"claude-x","content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":5,"output_tokens":1}}})
    s += sse("content_block_start", {"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}})
    s += sse("content_block_delta", {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"Reponse partiel"}})
    if full:
        s += sse("content_block_delta", {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"le complete."}})
        s += sse("content_block_stop", {"type":"content_block_stop","index":0})
        s += sse("message_delta", {"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":None},"usage":{"output_tokens":7}})
        s += sse("message_stop", {"type":"message_stop"})
    return s.encode()
FULL = scen.startswith("full")
def handler(req):
    calls["n"] += 1; calls["urls"].append(str(req.url))
    return httpx.Response(200, headers={"content-type":"text/event-stream"}, content=body(FULL))
kw = dict(model="claude-x", api_key="fausse-cle-test", max_retries=0,
          http_client=httpx.Client(transport=httpx.MockTransport(handler)),
          http_async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
if scen == "trunc_optout": kw["require_finish_signal"] = False
if scen == "trunc_baseurl": kw["base_url"] = "https://passerelle.example.test"
if scen == "trunc_invoke_streaming": kw["streaming"] = True
print("langchain-anthropic", m.version("langchain-anthropic"), "| scenario", scen)
try:
    llm = ChatAnthropic(**kw)
except Exception as e:
    print("CONSTRUCTION:", type(e).__name__, str(e)[:200]); sys.exit(0)
try:
    if scen == "trunc_astream":
        async def go():
            return [c async for c in llm.astream("salut")]
        chunks = asyncio.run(go())
        text = "".join(c.text for c in chunks)
        print("RESULT text=", repr(text))
    elif scen == "trunc_invoke_streaming":
        r = llm.invoke("salut")
        print("RESULT text=", repr(r.text), "stop_reason=", r.response_metadata.get("stop_reason"))
    else:
        chunks = list(llm.stream("salut"))
        text = "".join(c.text for c in chunks)
        last = chunks[-1].response_metadata if chunks else {}
        print("RESULT text=", repr(text), "stop_reason=", (sum(chunks[1:], chunks[0]).response_metadata.get("stop_reason") if chunks else None))
except Exception as e:
    mro = [c.__name__ for c in type(e).__mro__][:5]
    print("EXCEPTION", type(e).__module__ + "." + type(e).__name__, "mro=", mro, "|", str(e)[:200])
print("requetes HTTP =", calls["n"], "hote =", calls["urls"][0].split("/")[2] if calls["urls"] else None)

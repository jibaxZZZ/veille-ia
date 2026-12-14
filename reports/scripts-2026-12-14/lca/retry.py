# Usage: python -I retry.py  -> 1er flux coupe, 2e complet ; llm.with_retry(stop_after_attempt=2)
import sys, json, httpx2 as httpx
import importlib.metadata as m
from langchain_anthropic import ChatAnthropic
n = {"c": 0}
def sse(ev, d): return f"event: {ev}\ndata: {json.dumps(d)}\n\n"
def body(full):
    s = sse("message_start", {"type":"message_start","message":{"id":"msg_1","type":"message","role":"assistant","model":"claude-x","content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":5,"output_tokens":1}}})
    s += sse("content_block_start", {"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}})
    s += sse("content_block_delta", {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"essai%d" % n["c"]}})
    if full:
        s += sse("content_block_stop", {"type":"content_block_stop","index":0})
        s += sse("message_delta", {"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":None},"usage":{"output_tokens":2}})
        s += sse("message_stop", {"type":"message_stop"})
    return s.encode()
def h(req):
    n["c"] += 1
    return httpx.Response(200, headers={"content-type":"text/event-stream"}, content=body(n["c"] >= 2))
llm = ChatAnthropic(model="claude-x", api_key="fausse-cle-test", max_retries=0, streaming=True,
                    http_client=httpx.Client(transport=httpx.MockTransport(h)))
print("langchain-anthropic", m.version("langchain-anthropic"))
r = llm.with_retry(stop_after_attempt=2).invoke("salut")
print("RESULT text=", repr(r.text), "| requetes HTTP =", n["c"])

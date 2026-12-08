# usage: python -I drop_raw_test.py <port> <coupe|coupe-sse> <streaming|raw-stream>
# streaming : with_streaming_response.create(...) puis .read() ; raw-stream : with_raw_response.create(stream=True) puis http_response.read().
import sys, anthropic, urllib.request
port, cas, mode = sys.argv[1:4]
c = anthropic.Anthropic(base_url=f"http://127.0.0.1:{port}", api_key="fausse-cle-test", max_retries=2, default_headers={"x-cas": cas})
before = int(urllib.request.urlopen(f"http://127.0.0.1:{port}/count").read())
kw = dict(model="claude-opus-4-8", max_tokens=5, messages=[{"role":"user","content":"x"}])
try:
    if mode == "streaming":
        with c.messages.with_streaming_response.create(**kw, stream=(cas == "coupe-sse")) as r: data = r.read()
    else:
        r = c.messages.with_raw_response.create(**kw, stream=True); data = r.http_response.read()
    print("lu sans erreur:", len(data), "octets")
except Exception as e:
    print("exception:", type(e).__module__ + "." + type(e).__name__, "| APIConnectionError:", isinstance(e, anthropic.APIConnectionError), "| message:", str(e)[:140])
print("anthropic", anthropic.__version__, "| requetes recues:", int(urllib.request.urlopen(f"http://127.0.0.1:{port}/count").read()) - before)

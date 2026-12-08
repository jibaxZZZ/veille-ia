# usage: python -I drop_test.py <port> <coupe|coupe-sse> ; une requête, max_retries=2, affiche l'exception levée et le nb de requêtes reçues.
import sys, anthropic, urllib.request
port, cas = sys.argv[1], sys.argv[2]
c = anthropic.Anthropic(base_url=f"http://127.0.0.1:{port}", api_key="fausse-cle-test", max_retries=2, default_headers={"x-cas": cas})
before = int(urllib.request.urlopen(f"http://127.0.0.1:{port}/count").read())
try:
    if cas == "coupe":
        r = c.messages.create(model="claude-opus-4-8", max_tokens=5, messages=[{"role":"user","content":"x"}]); print("retour:", r)
    else:
        with c.messages.stream(model="claude-opus-4-8", max_tokens=5, messages=[{"role":"user","content":"x"}]) as s:
            for t in s.text_stream: print("texte recu:", t)
        print("flux termine sans erreur")
except Exception as e:
    print("exception:", type(e).__module__ + "." + type(e).__name__, "| APIConnectionError:", isinstance(e, anthropic.APIConnectionError), "| message:", str(e)[:150])
    print("cause:", type(e.__cause__).__name__ if e.__cause__ else None)
print("anthropic", anthropic.__version__, "| requetes recues:", int(urllib.request.urlopen(f"http://127.0.0.1:{port}/count").read()) - before)

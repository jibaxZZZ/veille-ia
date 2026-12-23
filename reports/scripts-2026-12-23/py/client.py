# usage: client.py <cas> ; vise http://127.0.0.1:18991
import sys, anthropic
print("anthropic", anthropic.__version__)
cas = sys.argv[1]
try:
    from anthropic import BetaAutoResumeMiddleware
except ImportError as e:
    print("ImportError:", e); BetaAutoResumeMiddleware = None
def client(**kw):
    mw = [BetaAutoResumeMiddleware(**kw)] if BetaAutoResumeMiddleware and kw else []
    return anthropic.Anthropic(base_url="http://127.0.0.1:18991", api_key="fausse-cle-test", max_retries=1, middleware=mw)
P = dict(model="claude-opus-5-6", max_tokens=5, messages=[{"role": "user", "content": "dis bonjour"}])
def show(m):
    print("content=", [b.text for b in m.content], "stop_reason=", m.stop_reason,
          "stop_details.type=", getattr(m.stop_details, "type", None), "usage.output_tokens=", m.usage.output_tokens,
          "iterations=", len(getattr(m.usage, "iterations", None) or []))
if cas == "brut":            # sans middleware : resumption activée à la main
    m = client().beta.messages.create(**P, resumption={"type": "enabled"}, betas=["resumption-2026-10-08"]); show(m)
    print("type(stop_details)=", type(m.stop_details).__name__, "resumption=", m.stop_details.resumption)
elif cas == "auto":
    show(client(max_resumes=3).beta.messages.create(**P))
elif cas == "max1":
    show(client(max_resumes=1).beta.messages.create(**P))
elif cas == "off":
    show(client(max_resumes=3).beta.messages.create(**P, resumption={"type": "disabled"}))
elif cas == "nonbeta":
    show(client(max_resumes=3).messages.create(**P))
elif cas == "should":
    seen = []
    def sr(ctx): seen.append((ctx.message.stop_reason, dict(ctx.resumes_taken), ctx.request_id)); return len(seen) < 2
    show(client(should_resume=sr).beta.messages.create(**P)); print("should_resume vu:", seen)
elif cas == "stream":
    with client(max_resumes=3).beta.messages.stream(**P) as s:
        print("text_stream=", list(s.text_stream)); show(s.get_final_message())
elif cas == "fail":
    try: show(client(max_resumes=3).beta.messages.create(**P))
    except Exception as e: print("EXC", type(e).__name__, str(e)[:120])
elif cas == "noargs":
    try: BetaAutoResumeMiddleware()
    except Exception as e: print("EXC", type(e).__name__, e)

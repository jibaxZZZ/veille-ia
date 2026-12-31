# usage: python t.py <part> ; tests inspect-ai (quickstart, symlink, grouped, auth)
import sys, os, json, threading, tempfile, asyncio
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.metadata as m
part = sys.argv[1]
print("inspect-ai", m.version("inspect-ai"))
from inspect_ai import Task, eval
from inspect_ai.dataset import Sample
from inspect_ai.solver import generate
from inspect_ai.scorer import match, accuracy

def task(**kw):
    return Task(dataset=[Sample(input="Say hi", target="Default output from mockllm/model", metadata={"cat": c}) for c in ("a", "b")],
                solver=generate(), scorer=match(location="any"), **kw)

d = tempfile.mkdtemp(prefix="ins-", dir=".")
if part == "quick":
    log = eval(task(), model="mockllm/model", epochs=2, log_dir=d, display="none")[0]
    if log.results is None: print("status", log.status, "error", (log.error.message[:300] if log.error else None)); sys.exit(1)
    print("status", log.status, "samples", len(log.samples), "metrics", {k: v.value for s in log.results.scores for k, v in s.metrics.items()})
elif part == "symlink":
    from inspect_ai.log import write_eval_log, read_eval_log
    log = eval(task(), model="mockllm/model", log_dir=d, display="none")[0]
    for ext in ("json", "eval"):
        canary = os.path.join(d, f"canary-{ext}.txt"); open(canary, "w").write("CANARY\n")
        link = os.path.join(d, f"linked.{ext}"); os.symlink(os.path.basename(canary), link)
        try:
            write_eval_log(log, link); r = "written"
        except Exception as e:
            r = f"{type(e).__name__}: {str(e)[:160]}"
        c = open(canary, "rb").read()
        print(ext, "->", r, "| islink", os.path.islink(link), "| canary", "intact" if c == b"CANARY\n" else f"OVERWRITTEN ({len(c)} bytes)")
    # regular file still OK
    write_eval_log(log, os.path.join(d, "plain.json")); print("plain.json ok, samples", len(read_eval_log(os.path.join(d, "plain.json")).samples))
elif part == "grouped":
    from inspect_ai.scorer import grouped, metric, Metric
    try:
        from inspect_ai.scorer import frequency
    except ImportError as e:
        frequency = None; print("frequency import:", e)
    @metric(scores="unreduced")
    def unred() -> Metric:
        def f(scores): return float(len(scores))
        return f
    @metric
    def red() -> Metric:
        def f(scores): return float(len(scores))
        return f
    for name, mk in (("frequency", frequency), ("unred", unred), ("red", red)):
        if mk is None: continue
        try:
            g = grouped(mk(), "cat"); print(name, "grouped() call -> ok")
        except Exception as e:
            print(name, "grouped() call ->", type(e).__name__, str(e)[:150]); continue
        try:
            log = eval(task(metrics=[g]), model="mockllm/model", epochs=3, log_dir=d, display="none")[0]
            print(name, "eval ->", log.status, {k: v.value for s in log.results.scores for k, v in s.metrics.items()} if log.results else str(log.error.message)[:150] if log.error else None)
        except Exception as e:
            print(name, "eval ->", type(e).__name__, str(e)[:150])
elif part == "auth":
    seen = []
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length", 0)))
            seen.append({"x-api-key": self.headers.get("x-api-key"), "authorization": self.headers.get("authorization")})
            body = json.dumps({"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                               "content": [{"type": "text", "text": "hi"}], "stop_reason": "end_turn", "stop_sequence": None,
                               "usage": {"input_tokens": 3, "output_tokens": 1}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(body))); self.end_headers(); self.wfile.write(body)
    srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    # fake credentials only, set by this script; real ones are removed without being read
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL"): os.environ.pop(k, None)
    from inspect_ai.model import get_model, GenerateConfig
    for case, env, kw in (("explicit key + env token", {"ANTHROPIC_AUTH_TOKEN": "FAKE-ENV-TOKEN"}, {"api_key": "FAKE-EXPLICIT-KEY"}),
                          ("env token only", {"ANTHROPIC_AUTH_TOKEN": "FAKE-ENV-TOKEN"}, {}),
                          ("env key + env token", {"ANTHROPIC_AUTH_TOKEN": "FAKE-ENV-TOKEN", "ANTHROPIC_API_KEY": "FAKE-ENV-KEY"}, {}),
                          ("explicit key only", {}, {"api_key": "FAKE-EXPLICIT-KEY"})):
        for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"): os.environ.pop(k, None)
        os.environ.update(env); seen.clear()
        try:
            out = asyncio.run(get_model("anthropic/claude-opus-5-6", base_url=base, memoize=False, config=GenerateConfig(max_retries=0, timeout=20), **kw).generate("hi"))
            r = out.completion
        except Exception as e:
            r = f"{type(e).__name__}: {str(e)[:120]}"
        print(f"{case:26} -> {r!r:6} headers {seen[-1] if seen else None}")

# usage: python lf.py ; ChatAnthropic -> faux serveur Anthropic ; Langfuse -> faux collecteur OTLP ; affiche usage_details exporté
import os, json, threading, time, gzip
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.metadata as m
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
print("langfuse", m.version("langfuse"), "langchain-anthropic", m.version("langchain-anthropic"))
CASES = {
 "tiers = agrégat (2048+952=3000)": {"cache_creation_input_tokens": 3000, "cache_creation": {"ephemeral_5m_input_tokens": 2048, "ephemeral_1h_input_tokens": 952}},
 "agrégat > tiers (3100 vs 3000)": {"cache_creation_input_tokens": 3100, "cache_creation": {"ephemeral_5m_input_tokens": 2048, "ephemeral_1h_input_tokens": 952}},
 "sans objet imbriqué (3000)":     {"cache_creation_input_tokens": 3000},
}
cur = {}
spans = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length", 0)))
        if self.path.endswith("/v1/messages"):
            u = {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 500, **cur}
            body = json.dumps({"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn", "stop_sequence": None, "usage": u}).encode()
            ct = "application/json"
        else:
            req = ExportTraceServiceRequest(); req.ParseFromString(gzip.decompress(raw) if self.headers.get('content-encoding') == 'gzip' else raw)
            for rs in req.resource_spans:
                for ss in rs.scope_spans:
                    for sp in ss.spans:
                        for a in sp.attributes:
                            if a.key == "langfuse.observation.usage_details": spans.append(json.loads(a.value.string_value))
            body = b""; ct = "application/x-protobuf"
        self.send_response(200); self.send_header("content-type", ct); self.send_header("content-length", str(len(body))); self.end_headers(); self.wfile.write(body)
srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"
for k in [k for k in list(os.environ) if k.startswith(("LANGFUSE_", "ANTHROPIC_"))]: os.environ.pop(k)
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from langchain_anthropic import ChatAnthropic
lf = Langfuse(public_key="FAKE-PUBLIC", secret_key="FAKE-SECRET", host=base, tracing_enabled=True)
llm = ChatAnthropic(model="claude-opus-5-6", base_url=base, api_key="FAKE-KEY", max_retries=0)
for name, extra in CASES.items():
    cur.clear(); cur.update(extra); spans.clear()
    msg = llm.invoke("hi", config={"callbacks": [CallbackHandler()]})
    lf.flush(); time.sleep(0.5)
    ud = spans[-1] if spans else None
    cw = {k: v for k, v in (ud or {}).items() if "creation" in k}
    print(f"{name}\n   usage_metadata LC: {msg.usage_metadata.get('input_token_details')}\n   usage_details Langfuse: {ud}\n   écritures cache comptées: {sum(cw.values())} ({cw})")

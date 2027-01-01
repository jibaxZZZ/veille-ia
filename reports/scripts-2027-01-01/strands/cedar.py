"""strands : CedarAuthorization(namespace=...) (#7243), appelé directement via before_tool_call
avec un faux événement (aucun modèle). Politique namespacée : seul MyApp::Action::"read_file" est permis.
Usage : python -I cedar.py
"""
import importlib.metadata as m
from types import SimpleNamespace
from strands.vended_interventions.cedar.cedar_authorization import CedarAuthorization

NS_POLICY = 'permit(principal, action == MyApp::Action::"read_file", resource);'
PLAIN_POLICY = 'permit(principal, action == Action::"read_file", resource);'

class St(dict):
    def set(self, k, v): self[k] = v

class Ag:  # faux agent : seul agent.state (get/set) est utilisé par le compteur d'appels
    def __init__(self): self.state = St()

def decide(h, tool):
    ev = SimpleNamespace(invocation_state={}, tool_use={"name": tool, "toolUseId": "t", "input": {}}, agent=Ag())
    d = h.before_tool_call(ev)
    return type(d).__name__ + (f"({d.reason[:90]})" if getattr(d, "reason", None) else "")

print("strands-agents", m.version("strands-agents"))
for label, policy, kw in [
    ("politique namespacée, namespace='MyApp'", NS_POLICY, {"namespace": "MyApp"}),
    ("politique namespacée, sans namespace", NS_POLICY, {}),
    ("politique simple, namespace='MyApp'", PLAIN_POLICY, {"namespace": "MyApp"}),
    ("politique simple, sans namespace", PLAIN_POLICY, {}),
    ("namespace imbriqué 'MyApp::Agent'", NS_POLICY, {"namespace": "MyApp::Agent"}),
    ("namespace ''", PLAIN_POLICY, {"namespace": ""}),
]:
    try:
        h = CedarAuthorization(policies=policy, **kw)
    except Exception as e:
        print(f"{label}: construction -> {type(e).__name__}: {str(e)[:110]}"); continue
    print(f"{label}: principal={h._principal} | read_file -> {decide(h, 'read_file')} | delete_file -> {decide(h, 'delete_file')}")

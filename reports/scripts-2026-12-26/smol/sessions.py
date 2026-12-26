"""usage: python sessions.py <port> ; lance GradioUI(agent) en local, 2 sessions gradio_client, A pose une variable, B la lit."""
import sys, threading, time
sys.path.insert(0, sys.argv[2])
import importlib.metadata as md
from smolagents import CodeAgent, GradioUI
from fake import Fake, SEEN
from gradio_client import Client
port = int(sys.argv[1])
agent = CodeAgent(tools=[], model=Fake(model_id="fake"), max_steps=2, verbosity_level=0)
ui = GradioUI(agent)
app = ui.create_app()
app.launch(prevent_thread_lock=True, server_port=port, quiet=True, share=False)
time.sleep(1)
def ask(c, msg):
    r = c.predict(msg, api_name="/_stream_response")
    return str(r)[-120:]
a = Client(f"http://127.0.0.1:{port}/", verbose=False)
b = Client(f"http://127.0.0.1:{port}/", verbose=False)
print("smolagents", md.version("smolagents"))
print("A SET ->", ask(a, "SET secret"))
print("B GET ->", ask(b, "GET secret"))
print("A GET ->", ask(a, "GET secret"))
print("XYZ vu par le modèle à l'appel de B :", "XYZ" in SEEN[1], "| mémoire de B contient 'SET secret' :", "SET secret" in SEEN[1])
print("agent d'origine : étapes en mémoire =", len(agent.memory.steps), "| variable 'secret' dans l'exécuteur d'origine :", "secret" in agent.python_executor.state)
app.close()

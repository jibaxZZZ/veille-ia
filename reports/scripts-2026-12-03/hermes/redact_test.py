# usage: python -I redact_test.py
# Passe des chaînes contenant de faux secrets (hunter2Secret9, abc123…) et du code/prose dans les 4 fonctions
# de masquage de Hermes (agent.redact) ; affiche pour chaque cas : MASQUÉ / FUITE (secret visible), ou INTACT / ABÎMÉ (texte sans secret).
import agent.redact as r, inspect
from agent.redact import redact_sensitive_text, redact_terminal_output, redact_for_egress
print("module :", inspect.getfile(r))
fns = {"sensitive": lambda t: redact_sensitive_text(t, force=True),
       "file_read": lambda t: redact_sensitive_text(t, force=True, file_read=True),
       "terminal": lambda t: redact_terminal_output(t, "ps aux", force=True),
       "egress": lambda t: redact_for_egress(t)}
SECRETS = [  # (texte, faux secret attendu masqué)
    ("docker run --token abc123", "abc123"),
    ("args=a,-token hunter2Secret9", "hunter2Secret9"),
    ("x;-password=hunter2Secret9", "hunter2Secret9"),
    ("subprocess.run(['cmd','-token','hunter2Secret9'])", "hunter2Secret9"),
    ('["docker", "login", "-u", "me", "-p", "hunter2Secret9"]', "hunter2Secret9"),
    ("EXTRA_ARGS=--password=hunter2Secret9", "hunter2Secret9"),
    ("args=(--password hunter2Secret9)", "hunter2Secret9"),
    ("gcloud x --args=a,--password hunter2Secret9", "hunter2Secret9"),
    ("run(a)--token=hunter2Secret9", "hunter2Secret9"),
    # cas limite ajouté (hors tests du dépôt) : flag d'API dans une liste YAML
    ("args: [--api-key, hunter2Secret9]", "hunter2Secret9"),
]
CLEAN = [  # texte sans secret : doit rester identique
    'print("a)-token bcd")',
    '{"msg": "done)-token abc"}',
    "template `${n}-token budget`",
    'arg("--token", "Service-account token to store in .env")',
    '("python", ["--token", "-c", "print(1)"])',
    # cas limite ajouté : prose française
    "Le modèle a une fenêtre de (200k)-token context.",
]
tot = {"fuite": 0, "abime": 0}
for t, s in SECRETS:
    res = {k: ("MASQUÉ" if s not in f(t) else "FUITE") for k, f in fns.items()}
    tot["fuite"] += sum(v == "FUITE" for v in res.values())
    print("SECRET", repr(t)[:60].ljust(60), " ".join(f"{k}={v}" for k, v in res.items()))
for t in CLEAN:
    outs = {k: f(t) for k, f in fns.items()}
    res = {k: ("INTACT" if o == t else "ABÎMÉ") for k, o in outs.items()}
    tot["abime"] += sum(v == "ABÎMÉ" for v in res.values())
    ex = next((o for o in outs.values() if o != t), "")
    print("PROPRE", repr(t)[:60].ljust(60), " ".join(f"{k}={v}" for k, v in res.items()), ("-> " + ex[:60]) if ex else "")
print(f"TOTAL fuites={tot['fuite']}/{4*len(SECRETS)}  textes abîmés={tot['abime']}/{4*len(CLEAN)}")

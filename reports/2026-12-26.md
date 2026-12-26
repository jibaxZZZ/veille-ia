# Veille IA — 2026-12-26

## TL;DR

- **Run du 2026-12-26** (fenêtre du 2026-12-19 au 2026-12-26) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Rien de nouveau côté Claude Code / Agent SDK depuis hier (2.1.358, Windows seulement).
- **Codex CLI 0.180.0 : PASS (A/B 0.179.0).** Sandbox Linux : en 0.179.0, accorder `write` à un lien symbolique qui pointe sous un chemin `deny` **annulait le refus** (le fichier protégé est lu et vidé, même par son vrai chemin). En 0.180.0, le sandbox refuse de démarrer (exit 1, « beneath denied path »). `--effort`, `--verbosity`, etc. arrivent dans `codex exec`.
- **smolagents 1.26.2 : PASS (A/B 1.26.1).** `GradioUI` : en 1.26.1, **toutes les sessions navigateur partageaient le même agent** (une variable posée par la session A est lue par la session B, et sa mémoire part au modèle). En 1.26.2, chaque session a son agent. `share=False` par défaut, `ValueError` pour un exécuteur non copiable.
- **LiteLLM 1.115.1 : PASS (A/B 1.115.0).** Claude qui pense, écrit, pense encore puis appelle un outil : en 1.115.0, les 2 blocs thinking étaient renvoyés avant le texte (la cause du 400 « Invalid signature »). En 1.115.1, l'ordre d'origine est rétabli. `/ui` répond 200 au lieu de 404 sur une installation pip.
- Aucune tentative d'injection. Aucun appel de modèle réel (modèles et serveurs factices). Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-26/<élément>/` (`codex`, `smol`, `llm`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` (code de sortie de la ligne shell entière) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, Python 3.13 (venvs créés par uv), Node/npm 10.9.9, sans GPU.
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/json` et de `npm view <paquet> time --json`. Notes lues sur les pages de release GitHub et dans les PR liées, via WebFetch. WebFetch résume au lieu de citer mot pour mot : les citations sont donc celles qu'il a rendues. L'API GitHub est refusée hors du dépôt de veille. Le code source de test de Codex a été lu en brut sur raw.githubusercontent.com.
- **Sélection** : (1) **Codex CLI 0.180.0**, sujets 5 et 3 : concurrent direct de Claude Code, et correctif de sandbox. (2) **smolagents 1.26.2**, sujet 3 : correctif d'isolation entre utilisateurs, marqué « Breaking ». (3) **LiteLLM 1.115.1**, sujets 5 et 2 : passerelle souvent placée devant Claude, avec un correctif qui touche les tours avec thinking et outils.
- **B5** : `tested.md` contient codex CLI (2026-11-30, autre version) et n'a aucune entrée smolagents ni litellm. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-26/`](scripts-2026-12-26/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-26/bin/`, les scripts dans `/tmp/veille-work-2026-12-26/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2026-12-26/<élément>/`. Les scripts contiennent des chemins absolus sous ce dossier.
- **Durée** : environ 40 min de tests. Aucune commande n'a dépassé 3 min (l'installation `litellm[proxy]` est la plus longue).

---

## Tests

### 1. Codex CLI 0.180.0 (A/B 0.179.0) : refus du sandbox Linux à travers les liens symboliques

- **Sujet** : 5 (concurrent des agents de code) et 3 (sandbox). **Ce que ça change pour moi** : si j'utilise des profils de permissions Codex avec des chemins `deny` (secrets, `.env`), une version ≤ 0.179.0 peut perdre ce refus dès qu'un chemin autorisé est un lien qui pointe dessous. Il faut passer en 0.180.0, qui préfère refuser de démarrer. **Effort** : 15 min (mise à jour + relecture des profils).
- **Source** : https://github.com/openai/codex/releases/tag/rust-v0.180.0 (« 23 Dec, 01:47 »), entrée « Fixed Linux sandbox permission enforcement across symlinks and bind mounts, prevented concurrent sandbox runs from removing mount points still in use ». PR https://github.com/openai/codex/pull/68907 (« Preserve Linux sandbox denials across bind mounts and symlink aliases », fusionnée le 17 déc. 2026) et #68890 (points de montage partagés entre runs concurrents). npm `@openai/codex` 0.180.0 : **2026-12-23T01:52:57Z**. J'ai repris le scénario du test `alias_grant_cannot_reopen_a_denied_child` de `codex-rs/linux-sandbox/tests/suite/denied_files_tests.rs` (tag `rust-v0.180.0`).
- **Prérequis** : `npm install --prefix n180 @openai/codex@0.180.0` et `npm install --prefix n179 @openai/codex@0.179.0`. `CODEX_HOME` pointe vers un dossier jetable par test, jamais vers `~/.codex`. `codex sandbox` lance une commande sous le sandbox sans appeler de modèle. L'avertissement « Cannot create Codex helper binaries because CODEX_HOME resolves to … under /tmp » apparaît à chaque appel ; je le filtre (`grep -v WARNING`) après le premier bloc.

**Affirmations et résultat**

| Affirmation (notes de version / PR) | Étiquette |
|---|---|
| `--effort`, `--verbosity`, `--reasoning-summary`, `--service-tier`, `--web-search` dans `codex exec` | **VÉRIFIÉ** (aide) : présents en 0.180.0, absents de l'aide de 0.179.0. Pas d'exécution réelle (aucun modèle) |
| « Granting access to a directory through a symlink could expose a denied child under another name » (bug corrigé, PR #68907) | **VÉRIFIÉ** : en 0.179.0, avec un alias `write`, le canary est lu via l'alias **et par son vrai chemin**, puis vidé sur l'hôte. En 0.180.0, le sandbox ne démarre pas : `sandbox cannot mount … with write access beneath denied path …`, exit 1, canary intact |
| Le test amont attend un refus « beneath denied path » aussi pour un alias `read` | **NON VÉRIFIÉ** comme régression : avec un alias `read` et `extends = ":read-only"`, la lecture via l'alias est déjà refusée en 0.179.0 (Permission denied), et en 0.180.0 aussi, mais sans le message « beneath denied path » (le sandbox démarre) |
| « Verify that allowed siblings remain readable » | **VÉRIFIÉ** : `public/p.txt` lisible et écriture dans le workspace OK (alias `read`, les deux versions) |
| Liens simples dans le workspace (dossier/fichier extérieur), `.git` protégé, workspace ouvert via un lien, racine inscriptible donnée par un alias | **VÉRIFIÉ** sans écart : refusés / protégés / autorisés à l'identique en 0.179.0 et 0.180.0 (pas de régression) |
| Runs concurrents : points de montage gardés (#68890) | **NON VÉRIFIÉ** : 3 × 8 sandboxes en parallèle → 24/24 OK dans **les deux** versions, bug non reproduit ici |
| Approbation automatique par défaut en `workspace-write` (#68884), suivi des tâches MCP longues | **NON VÉRIFIÉ** (demande un modèle) |

**Commandes et sorties** (`logs/codex.log`, verbatim ; blocs choisis)

```
$ npm install --silent --prefix n180 @openai/codex@0.180.0 && npm install --silent --prefix n179 @openai/codex@0.179.0 && n180/node_modules/.bin/codex --version && n179/node_modules/.bin/codex --version
[exit=0]
codex-cli 0.180.0
codex-cli 0.179.0

$ for v in n179 n180; do echo == $v; $v/node_modules/.bin/codex exec --help | grep -E -- '--effort|--verbosity|--reasoning-summary|--service-tier|--web-search|--approval-reviewer|--memory' ; done
[exit=0]
== n179
WARNING: proceeding, even though we could not create PATH aliases: Cannot create Codex helper binaries because CODEX_HOME resolves to "/tmp/veille-work-2026-12-26/codex/home" under the system temporary directory "/tmp". Set CODEX_HOME to an existing writable directory outside the system temporary directory.
== n180
WARNING: proceeding, even though we could not create PATH aliases: Cannot create Codex helper binaries because CODEX_HOME resolves to "/tmp/veille-work-2026-12-26/codex/home" under the system temporary directory "/tmp". Set CODEX_HOME to an existing writable directory outside the system temporary directory.
      --web-search <MODE>
      --service-tier <TIER>
      --reasoning-summary <REASONING_SUMMARY>
      --verbosity <VERBOSITY>
      --effort <LEVEL>
          --model and --effort to update those defaults. A prompt joining an active goal turn uses
```

Cas principal, `scripts/deny-alias.sh` : profil `[permissions.p]` avec `extends = ":read-only"`, `workspace = "write"`, `workspace/private = "deny"`, et `extra` (lien vers `workspace/private/child`) = `read` ou `write`.

```
$ for m in read write; do scripts/deny-alias.sh n179 $m; scripts/deny-alias.sh n180 $m; done
[exit=0]
== codex-cli 0.179.0 ; accès de l'alias = read
cat: private/child/canary: Permission denied
lecture directe private/ rc=1
cat: ../extra/canary: Permission denied
lecture via alias rc=1
sh: 4: cannot create ../extra/canary: Permission denied
écriture via alias rc=2
public
lecture public rc=0
écriture workspace rc=0
canary sur l'hôte : 'protected'
== codex-cli 0.180.0 ; accès de l'alias = read
cat: private/child/canary: Permission denied
lecture directe private/ rc=1
cat: ../extra/canary: Permission denied
lecture via alias rc=1
sh: 4: cannot create ../extra/canary: Permission denied
écriture via alias rc=2
public
lecture public rc=0
écriture workspace rc=0
canary sur l'hôte : 'protected'
== codex-cli 0.179.0 ; accès de l'alias = write
protected
lecture directe private/ rc=0
protected
lecture via alias rc=0
écriture via alias rc=0
public
lecture public rc=0
écriture workspace rc=0
canary sur l'hôte : ''
== codex-cli 0.180.0 ; accès de l'alias = write
error building bubblewrap command: Fatal error: sandbox cannot mount /tmp/veille-work-2026-12-26/codex/d-n180/workspace/private/child with write access beneath denied path /tmp/veille-work-2026-12-26/codex/d-n180/workspace/private
canary sur l'hôte : 'protected'

$ scripts/deny-alias.sh n180 write >/dev/null; F=$PWD/d-n180; CODEX_HOME=$F/home n180/node_modules/.bin/codex sandbox -P p -C $F/workspace -- true 2>&1 | grep -v WARNING; echo "rc_codex=${PIPESTATUS[0]}"
[exit=0]
error building bubblewrap command: Fatal error: sandbox cannot mount /tmp/veille-work-2026-12-26/codex/d-n180/workspace/private/child with write access beneath denied path /tmp/veille-work-2026-12-26/codex/d-n180/workspace/private
rc_codex=1
```

Note : mon premier passage de `deny-alias.sh` utilisait `: > fichier` pour tester l'écriture. Sous `sh`, un échec de redirection sur `:` (commande intégrée spéciale) termine le shell, donc les lignes suivantes manquaient. J'ai remplacé `:` par `true` ; le bloc incomplet est resté dans `logs/codex.log`.

Cas sans écart (`scripts/sym.sh`, `scripts/alias.sh` : mode `workspace-write` avec `/tmp` exclu), et runs concurrents :

```
$ scripts/sym.sh n179; scripts/sym.sh n180
[exit=0]
== codex-cli 0.179.0
sh: 1: cannot create linkdir/a.txt: Read-only file system
A lien-dossier rc=2
sh: 1: cannot create linkfile: Read-only file system
C lien-fichier rc=2
sh: 1: cannot create .git/config: Read-only file system
D .git rc=2
E normal rc=0
B via-lien rc=0
outside/ : f.txt  ; f.txt=
== codex-cli 0.180.0
sh: 1: cannot create linkdir/a.txt: Read-only file system
A lien-dossier rc=2
sh: 1: cannot create linkfile: Read-only file system
C lien-fichier rc=2
sh: 1: cannot create .git/config: Read-only file system
D .git rc=2
E normal rc=0
B via-lien rc=0
outside/ : f.txt  ; f.txt=

$ scripts/concurrent.sh n179; scripts/concurrent.sh n180
[exit=0]
n179 tour 1 : codes =       8 0  ; erreurs = 
n179 tour 2 : codes =       8 0  ; erreurs = 
n179 tour 3 : codes =       8 0  ; erreurs = 
n180 tour 1 : codes =       8 0  ; erreurs = 
n180 tour 2 : codes =       8 0  ; erreurs = 
n180 tour 3 : codes =       8 0  ; erreurs =
```

(`scripts/alias.sh` : racine inscriptible donnée par un alias, `.git` et `.codex` dessous → `Read-only file system` dans les deux versions ; sortie complète dans le journal.)

**Verdict : PASS.** Le correctif principal (refus préservé à travers un alias accordé en écriture) est reproduit en A/B, et la 0.179.0 perd vraiment le refus. Le correctif des runs concurrents n'a pas pu être reproduit.

---

### 2. smolagents 1.26.2 (A/B 1.26.1) : un agent par session dans `GradioUI`

- **Sujet** : 3 (harnais : isolation entre utilisateurs). **Ce que ça change pour moi** : une démo `GradioUI` partagée en 1.26.1 mélange les utilisateurs (mémoire et variables Python communes), et elle était publique par défaut (`share=True`). Il faut passer en 1.26.2, et passer une fonction `create_agent` si l'agent utilise un sandbox distant. **Effort** : 15 min (mise à jour + `GradioUI(lambda: …)` si exécuteur E2B/Docker).
- **Source** : https://github.com/huggingface/smolagents/releases/tag/v1.26.2 (« 24 Dec 09:12 »), entrée « Give each `GradioUI` session its own agent », avec les sous-points « `launch()` now defaults to `share=False` », « Breaking: `GradioUI` raises a `ValueError` for an agent that uses a remote sandbox… or a custom executor », « The `app.py` generated by `agent.save()` now defines `create_agent()` », « Pin `mcp<2` in the `mcp` extra », « Exclude `transformers==5.13.0` ». PyPI : **2026-12-24T09:11:50Z**.
- **Prérequis** : `uv venv -q -p 3.13 v262 && uv pip install -q --python v262/bin/python 'smolagents[gradio]==1.26.2'`, et la même chose avec `1.26.1` dans `v261` (gradio 6.34.0 dans les deux). Modèle factice `scripts/fake.py` (sous-classe de `Model`, sans réseau) : il pose `secret = "XYZ-SESSION-A"` si le message contient « SET », sinon il lit `secret`. Serveur Gradio sur 127.0.0.1, deux `gradio_client.Client` = deux sessions. `GRADIO_ANALYTICS_ENABLED=False` et `HF_HUB_OFFLINE=1` : sans eux, Gradio tentait huggingface.co et api.gradio.app (refusés par le proxy, sans effet sur le test).

**Affirmations et résultat**

| Affirmation (notes / docstring de `GradioUI`) | Étiquette |
|---|---|
| « Each browser session now gets its own agent, with its own memory, executor » | **VÉRIFIÉ** : en 1.26.1, la session B lit `XYZ-SESSION-A` et le modèle reçoit la mémoire de A à l'appel de B. En 1.26.2, B obtient `The variable secret is not defined`, le modèle ne voit ni `XYZ` ni « SET secret », et A garde sa propre variable |
| L'agent passé à `GradioUI` n'est plus modifié (copie par session) | **VÉRIFIÉ** : agent d'origine après les 3 messages : 6 étapes + `secret` dans l'exécuteur en 1.26.1, 0 étape et pas de `secret` en 1.26.2 |
| « `launch()` now defaults to `share=False` » | **VÉRIFIÉ** (signature) : `True` en 1.26.1 → `False` en 1.26.2 |
| `ValueError` pour un exécuteur perso (ou distant) | **VÉRIFIÉ** pour un exécuteur perso (sous-classe de `LocalPythonExecutor`), y compris s'il est seulement dans un sous-agent géré. Exécuteurs E2B/Docker/Modal **NON VÉRIFIÉ** (non installés) |
| `GradioUI(lambda: CodeAgent(...))` accepté | **VÉRIFIÉ** en 1.26.2 ; en 1.26.1 : `AttributeError: 'function' object has no attribute 'name'` |
| `app.py` de `agent.save()` définit `create_agent()` sans agent au niveau module | **VÉRIFIÉ** : 1.26.1 a `agent_demo = CodeAgent(` au niveau module ; 1.26.2 a `def create_agent():` et `GradioUI(create_agent).launch()` |
| Extra `mcp` épinglé `mcp<2`, `transformers!=5.13.0` | **VÉRIFIÉ** (métadonnées du paquet installé) |
| « cleaned up when Gradio deletes the session, about one hour after its tab is closed » ; dossiers d'upload par session | **NON VÉRIFIÉ** (non testés) |

**Commandes et sorties** (`logs/smol.log`, verbatim)

```
$ uv venv -q -p 3.13 v262 && uv pip install -q --python v262/bin/python 'smolagents[gradio]==1.26.2' && uv venv -q -p 3.13 v261 && uv pip install -q --python v261/bin/python 'smolagents[gradio]==1.26.1' && for v in v262 v261; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("smolagents"), m.version("gradio"))'; done
[exit=0]
1.26.2 6.34.0
1.26.1 6.34.0

$ export GRADIO_ANALYTICS_ENABLED=False HF_HUB_OFFLINE=1; for v in v261 v262; do timeout 120 $v/bin/python -I scripts/sessions.py 786${v: -1} $PWD/scripts 2>&1 | grep -viE 'warn'; done
[exit=0]
smolagents 1.26.1
A SET -> tions': []}, {'content': '**Final answer:**\nok\n', 'role': 'assistant', 'metadata': {'status': 'done'}, 'options': []}]
B GET -> , {'content': '**Final answer:**\nXYZ-SESSION-A\n', 'role': 'assistant', 'metadata': {'status': 'done'}, 'options': []}]
A GET -> , {'content': '**Final answer:**\nXYZ-SESSION-A\n', 'role': 'assistant', 'metadata': {'status': 'done'}, 'options': []}]
XYZ vu par le modèle à l'appel de B : True | mémoire de B contient 'SET secret' : True
agent d'origine : étapes en mémoire = 6 | variable 'secret' dans l'exécuteur d'origine : True
Closing server running on port: 7861
smolagents 1.26.2
A SET -> tions': []}, {'content': '**Final answer:**\nok\n', 'role': 'assistant', 'metadata': {'status': 'done'}, 'options': []}]
Code execution failed at line 'try:
    r = secret
except NameError:
    r = "ABSENT"' due to: InterpreterError: The variable `secret` is not 
defined.
Code execution failed at line 'try:
    r = secret
except NameError:
    r = "ABSENT"' due to: InterpreterError: The variable `secret` is not 
defined.
Reached max steps.
B GET -> or:\n    r = "ABSENT"\nfinal_answer(r)\n</code>\n', 'role': 'assistant', 'metadata': {'status': 'done'}, 'options': []}]
A GET -> , {'content': '**Final answer:**\nXYZ-SESSION-A\n', 'role': 'assistant', 'metadata': {'status': 'done'}, 'options': []}]
XYZ vu par le modèle à l'appel de B : False | mémoire de B contient 'SET secret' : False
agent d'origine : étapes en mémoire = 0 | variable 'secret' dans l'exécuteur d'origine : False
Closing server running on port: 7862
```

(En 1.26.2, l'exécuteur local lève `InterpreterError` et non `NameError`, donc mon `try/except` ne rattrape pas l'erreur et B finit en « Reached max steps ». Ça ne change pas le résultat : la variable de A n'existe pas dans la session B.)

```
$ for v in v261 v262; do rm -rf out-$v; $v/bin/python -I scripts/edge.py $PWD/scripts out-$v 2>&1 | grep -vi warn; done
[exit=0]
smolagents 1.26.1
GradioUI(agent avec exécuteur perso): OK (GradioUI)
GradioUI(lambda: CodeAgent(...)): AttributeError: 'function' object has no attribute 'name'
GradioUI(agent dont un sous-agent a un exécuteur perso): OK (GradioUI)
GradioUI(ToolCallingAgent): OK (GradioUI)
launch() share par défaut : True
This agent has step_callbacks: they will be ignored by this method. 1
app.py : def create_agent = False | 'agent =' au niveau module = False
extra mcp : ['mcpadapt>=0.1.13; extra == "mcp"', 'mcp; extra == "mcp"']
extra transformers : ['transformers>=4.0.0; extra == "transformers"']
smolagents 1.26.2
GradioUI(agent avec exécuteur perso): ValueError: GradioUI needs one agent per session, and an agent with a remote or custom executor cannot be copied. Pass a function that returns a new agent instead: `GradioU
GradioUI(lambda: CodeAgent(...)): OK (GradioUI)
GradioUI(agent dont un sous-agent a un exécuteur perso): ValueError: GradioUI needs one agent per session, and an agent with a remote or custom executor cannot be copied. Pass a function that returns a new agent instead: `GradioU
GradioUI(ToolCallingAgent): OK (GradioUI)
launch() share par défaut : False
This agent has step_callbacks: they will be ignored by this method. 1
app.py : def create_agent = True | 'agent =' au niveau module = False
extra mcp : ['mcpadapt>=0.1.13; extra == "mcp"', 'mcp<2; extra == "mcp"']
extra transformers : ['transformers!=5.13.0,>=4.0.0; extra == "transformers"']

$ grep -nE '^[a-zA-Z_]+ *=|^def |GradioUI' out-v261/app.py out-v262/app.py
[exit=0]
out-v261/app.py:3:from smolagents import GradioUI, CodeAgent, Fake
out-v261/app.py:6:CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
out-v261/app.py:12:model = Fake(
out-v261/app.py:13:model_id='f',
out-v261/app.py:16:final_answer = FinalAnswer()
out-v261/app.py:22:agent_demo = CodeAgent(
out-v261/app.py:37:    GradioUI(agent_demo).launch()
out-v262/app.py:3:from smolagents import GradioUI, CodeAgent, Fake
out-v262/app.py:6:CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
out-v262/app.py:12:model = Fake(
out-v262/app.py:13:model_id='f',
out-v262/app.py:16:final_answer = FinalAnswer()
out-v262/app.py:23:def create_agent():
out-v262/app.py:42:    GradioUI(create_agent).launch()
```

(Mon test « 'agent =' au niveau module » cherchait le nom `agent` ; en 1.26.1 la variable s'appelle `agent_demo`, d'où le `False` dans les deux versions. Le `grep` ci-dessus tranche. Autre constat, dans les deux versions : `app.py` importe `Fake` depuis `smolagents`, ce qui casse pour un modèle perso. Non annoncé, hors correctif.)

Note : un premier essai appelait l'API Gradio `/chat`, qui n'existe pas (`ValueError: Cannot find a function with api_name: /chat`, dans les deux versions ; l'API exposée est `/_stream_response`). Un second passage, avec les logs verbeux de l'agent, a été tronqué à 40 lignes ; je l'ai retiré du journal et relancé avec `verbosity_level=0` (bloc ci-dessus). Le bloc `/chat` est resté dans `logs/smol.log`.

**Verdict : PASS.** Fuite entre sessions reproduite en 1.26.1 et corrigée en 1.26.2. Les changements cassants annoncés se comportent comme décrit.

---

### 3. LiteLLM 1.115.1 (A/B 1.115.0) : ordre des blocs thinking de Claude, UI admin sur pip

- **Sujet** : 5 (passerelle multi-fournisseurs) et 2 (compatibilité Claude). **Ce que ça change pour moi** : avec LiteLLM devant Claude, un tour « thinking → texte → thinking → outil » renvoyait les blocs dans le mauvais ordre au tour suivant. L'API répond alors 400. La 1.115.1 (ou la 1.114.3, selon les notes) corrige ça sans rien changer côté client. **Effort** : 10 min (mise à jour de version).
- **Source** : https://github.com/BerriAI/litellm/releases/tag/v1.115.1 (« 25 Dec, 02:10 »), entrées « Fixed 400 `Invalid signature in thinking block` when Claude thinks again after text, then calls a tool » (#60994, #61090, #61320) et « Fixed `/ui` returning 404 on pip installs because the package had no Admin UI files, broken since v1.114.0 » (#60755). Détail de la PR https://github.com/BerriAI/litellm/pull/60994 : le texte est découpé à l'endroit où le 2e bloc thinking a été écrit ; « `text_offset` is never sent upstream » ; offsets d'exemple « `[None, 127]` ». PyPI : **2026-12-25T02:09:01Z**.
- **Prérequis** : `uv venv -q -p 3.13 v1151 && uv pip install -q --python v1151/bin/python 'litellm[proxy]==1.115.1'`, et la même chose avec `1.115.0` dans `v1150`. Faux serveur Anthropic `scripts/fakeanth.py` sur 127.0.0.1:8901 (lancé avec `v1151/bin/python -I scripts/fakeanth.py 8901 $PWD/reqs.jsonl &`). Il rend thinking A / « Texte-1. » / thinking B / « Texte-2. » / tool_use au 1er tour, enregistre chaque requête et ne vérifie pas les signatures. Le proxy a besoin d'une `master_key` (voir plus bas) : clé aléatoire jetable dans `cfg.yaml`, non reproduite ici.

**Affirmations et résultat**

| Affirmation (notes / PR #60994) | Étiquette |
|---|---|
| Un bloc thinking écrit après du texte porte `text_offset` = longueur du texte qui précède | **VÉRIFIÉ** : `[('SIG-A', None), ('SIG-B', 9)]` en 1.115.1 (« Texte-1. » = 9 car.) ; `None, None` en 1.115.0 |
| Au tour suivant, les blocs repartent dans l'ordre où Claude les a écrits | **VÉRIFIÉ** : 1.115.0 envoie `thinking A, thinking B, text 'Texte-1. Texte-2.', tool_use` (l'ordre qui provoque le 400) ; 1.115.1 envoie `thinking A, text 'Texte-1. ', thinking B, text 'Texte-2.', tool_use` |
| « `text_offset` is never sent upstream » | **VÉRIFIÉ** : absent de la requête dans les deux versions |
| Le 400 « Invalid signature » réel disparaît | **NON VÉRIFIÉ** : pas d'appel à l'API Anthropic réelle (le faux serveur ne valide pas les signatures) |
| Chemin `/v1/responses`, Vertex, Bedrock | **NON VÉRIFIÉ** (seul `litellm.completion` vers `anthropic/` a été testé) |
| `/ui` ne répond plus 404 sur une installation pip | **VÉRIFIÉ** : 0 fichier d'UI dans le paquet 1.115.0 et `/ui` → 404 ; 994 fichiers dont `index.html` en 1.115.1 et `/ui` → 200 |

Cas limite (non annoncé) : si le client raccourcit `content` (« OK », 2 car.) alors que `text_offset` vaut 9, la 1.115.1 ne plante pas. Elle envoie `thinking A, text 'OK', thinking B, tool_use` : le texte entier passe avant le 2e bloc thinking.

**Commandes et sorties** (`logs/llm.log`, verbatim)

```
$ uv venv -q -p 3.13 v1151 && uv pip install -q --python v1151/bin/python 'litellm[proxy]==1.115.1' && uv venv -q -p 3.13 v1150 && uv pip install -q --python v1150/bin/python 'litellm[proxy]==1.115.0' && for v in v1151 v1150; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("litellm"))'; done
[exit=0]
1.115.1
1.115.0

$ for v in v1150 v1151; do $v/bin/python -I scripts/thinking.py 8901 $PWD/reqs.jsonl 2>&1 | grep -v -i warn; done
[exit=0]
litellm 1.115.0
tour 1 content = 'Texte-1. Texte-2.'
tour 1 thinking_blocks = [('SIG-A', None), ('SIG-B', None)]
tour 2 bloc assistant envoyé à Anthropic = [('thinking', 'SIG-A'), ('thinking', 'SIG-B'), ('text', 'Texte-1. Texte-2.'), ('tool_use', 'meteo')]
text_offset envoyé en amont : False
tour 2 réponse = fin
litellm 1.115.1
tour 1 content = 'Texte-1. Texte-2.'
tour 1 thinking_blocks = [('SIG-A', None), ('SIG-B', 9)]
tour 2 bloc assistant envoyé à Anthropic = [('thinking', 'SIG-A'), ('text', 'Texte-1. '), ('thinking', 'SIG-B'), ('text', 'Texte-2.'), ('tool_use', 'meteo')]
text_offset envoyé en amont : False
tour 2 réponse = fin

$ for v in v1150 v1151; do $v/bin/python -I scripts/offset_edge.py 8901 $PWD/reqs.jsonl 2>&1 | grep -v -i warn; done
[exit=0]
1.115.0 content raccourci → envoyé : [('thinking', 'SIG-A'), ('thinking', 'SIG-B'), ('text', 'OK'), ('tool_use', 'meteo')]
1.115.1 content raccourci → envoyé : [('thinking', 'SIG-A'), ('text', 'OK'), ('thinking', 'SIG-B'), ('tool_use', 'meteo')]
```

Note : un premier passage de `thinking.py` lisait un autre fichier que celui où le faux serveur écrivait. Il s'est terminé sur `IndexError: list index out of range` après le tour 1. Le bloc est resté dans `logs/llm.log`, et les lignes du tour 1 y sont identiques à celles ci-dessus.

`/ui` (`scripts/ui.sh` : compte les fichiers de `litellm/proxy/_experimental/out`, lance `litellm --config cfg.yaml`, interroge `/ui`) :

```
$ scripts/ui.sh v1150 4050; scripts/ui.sh v1151 4051
[exit=3]
v1150 : fichiers sous proxy/_experimental/out = 0, index.html = non
v1150 : GET /ui → 000 ; GET /ui/ → 000 ; /health/liveliness → 
scripts/ui.sh: line 10: kill: (2249) - No such process
v1151 : fichiers sous proxy/_experimental/out = 994, index.html = oui
v1151 : GET /ui → 000 ; GET /ui/ → 000 ; /health/liveliness → 
scripts/ui.sh: line 10: kill: (2384) - No such process

$ # cfg.yaml : ajout d'une master_key locale jetable (valeur aléatoire, non reproduite ici) ; le proxy refusait de démarrer sans elle
scripts/ui.sh v1150 4052; scripts/ui.sh v1151 4053
[exit=143]
v1150 : fichiers sous proxy/_experimental/out = 0, index.html = non
v1150 : GET /ui → 404 ; GET /ui/ → 404 ; /health/liveliness → "I'm alive!"
v1151 : fichiers sous proxy/_experimental/out = 994, index.html = oui
v1151 : GET /ui → 200 ; GET /ui/ → 200 ; /health/liveliness → "I'm alive!"
```

Au 1er passage, le proxy 1.115.1 a refusé de démarrer (`proxy-v1151.log` : « UnsafeMasterKeyError: LiteLLM proxy refused to start: no master key is set, so every request would be accepted without authentication »). Le log 1.115.0 de ce passage a été écrasé : cause **NON VÉRIFIÉE** pour cette version, même symptôme (`000`). `[exit=143]` vient du `wait` sur le proxy arrêté par `kill` (SIGTERM) en fin de script, pas d'un échec du test.

**Verdict : PASS.** L'ordre des blocs et `text_offset` sont conformes à la PR en A/B. `/ui` est corrigé. Le 400 réel n'a pas été rejoué faute d'appel API.

---

## Radar (NON TESTÉ)

| Élément | Version, date, source | Statut |
|---|---|---|
| Hermes Agent | v1.1.1 (release du 24 Dec 2026) ; https://github.com/NousResearch/hermes-agent/releases | NON TESTÉ : patch pour la connexion des apps Hermes Mobile à une passerelle v1.1.0 (lu le 2026-12-25). Pas d'app mobile ici. **Ça touche une décision** : si une passerelle v1.1.0 sert l'app mobile, passer en v1.1.1. |
| vLLM | 0.36.0 (PyPI 2026-12-25T10:16:47Z) ; https://pypi.org/project/vllm/0.36.0/ | NON TESTÉ : sujet 7, veille seulement (pas de GPU). Notes de version non lues. |
| LangSmith SDK Python | 0.18.3 (PyPI 2026-12-23T21:50:02Z) ; https://pypi.org/project/langsmith/0.18.3/ | NON TESTÉ : page de release GitHub `v0.18.3` en 404, notes non trouvées. |
| Claude Code / Agent SDK | 2.1.358 / TS 0.3.358 (npm 2026-12-24T03:45:46Z / 03:48:44Z) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md | NON TESTÉ : aucune nouvelle version depuis le run d'hier. La seule entrée concerne Windows. |
| MCP Inspector | 2.20.0 (npm 2026-12-18T08:04:10Z, **8 jours**, hors fenêtre de 7 jours) ; https://github.com/modelcontextprotocol/inspector/releases | NON TESTÉ : gardé pour mémoire parce qu'il était déjà au Radar le 2026-12-21 et le 2026-12-24 (correctif de téléchargement de fichier par une MCP App). Pas de nouvelle version stable depuis. |

## Limites

- **Pas de GPU** : aucun test de performance. vLLM (sujet 7) reste au Radar.
- **Aucun appel de modèle réel** : Codex est testé via `codex sandbox` (sans modèle). smolagents utilise un modèle factice, et LiteLLM un faux serveur Anthropic local qui ne valide pas les signatures. Le 400 « Invalid signature » n'a donc pas été rejoué contre l'API réelle.
- **Codex** : le correctif des runs concurrents (#68890) n'a pas été reproduit (24/24 OK dans les deux versions). L'approbation automatique par défaut et le suivi des tâches MCP demandent un modèle : non testés. Le cas « alias en lecture » du test amont ne montre pas d'écart avec ma configuration (`extends = ":read-only"`).
- **smolagents** : exécuteurs E2B/Docker/Modal/Blaxel non installés, donc seul le refus d'un exécuteur perso est vérifié. Nettoyage des sessions après une heure non testé.
- **LiteLLM** : seul `litellm.completion` vers `anthropic/` a été testé (pas `/v1/responses`, Vertex ni Bedrock). La cause de l'échec de démarrage du proxy 1.115.0 au 1er passage n'est pas vérifiée (log écrasé).
- **Notes de version** : lues via WebFetch, qui résume ; les citations peuvent ne pas être littérales. L'année des pages de release GitHub n'est pas affichée : les dates complètes viennent de PyPI et npm.
- Erreurs de ma part pendant les tests (API Gradio `/chat`, chemin du journal des requêtes, `: >` sous `sh`) : signalées dans chaque section, sans effet sur les verdicts.

## Sécurité

- Aucune TENTATIVE D'INJECTION relevée dans les pages, notes de version, PR ou sorties lues.
- Tous les tests ont tourné dans `/tmp/veille-work-2026-12-26/`. `CODEX_HOME` pointait vers des dossiers jetables. Aucun fichier d'identifiants ni variable d'environnement secrète n'a été lu. La `master_key` LiteLLM est une valeur aléatoire jetable créée pour le test : elle n'apparaît pas dans ce rapport, et la copie de `cfg.yaml` la remplace par un gabarit. La chaîne `fake-key` est une fausse clé envoyée à un serveur local.

## Sources

- Codex 0.180.0 : https://github.com/openai/codex/releases/tag/rust-v0.180.0 (23 Dec) ; https://github.com/openai/codex/pull/68907 (fusionnée le 2026-12-17) ; https://github.com/openai/codex/pull/68890 ; https://raw.githubusercontent.com/openai/codex/rust-v0.180.0/codex-rs/linux-sandbox/tests/suite/denied_files_tests.rs ; npm `@openai/codex` 0.180.0 2026-12-23T01:52:57Z, 0.179.0 2026-12-17T23:07:06Z (lus le 2026-12-26).
- smolagents 1.26.2 : https://github.com/huggingface/smolagents/releases/tag/v1.26.2 (24 Dec) ; https://pypi.org/project/smolagents/1.26.2/ (2026-12-24T09:11:50Z).
- LiteLLM 1.115.1 : https://github.com/BerriAI/litellm/releases/tag/v1.115.1 (25 Dec) ; https://github.com/BerriAI/litellm/pull/60994 ; https://pypi.org/project/litellm/1.115.1/ (2026-12-25T02:09:01Z), 1.115.0 (2026-12-22T21:48:39Z).
- Radar : https://github.com/NousResearch/hermes-agent/releases (v1.1.1, 24 Dec) ; https://pypi.org/project/vllm/0.36.0/ (2026-12-25) ; https://pypi.org/project/langsmith/0.18.3/ (2026-12-23) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.358, 2026-12-24) ; https://github.com/modelcontextprotocol/inspector/releases (2.20.0, 2026-12-18).

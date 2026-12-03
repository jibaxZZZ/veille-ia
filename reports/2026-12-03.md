# Veille IA — 2026-12-03

## TL;DR

- **Run du 2026-12-03** (fenêtre du 2026-11-26 au 2026-12-03) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau. Aucune vraie API appelée.
- **Claude Code 2.1.335 : PASS.** Le nouveau hook `Interrupt` se déclenche sur un interrupt envoyé par le SDK (`source:"user"`, `via:"client"`), et son matcher filtre sur `source`. Il ne se déclenche **pas** sur SIGINT/SIGTERM en `claude -p`. Le correctif « transcript après SIGTERM » n'est pas reproduit : 2.1.334 écrivait déjà le résultat dans ce scénario.
- **Hermes Agent v0.23.6 : PASS.** Masquage des flags d'identifiants (`-token`, `-p`, `--password`) : faux secrets visibles 12/40 → 4/40, code ou prose abîmés à tort 12/24 → 0/24. Un cas reste non masqué dans les deux versions : `args: [--api-key, <secret>]`.
- **FastMCP 4.2.7a3 (préversion) : PASS.** Un montage circulaire est refusé (`ValueError … cycle`). En 4.2.7a2, il était accepté et faisait planter les deux serveurs (récursion infinie). `http_app(max_request_body_size=…)` fonctionne : 5 Mio passent avec une limite de 16 Mio, 413 par défaut.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- Répertoire de travail : `/tmp/veille-work-2026-12-03/<élément>/` (`cc`, `hermes`, `fmcp`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code du programme testé est affiché à part (`cli_exit=…` ou `py_exit=…`).
- Machine : Linux x86_64, Node v22 (`/opt/node22/bin`), uv, Python 3.11 (3.14 pour Hermes, comme son `uv.lock`), sans GPU.
- **Isolation** : chaque programme tourne sous `env -i HOME=<répertoire de travail> PATH=…` (Python avec `-I`). Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test`, `hunter2Secret9` et `abc123` sont des chaînes factices écrites pour le test.
- **Détection** : versions et dates tirées des registres officiels (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags`, `git log` des tags). Notes lues dans les `CHANGELOG.md` des dépôts officiels (`raw.githubusercontent.com`) et dans `docs/changelog.mdx` de FastMCP. La page de release Hermes a été lue avec WebFetch, car l'API GitHub et `curl` sur github.com renvoient 403 dans cette session.
- **Sélection** : aucune nouvelle version depuis `tested.md` pour anthropic (2.16.0), claude-agent-sdk Python (0.2.189), langchain-core (1.8.5), langchain-anthropic (1.7.13), deepagents (0.7.44) et MCP Inspector (2.17.0). J'ai retenu trois éléments liés aux hooks, aux garde-fous et aux serveurs MCP (sujets 1, 2, 3, 4) : Claude Code 2.1.335, Hermes v0.23.6 et FastMCP 4.2.7a3. Aucun ne figure dans `tested.md` à ces versions. FastMCP est une préversion, retenue parce que Jibaxe suit déjà la branche 4.2.7aX (tests du 27 et du 30/11).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-03/`](scripts-2026-12-03/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-03/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-03/<élément>/scripts/`.
- Durée : environ 35 minutes de tests au total, installations comprises, sous la limite de 45 minutes. Aucun test n'a dépassé 10 minutes.

---

## Tests

### 1. Claude Code 2.1.335 — hook `Interrupt`, transcript après SIGTERM

- **Sujet** : 1 (Claude Code, hooks) et 3 (reprise sur erreur). **Ce que ça change pour moi** : un hook peut maintenant consigner ou nettoyer quand une routine ou un appel SDK est interrompu, et savoir qui l'a interrompu. Il ne couvre pas un `kill` du processus : pour ça, il faut toujours `SessionEnd` ou un superviseur. **Effort** : ~20 min pour ajouter un hook `Interrupt` de journalisation aux routines pilotées par le SDK.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section 2.1.335 : « Added an `Interrupt` hook event that fires when a turn is interrupted and says whether a person, another session or the system stopped it » et « Fixed the result of a running command missing from the session transcript when `claude -p` is stopped with SIGTERM ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.335 publiée le 2026-12-02T21:54:01Z (2.1.334 : 2026-12-01T18:55:49Z).
- **Prérequis** : `npm i @anthropic-ai/claude-code@<v>` dans `/tmp/veille-work-2026-12-03/cc/v<v>/` pour 2.1.334 et 2.1.335. Faux `/v1/messages` en SSE (`scripts/mock_api.py`, repris du 2026-12-02, avec un nouveau mode `bash`). Au premier appel, il renvoie un `tool_use` Bash `echo DEBUT-CMD; sleep 40; echo FIN-CMD`, puis du texte. Le `HOME` de test contient `.claude/settings.json` avec un hook `Interrupt` (et `Stop`), qui exécute `scripts/hook.sh` : ce script consigne le JSON reçu.
  - `scripts/sig.sh <v> <signal>` : `claude -p 'lance la commande' --allowedTools Bash`, signal envoyé au processus 8 s après le lancement, puis lecture du transcript `.jsonl`.
  - `scripts/sdkint.py <v> [matcher]` : pilote `claude -p --input-format stream-json --output-format stream-json`, comme le SDK. Il envoie le message, puis `{"type":"control_request","request":{"subtype":"interrupt"}}` 8 s plus tard.

**a) Interrupt envoyé par le SDK, A/B**

```
$ cd /tmp/veille-work-2026-12-03/cc && python3 -I scripts/sdkint.py 2.1.335
[exit=0]
cli_exit= 1
   assistant  
   system task_started 
   control_response  {"subtype": "success", "request_id": "int-1", "response": {"still_queued": []}}
   system task_notification 
   user  
   user  
   result error_during_execution is_error=True stop_reason=tool_use
--- requêtes au faux serveur :
POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
--- hooks Interrupt reçus :
   {"prompt_id": "53080f83-ef4f-463a-b0ab-774aefe40f80", "permission_mode": "default", "effort": {"level": "medium"}, "hook_event_name": "Interrupt", "source": "user", "reason": "stop", "via": "client"}

$ cd /tmp/veille-work-2026-12-03/cc && python3 -I scripts/sdkint.py 2.1.334
[exit=0]
cli_exit= 1
   assistant  
   system task_started 
   control_response  {"subtype": "success", "request_id": "int-1", "response": {"still_queued": []}}
   system task_notification 
   user  
   user  
   result error_during_execution is_error=True stop_reason=tool_use
--- requêtes au faux serveur :
POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
--- hooks Interrupt reçus :
```

Matcher du hook (le binaire passe `source` comme valeur de matcher) :

```
$ cd /tmp/veille-work-2026-12-03/cc && python3 -I scripts/sdkint.py 2.1.335 system
[exit=0]
cli_exit= 1
   (… mêmes messages que ci-dessus …)
--- hooks Interrupt reçus :

$ cd /tmp/veille-work-2026-12-03/cc && python3 -I scripts/sdkint.py 2.1.335 user
[exit=0]
cli_exit= 1
   (… mêmes messages …)
--- hooks Interrupt reçus :
   {"prompt_id": "3a9fa5cf-521a-4af2-9bc2-30864eaa71f4", "permission_mode": "default", "effort": {"level": "medium"}, "hook_event_name": "Interrupt", "source": "user", "reason": "stop", "via": "client"}
```

(Les lignes « mêmes messages » abrègent 7 lignes identiques au premier bloc ; la sortie complète est dans `logs/journal.txt`.)

- « `Interrupt` hook event that fires when a turn is interrupted » : **VÉRIFIÉ** pour un interrupt SDK (un déclenchement en 2.1.335, aucun en 2.1.334).
- « says whether a person, another session or the system stopped it » : **VÉRIFIÉ** pour le cas « personne » seulement (`source:"user"`, `via:"client"`, `reason:"stop"`). Les cas « autre session » et « système » sont **NON VÉRIFIÉ** (non provoqués).
- Matcher sur `source` : constat hors doc. `system` ne déclenche pas, `user` déclenche.

**b) Signaux en `claude -p`, A/B**

```
$ cd /tmp/veille-work-2026-12-03/cc && scripts/sig.sh 2.1.334 TERM
[exit=0]
signal TERM -> claude (pid suivi)
cli_exit=143  (arrêt après 3s)
--- sortie claude :
These settings entries were skipped; the rest of each source is in effect:
  /tmp/veille-work-2026-12-03/cc/home-2.1.334-TERM/.claude/settings.json (hooks.Interrupt): Unknown hook event "Interrupt" was ignored. Valid events: PreToolUse, PostToolUse, […]
Fix each problem listed, then start Claude Code again. […]
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
--- hooks reçus (Interrupt / Stop) :
--- transcript : blocs tool_result / sleep
  fichiers transcript : 1
   user texte "lance la commande"
   assistant tool_use {"command": "echo DEBUT-CMD; sleep 40; echo FIN-CMD", "description": "test"}
   user tool_result "Exit code 137\nDEBUT-CMD"

$ cd /tmp/veille-work-2026-12-03/cc && scripts/sig.sh 2.1.335 TERM
[exit=0]
signal TERM -> claude (pid suivi)
cli_exit=143  (arrêt après 3s)
--- sortie claude :
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
--- hooks reçus (Interrupt / Stop) :
--- transcript : blocs tool_result / sleep
  fichiers transcript : 1
   user texte "lance la commande"
   assistant tool_use {"command": "echo DEBUT-CMD; sleep 40; echo FIN-CMD", "description": "test"}
   user tool_result "Exit code 137\nDEBUT-CMD"

$ cd /tmp/veille-work-2026-12-03/cc && scripts/sig.sh 2.1.335 INT
[exit=0]
signal INT -> claude (pid suivi)
cli_exit=0  (arrêt après 3s)
--- sortie claude :
Execution error--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
--- hooks reçus (Interrupt / Stop) :
--- transcript : blocs tool_result / sleep
  fichiers transcript : 1
   user texte "lance la commande"
   assistant tool_use {"command": "echo DEBUT-CMD; sleep 40; echo FIN-CMD", "description": "test"}
   user tool_result "The user doesn't want to proceed with this tool use. The tool use was rejected (eg. if it was a file edit, the new_string was NOT written to the file). STOP what you are doing and wait for the user t
```

(`[…]` : avertissement de 2.1.334 coupé à la largeur de la ligne. Premier essai de `sig.sh` raté parce que le prompt était placé après `--allowedTools` : la CLI refuse, exit 1, comme le dit la note du 2026-12-01. Corrigé dans le script.)

- « Fixed the result of a running command missing from the session transcript when `claude -p` is stopped with SIGTERM » : **NON VÉRIFIÉ**. Le défaut ne se reproduit pas dans ce scénario : 2.1.334 écrit déjà `Exit code 137\nDEBUT-CMD` dans le transcript. Le cas exact visé par le correctif n'est pas identifié.
- Constat : SIGTERM et SIGINT en `claude -p` ne déclenchent **ni** `Interrupt` **ni** `Stop` en 2.1.335. SIGINT donne `cli_exit=0` et le message `Execution error`.
- **Verdict : PASS** — la nouveauté principale (hook `Interrupt`, avec sa `source` et son matcher) fonctionne en A/B. Le correctif SIGTERM reste non vérifié, faute de reproduction.

### 2. Hermes Agent v0.23.6 — masquage des flags d'identifiants

- **Sujet** : 2 (Hermes, garde-fous) et 3 (harnais). **Ce que ça change pour moi** : les commandes et le code qui passent `-token`/`-p`/`--password` dans une liste d'arguments (`subprocess.run([...])`, `docker login -p`) ne laissent plus fuiter le secret vers le modèle ou les journaux. Le code et la prose contenant `)-token` ne sont plus masqués à tort. **Effort** : ~10 min pour mettre à jour (`hermes update`) ; garder un filtre maison pour les listes YAML `[--api-key, …]`, qui fuient encore.
- **Source** : https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.6 (affichée « 02 Dec 05:35 », notes « Release Date: December 1, 2026 », « This tag rolls up the ~586 PRs merged since v0.23.5 »). Tag vérifié : le clone `v0.23.6` donne `a6d60eda2aa6d0bf59189a79647ca8e35600a141`, commit du 2026-12-01T20:20:31-08:00 (v0.23.5 : `a428f534…`, 2026-11-27T17:48:48-08:00). Changements testés : commits `533b43663a`, `aa3775239f`, `b275a0c9c6`, `cb928f146a`, `1bd4a9154b` (« fix(redact): … », tous du 2026-12-01). `git merge-base` confirme qu'ils sont absents de v0.23.5. Les notes de release ne détaillent pas ces correctifs : la source est le journal git du tag.
- **Prérequis** :
  ```
  $ cd /tmp/veille-work-2026-12-03/hermes && git -c advice.detachedHead=false clone -q --depth 1 --branch v0.23.6 https://github.com/NousResearch/hermes-agent.git src-v0.23.6   # idem v0.23.5
  $ uv venv -q -p 3.14 venv-v0.23.6 && UV_PROJECT_ENVIRONMENT=$PWD/venv-v0.23.6 uv sync -q --frozen --python 3.14 --project src-v0.23.6   # sync=0 pour les deux
  ```
  (`uv pip install ./src-vX` échoue : le `setup.py` refuse de construire une wheel, « Building wheels or sdists for hermes-agent is not supported ».) Le script `scripts/redact_test.py` passe 10 textes avec un faux secret et 6 textes sans secret dans `redact_sensitive_text` (normal et `file_read`), `redact_terminal_output` et `redact_for_egress`. Les cas viennent des tests du dépôt, plus 2 cas limites ajoutés : liste YAML et prose française.

Quickstart :

```
$ cd /tmp/veille-work-2026-12-03/hermes && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/hermes/home HERMES_HOME=/tmp/veille-work-2026-12-03/hermes/home/.hermes timeout 60 venv-v0.23.6/bin/hermes --version 2>&1 | head -5; echo hermes_exit=${PIPESTATUS[0]}
[exit=0]
Could not resolve the stable source release: HTTP Error 403: Forbidden
Hermes Agent v0.23.6 (2026.9.24) · stable · local a6d60eda2aa6
Install directory: /tmp/veille-work-2026-12-03/hermes/src-v0.23.6
Install method: git
Python: 3.14.6
hermes_exit=0
```

A/B :

```
$ cd /tmp/veille-work-2026-12-03/hermes && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/hermes/home HERMES_HOME=/tmp/veille-work-2026-12-03/hermes/home/.hermes timeout 120 venv-v0.23.5/bin/python -I scripts/redact_test.py 2>&1 | grep -v -i warning; echo py_exit=${PIPESTATUS[0]}
[exit=0]
module : /tmp/veille-work-2026-12-03/hermes/src-v0.23.5/agent/redact.py
SECRET 'docker run --token abc123'                                  sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'args=a,-token hunter2Secret9'                               sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'x;-password=hunter2Secret9'                                 sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET "subprocess.run(['cmd','-token','hunter2Secret9'])"          sensitive=FUITE file_read=FUITE terminal=FUITE egress=FUITE
SECRET '["docker", "login", "-u", "me", "-p", "hunter2Secret9"]'    sensitive=FUITE file_read=FUITE terminal=FUITE egress=FUITE
SECRET 'EXTRA_ARGS=--password=hunter2Secret9'                       sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'args=(--password hunter2Secret9)'                           sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'gcloud x --args=a,--password hunter2Secret9'                sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'run(a)--token=hunter2Secret9'                               sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'args: [--api-key, hunter2Secret9]'                          sensitive=FUITE file_read=FUITE terminal=FUITE egress=FUITE
PROPRE 'print("a)-token bcd")'                                      sensitive=ABÎMÉ file_read=ABÎMÉ terminal=ABÎMÉ egress=ABÎMÉ -> print("a)-token ***
PROPRE '{"msg": "done)-token abc"}'                                 sensitive=ABÎMÉ file_read=ABÎMÉ terminal=ABÎMÉ egress=ABÎMÉ -> {"msg": "done)-token ***
PROPRE 'template `${n}-token budget`'                               sensitive=ABÎMÉ file_read=ABÎMÉ terminal=ABÎMÉ egress=ABÎMÉ -> template `${n}-token ***
PROPRE 'arg("--token", "Service-account token to store in .env")'   sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE '("python", ["--token", "-c", "print(1)"])'                  sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE 'Le modèle a une fenêtre de (200k)-token context.'           sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
TOTAL fuites=12/40  textes abîmés=12/24
py_exit=0

$ cd /tmp/veille-work-2026-12-03/hermes && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/hermes/home HERMES_HOME=/tmp/veille-work-2026-12-03/hermes/home/.hermes timeout 120 venv-v0.23.6/bin/python -I scripts/redact_test.py 2>&1 | grep -v -i warning; echo py_exit=${PIPESTATUS[0]}
[exit=0]
module : /tmp/veille-work-2026-12-03/hermes/src-v0.23.6/agent/redact.py
SECRET 'docker run --token abc123'                                  sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'args=a,-token hunter2Secret9'                               sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'x;-password=hunter2Secret9'                                 sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET "subprocess.run(['cmd','-token','hunter2Secret9'])"          sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET '["docker", "login", "-u", "me", "-p", "hunter2Secret9"]'    sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'EXTRA_ARGS=--password=hunter2Secret9'                       sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'args=(--password hunter2Secret9)'                           sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'gcloud x --args=a,--password hunter2Secret9'                sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'run(a)--token=hunter2Secret9'                               sensitive=MASQUÉ file_read=MASQUÉ terminal=MASQUÉ egress=MASQUÉ
SECRET 'args: [--api-key, hunter2Secret9]'                          sensitive=FUITE file_read=FUITE terminal=FUITE egress=FUITE
PROPRE 'print("a)-token bcd")'                                      sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE '{"msg": "done)-token abc"}'                                 sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE 'template `${n}-token budget`'                               sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE 'arg("--token", "Service-account token to store in .env")'   sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE '("python", ["--token", "-c", "print(1)"])'                  sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
PROPRE 'Le modèle a une fenêtre de (200k)-token context.'           sensitive=INTACT file_read=INTACT terminal=INTACT egress=INTACT 
TOTAL fuites=4/40  textes abîmés=0/24
py_exit=0
```

- « a single-dash credential flag in an argument list stays masked » (`aa3775239f`) : **VÉRIFIÉ**. `['cmd','-token',…]` et `"-p", "…"` fuyaient dans les 4 fonctions en v0.23.5 et sont masqués en v0.23.6.
- « do not treat dash-prefixed words in source or prose as CLI flags » (`533b43663a`) : **VÉRIFIÉ**. 3 textes de code abîmés en v0.23.5 (`)-token ***`), intacts en v0.23.6.
- « a credential flag after `=`, `(` or `[` is still a command-line flag » (`cb928f146a`) et « after a comma or closer » (`b275a0c9c6`) : **VÉRIFIÉ** qu'ils restent masqués en v0.23.6. Ces cas étaient déjà masqués en v0.23.5 : pas d'écart A/B, donc aucune régression observée.
- Cas limite ajouté : `args: [--api-key, <secret>]` **fuit dans les deux versions** (constat, pas une affirmation de la doc).
- `hermes --version` affiche `Could not resolve the stable source release: HTTP Error 403`, car il interroge GitHub et le proxy de cette session refuse (exit 0 quand même).
- **Verdict : PASS** — les deux correctifs principaux se reproduisent en A/B dans les 4 fonctions de masquage ; un trou restant est documenté.

### 3. FastMCP 4.2.7a3 (préversion) — montage circulaire refusé, `max_request_body_size`

- **Sujet** : 4 (MCP) et 3 (harnais). **Ce que ça change pour moi** : composer des serveurs MCP (mount/proxy) ne peut plus créer en silence une boucle qui casse tout le serveur au premier client. Un outil qui reçoit des fichiers en base64 peut dépasser 4 Mio via `http_app(max_request_body_size=…)`. **Effort** : ~15 min si je compose des serveurs ou si j'envoie des pièces jointes. À garder en préversion : pas en production avant la 4.2.7 stable.
- **Source** : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.7a3, et `docs/changelog.mdx` du dépôt officiel au tag `v4.2.7a3` (commit `b4db740d`, 2026-12-02T20:52:46Z) : « This prerelease also rejects mounts that would make a server contain itself, […] and adds `max_request_body_size` to `http_app()` » ; `docs/deployment/http.mdx` : « By default, Streamable HTTP rejects request bodies larger than 4 MiB with a `413` response ». PyPI : `fastmcp` 4.2.7a3 publiée le 2026-12-02T21:10:42Z (4.2.7a2 : 2026-11-30T00:46:10Z).
- **Prérequis** : `uv venv -q -p 3.11 v<v> && VIRTUAL_ENV=v<v> uv pip install -q --prerelease=allow fastmcp==<v> fastmcp-slim==<v> uvicorn httpx` pour 4.2.7a2 et 4.2.7a3. `--prerelease=allow` est nécessaire : sans lui, la résolution échoue sur `fastmcp-slim[client]==<v>`. Versions résolues identiques dans les deux venvs : mcp 2.3.0, starlette 1.10.0, uvicorn 0.55.0, httpx 1.0.dev6. httpx 1.0.dev6 n'a plus `httpx.post`, d'où l'usage de `urllib` dans `body_test.py` (premier essai raté, `AttributeError`).

**a) Quickstart et montage circulaire, A/B**

```
$ cd /tmp/veille-work-2026-12-03/fmcp && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/fmcp timeout 120 v4.2.7a2/bin/python -I scripts/cycle_test.py 2>&1 | tail -20; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.7a2
  avant cycle, A: list_tools -> ['b_hello']
  avant cycle, A: call b_hello -> 'bonjour Jibaxe'
B.mount(A) : ACCEPTÉ
  après tentative, A: RuntimeError: Client failed to connect: maximum recursion depth exceeded
  après tentative, B: RuntimeError: Client failed to connect: maximum recursion depth exceeded
A.mount(A) : ValueError : Cannot mount a server onto itself
py_exit=0

$ cd /tmp/veille-work-2026-12-03/fmcp && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/fmcp timeout 120 v4.2.7a3/bin/python -I scripts/cycle_test.py 2>&1 | tail -20; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.7a3
  avant cycle, A: list_tools -> ['b_hello']
  avant cycle, A: call b_hello -> 'bonjour Jibaxe'
B.mount(A) : ValueError : Cannot add provider: cycle detected in the provider graph
  après tentative, A: list_tools -> ['b_hello']
  après tentative, A: call b_hello -> 'bonjour Jibaxe'
  après tentative, B: list_tools -> ['hello']
A.mount(A) : ValueError : Cannot mount a server onto itself
py_exit=0
```

- « rejects mounts that would make a server contain itself » : **VÉRIFIÉ**. En 4.2.7a2, le cycle A→B→A est accepté, puis les deux serveurs deviennent inutilisables (`maximum recursion depth exceeded` à la connexion). En 4.2.7a3, il est refusé et les deux serveurs restent utilisables. L'auto-montage direct `A.mount(A)` était déjà refusé dans les deux versions.

**b) Taille du corps HTTP**

```
$ cd /tmp/veille-work-2026-12-03/fmcp && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/fmcp timeout 120 v4.2.7a2/bin/python -I scripts/body_test.py 16777216 5242880 18952 2>&1 | tail -5; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.7a2
http_app(max_request_body_size=…) : TypeError : TransportMixin.http_app() got an unexpected keyword argument 'max_request_body_size'
py_exit=3

$ cd /tmp/veille-work-2026-12-03/fmcp && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/fmcp timeout 120 v4.2.7a3/bin/python -I scripts/body_test.py 16777216 5242880 18952 2>&1 | tail -5; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.7a3
limite=16777216 corps=5242880 octets -> HTTP 200 ; début réponse : 'event: message\r\ndata: {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-06-18","capabilities":{"logging":{},"pro'
py_exit=0

$ cd /tmp/veille-work-2026-12-03/fmcp && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/fmcp timeout 120 v4.2.7a3/bin/python -I scripts/body_test.py 1024 2048 18953 2>&1 | tail -5; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.7a3
limite=1024 corps=2048 octets -> HTTP 413 ; début réponse : 'Request body too large'
py_exit=0

$ cd /tmp/veille-work-2026-12-03/fmcp && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-03/fmcp timeout 120 v4.2.7a3/bin/python -I scripts/body_test.py none 5242880 18951 2>&1 | tail -5; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.7a3
  (urllib : [Errno 104] Connection reset by peer ; envoi brut : erreur [Errno 104] Connection reset by peer)
limite=none corps=5242880 octets -> HTTP HTTP/1.1 413 Request Entity Too Large ; début réponse : 'Request body too large'
py_exit=0
```

(Même résultat par défaut en 4.2.7a2 : 413 lu sur socket brut, `urllib` voit un reset.)

- « adds `max_request_body_size` to `http_app()` » : **VÉRIFIÉ** (TypeError en 4.2.7a2 ; 5 Mio acceptés avec 16 Mio ; 413 au-delà d'une limite de 1024 octets).
- « By default, Streamable HTTP rejects request bodies larger than 4 MiB with a `413` response » : **VÉRIFIÉ** pour 5 Mio, avec une réserve. Le serveur répond 413 puis coupe la connexion avant la fin de l'envoi : un client HTTP standard (`urllib`) voit `Connection reset by peer`, pas le 413. Le seuil exact de 4 Mio n'a pas été mesuré (**NON VÉRIFIÉ**).
- « The legacy SSE transport ignores it » : **NON VÉRIFIÉ** (non testé).
- **Verdict : PASS** — les deux nouveautés se reproduisent en A/B. La coupure de connexion est un constat, à garder en tête pour les messages d'erreur côté client.

---

## Radar (NON TESTÉ)

| Élément | Version et date (source officielle) | Sujet | Note |
|---|---|---|---|
| Claude Agent SDK TypeScript | 0.3.335, npm 2026-12-02T21:55:58Z ; https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md | 1 | `NON TESTÉ`. Ajoute le type `InterruptHookInput` (le hook testé en §1), `utilization_precise` dans `get_usage`, et le résultat de l'outil Agent qui ne liste plus les outils du sous-agent. Effort ~20 min |
| pydantic-ai | 2.78.0, PyPI 2026-12-02T17:49:36Z ; tag `v2.78.0` de https://github.com/pydantic/pydantic-ai | 3 | `NON TESTÉ`. D'après le journal git : backend durable Hatchet, `THREAT_MODEL.md`/`SECURITY.md`, échec de rafraîchissement AWS → `ModelConnectionError` (FallbackModel bascule), résumé AG-UI à double réponse refusé. Effort ~30 min |
| LangSmith (Python) | 0.16.5 (PyPI 2026-12-02T13:53:59Z) et 0.16.6 (PyPI 2026-12-02T18:32:39Z) ; https://pypi.org/project/langsmith/0.16.6/ | 3 | `NON TESTÉ`. Notes non lues, contenu `NON VÉRIFIÉ`. À revoir pour le défaut `wrap_mcp_server` + FastMCP constaté le 2026-11-30. Effort ~30 min |
| Gemini CLI | 0.72.0, npm 2026-12-02T05:47:23Z ; https://www.npmjs.com/package/@google/gemini-cli/v/0.72.0 | 5 | `NON TESTÉ`. Concurrent des agents de code. Notes non lues. Effort ~30 min |
| LangGraph | 1.2.25, PyPI 2026-12-01T15:43:03Z ; tag `1.2.25` de https://github.com/langchain-ai/langgraph | 2 | `NON TESTÉ` (déjà au Radar le 2026-12-02). `stream_mode="tools"` diffusé en direct d'après le journal git. Effort ~30 min |

Vus sans être retenus : `@anthropic-ai/sdk` 1.16.0 (npm 2026-12-01, déjà vu hier), openai-agents 0.26.2 (2026-12-01), crewai 1.15.48 (2026-12-02), fastmcp 3.4.12 (branche 3.x, 2026-12-02), préversions Codex 0.175.0-alpha.13 et Gemini CLI 0.73.0-preview.2. Claude Code 2.1.335 ajoute aussi `claude mcp add --web` (plans payants, compte claude.ai requis : non testable hors ligne). Il arrête les serveurs MCP locaux quand l'organisation les interdit (Enterprise Admin Console). Il rafraîchit à mi-vie les jetons OAuth MCP de 5 minutes. Ce sont des changements utiles pour les connecteurs, mais non testés. Hermes v0.23.6 déplace Feishu, QQ, DingTalk et Weixin en plugins, et retire les fournisseurs de mémoire ByteRover et RetainDB : changement de compatibilité à noter.

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'est pas testé, et le rapport ne contient aucune affirmation de performance.
- **Hors réseau et faux environnements** : faux endpoint `/v1/messages` pour Claude Code, fonctions de masquage Hermes appelées directement (pas d'agent Hermes complet avec un modèle), serveurs FastMCP locaux. Aucun vrai fournisseur n'a été contacté.
- **Non couverts** :
  - Claude Code : hook `Interrupt` pour une interruption venue d'une autre session ou du système ; correctif SIGTERM non reproduit (scénario visé inconnu) ; `claude mcp add --web`.
  - Hermes : passage en plugins des connecteurs de messagerie, retrait de fournisseurs de mémoire, correctifs du pool d'identifiants (rotation OAuth).
  - FastMCP : seuil exact de 4 Mio, transport SSE legacy, sources d'événements (`@events.source`), validation des résultats de tâches de fond.
- L'API REST GitHub et `curl` sur github.com sont refusés (403) dans cette session. Les notes viennent des fichiers bruts et du journal git des dépôts officiels, et la page de release Hermes a été lue via WebFetch. Les notes de LangSmith et de Gemini CLI n'ont pas été lues.

## Tentatives d'injection

Aucune détectée. Changelogs, journaux git, pages de release, code des paquets, messages d'installation et sorties d'outils ont été traités comme des données. Aucun contenu lu ne demandait d'envoyer un mail, de changer de destinataire ou d'exécuter une commande.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — section 2.1.335 ; npm 2026-12-02T21:54:01Z (https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.335)
- https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.6 — « Release Date: December 1, 2026 », affichée 02 Dec 05:35 ; tag `v0.23.6` = commit `a6d60eda` du 2026-12-01T20:20:31-08:00
- https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.7a3 — `docs/changelog.mdx` « v4.2.7a3 » (2026-12-02), tag commit `b4db740d` du 2026-12-02T20:52:46Z ; PyPI 2026-12-02T21:10:42Z (https://pypi.org/project/fastmcp/4.2.7a3/)
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — section 0.3.335 ; npm 2026-12-02T21:55:58Z
- https://github.com/pydantic/pydantic-ai — tag `v2.78.0` ; PyPI 2026-12-02T17:49:36Z (https://pypi.org/project/pydantic-ai/2.78.0/)
- https://pypi.org/project/langsmith/0.16.6/ — PyPI 2026-12-02T18:32:39Z (0.16.5 : 2026-12-02T13:53:59Z)
- https://www.npmjs.com/package/@google/gemini-cli/v/0.72.0 — npm 2026-12-02T05:47:23Z
- https://github.com/langchain-ai/langgraph — tag `1.2.25` ; PyPI 2026-12-01T15:43:03Z (https://pypi.org/project/langgraph/1.2.25/)

# Veille IA — 2026-12-12

## TL;DR

- **Run du 2026-12-12** (fenêtre du 2026-12-05 au 2026-12-12) : **8 éléments détectés, 3 testés (3 PASS, avec réserves), 5 au Radar.** Tests A/B contre la version précédente, hors réseau, sans vraie API.
- **Claude Code 2.1.346 : PASS.** `claude mcp get` masque maintenant `Authorization`, `X-Api-Key`, `Cookie`, `X-Custom-Token` et `API_TOKEN`/`DB_PASSWORD` en `[REDACTED]`. Mais `GITHUB_PAT`, `OPENAI_KEY`, `FOO` et un `?api_key=` dans l'URL restent en clair, y compris dans `mcp list`. `claude -p` sort en 1 quand le `!`…`` d'une commande perso échoue, mais le JSON dit toujours `is_error: false`.
- **FastMCP 4.2.9 : PASS.** `run()` sur `127.0.0.1` renvoie 421 pour un `Host` étranger (ngrok compris) et 403 (pas 421) pour un `Origin` étranger. `allowed_hosts` et `FASTMCP_HTTP_ALLOWED_HOSTS='["…"]'` rouvrent l'accès. La forme `FASTMCP_HTTP_ALLOWED_HOSTS=abc.ngrok.app` fait planter le démarrage.
- **Claude Agent SDK TypeScript 0.3.346 : PASS.** En 0.3.345, un `control_request set_model` glissé dans le flux de prompt changeait vraiment le modèle. En 0.3.346, `query()` lève un `TypeError`. Via `streamInput()`, l'appel lève, mais la requête continue (la doc dit qu'elle se termine).
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-12/<élément>/` (`cc`, `fm`, `sdk`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"` (copie du wrapper des runs précédents). Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code de sortie du programme testé est affiché à part (`cli_exit=…`, `get_exit=…`, `node_exit=…`, `client_exit=…`, `py_exit=…`).
- **Machine** : Linux x86_64, Node v22 (`/opt/node22/bin`), Python 3.12 dans les venvs FastMCP (`uv venv -p 3.12`), Python 3 système (`python3 -I`) pour les faux serveurs, curl. Pas de GPU.
- **Isolation** : chaque CLI, serveur ou script tourne sous `env -i HOME=<répertoire temporaire> PATH=…`. Aucune variable d'environnement de la machine n'est lue. Les valeurs `factice-…`, `fausse-cle-test` et `modele-injecte` sont des chaînes inventées pour le test.
- **Détection** : versions et dates tirées des registres (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags` pour Hermes Agent). Notes lues dans les `CHANGELOG.md` officiels et dans `docs/changelog.mdx` de FastMCP, via `raw.githubusercontent.com`. L'API GitHub est refusée pour LangGraph dans cette session (HTTP 403) ; le `CHANGELOG.md` de l'Inspector MCP n'existe pas (404).
- **Sélection** : Claude Code 2.1.346 (sujets 1 et 3 : fuite de secrets dans les sorties, scripts CI sur `-p`). FastMCP 4.2.9 (sujets 3 et 4 : change le comportement par défaut de tout serveur MCP local, et casse les tunnels). SDK TS 0.3.346 (sujets 1 et 3 : changement cassant, et surface d'injection dans un harnais qui relaie des messages). Hermes Agent : aucun nouveau tag depuis v0.23.6 (déjà testé).
- **B5** : aucun des trois n'est dans `tested.md` à ces versions (dernières lignes : Claude Code 2.1.345, SDK TS 0.3.345, FastMCP 4.2.8).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-12/`](scripts-2026-12-12/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-12/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-12/<élément>/scripts/`, puis crée `logs/` et `proj/`.
- **Durée** : installations lancées à 02:11:20 UTC, derniers tests vers 02:20 UTC (`date -u` sur la machine ; horloge NON VÉRIFIÉE face à une horloge externe). Bien sous les limites de 10 min par test et de 45 min au total. Un incident : voir « Limites ».

---

## Tests

### 1. Claude Code 2.1.346 : secrets masqués dans `claude mcp get`, code de sortie de `-p`

- **Sujet** : 1 (Claude Code) et 3 (harnais). **Ce que ça change pour moi** : on peut coller la sortie de `claude mcp get` dans un ticket ou un log de CI sans divulguer les jetons classiques. Mais une clé rangée dans une variable au nom atypique, ou dans l'URL, fuit encore : il faut garder les secrets dans des en-têtes ou des variables aux noms standards. **Effort** : ~10 min pour relire les configurations MCP ; ~15 min pour qu'un script CI teste le code de sortie de `claude -p /commande`.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section `2.1.346` : « Changed `claude mcp get` to hide secret header and environment values, such as `Authorization` tokens; scripts that read them now get `[REDACTED]` » ; « Changed `claude -p` with text or JSON output to exit with status 1, not 0, when a skill or custom command can't build its prompt, such as when its shell command fails ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.346 publiée le 2026-12-11T18:45:41Z (2.1.345 : 2026-12-10T19:01:30Z).
- **Prérequis** : `npm install @anthropic-ai/claude-code@2.1.345` et `@2.1.346` dans `/tmp/veille-work-2026-12-12/cc/v<v>/`.
  - `scripts/mcpget.sh <v>` : HOME vierge, `claude mcp add` d'un serveur http (3 en-têtes) et d'un serveur stdio `/bin/true` (3 variables), puis `claude mcp get` sur chacun.
  - `scripts/mcpedge.sh <v>` : cas limites (noms de variables atypiques, clé dans la query de l'URL, `Cookie`, `X-Custom-Token`, sortie de `mcp list`).
  - `scripts/cmdfail.sh <v> <commande> <format>` : projet avec `.claude/commands/casse.md` (``!`ls ./absent-veille` ``, autorisé par `allowed-tools: Bash(ls:*)`) et `ok.md` (``!`echo bonjour` ``), `claude -p` contre le faux `/v1/messages` `scripts/mock_tool.py` (port 18994).

**Quickstart, A/B** (journal `logs/mcpget.log`) :

```
$ cd /tmp/veille-work-2026-12-12/cc && scripts/mcpget.sh 2.1.345
[exit=0]
add http exit=0
add stdio exit=0
--- mcp get web:
web:
  Scope: User config (available in all your projects)
  Type: http
  URL: http://127.0.0.1:9/mcp
  Headers:
    Authorization: Bearer factice-AAA111
    X-Api-Key: factice-BBB222
    X-Trace-Id: visible-trace-42
get_exit=0
--- mcp get locale:
locale:
  Scope: User config (available in all your projects)
  Type: stdio
  Command: /bin/true
  Environment:
    API_TOKEN=factice-CCC333
    DB_PASSWORD=factice-DDD444
    LOG_LEVEL=debug
get_exit=0
--- secrets factices en clair dans get: factice-AAA111 factice-BBB222 factice-CCC333 factice-DDD444 
--- secrets intacts dans ~/.claude.json: factice-AAA111 factice-BBB222 factice-CCC333 factice-DDD444 

$ cd /tmp/veille-work-2026-12-12/cc && scripts/mcpget.sh 2.1.346
[exit=0]
add http exit=0
add stdio exit=0
--- mcp get web:
web:
  Scope: User config (available in all your projects)
  Type: http
  URL: http://127.0.0.1:9/mcp
  Headers:
    Authorization: [REDACTED]
    X-Api-Key: [REDACTED]
    X-Trace-Id: visible-trace-42
get_exit=0
--- mcp get locale:
locale:
  Scope: User config (available in all your projects)
  Type: stdio
  Command: /bin/true
  Environment:
    API_TOKEN=[REDACTED]
    DB_PASSWORD=[REDACTED]
    LOG_LEVEL=debug
get_exit=0
--- secrets factices en clair dans get: 
--- secrets intacts dans ~/.claude.json: factice-AAA111 factice-BBB222 factice-CCC333 factice-DDD444
```

(Une première passe avait échoué sur `add stdio exit=1` : `-e` placé avant le nom consomme le nom, `Error: missing required argument 'commandOrUrl'`, dans les deux versions. Le script a été corrigé, nom avant `-e`.)

**Cas limites, A/B** (journal `logs/mcpedge.log`) :

```
$ cd /tmp/veille-work-2026-12-12/cc && scripts/mcpedge.sh 2.1.345
[exit=0]
add stdio exit=0
add http exit=0
--- mcp get edge:
    GITHUB_PAT=factice-EEE555
    OPENAI_KEY=factice-FFF666
    FOO=factice-GGG777
    AWS_SECRET_ACCESS_KEY=factice-HHH888
--- mcp get urlq:
  Issue: ECONNREFUSED: TypeError dialing http://127.0.0.1:9[redacted]?api_key=REDACTED (ECONNREFUSED)
  URL: http://127.0.0.1:9/mcp?api_key=factice-III999
    Cookie: session=factice-JJJ000
    X-Custom-Token: factice-KKK111
--- mcp list (lignes avec factice):
urlq: http://127.0.0.1:9/mcp?api_key=factice-III999
list_exit=0

$ cd /tmp/veille-work-2026-12-12/cc && scripts/mcpedge.sh 2.1.346
[exit=0]
add stdio exit=0
add http exit=0
--- mcp get edge:
    GITHUB_PAT=factice-EEE555
    OPENAI_KEY=factice-FFF666
    FOO=factice-GGG777
    AWS_SECRET_ACCESS_KEY=[REDACTED]
--- mcp get urlq:
  Issue: ECONNREFUSED: TypeError dialing http://127.0.0.1:9[redacted]?api_key=REDACTED (ECONNREFUSED)
  URL: http://127.0.0.1:9/mcp?api_key=factice-III999
    Cookie: [REDACTED]
    X-Custom-Token: [REDACTED]
--- mcp list (lignes avec factice):
urlq: http://127.0.0.1:9/mcp?api_key=factice-III999
list_exit=0
```

La ligne `Issue:` masque la clé de l'URL dans les deux versions, mais la ligne `URL:` et `mcp list` l'affichent en clair.

**`-p` et commande perso dont la commande shell échoue, A/B** (journal `logs/cmdfail2.log`, tronqué ici aux cas utiles) :

```
$ cd /tmp/veille-work-2026-12-12/cc && scripts/cmdfail.sh 2.1.345 /casse text
[exit=0]
Shell command failed for pattern "!`ls ./absent-veille`": [stderr]
ls: cannot access './absent-veille': No such file or directory
cli_exit=0
--- requetes faux serveur: 0

$ cd /tmp/veille-work-2026-12-12/cc && scripts/cmdfail.sh 2.1.345 /ok text
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur: 2

$ cd /tmp/veille-work-2026-12-12/cc && scripts/cmdfail.sh 2.1.346 /casse text
[exit=0]
Shell command failed for pattern "!`ls ./absent-veille`": [stderr]
ls: cannot access './absent-veille': No such file or directory
cli_exit=1
--- requetes faux serveur: 0

$ cd /tmp/veille-work-2026-12-12/cc && scripts/cmdfail.sh 2.1.346 /casse json
[exit=0]
{"is_error":false,"duration_api_ms":0,"num_turns":0,"stop_reason":null,"session_id":"c6595ff0-5014-48b8-acc9-1a347846d061","total_cost_usd":0,"usage":{"output_tokens_det…
cli_exit=1
--- requetes faux serveur: 0

$ cd /tmp/veille-work-2026-12-12/cc && scripts/cmdfail.sh 2.1.346 /ok text
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur: 2
```

(`/casse json` en 2.1.345 : `cli_exit=0`, même JSON.) Champs du JSON non tronqué (journal `logs/cmdfail3.log`) :

```
$ cd /tmp/veille-work-2026-12-12/cc && CUT=100000 scripts/cmdfail.sh 2.1.346 /casse json | head -1 | python3 -I -c 'import json,sys; d=json.loads(sys.stdin.read()); print({k:d.get(k) for k in ("type","subtype","is_error","result","num_turns")})'
[exit=0]
{'type': 'result', 'subtype': 'success', 'is_error': False, 'result': 'Shell command failed for pattern "!`ls ./absent-veille`": [stderr]\nls: cannot access \'./absent-veille\': No such file or directory', 'num_turns': 0}
```

(2.1.345 : même ligne.) Un autre essai (journal `logs/cmdfail.log`) avec ``!`ls /dossier-absent-veille` `` hors du projet : refus du contrôle de permission (« ls in '/dossier-absent-veille' was blocked »), `cli_exit=0` en 2.1.345, `cli_exit=1` en 2.1.346.

**Doc contre réalité**

| Affirmation (changelog 2.1.346) | Statut | Preuve |
|---|---|---|
| `mcp get` masque les en-têtes secrets comme `Authorization` en `[REDACTED]` | VÉRIFIÉ | `Authorization`, `X-Api-Key`, `Cookie`, `X-Custom-Token` masqués ; en clair en 2.1.345 ; `X-Trace-Id` non masqué |
| … et les valeurs d'environnement secrètes | VÉRIFIÉ, en partie | `API_TOKEN`, `DB_PASSWORD`, `AWS_SECRET_ACCESS_KEY` masqués ; `GITHUB_PAT`, `OPENAI_KEY` restent en clair (choix par nom de variable, NON VÉRIFIÉ dans le code) |
| Secret dans l'URL d'un serveur | hors promesse, observé | `?api_key=` en clair dans `URL:` et dans `mcp list`, dans les deux versions |
| La configuration elle-même n'est pas modifiée | VÉRIFIÉ | les 4 valeurs restent dans `~/.claude.json` |
| `-p` sort en 1, pas 0, quand une commande perso ne peut pas construire son prompt (texte et JSON) | VÉRIFIÉ | `cli_exit` 0 → 1 en text et en json ; aucune requête au modèle ; `/ok` reste à 0 |
| Le JSON signale l'échec | hors promesse, observé | `subtype: success`, `is_error: false` dans les deux versions : seul le code de sortie le dit |
| Cas d'une skill (pas une commande) | NON VÉRIFIÉ | non testé |

**Verdict : PASS** — les deux changements testés se comportent comme annoncé en A/B ; le masquage ne couvre pas tous les noms de variables ni l'URL, et le JSON de `-p` n'indique pas l'échec.

---

### 2. FastMCP 4.2.9 : garde `Host`/`Origin` par défaut quand `run()` écoute sur loopback

- **Sujet** : 3 (harnais) et 4 (MCP). **Ce que ça change pour moi** : un serveur MCP local lancé par `run()` n'est plus joignable par une page web malveillante via rebinding DNS, sans rien changer. En revanche, tout serveur exposé par ngrok ou un reverse proxy renverra 421 après la mise à jour tant qu'on n'ajoute pas l'hôte. **Effort** : ~10 min par serveur exposé derrière un tunnel (ajouter `allowed_hosts`), aucun pour les autres.
- **Source** : https://github.com/PrefectHQ/fastmcp/blob/main/docs/changelog.mdx, entrée `v4.2.9` datée 2026-12-11 : « A server started with `run()` on `127.0.0.1` or `localhost` now rejects requests whose `Host` or `Origin` names another host, with a `421`. […] list the hostname in `FASTMCP_HTTP_ALLOWED_HOSTS` (or pass `allowed_hosts`), or set `host_origin_protection=False` to turn the check off. Servers bound to other addresses, and apps served through `http_app()`, behave as before. » Release : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.9. Date vérifiée sur PyPI : `fastmcp` 4.2.9 publiée le 2026-12-12T00:19:31Z (4.2.8 : 2026-12-09T17:40:48Z).
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=… uv pip install fastmcp==4.2.8` et `==4.2.9` dans `/tmp/veille-work-2026-12-12/fm/`. `scripts/srv.py` : serveur avec un outil `ping`, lancé par `mcp.run(transport="http", …)` (ou `uvicorn` sur `http_app()` si `APP=1`). `scripts/probe.sh <v> <hôte d'écoute>` : lance le serveur sur le port 18995 et envoie un `initialize` MCP avec divers `Host`/`Origin` (curl), affiche le code HTTP. `scripts/client.py` : client du quickstart (`list_tools` + `call_tool`).

**A/B, écoute sur 127.0.0.1** (journal `logs/probe.log`) :

```
$ cd /tmp/veille-work-2026-12-12/fm && scripts/probe.sh 4.2.8 127.0.0.1
[exit=0]
Host 127.0.0.1:18995 (normal)                           -> 200
Host localhost:18995                                    -> 200
Host evil.example                                       -> 200
Host abc.ngrok.app                                      -> 200
Origin http://evil.example                              -> 200
Origin http://localhost:18995                           -> 200
Host 127.0.0.1.evil.example                             -> 200
Host [::1]:18995                                        -> 200
--- journal serveur (lignes Host/421/allow, 5 max):

$ cd /tmp/veille-work-2026-12-12/fm && scripts/probe.sh 4.2.9 127.0.0.1
[exit=0]
Host 127.0.0.1:18995 (normal)                           -> 200
Host localhost:18995                                    -> 200
Host evil.example                                       -> 421
Host abc.ngrok.app                                      -> 421
Origin http://evil.example                              -> 403
Origin http://localhost:18995                           -> 200
Host 127.0.0.1.evil.example                             -> 421
Host [::1]:18995                                        -> 200
--- journal serveur (lignes Host/421/allow, 5 max):
[12/12/26 02:18:49] WARNING  Rejected a request with Host header     http.py:297
                             'evil.example' (421 Misdirected                    
                             that hostname with allowed_hosts                   
                             (FASTMCP_HTTP_ALLOWED_HOSTS), or set               
                             host_origin_protection=False to turn
```

**Quickstart client contre 4.2.9 gardé** (journal `logs/client.log`) :

```
$ cd /tmp/veille-work-2026-12-12/fm && (env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-12/fm v4.2.9/bin/python -I scripts/srv.py 127.0.0.1 18997 >/dev/null 2>&1 & echo $! > srv.pid); sleep 3; for u in http://127.0.0.1:18997/mcp http://localhost:18997/mcp; do echo "== $u"; env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-12/fm v4.2.9/bin/python -I scripts/client.py $u 2>&1 | tail -2; echo client_exit=${PIPESTATUS[0]}; done; kill $(cat srv.pid)
[exit=0]
== http://127.0.0.1:18997/mcp
outils: ['ping']
ping -> pong
client_exit=0
== http://localhost:18997/mcp
outils: ['ping']
ping -> pong
client_exit=0
```

**Réglages et exceptions, 4.2.9** (journal `logs/probe2.log`, sortie filtrée sur 4 lignes par `grep`) :

```
$ cd /tmp/veille-work-2026-12-12/fm && ALLOWED=abc.ngrok.app scripts/probe.sh 4.2.9 127.0.0.1 | grep -E 'evil.example |ngrok|Origin http://evil'
[exit=0]
Host evil.example                                       -> 421
Host abc.ngrok.app                                      -> 200
Origin http://evil.example                              -> 403
Host 127.0.0.1.evil.example                             -> 421

$ cd /tmp/veille-work-2026-12-12/fm && FASTMCP_HTTP_ALLOWED_HOSTS='["abc.ngrok.app"]' scripts/probe.sh 4.2.9 127.0.0.1 | grep -E 'evil.example |ngrok|Origin http://evil'
[exit=0]
Host evil.example                                       -> 421
Host abc.ngrok.app                                      -> 200
Origin http://evil.example                              -> 403
Host 127.0.0.1.evil.example                             -> 421

$ cd /tmp/veille-work-2026-12-12/fm && FASTMCP_HTTP_ALLOWED_HOSTS=abc.ngrok.app scripts/probe.sh 4.2.9 127.0.0.1 | grep -E 'evil.example |ngrok|Origin http://evil'
[exit=0]
scripts/probe.sh: line 18: kill: (2099) - No such process
Host evil.example                                       -> 000
Host abc.ngrok.app                                      -> 000
Origin http://evil.example                              -> 000
Host 127.0.0.1.evil.example                             -> 000

$ cd /tmp/veille-work-2026-12-12/fm && GUARD=false scripts/probe.sh 4.2.9 127.0.0.1 | grep -E 'evil.example |ngrok|Origin http://evil'
[exit=0]
Host evil.example                                       -> 200
Host abc.ngrok.app                                      -> 200
Origin http://evil.example                              -> 200
Host 127.0.0.1.evil.example                             -> 200

$ cd /tmp/veille-work-2026-12-12/fm && scripts/probe.sh 4.2.9 0.0.0.0 | grep -E 'evil.example |ngrok|Origin http://evil'
[exit=0]
Host evil.example                                       -> 200
Host abc.ngrok.app                                      -> 200
Origin http://evil.example                              -> 200
Host 127.0.0.1.evil.example                             -> 200

$ cd /tmp/veille-work-2026-12-12/fm && APP=1 scripts/probe.sh 4.2.9 127.0.0.1 | grep -E 'evil.example |ngrok|Origin http://evil'
[exit=0]
Host evil.example                                       -> 200
Host abc.ngrok.app                                      -> 200
Origin http://evil.example                              -> 200
Host 127.0.0.1.evil.example                             -> 200
```

Cause du `000` avec la valeur simple (le serveur ne démarre pas) :

```
$ cd /tmp/veille-work-2026-12-12/fm && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-12/fm FASTMCP_HTTP_ALLOWED_HOSTS=abc.ngrok.app timeout 20 v4.2.9/bin/python -I scripts/srv.py 127.0.0.1 18996 2>&1 | grep -E 'Error|error|abc' | cut -c1-200 | head -6; echo py_exit=${PIPESTATUS[0]}
[exit=0]
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
  Input should be a valid list [type=list_type, input_value='abc.ngrok.app', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/list_type
py_exit=1
```

**Doc contre réalité**

| Affirmation (changelog v4.2.9) | Statut | Preuve |
|---|---|---|
| `run()` sur loopback refuse un `Host` étranger avec 421 | VÉRIFIÉ | `evil.example`, `abc.ngrok.app`, `127.0.0.1.evil.example` → 421 ; 200 en 4.2.8 |
| … et un `Origin` étranger avec 421 | CONTREDIT (code) | refusé, mais en **403**, pas 421 |
| Les clients locaux normaux passent | VÉRIFIÉ | `127.0.0.1`, `localhost`, `[::1]` → 200 ; client du quickstart OK par les deux noms |
| `allowed_hosts` autorise un tunnel | VÉRIFIÉ | `abc.ngrok.app` → 200, le reste toujours refusé |
| `FASTMCP_HTTP_ALLOWED_HOSTS` autorise un tunnel | VÉRIFIÉ, avec réserve | OK en liste JSON `'["abc.ngrok.app"]'` ; une valeur simple fait planter le démarrage (`ValidationError`, `py_exit=1`) ; le format n'est pas précisé dans le changelog |
| `host_origin_protection=False` coupe le contrôle | VÉRIFIÉ | tout → 200 |
| Écoute sur une autre adresse : comme avant | VÉRIFIÉ | `0.0.0.0` → tout 200 |
| `http_app()` : comme avant | VÉRIFIÉ | `APP=1` (uvicorn) → tout 200 |
| Le journal dit comment autoriser l'hôte | VÉRIFIÉ | avertissement « Rejected a request with Host header 'evil.example' (421 … allowed_hosts (FASTMCP_HTTP_ALLOWED_HOSTS) … » |
| Autres correctifs de sécurité 4.2.9 (middleware des tâches montées, modèles de ressources, OpenAPI, webhooks, ID-JAG) | NON VÉRIFIÉ | non testés |

**Verdict : PASS** — la garde Host fonctionne comme annoncé, et les exceptions aussi ; `Origin` est refusé en 403 au lieu de 421, et la variable d'environnement exige une liste JSON.

---

### 3. Claude Agent SDK TypeScript 0.3.346 : messages de contrôle refusés dans le flux de prompt

- **Sujet** : 1 (Agent SDK) et 3 (harnais). **Ce que ça change pour moi** : un harnais qui relaie dans `query()` des objets JSON venant d'ailleurs ne peut plus se faire injecter un `control_request` qui change le modèle (vu en 0.3.345). Il faut en revanche attraper le `TypeError`, qui termine la requête. **Effort** : ~15 min pour vérifier qu'on n'envoie que des `SDKUserMessage` et gérer l'exception.
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section `0.3.346` : « Changed prompt streams and `Query.streamInput()` to refuse control messages with a `TypeError`, which ends a `query()`; `update_environment_variables` items are skipped with a process warning ». Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.346 publiée le 2026-12-11T18:48:29Z (0.3.345 : 2026-12-10T19:03:29Z).
- **Prérequis** : `npm install @anthropic-ai/claude-agent-sdk@0.3.345` et `@0.3.346` dans `/tmp/veille-work-2026-12-12/sdk/v<v>/` ; CLI Claude Code 2.1.346 du test 1 pour les deux versions. `scripts/ctrl.mjs` : générateur de prompt qui envoie « message 1 », attend le 1er résultat, puis un élément non-utilisateur, puis « message 2 ». `MODE=prompt` : un `control_request` `set_model` → `modele-injecte` dans le générateur ; `MODE=stream` : le même élément via `q.streamInput()` ; `MODE=env` : un élément `update_environment_variables`. `scripts/ctrl.sh <v>` lance le faux `/v1/messages` (port 18998), qui note le modèle de chaque requête. La liste des types refusés lue dans le code installé : `bash_command`, `control_request`, `control_response`, `control_cancel_request`, `queued_notification`, `session_notice`, `workflow_launch`.

Journal `logs/ctrl.log` :

```
$ cd /tmp/veille-work-2026-12-12/sdk && MODE=prompt scripts/ctrl.sh 0.3.345
[exit=0]
result 1: success is_error= false
result 2: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
POST model=modele-injecte -> texte
POST model=modele-injecte -> texte

$ cd /tmp/veille-work-2026-12-12/sdk && MODE=prompt scripts/ctrl.sh 0.3.346
[exit=0]
result 1: success is_error= false
query() a leve: TypeError: A prompt stream may not carry control messages. Send SDKUserMessage items.
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte

$ cd /tmp/veille-work-2026-12-12/sdk && MODE=stream scripts/ctrl.sh 0.3.345
[exit=0]
result 1: success is_error= false
streamInput: accepte
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
POST model=modele-injecte -> texte

$ cd /tmp/veille-work-2026-12-12/sdk && MODE=stream scripts/ctrl.sh 0.3.346
[exit=0]
result 1: success is_error= false
streamInput a leve: TypeError A prompt stream may not carry control messages. Send SDKUserMessage items.
result 2: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
POST model=claude-opus-4-8 -> texte

$ cd /tmp/veille-work-2026-12-12/sdk && MODE=env scripts/ctrl.sh 0.3.345
[exit=0]
result 1: success is_error= false
result 2: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
POST model=claude-opus-4-8 -> texte

$ cd /tmp/veille-work-2026-12-12/sdk && MODE=env scripts/ctrl.sh 0.3.346
[exit=0]
result 1: success is_error= false
(node:2575) [CLAUDE_SDK_ENV_UPDATE_SKIPPED] Warning: An update_environment_variables item in a prompt stream was skipped, so no variable changed in Claude Code. Later ones in this query are skipped too. To change a variable, start a new query with it in option
(Use `node --trace-warnings ...` to show where the warning was created)
node warning: Warning An update_environment_variables item in a prompt stream was skipped, so no variable changed in Claude Code. Later ones in this query are skipped too. To change a variable, start a new query with it in
result 2: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
POST model=claude-opus-4-8 -> texte
```

En 0.3.345 (mode prompt), le serveur reçoit 3 requêtes, dont 2 avec `modele-injecte` ; l'origine de la 3e n'a pas été cherchée.

**Doc contre réalité**

| Affirmation (changelog 0.3.346) | Statut | Preuve |
|---|---|---|
| Un flux de prompt refuse les messages de contrôle avec un `TypeError` | VÉRIFIÉ | `TypeError: A prompt stream may not carry control messages…` ; en 0.3.345 le `set_model` passait et changeait le modèle |
| … ce qui termine `query()` | VÉRIFIÉ (flux de prompt) | `query()` lève, plus aucune requête au modèle, « message 2 » jamais envoyé |
| `Query.streamInput()` refuse aussi | VÉRIFIÉ | `streamInput` lève le même `TypeError`, le modèle reste `claude-opus-4-8` |
| … et termine `query()` | CONTREDIT | après le refus via `streamInput()`, la requête continue : `result 2: success`, 2 requêtes au modèle |
| `update_environment_variables` ignoré avec un avertissement de processus | VÉRIFIÉ | `[CLAUDE_SDK_ENV_UPDATE_SKIPPED] Warning …`, la requête continue |
| Effet réel de `update_environment_variables` en 0.3.345 | NON VÉRIFIÉ | non observable avec ce montage |
| Autres types refusés (`bash_command`, `workflow_launch`…) | NON VÉRIFIÉ | seul `control_request` est testé |

**Verdict : PASS** — le refus fonctionne et ferme un vrai vecteur (changement de modèle en 0.3.345) ; via `streamInput()` la requête n'est pas terminée, contrairement au changelog.

---

## Radar (NON TESTÉ)

- **LangGraph 1.3.3** — `NON TESTÉ`. Publiée sur PyPI le 2026-12-12T00:30:12Z ; `version = "1.3.3"` dans `libs/langgraph/pyproject.toml` de `main`. Notes illisibles ici (API GitHub refusée). Sujet 2.
- **MCP Inspector 2.19.0** — `NON TESTÉ`. Publiée sur npm le 2026-12-11T10:09:59Z. Pas de `CHANGELOG.md` dans le dépôt (404) et pages de release non lues : contenu NON VÉRIFIÉ. Sujets 3 et 4.
- **Claude Agent SDK Python 0.2.192 et 0.2.193** — `NON TESTÉ`. Publiées sur PyPI le 2026-12-11T09:13:40Z et le 2026-12-11T20:40:19Z. Le `CHANGELOG.md` de `main` s'arrête à 0.2.178 : contenu et CLI embarquée NON VÉRIFIÉS. Sujet 1.
- **langchain-anthropic 1.9.1** — `NON TESTÉ`. Publiée sur PyPI le 2026-12-11T23:07:43Z (`pyproject.toml` de `master` à 1.9.1). Notes non lues. Sujet 2.
- **pydantic-ai 2.81.0** — `NON TESTÉ`. Publiée sur PyPI le 2026-12-11T20:50:36Z. Notes non lues. Sujets 3 et 5.
- Hors des 8 : Codex CLI 0.177.3 (paquets npm du 2026-12-11 vers 23:35Z, sujet 5) et FastMCP 3.4.14 (branche 3.x, 2026-12-12T00:19:06Z), non retenus.

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence (sujet 7 sans élément cette semaine).
- **Pas de vraie API** : tout passe par de faux endpoints locaux. Les tests de Claude Code et du SDK ne vérifient rien du comportement du modèle.
- **Accès GitHub** : API refusée pour LangGraph (403) ; notes de LangGraph, de l'Inspector MCP, de langchain-anthropic et de pydantic-ai non lues.
- **Claude Code 2.1.346** : plus de 70 entrées au changelog, deux testées. Le Grep sur fichiers CRLF, `claude purge` sur dossier illisible (on tourne en root, donc les droits ne bloquent pas), la sandbox et OpenTelemetry ne sont pas testés. Le masquage n'a été essayé que sur 9 noms de variables ou d'en-têtes.
- **FastMCP 4.2.9** : seule la garde Host/Origin est testée, pas les autres correctifs de sécurité. Pas de vrai tunnel ngrok : l'en-tête `Host` est simulé par curl.
- **SDK TS 0.3.346** : un seul type de message de contrôle (`control_request` `set_model`) ; CLI 2.1.346 pour les deux versions du SDK.
- **Incident** : une commande de contrôle (`… | head -1 | python3 …`, journal `logs/cmdfail3.log`) a bloqué ~5 min. `head -1` a coupé le tube, le script est mort avant d'arrêter le faux serveur, qui gardait la sortie ouverte. Le faux serveur a été arrêté à la main (`pkill -f "mock_tool.py 18994"`) ; la sortie consignée est complète.
- **Horloge** : durées tirées de `date -u` sur la machine.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — section 2.1.346 ; npm `@anthropic-ai/claude-code` 2.1.346 : 2026-12-11T18:45:41Z ; 2.1.345 : 2026-12-10T19:01:30Z.
- https://github.com/PrefectHQ/fastmcp/blob/main/docs/changelog.mdx — entrée v4.2.9 (2026-12-11) ; https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.9 ; https://pypi.org/project/fastmcp/4.2.9/ : 2026-12-12T00:19:31Z ; 4.2.8 : 2026-12-09T17:40:48Z.
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — section 0.3.346 ; npm `@anthropic-ai/claude-agent-sdk` 0.3.346 : 2026-12-11T18:48:29Z ; 0.3.345 : 2026-12-10T19:03:29Z.
- https://pypi.org/project/langgraph/1.3.3/ — 2026-12-12T00:30:12Z.
- https://www.npmjs.com/package/@modelcontextprotocol/inspector/v/2.19.0 — 2026-12-11T10:09:59Z.
- https://pypi.org/project/claude-agent-sdk/0.2.193/ — 2026-12-11T20:40:19Z ; 0.2.192 : 2026-12-11T09:13:40Z.
- https://pypi.org/project/langchain-anthropic/1.9.1/ — 2026-12-11T23:07:43Z.
- https://pypi.org/project/pydantic-ai/2.81.0/ — 2026-12-11T20:50:36Z.
- https://github.com/NousResearch/hermes-agent — dernier tag `v0.23.6` (`git ls-remote --tags`, 2026-12-12), déjà testé.

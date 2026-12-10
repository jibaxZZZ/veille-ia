# Veille IA — 2026-12-10

## TL;DR

- **Run du 2026-12-10** (fenêtre du 2026-12-03 au 2026-12-10) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau, sans vraie API.
- **Claude Code 2.1.341 : PASS.** `customHeadersHelper` ajoute bien ses en-têtes aux requêtes modèle, ce que 2.1.340 ignore. Il passe avant `ANTHROPIC_CUSTOM_HEADERS`. Un helper en échec ou au JSON invalide n'arrête rien : un avertissement s'affiche, la requête part sans l'en-tête et le code de sortie reste 0. Un helper déclaré dans `<projet>/.claude/settings.json` n'a jamais été appelé, que le projet soit marqué approuvé ou non, et sans avertissement. `claude -p '/compact'` affiche maintenant l'erreur au lieu d'une ligne vide.
- **Claude Agent SDK TypeScript 0.3.341 : PASS.** Un agent invalide dans `agents` faisait disparaître tous les agents en 0.3.340, sans aucun signal. En 0.3.341, les agents valides se chargent et un message système `informational` de niveau `warning` nomme le champ fautif (4 variantes sur 4).
- **FastMCP 4.2.8 : PASS.** Un proxy `create_proxy(..., auth=...)` ne transmet plus le jeton du client au backend (4.2.7 le transmettait). Sans `auth`, le jeton passe toujours, et des `headers=` sur le transport backend restent utilisés.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-10/<élément>/` (`cc`, `sdk`, `fm`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code de sortie du programme testé est affiché à part (`cli_exit=…`, `node_exit=…`).
- **Machine** : Linux x86_64, Node v22.23.5, uv, Python 3.12.3 dans les venvs FastMCP (`uv venv -p 3.12`), Python 3 système (`python3 -I`) pour les faux serveurs. Pas de GPU.
- **Isolation** : la CLI et le SDK tournent sous `env -i HOME=<répertoire temporaire> PATH=…`, avec un faux endpoint `/v1/messages` local. Les processus FastMCP tournent sous `env -i` avec `python -I`. Aucune variable d'environnement de la machine n'est lue. Les clés et jetons (`fausse-cle-test`, `jeton-client-factice`, `jeton-backend-factice`, `jeton-factice-N`) sont des chaînes factices.
- **Détection** : versions et dates tirées des registres officiels (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags` pour Hermes). Les notes viennent des `CHANGELOG.md` officiels (`raw.githubusercontent.com`) et du changelog FastMCP (`docs/changelog.mdx` du dépôt). L'API GitHub est refusée pour les dépôts LangGraph et FastMCP dans cette session.
- **Sélection** : `customHeadersHelper` touche directement les harnais derrière une passerelle à jetons courts (sujets 1 et 3). Le correctif `agents` du SDK TS touche les subagents déclarés en code (sujet 1). Le proxy FastMCP authentifié touche la sécurité des connecteurs MCP (sujets 3 et 4). Hermes Agent : aucun nouveau tag depuis v0.23.6 (déjà testé). Les éléments écartés sont au Radar.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-10/`](scripts-2026-12-10/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-10/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-10/<élément>/scripts/`, puis crée `logs/` (et `proj/` pour `cc` et `sdk`). Installations : voir « Prérequis » de chaque test.
- **Durée** : installations lancées à 02:08 UTC, derniers tests vers 02:11 UTC (`date -u`), plus deux témoins ajoutés après la 1re notation du grader. Bien sous les limites de 10 minutes par test et de 45 minutes au total.

---

## Tests

### 1. Claude Code 2.1.341 — `customHeadersHelper`, erreur de `/compact` en `-p`

- **Sujet** : 1 (Claude Code) et 3 (harnais). **Ce que ça change pour moi** : derrière une passerelle à jeton court, un script peut fournir l'en-tête à chaque lancement, sans jeton figé dans `ANTHROPIC_CUSTOM_HEADERS`. Mais si le script échoue, la routine continue sans l'en-tête et sort en 0 : il faut surveiller la ligne `customHeadersHelper failed` ou les 401 côté passerelle. **Effort** : ~30 min pour écrire le helper et une alerte.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section `2.1.341` : « Added `customHeadersHelper`, a setting for a command that adds HTTP headers to model requests, for gateways that need a short-lived token » ; « Fixed `claude -p` printing a blank line, instead of the error, when a built-in command such as `/compact` fails ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.341 publiée le 2026-12-09T18:20:46Z (2.1.340 : 2026-12-08T20:08:00Z). La page https://code.claude.com/docs/en/settings.md ne mentionne pas encore `customHeadersHelper` (grep à 0 occurrence le 2026-12-10).
- **Prérequis** : `npm install @anthropic-ai/claude-code@2.1.340` et `@2.1.341` dans `/tmp/veille-work-2026-12-10/cc/v<v>/`. `scripts/mock_hdr.py` : faux `/v1/messages` sur le port 18991, qui consigne les en-têtes `x-gw*` de chaque POST et répond `FIN-DU-MOCK`. `scripts/helper.sh` : faux helper qui compte ses appels et, selon `HMODE`, imprime `{"X-Gw-Token": "jeton-factice-N"}` (`ok`), sort en 1 (`fail`) ou imprime du texte non JSON (`badjson`). `scripts/case.sh` écrit `USERSETTINGS` dans `~/.claude/settings.json` ou `PROJSETTINGS` dans `<projet>/.claude/settings.json`, puis lance `claude -p`.

Helper dans les réglages utilisateur, A/B :

```
$ cd /tmp/veille-work-2026-12-10/cc && HMODE=ok USERSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' scripts/case.sh 2.1.340 -p --model claude-opus-4-8 'bonjour'
[exit=0]
FIN-DU-MOCK
cli_exit=0
appels helper: 0
--- requetes faux serveur:
POST /v1/messages x-gw={}

$ cd /tmp/veille-work-2026-12-10/cc && HMODE=ok USERSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
FIN-DU-MOCK
cli_exit=0
appels helper: 1
--- requetes faux serveur:
POST /v1/messages x-gw={"x-gw-token": "jeton-factice-1"}
```

Cas limites sur 2.1.341 : helper en échec, JSON invalide, en-tête aussi fourni par `ANTHROPIC_CUSTOM_HEADERS` :

```
$ cd /tmp/veille-work-2026-12-10/cc && HMODE=fail USERSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
customHeadersHelper failed: exited 1: erreur volontaire
FIN-DU-MOCK
cli_exit=0
appels helper: 1
--- requetes faux serveur:
POST /v1/messages x-gw={}

$ cd /tmp/veille-work-2026-12-10/cc && HMODE=badjson USERSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
customHeadersHelper failed: customHeadersHelper did not return valid JSON
FIN-DU-MOCK
cli_exit=0
appels helper: 1
--- requetes faux serveur:
POST /v1/messages x-gw={}

$ cd /tmp/veille-work-2026-12-10/cc && HMODE=ok USERSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' ENVX='ANTHROPIC_CUSTOM_HEADERS=X-Gw-Token:statique' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
FIN-DU-MOCK
cli_exit=0
appels helper: 1
--- requetes faux serveur:
POST /v1/messages x-gw={"x-gw-token": "jeton-factice-1"}
```

Helper dans les réglages d'un projet, d'abord jamais approuvé (cas d'un dépôt cloné non fiable), puis marqué approuvé (`TRUST=1` écrit `projects["<projet>"].hasTrustDialogAccepted: true` dans `~/.claude.json`) :

```
$ cd /tmp/veille-work-2026-12-10/cc && HMODE=ok PROJSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
FIN-DU-MOCK
cli_exit=0
appels helper: 0
--- requetes faux serveur:
POST /v1/messages x-gw={}

$ cd /tmp/veille-work-2026-12-10/cc && TRUST=1 HMODE=ok PROJSETTINGS='{"customHeadersHelper":"/tmp/veille-work-2026-12-10/cc/scripts/helper.sh"}' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
FIN-DU-MOCK
cli_exit=0
appels helper: 0
--- requetes faux serveur:
POST /v1/messages x-gw={}
```

Témoin : `ANTHROPIC_CUSTOM_HEADERS` seul, sans helper, sur 2.1.341 :

```
$ cd /tmp/veille-work-2026-12-10/cc && ENVX='ANTHROPIC_CUSTOM_HEADERS=X-Gw-Token:statique' scripts/case.sh 2.1.341 -p --model claude-opus-4-8 'bonjour'
[exit=0]
FIN-DU-MOCK
cli_exit=0
appels helper: 0
--- requetes faux serveur:
POST /v1/messages x-gw={"x-gw-token": "statique"}
```

`/compact` sans conversation en `-p`, A/B :

```
$ cd /tmp/veille-work-2026-12-10/cc && scripts/case.sh 2.1.340 -p --model claude-opus-4-8 '/compact'
[exit=0]

cli_exit=0
appels helper: 0
--- requetes faux serveur:

$ cd /tmp/veille-work-2026-12-10/cc && scripts/case.sh 2.1.341 -p --model claude-opus-4-8 '/compact'
[exit=0]
Error: No messages to compact
cli_exit=0
appels helper: 0
--- requetes faux serveur:
```

Tentative sur le correctif `defaultMode` au premier niveau, sans résultat exploitable :

```
$ cd /tmp/veille-work-2026-12-10/cc && USERSETTINGS='{"defaultMode":"default"}' scripts/case.sh 2.1.341 -p --output-format stream-json --verbose --model claude-opus-4-8 'bonjour' | grep -oE '"permissionMode":"[a-zA-Z]+"|cli_exit=.*' | sort | uniq -c
[exit=0]
      1 cli_exit=0
```

(Même sortie en 2.1.340. `case.sh` coupe chaque ligne à 300 caractères, donc le champ `permissionMode` du message init est perdu. Le test ne dit rien.)

| Affirmation (CHANGELOG 2.1.341) | Étiquette | Preuve |
|---|---|---|
| `customHeadersHelper` ajoute des en-têtes HTTP aux requêtes modèle | **VÉRIFIÉ** | `x-gw-token: jeton-factice-1` reçu en 2.1.341, rien en 2.1.340, helper appelé une fois |
| Usage pour un « short-lived token » : rafraîchissement du jeton en cours de session | **NON VÉRIFIÉ** | une seule requête modèle par run ; fréquence d'appel du helper sur une longue session non mesurée, non documentée |
| Priorité du helper sur `ANTHROPIC_CUSTOM_HEADERS` pour un même en-tête (non documentée) | **VÉRIFIÉ** (constat) | seul, `ANTHROPIC_CUSTOM_HEADERS` donne `statique` ; avec le helper, `jeton-factice-1` |
| Helper déclaré dans les réglages de projet (non documenté) | constat | 0 appel, projet approuvé ou non ; cause non établie (portée du réglage ou marquage d'approbation non reconnu) : **NON VÉRIFIÉ** |
| Comportement en cas d'échec du helper (non documenté) | constat | avertissement sur la sortie, requête envoyée sans l'en-tête, `cli_exit=0` (échec et JSON invalide) |
| `claude -p` affiche l'erreur d'une commande intégrée comme `/compact` au lieu d'une ligne vide | **VÉRIFIÉ** | ligne vide en 2.1.340, `Error: No messages to compact` en 2.1.341 ; code de sortie 0 dans les deux cas |
| Sessions qui démarraient en mode auto avec `"defaultMode": "default"` au premier niveau | **NON VÉRIFIÉ** | test raté (sortie tronquée), voir ci-dessus |

**Verdict : PASS** — le helper fonctionne en A/B depuis les réglages utilisateur et l'emporte sur `ANTHROPIC_CUSTOM_HEADERS` ; il n'a pas été appelé depuis les réglages de projet ; son échec est silencieux pour le code de sortie, ce qu'il faut surveiller.

### 2. Claude Agent SDK TypeScript 0.3.341 — un agent invalide ne vide plus la liste

- **Sujet** : 1 (Agent SDK, subagents). **Ce que ça change pour moi** : avant, une faute de frappe dans un seul agent déclaré en code supprimait tous mes subagents sans erreur, et la routine tournait sans eux. Maintenant les autres se chargent et je peux bloquer sur le message système `informational` de niveau `warning`. **Effort** : ~20 min pour monter le SDK et faire échouer le harnais sur ce message.
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section `0.3.341` : « Fixed one invalid definition in the `agents` option silently dropping every agent; valid agents now load, and a warning lists the problems ». Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.341 publiée le 2026-12-09T18:21:44Z (0.3.340 : 2026-12-08T20:09:49Z).
- **Prérequis** : `npm install @anthropic-ai/claude-agent-sdk@0.3.340 zod` et `@0.3.341 zod` dans `/tmp/veille-work-2026-12-10/sdk/v<v>/`. `scripts/mock_hdr.py` (le même faux endpoint) sur le port 18992. `scripts/agents.mjs` lance `query()` avec `agents = { bon: valide, mauvais: <variante BAD> }` et `settingSources: []`, puis affiche les agents du message `init`, les autres messages système et les lignes stderr (callback `stderr`). `scripts/case.sh <version>` l'enveloppe.

Témoin sans agent invalide, puis agent sans `prompt`, A/B :

```
$ cd /tmp/veille-work-2026-12-10/sdk && BAD=aucun scripts/case.sh 0.3.340
[exit=0]
init agents: ["bon","claude","Explore","general-purpose","Plan","statusline-setup"]
result: success is_error= false
query() a leve: non
node_exit=0
requetes: 1

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=aucun scripts/case.sh 0.3.341
[exit=0]
init agents: ["bon","claude","Explore","general-purpose","Plan","statusline-setup"]
result: success is_error= false
query() a leve: non
node_exit=0
requetes: 1

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=sans_prompt scripts/case.sh 0.3.340
[exit=0]
init agents: ["claude","Explore","general-purpose","Plan","statusline-setup"]
result: success is_error= false
query() a leve: non
node_exit=0
requetes: 1

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=sans_prompt scripts/case.sh 0.3.341
[exit=0]
init agents: ["bon","claude","Explore","general-purpose","Plan","statusline-setup"]
system informational {"type":"system","subtype":"informational","content":"Some agent definitions were not loaded, and the session continues without them. Fix these and start a new session:\nmauvais.prompt: Invalid input: expected string, received undefined","level":"war
result: success is_error= false
query() a leve: non
node_exit=0
requetes: 1
```

Trois autres variantes, A/B. Trois lignes de chaque sortie ont été retirées à la rédaction (le journal brut les contient) : `node_exit`, `requetes` et `query() a leve`. Elles valaient `query() a leve: non`, `node_exit=0`, `requetes: 1` dans les 6 cas.

```
$ cd /tmp/veille-work-2026-12-10/sdk && BAD=description_nombre scripts/case.sh 0.3.340
[exit=0]
init agents: ["claude","Explore","general-purpose","Plan","statusline-setup"]
result: success is_error= false

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=description_nombre scripts/case.sh 0.3.341
[exit=0]
init agents: ["bon","claude","Explore","general-purpose","Plan","statusline-setup"]
system informational {"type":"system","subtype":"informational","content":"Some agent definitions were not loaded, and the session continues without them. Fix these and start a new session:\nmauvais.description: Invalid input: expected string, received number","level":"w
result: success is_error= false

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=outils_chaine scripts/case.sh 0.3.340
[exit=0]
init agents: ["claude","Explore","general-purpose","Plan","statusline-setup"]
result: success is_error= false

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=outils_chaine scripts/case.sh 0.3.341
[exit=0]
init agents: ["bon","claude","Explore","general-purpose","Plan","statusline-setup"]
system informational {"type":"system","subtype":"informational","content":"Some agent definitions were not loaded, and the session continues without them. Fix these and start a new session:\nmauvais.tools: Invalid input: expected array, received string","level":"warning"
result: success is_error= false

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=modele_inconnu scripts/case.sh 0.3.340
[exit=0]
init agents: ["claude","Explore","general-purpose","Plan","statusline-setup"]
result: success is_error= false

$ cd /tmp/veille-work-2026-12-10/sdk && BAD=modele_inconnu scripts/case.sh 0.3.341
[exit=0]
init agents: ["bon","claude","Explore","general-purpose","Plan","statusline-setup"]
system informational {"type":"system","subtype":"informational","content":"Some agent definitions were not loaded, and the session continues without them. Fix these and start a new session:\nmauvais.model: Invalid input: expected string, received number","level":"warning
result: success is_error= false
```

(Le message système est coupé à 250 caractères par `agents.mjs`. La variante `modele_inconnu` passe en fait un `model` numérique.)

| Affirmation (CHANGELOG 0.3.341) | Étiquette | Preuve |
|---|---|---|
| Une définition invalide faisait disparaître tous les agents en silence | **VÉRIFIÉ** (en 0.3.340) | `bon` absent de `init agents` dans les 4 variantes, aucun message ni ligne stderr, `is_error=false` |
| Les agents valides se chargent désormais | **VÉRIFIÉ** | `bon` présent dans les 4 variantes en 0.3.341 |
| Un avertissement liste les problèmes | **VÉRIFIÉ** | message `system/informational`, `level: "warning"`, champ fautif nommé (`mauvais.prompt`, `.description`, `.tools`, `.model`) ; rien sur stderr, la session ne lève pas d'exception |
| `customHeadersHelper`, avertissement sandbox Linux, `plugin_errors` étendu, `resumeSessionAt` + `forkSession` | **NON VÉRIFIÉ** | non testés ici (`customHeadersHelper` testé côté CLI au test 1) |

**Verdict : PASS** — le correctif est reproduit en A/B sur 4 variantes ; l'avertissement n'arrive que dans le flux de messages, pas sur stderr.

### 3. FastMCP 4.2.8 — un proxy authentifié ne transmet plus le jeton du client

- **Sujet** : 3 (harnais : permissions) et 4 (MCP et connecteurs). **Ce que ça change pour moi** : un proxy MCP qui protège un backend avec `auth=` ne fait plus fuir le jeton de l'utilisateur vers ce backend. Si le backend a besoin d'un jeton, il faut le donner explicitement par `headers=` ou `auth=` sur le transport backend, sinon l'appel arrive sans `Authorization`. **Effort** : ~15 min par proxy pour vérifier qu'aucun backend ne comptait sur le jeton relayé.
- **Source** : https://github.com/PrefectHQ/fastmcp/blob/main/docs/changelog.mdx, entrée `v4.2.8` datée 2026-12-09 : « Authenticated proxies no longer forward the client's token. A proxy built with `create_proxy(..., auth=...)` used to accept the client's bearer token and then send that same `Authorization` header to the backend […] It now drops the header when its own auth accepted the request. If the backend needs credentials, set them on the backend transport with `headers=` or `auth=`. Proxies without `auth` keep forwarding headers as before. » (PR https://github.com/PrefectHQ/fastmcp/pull/7156). Release : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.8. Date vérifiée sur PyPI : `fastmcp` 4.2.8 publiée le 2026-12-09T17:40:48Z (4.2.7 : 2026-12-04T18:16:24Z).
- **Prérequis** : `uv venv -p 3.12 venv-<v>` puis `uv pip install fastmcp==<v>` (4.2.7 et 4.2.8) dans `/tmp/veille-work-2026-12-10/fm/`. `scripts/backend.py` : serveur MCP HTTP sur 18993 dont l'outil `whoami` renvoie l'en-tête `Authorization` reçu. `scripts/proxy.py` : `create_proxy` HTTP sur 18994, avec `auth=StaticTokenVerifier(...)` si `AUTH=1`, et un transport backend portant `Authorization: Bearer jeton-backend-factice` si `BACKHDR=1`. `scripts/client.py` appelle `whoami` à travers le proxy avec le jeton donné. `scripts/case.sh <version> [jeton]` enchaîne le tout.

Proxy authentifié, A/B :

```
$ cd /tmp/veille-work-2026-12-10/fm && AUTH=1 scripts/case.sh 4.2.7 jeton-client-factice
[exit=0]
fastmcp 4.2.7 AUTH=1 BACKHDR=0
backend a recu Authorization = Bearer jeton-client-factice

$ cd /tmp/veille-work-2026-12-10/fm && AUTH=1 scripts/case.sh 4.2.8 jeton-client-factice
[exit=0]
fastmcp 4.2.8 AUTH=1 BACKHDR=0
backend a recu Authorization = ABSENT
```

Proxy sans `auth`, puis proxy authentifié avec en-tête propre au backend, A/B :

```
$ cd /tmp/veille-work-2026-12-10/fm && scripts/case.sh 4.2.7 jeton-client-factice
[exit=0]
fastmcp 4.2.7 AUTH=0 BACKHDR=0
backend a recu Authorization = Bearer jeton-client-factice

$ cd /tmp/veille-work-2026-12-10/fm && AUTH=1 BACKHDR=1 scripts/case.sh 4.2.7 jeton-client-factice
[exit=0]
fastmcp 4.2.7 AUTH=1 BACKHDR=1
backend a recu Authorization = Bearer jeton-backend-factice

$ cd /tmp/veille-work-2026-12-10/fm && scripts/case.sh 4.2.8 jeton-client-factice
[exit=0]
fastmcp 4.2.8 AUTH=0 BACKHDR=0
backend a recu Authorization = Bearer jeton-client-factice

$ cd /tmp/veille-work-2026-12-10/fm && AUTH=1 BACKHDR=1 scripts/case.sh 4.2.8 jeton-client-factice
[exit=0]
fastmcp 4.2.8 AUTH=1 BACKHDR=1
backend a recu Authorization = Bearer jeton-backend-factice
```

Jeton client refusé par le proxy 4.2.8 :

```
$ cd /tmp/veille-work-2026-12-10/fm && AUTH=1 scripts/case.sh 4.2.8 mauvais-jeton
[exit=0]
fastmcp 4.2.8 AUTH=1 BACKHDR=0
client erreur: MCPError Server returned an error response
```

Tentative sur `enabled=False` (autre point de la release), avec la même erreur dans les deux versions :

```
$ cd /tmp/veille-work-2026-12-10/fm && venv-4.2.8/bin/python -I scripts/enabled.py
[exit=1]
Traceback (most recent call last):
  File "/tmp/veille-work-2026-12-10/fm/scripts/enabled.py", line 6, in <module>
    @tool(enabled=False)
     ^^^^^^^^^^^^^^^^^^^
TypeError: tool() got an unexpected keyword argument 'enabled'
```

(Le décorateur autonome `fastmcp.tools.tool` n'accepte pas `enabled`. Le champ existe dans la dataclass `ToolMeta`, mais je n'ai pas trouvé de chemin public pour le régler. Erreur de mon script, pas de FastMCP.)

| Affirmation (changelog v4.2.8) | Étiquette | Preuve |
|---|---|---|
| Un proxy avec `auth=` ne transmet plus l'`Authorization` du client au backend | **VÉRIFIÉ** | `Bearer jeton-client-factice` reçu en 4.2.7, `ABSENT` en 4.2.8 |
| Les identifiants du backend se règlent par `headers=` sur le transport backend | **VÉRIFIÉ** | `Bearer jeton-backend-factice` reçu en 4.2.7 et 4.2.8 avec `BACKHDR=1` |
| Les proxys sans `auth` transmettent toujours les en-têtes | **VÉRIFIÉ** | `Bearer jeton-client-factice` reçu en 4.2.8 avec `AUTH=0` |
| Un jeton client invalide est refusé par le proxy | **VÉRIFIÉ** | `MCPError` côté client avec `mauvais-jeton` (corps exact de la réponse non consigné) |
| Composants `enabled=False` dans `ToolMeta` masqués et non appelables | **NON VÉRIFIÉ** | script invalide, voir ci-dessus |
| Découverte de la config projet Claude Code, `keep_alive` du `Client`, stdio sans handshake | **NON VÉRIFIÉ** | non testés |

**Verdict : PASS** — la fin de la transmission du jeton client est reproduite en A/B, et les deux cas qui doivent rester inchangés le sont.

---

## Radar (NON TESTÉ)

| Élément | Version / date (registre) | Pourquoi pas testé | Statut |
|---|---|---|---|
| anthropic SDK Python — outils async (`wait_20261101`, `capabilities.async_tools`), `permission_policy` des outils custom Managed Agents ; flux muet coupé à 5 min au lieu de 10 ; signature AWS sur un seul instantané d'identifiants | 2.19.0 / PyPI 2026-12-09T18:49:56Z | quota de 3 tests ; le délai de 5 min est testable au prochain run (sujet 1 : Managed Agents) | NON TESTÉ |
| Claude Code 2.1.341 — sandbox : identifiants SSH et cloud plus lisibles par défaut (`sandbox.credentials.preset`) ; `claude -p` s'arrête avant de reprendre la session d'un autre compte (`--allow-account-switch`, en déploiement) ; sessions de fond qui demandent l'approbation du dossier | 2.1.341 / npm 2026-12-09T18:20:46Z | sandbox Linux non disponible ici, changement de compte en déploiement progressif ; à lire avant de mettre à jour des routines (sujets 1 et 3) | NON TESTÉ |
| LangGraph | 1.3.1 / PyPI 2026-12-10T01:27:57Z | notes non lues (API GitHub refusée), publiée il y a moins d'une heure au moment de la détection | NON TESTÉ |
| openai-agents | 0.27.0 / PyPI 2026-12-09T18:31:07Z | concurrent (sujet 5) ; notes non lues | NON TESTÉ |
| deepagents | 0.7.48 / PyPI 2026-12-09T22:28:51Z (0.7.47 le même jour) | notes non lues ; quota de 3 tests atteint | NON TESTÉ |

## Limites

- **Pas de GPU** : aucun test de performance. Le sujet 7 (inférence) n'a rien donné de testable ce run (vLLM 0.35.0 du 2026-12-08 vu sur PyPI, non lu).
- **Pas de vraie API** : Claude Code et le SDK TS ne parlent qu'à un faux endpoint local. Le comportement d'une vraie passerelle face à une requête sans l'en-tête du helper (401) n'est pas testé.
- **Claude Code** : fréquence d'appel de `customHeadersHelper` sur une longue session et en cas d'erreur 401 : NON VÉRIFIÉ (une seule requête par run). Le correctif `defaultMode` n'a pas pu être lu (sortie tronquée par mon script). Le reste du très long CHANGELOG 2.1.341 n'est pas testé.
- **SDK TS** : seules 4 variantes invalides ; un agent au nom invalide ou un `agents` non-objet ne sont pas testés.
- **FastMCP** : testé en HTTP streamable uniquement, avec `StaticTokenVerifier` ; un proxy OAuth réel et les autres transports (SSE) ne sont pas testés. Le point `enabled=False` est NON VÉRIFIÉ.
- **Accès** : l'API GitHub est refusée pour les dépôts LangGraph et FastMCP dans cette session. Les notes FastMCP viennent du fichier `docs/changelog.mdx` du dépôt.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — 2.1.341, npm 2026-12-09T18:20:46Z
- https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.341 — 2026-12-09
- https://code.claude.com/docs/en/settings.md — consultée le 2026-12-10 (pas d'entrée `customHeadersHelper`)
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — 0.3.341, npm 2026-12-09T18:21:44Z
- https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk/v/0.3.341 — 2026-12-09
- https://github.com/PrefectHQ/fastmcp/blob/main/docs/changelog.mdx — v4.2.8 datée 2026-12-09
- https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.8 — 2026-12-09
- https://pypi.org/project/fastmcp/4.2.8/ — 2026-12-09T17:40:48Z
- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — 2.19.0 (2026-12-09)
- https://pypi.org/project/anthropic/2.19.0/ — 2026-12-09T18:49:56Z
- https://pypi.org/project/langgraph/1.3.1/ — 2026-12-10T01:27:57Z
- https://pypi.org/project/openai-agents/0.27.0/ — 2026-12-09T18:31:07Z
- https://pypi.org/project/deepagents/0.7.48/ — 2026-12-09T22:28:51Z
- https://github.com/NousResearch/hermes-agent (tags, dernier v0.23.6) — vérifié le 2026-12-10

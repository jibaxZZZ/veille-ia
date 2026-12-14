# Veille IA — 2026-12-14

## TL;DR

- **Run du 2026-12-14** (fenêtre du 2026-12-07 au 2026-12-14) : **6 éléments détectés, 3 testés (3 PASS), 3 au Radar.** Tests A/B contre la version précédente, en local, avec de faux serveurs. Aucune vraie API n'a été appelée.
- **`langchain-anthropic` 1.9.1 : PASS.** Un flux Claude coupé avant `message_delta`/`stop_reason` était rendu comme une réponse complète en 1.9.0 (`'Reponse partiel'`). En 1.9.1 il lève `IncompleteStreamError` en `stream`, `astream` et `invoke(streaming=True)`, et `with_retry` relance (2 requêtes, réponse complète). L'opt-out et les `base_url` personnalisées gardent l'ancien comportement.
- **MCP Inspector 2.19.0 (CLI) : PASS.** Un `--method` non supporté est maintenant refusé avec son propre message, même si on passe aussi `--tool-name` ou `--log-level`. En 2.18.0, c'était le message sur l'option inutile qui sortait. Les refus d'arguments portent le code `usage` au lieu de `error`. Le code de sortie reste 1.
- **pydantic-ai 2.81.0 : PASS.** Avec `MCPToolset(log_level=…)`, un serveur qui répond « Method not found » à `logging/setLevel` faisait échouer la connexion en 2.80.0 (`MCPError`). En 2.81.0, la connexion se fait avec un `UserWarning`. Les autres erreurs (-32603) remontent toujours.
- Pas de nouvelle version de Claude Code (2.1.346), de l'Agent SDK TS (0.3.346) ni de Hermes Agent (v0.23.6), toutes déjà testées. Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-14/<élément>/` (`lca`, `insp`, `pai`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"` (copie de celui des runs précédents). Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** (toujours 0 ici, car chaque commande finit par un `echo`) et la sortie tronquée à 40 lignes. Le vrai code de sortie du programme est affiché à part (`py_exit=…`, `cli_exit=…`, `pipestatus=…`).
- **Machine** : Linux x86_64, Python 3.12 dans des venvs `uv venv -p 3.12` (uv 0.11.32), Node v22.23.5 et npm 10.9.9, Python 3 système (`python3 -I`) pour les faux serveurs MCP. Pas de GPU.
- **Isolation** : chaque test tourne sous `env -i HOME=<répertoire de travail> PATH=…`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` est une chaîne inventée pour le test.
- **Détection** : versions et dates tirées des registres (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags` pour Hermes Agent). Notes lues avec WebFetch sur les pages des releases GitHub (Inspector, langchain-anthropic, pydantic-ai, Codex, claude-agent-sdk-python) et sur la PR langchain #42365. L'API GitHub (`gh api`) renvoie 403 pour ces dépôts dans cette session.
- **Sélection** : les 3 éléments qui avaient des notes lisibles et un correctif testable sans compte. `langchain-anthropic` 1.9.1 (sujets 2 et 3 : reprise sur erreur en LangGraph/LangChain). MCP Inspector 2.19.0 (sujets 3 et 4 : outillage MCP, CLI en CI). pydantic-ai 2.81.0 (sujets 3 et 4 : harnais concurrent, connexion MCP). Pour Inspector et pydantic-ai, j'ai choisi un correctif testable en CLI ou en Python parmi des dizaines. Les correctifs de sécurité de l'interface web d'Inspector ne sont pas testés.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions (dernières lignes : langchain-anthropic 1.9.0, mcp-inspector 2.18.0, pydantic-ai 2.77.0).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-14/`](scripts-2026-12-14/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-14/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-14/<élément>/scripts/`, puis crée `logs/`.
- **Durée** : premières installations à 02:12 UTC, derniers tests vers 02:17 UTC (`date -u` sur la machine ; horloge NON VÉRIFIÉE face à une horloge externe). Chaque test a duré moins de 2 min.

---

## Tests

### 1. `langchain-anthropic` 1.9.1 : un flux sans signal de fin lève `IncompleteStreamError`

- **Sujet** : 2 (LangGraph/LangChain) et 3 (reprise sur erreur). **Ce que ça change pour moi** : un agent LangGraph sur Claude ne prend plus une réponse coupée par le réseau pour une réponse finale. Il faut traiter cette exception (relance) là où l'agent streame. **Effort** : ~10 min (montée de version + `with_retry` ou gestion de l'exception) ; ~30 min pour vérifier les passerelles avec `base_url`, qui ne sont pas couvertes.
- **Source** : https://github.com/langchain-ai/langchain/releases/tag/langchain-anthropic%3D%3D1.9.1 (« feat(anthropic): require a finish signal by default on Anthropic's own API (#42365) ») et https://github.com/langchain-ai/langchain/pull/42365 (fusionnée le 2026-12-10, selon la page). Date vérifiée sur PyPI : 1.9.1 publiée le 2026-12-11T23:07:43Z. Référence A/B : 1.9.0.
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "langchain-anthropic==<v>" "langchain-core==1.9.4"` pour 1.9.0 et 1.9.1. Résultat : anthropic 2.20.0, httpx 0.29.0 dans les deux venvs ; 1.9.1 exige `langchain-core>=1.9.4` (métadonnées PyPI). Le faux serveur est un `httpx2.MockTransport` passé en `http_client`/`http_async_client`. L'URL de base par défaut est donc conservée (`api.anthropic.com`), et la PR dit que la vérification reste active dans ce cas. Le flux simulé envoie `message_start`, `content_block_start` et un delta `"Reponse partiel"`, puis se ferme (scénarios `trunc_*`). Le scénario `full_*` envoie aussi la suite, `message_delta` (`stop_reason: end_turn`) et `message_stop`.

**Affirmations de la doc et résultat**

| Affirmation (PR #42365) | Étiquette |
|---|---|
| ChatAnthropic « raises a retryable `IncompleteStreamError` » quand un flux finit sans stop reason, au lieu de rendre la réponse partielle | **VÉRIFIÉ** en `stream`, `astream`, `invoke(streaming=True)` (1.9.0 : texte partiel rendu, `stop_reason=None`) |
| « retryable » | **VÉRIFIÉ** : `is_retryable = True` dans `langchain_core/exceptions.py`, et `with_retry(stop_after_attempt=2)` fait 2 requêtes et rend la réponse complète (1.9.0 : 1 requête, réponse partielle rendue) |
| « Set `require_finish_signal=False` to turn it off » | **VÉRIFIÉ** (texte partiel rendu, pas d'exception) |
| Active avec l'URL par défaut et un `http_client` personnalisé | **VÉRIFIÉ** |
| Désactivée avec une `base_url` personnalisée ou `ANTHROPIC_BASE_URL` | **VÉRIFIÉ** (les deux : texte partiel rendu en 1.9.1) |
| Désactivée avec `client`/`async_client` personnalisés, Bedrock, Vertex, Foundry, `ChatAnthropicBedrock`… ; active derrière la passerelle LangSmith ; `stream_events` v3 | **NON VÉRIFIÉ** (non testés) |
| Un flux complet n'est pas affecté | **VÉRIFIÉ** (`'Reponse partielle complete.'`, `end_turn`, dans les deux versions) |

**Commandes et sorties** (extraits de `logs/finish.log`, chaque bloc = une commande `bin/run`)

```
$ env -i HOME=/tmp/veille-work-2026-12-14/lca PATH=/usr/bin:/bin v1.9.0/bin/python -I scripts/finish.py trunc_stream; echo py_exit=$?
[exit=0]
langchain-anthropic 1.9.0 | scenario trunc_stream
RESULT text= 'Reponse partiel' stop_reason= None
requetes HTTP = 1 hote = api.anthropic.com
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-14/lca PATH=/usr/bin:/bin v1.9.1/bin/python -I scripts/finish.py trunc_stream; echo py_exit=$?
[exit=0]
langchain-anthropic 1.9.1 | scenario trunc_stream
EXCEPTION langchain_core.exceptions.IncompleteStreamError mro= ['IncompleteStreamError', 'ModelError', 'LangChainException', 'Exception', 'BaseException'] | ChatAnthropic stream ended without a finish signal, so the response may be incomplete. If this model doesn't send a finish reason, set `require_finish_signal=False`.
requetes HTTP = 1 hote = api.anthropic.com
py_exit=0
```

Les autres scénarios ont la même commande, avec un autre argument (`py_exit=0` partout, car le script capture l'exception) :

| Scénario | 1.9.0 | 1.9.1 |
|---|---|---|
| `full_stream` | `RESULT text= 'Reponse partielle complete.' stop_reason= end_turn` | idem |
| `trunc_astream` | `RESULT text= 'Reponse partiel'` | `EXCEPTION langchain_core.exceptions.IncompleteStreamError …` |
| `trunc_invoke_streaming` | `RESULT text= 'Reponse partiel' stop_reason= None` | `EXCEPTION langchain_core.exceptions.IncompleteStreamError …` |
| `trunc_optout` (`require_finish_signal=False`) | `RESULT text= 'Reponse partiel' stop_reason= None` | idem |
| `trunc_baseurl` (`base_url=https://passerelle.example.test`) | `RESULT text= 'Reponse partiel' …`, `hote = passerelle.example.test` | idem |

```
$ env -i HOME=/tmp/veille-work-2026-12-14/lca PATH=/usr/bin:/bin ANTHROPIC_BASE_URL=https://passerelle-env.example.test v1.9.1/bin/python -I scripts/finish.py trunc_stream; echo py_exit=$?
[exit=0]
langchain-anthropic 1.9.1 | scenario trunc_stream
RESULT text= 'Reponse partiel' stop_reason= None
requetes HTTP = 1 hote = passerelle-env.example.test
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-14/lca PATH=/usr/bin:/bin v1.9.0/bin/python -I scripts/retry.py; echo py_exit=$?
[exit=0]
langchain-anthropic 1.9.0
RESULT text= 'essai1' | requetes HTTP = 1
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-14/lca PATH=/usr/bin:/bin v1.9.1/bin/python -I scripts/retry.py; echo py_exit=$?
[exit=0]
langchain-anthropic 1.9.1
RESULT text= 'essai2' | requetes HTTP = 2
py_exit=0
```

**Incident** : la 1re série passait un `httpx.Client`. Les 12 appels ont échoué avec `TypeError: Invalid http_client argument; httpx.Client is from the httpx package, but this SDK uses httpx2. Use httpx2.Client instead.` (anthropic 2.20.0, `py_exit=0`, 0 requête). J'ai corrigé le script (`import httpx2 as httpx`, httpx2 2.18.1) et vidé le journal avant de relancer. À retenir : avec anthropic 2.20.0, un `http_client` personnalisé doit être un client `httpx2`.

**Verdict : PASS.** Un flux coupé lève désormais une exception relançable au lieu de rendre une réponse tronquée. L'opt-out et les exclusions annoncées (`base_url`, `ANTHROPIC_BASE_URL`) se comportent comme le dit la PR.

---

### 2. MCP Inspector 2.19.0 (CLI) : `--method` non supporté refusé en premier, code `usage`

- **Sujet** : 3 (harnais, CI) et 4 (MCP). **Ce que ça change pour moi** : un script de CI qui distingue les fautes de frappe des erreurs serveur peut tester `error.code == "usage"`. Le code de sortie (1) ne permet pas de faire la différence. **Effort** : ~5 min (épingler 2.19.0 dans les scripts de CI) ; ~15 min si un script lit `error.code`.
- **Source** : https://github.com/modelcontextprotocol/inspector/releases/tag/2.19.0, avec les entrées « Report every command-line refusal with envelope code "usage" » (#3177) et « CLI: refuse an unsupported --method before its method-specific flags » (#3192). Page lue avec WebFetch, datée du « 11 Dec » sans année. Date vérifiée sur npm : 2.19.0 publiée le 2026-12-11T10:09:59Z. Référence A/B : 2.18.0 (npm, 2026-12-05T03:44:25Z).
- **Prérequis** : `mkdir n<v> && cd n<v> && npm init -y && npm install @modelcontextprotocol/inspector@<v>` pour 2.18.0 et 2.19.0. Serveur MCP stdio minimal `scripts/srv.py <journal>`, écrit à la main (JSON-RPC ligne par ligne, un outil `echo`). Il écrit `SPAWN` au démarrage et `RECV <méthode>` pour chaque message reçu.

**Affirmations de la doc et résultat**

| Affirmation (release 2.19.0) | Étiquette |
|---|---|
| « refuse an unsupported --method before its method-specific flags » | **VÉRIFIÉ** : `--method foo/bar` avec `--tool-name echo` ou `--log-level debug` → `Unsupported method: foo/bar…` en 2.19.0. En 2.18.0, le refus parlait de l'option (`--tool-name applies only to --method tools/call…`) |
| « Report every command-line refusal with envelope code "usage" » | **VÉRIFIÉ** sur 3 refus (méthode inconnue, méthode inconnue + option, `tools/call` sans `--tool-name`) : `"code":"usage"` en 2.19.0, `"code":"error"` en 2.18.0. « every » : **NON VÉRIFIÉ** (3 cas sur l'ensemble des refus possibles) |
| L'enveloppe d'erreur va sur stderr (`--help`) | **VÉRIFIÉ** (0 octet sur stdout, enveloppe sur stderr, dans les deux versions) |
| Correctifs de sécurité (vues MCP App, autorisation entreprise, visionneuse de contenu > 256 KiB, révocation de jetons), DPoP, TUI | **NON VÉRIFIÉ** (interface web/TUI, non testées) |

**Commandes et sorties** (`B` = `env -i HOME=/tmp/veille-work-2026-12-14/insp PATH=/usr/bin:/bin:/opt/node22/bin n<v>/node_modules/.bin/mcp-inspector --cli`, `S` = `python3 -I scripts/srv.py logs/srv-<v>.log` ; les commandes ont été journalisées en entier, comme ci-dessous)

```
$ timeout 60 env -i HOME=/tmp/veille-work-2026-12-14/insp PATH=/usr/bin:/bin:/opt/node22/bin n2.19.0/node_modules/.bin/mcp-inspector --cli python3 -I scripts/srv.py logs/srv-2.19.0.log --method tools/call --tool-name echo --tool-arg t=bonjour --format json; echo cli_exit=$?
[exit=0]
{"result":{"content":[{"type":"text","text":"echo:bonjour"}]}}
cli_exit=0

$ timeout 60 env -i HOME=/tmp/veille-work-2026-12-14/insp PATH=/usr/bin:/bin:/opt/node22/bin n2.19.0/node_modules/.bin/mcp-inspector --cli python3 -I scripts/srv.py logs/srv-2.19.0.log --method foo/bar --tool-name echo --format json; echo cli_exit=$?
[exit=0]
{"error":{"code":"usage","message":"Unsupported method: foo/bar. Supported --cli methods: initialize, tools/list, tools/call, resources/list, resources/read, resources/templates/list, prompts/list, prompts/get, logging/setLevel, skills/list, skills/get, resources/directory/read, events/list, events/poll, servers/list, servers/show, servers/add, servers/edit, servers/remove."}}
cli_exit=1

$ timeout 60 env -i HOME=/tmp/veille-work-2026-12-14/insp PATH=/usr/bin:/bin:/opt/node22/bin n2.18.0/node_modules/.bin/mcp-inspector --cli python3 -I scripts/srv.py logs/srv-2.18.0.log --method foo/bar --tool-name echo --format json; echo cli_exit=$?
[exit=0]
{"error":{"code":"error","message":"--tool-name applies only to --method tools/call; it has no effect with --method foo/bar."}}
cli_exit=1
```

| Arguments | 2.18.0 | 2.19.0 |
|---|---|---|
| `--method tools/list` (quickstart) | liste `echo`, `cli_exit=0` | idem |
| `--method foo/bar --tool-name echo` (sans `--format`) | `{"error":{"code":"error","message":"--tool-name applies only to --method tools/call; …"}}`, `cli_exit=1` | `{"error":{"code":"usage","message":"Unsupported method: foo/bar. …"}}`, `cli_exit=1` |
| `--method foo/bar --log-level debug --format json` | `{"error":{"code":"error","message":"--log-level applies only to --method logging/setLevel; it has no effect with --method foo/bar."}}`, `cli_exit=1` | `{"error":{"code":"usage","message":"Unsupported method: foo/bar. …"}}`, `cli_exit=1` |
| `--method foo/bar --format json` (stderr seul) | `{"error":{"code":"error","message":"Unsupported method: foo/bar. …"}}`, `cli_exit=1` | `{"error":{"code":"usage", …}}`, `cli_exit=1` |
| `--method tools/call --format json` (sans `--tool-name`) | `{"error":{"code":"error","message":"Tool name is required for tools/call method. Use --tool-name to specify the tool name."}}`, `cli_exit=1` | même message, `"code":"usage"`, `cli_exit=1` |

Journal du serveur (identique dans les deux versions) : aucun `SPAWN` pour les 3 appels `foo/bar`, donc le refus se fait avant de lancer le serveur. Pour `tools/call` sans `--tool-name`, on a `SPAWN`, `RECV initialize`, `RECV notifications/initialized`, `RECV tools/list` : le serveur est lancé et interrogé avant le refus, dans les deux versions (constat, pas une affirmation de la doc).

**Verdict : PASS.** Les deux changements de CLI annoncés sont observés. Rien n'a régressé sur le quickstart, et le code de sortie n'a pas changé.

---

### 3. pydantic-ai 2.81.0 : `MCPToolset(log_level=…)` survit à un serveur sans `logging/setLevel`

- **Sujet** : 3 (harnais concurrent : Pax/pydantic-ai-harness) et 4 (MCP). **Ce que ça change pour moi** : on peut fixer `log_level` sans risquer de casser la connexion aux serveurs MCP qui n'implémentent pas le logging. Ça ne change rien pour moi tant que je n'utilise pas pydantic-ai. **Effort** : ~5 min (montée de version) ; 0 si `log_level` n'est pas utilisé.
- **Source** : https://github.com/pydantic/pydantic-ai/releases/tag/v2.81.0, entrée « `MCPToolset` warns instead of failing when a server answers `logging/setLevel` with `-32601` (#16535) ». Page lue avec WebFetch, datée du 2026-12-11. Date vérifiée sur PyPI : pydantic-ai 2.81.0 publiée le 2026-12-11T20:50:36Z, pydantic-ai-slim 2.81.0 le 2026-12-11T20:50:45Z. Docstring installée (`pydantic_ai/mcp.py`) : « A server that answers `logging/setLevel` with "method not found" also warns, and the connection continues. » Référence A/B : 2.80.0.
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "pydantic-ai-slim[mcp]==<v>"` pour 2.80.0 et 2.81.0 (mcp 2.3.0 et fastmcp-slim 4.2.5 dans les deux). Serveur stdio `scripts/srv.py <journal> <mode>`, dérivé de celui du test 2, qui annonce la capacité `logging`. Pour `logging/setLevel`, il répond -32601 (`notfound`), -32603 (`internal`) ou `{}` (`ok`). Le client est `fastmcp.Client(StdioTransport("/usr/bin/python3", …))`, passé à `MCPToolset`.

**Affirmations de la doc et résultat**

| Affirmation | Étiquette |
|---|---|
| Un serveur qui répond -32601 à `logging/setLevel` → avertissement, la connexion continue | **VÉRIFIÉ** (2.80.0 : `MCPError Method not found`, connexion perdue ; 2.81.0 : `UserWarning`, outils listés) |
| Les autres erreurs ne sont pas avalées (code : `if e.error.code != METHOD_NOT_FOUND: raise`) | **VÉRIFIÉ** (-32603 → `MCPError boom interne` dans les deux versions) |
| `logging/setLevel` est bien envoyé quand `log_level` est fixé | **VÉRIFIÉ** (`RECV logging/setLevel` dans le journal du serveur, 6 fois pour 6 connexions avec `log_level`) |
| Session « moderne » : avertissement sans envoi | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (extraits de `logs/loglevel.log`)

```
$ env -i HOME=/tmp/veille-work-2026-12-14/pai PATH=/usr/bin:/bin timeout 120 v2.80.0/bin/python -I scripts/loglevel.py logs/srv.log notfound debug; echo py_exit=$?
[exit=0]
pydantic-ai-slim 2.80.0 | mode serveur = notfound | log_level = debug
EXCEPTION MCPError | Method not found
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-14/pai PATH=/usr/bin:/bin timeout 120 v2.81.0/bin/python -I scripts/loglevel.py logs/srv.log notfound debug; echo py_exit=$?
[exit=0]
pydantic-ai-slim 2.81.0 | mode serveur = notfound | log_level = debug
CONNEXION OK, outils = ['echo']
WARNING UserWarning | `log_level` was not applied: MCPToolset(client=<fastmcp.client.client.Client object at 0x7fd94af02270>) does not handle `logging/setLevel`.
py_exit=0
```

| Mode serveur / `log_level` | 2.80.0 | 2.81.0 |
|---|---|---|
| `internal debug` | `EXCEPTION MCPError \| boom interne` | idem |
| `ok debug` | `CONNEXION OK, outils = ['echo']` | idem |
| `notfound none` | `CONNEXION OK, outils = ['echo']` (pas de `setLevel` envoyé) | idem |

Remarque : le message d'avertissement désigne le serveur par la représentation de l'objet `Client`, pas par un nom lisible.

**Verdict : PASS.** Le correctif annoncé est observé. Les erreurs autres que « method not found » remontent toujours.

---

## Radar (NON TESTÉ)

| Élément | Version | Date (registre) | Pourquoi pas testé | Source |
|---|---|---|---|---|
| Claude Agent SDK Python | 0.2.193 | 2026-12-11T20:40:19Z (PyPI) | NON TESTÉ : releases GitHub sans notes (0.2.190–0.2.192), 0.2.193 absente de la page, `CHANGELOG.md` arrêté à 0.2.178. Contenu NON VÉRIFIÉ | https://pypi.org/project/claude-agent-sdk/ |
| Codex CLI | 0.177.4 (0.177.0 le 11/12) | 2026-12-12 (npm, binaires 22:08–22:11Z) | NON TESTÉ : nécessite un compte OpenAI ; la 0.177.3 passe le modèle par défaut à « GPT-6.3 Astra » (aussi sur Bedrock/Vertex), et la 0.177.0 apporte `never` avec réseau restreint (#66514) et une restriction d'outils par étape (#66530) | https://github.com/openai/codex/releases |
| MCP Inspector 2.19.0 — sécurité web | 2.19.0 | 2026-12-11T10:09:59Z (npm) | NON TESTÉ : les vues MCP App ne peuvent plus appeler d'outils masqués (GHSA-6977-jcvm-w66h), visionneuse plafonnée à 256 KiB (GHSA-77rc-j3p4-jpf5). Il faut l'interface web et un navigateur, hors budget. Fin de vie de la 1.x le 2027-01-01 | https://github.com/modelcontextprotocol/inspector/releases/tag/2.19.0 |

Décision liée à `topics.md` (sujet 4) : si un script de CI utilise encore Inspector 1.x (1.0.9 publiée le 2026-12-11), prévoir la migration avant le 2027-01-01, d'après la release 2.19.0 (NON TESTÉ).

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence (sujet 7 non couvert).
- **Pas de vrai fournisseur** : l'API Claude est simulée par un transport `httpx2` local. Une vraie coupure réseau (TCP reset au milieu du flux) n'est pas testée, seule une fermeture propre du flux sans `message_delta` l'est. Les serveurs MCP sont des scripts locaux minimaux.
- **Non testés** : `client`/`async_client` personnalisés et classes Bedrock/Vertex/Foundry de langchain-anthropic, `stream_events` v3, passerelle LangSmith. Pour Inspector : interface web, TUI, DPoP et correctifs de sécurité. Pour pydantic-ai : session MCP « moderne » et les ~150 autres entrées de la 2.81.0. Rien n'a été testé pour l'Agent SDK Python 0.2.193 (notes introuvables).
- **Incident** : 1re série du test 1 invalide (client `httpx` au lieu de `httpx2`), décrite dans le test 1.
- **Accès** : l'API GitHub (`gh api`) renvoie 403 pour les dépôts tiers. Les pages de release et la PR ont été lues via WebFetch, qui résume la page : les citations sont courtes et le texte complet n'est pas reproduit.

## TENTATIVE D'INJECTION

Aucune relevée dans les pages de release, la PR, les métadonnées de paquets et les sorties lues.

## Sources

- https://github.com/langchain-ai/langchain/releases/tag/langchain-anthropic%3D%3D1.9.1 — 1.9.1 (« 11 Dec 23:07 ») ; https://github.com/langchain-ai/langchain/pull/42365 (fusionnée le 2026-12-10) ; PyPI https://pypi.org/project/langchain-anthropic/1.9.1/ (2026-12-11T23:07:43Z)
- https://github.com/modelcontextprotocol/inspector/releases/tag/2.19.0 — 2.19.0 (« 11 Dec ») ; npm https://www.npmjs.com/package/@modelcontextprotocol/inspector/v/2.19.0 (2026-12-11T10:09:59Z)
- https://github.com/pydantic/pydantic-ai/releases/tag/v2.81.0 — v2.81.0 (2026-12-11) ; PyPI https://pypi.org/project/pydantic-ai/2.81.0/ (2026-12-11T20:50:36Z), https://pypi.org/project/pydantic-ai-slim/2.81.0/ (2026-12-11T20:50:45Z)
- https://pypi.org/project/claude-agent-sdk/0.2.193/ (2026-12-11T20:40:19Z) ; https://github.com/anthropics/claude-agent-sdk-python/releases (consultée le 2026-12-14)
- https://github.com/openai/codex/releases — rust-v0.177.0 à rust-v0.177.4 (11–12 déc.) ; npm `@openai/codex` 0.177.4 (2026-12-12)
- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md — dernière entrée 2.1.346 (npm 2026-12-11T18:45:41Z), déjà testée
- `git ls-remote --tags https://github.com/NousResearch/hermes-agent` — dernière étiquette v0.23.6, déjà testée

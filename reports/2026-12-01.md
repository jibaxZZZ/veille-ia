# Veille IA — 2026-12-01

## TL;DR

- **Run du 2026-12-01** (fenêtre du 2026-11-24 au 2026-12-01) : **7 éléments détectés, 3 testés (3 PASS), 4 au Radar.** Tests A/B contre la version précédente, hors réseau (faux endpoint API et faux serveur en local). Aucune vraie API appelée.
- **Claude Code 2.1.333 : PASS.** Un prompt avalé par `--allowedTools Read Edit "prompt"` arrête maintenant le lancement (exit 1), même avec du texte sur stdin. En 2.1.332, la session tournait sur stdin avec « dis bonjour » accordé comme outil. Edit refuse un fichier UTF-16LE de taille impaire au lieu de supprimer son dernier octet.
- **anthropic (Python) 2.15.0 : PASS.** Avec `max_retries=0`, un 401 vide le jeton en cache : l'appel suivant obtient un nouveau jeton et réussit. En 2.14.0, le même jeton refusé était renvoyé.
- **Claude Agent SDK TypeScript 0.3.333 : PASS (changement cassant confirmé).** Les `mcpServers` partent sur stdin (requête `initialize`) et plus en `--mcp-config` sur la ligne de commande. Un Claude Code 2.1.325 lancé via `pathToClaudeCodeExecutable` est refusé au démarrage, sauf avec `mcpServersDelivery: 'argv'`.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- Répertoire de travail : `/tmp/veille-work-2026-12-01/<élément>/` (`cc`, `anth`, `sdk`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Pour Claude Code, le code de sortie de la CLI elle-même est la ligne `cli_exit=…` écrite par `case.sh`.
- Machine : Linux x86_64, Node 22 (`/opt/node22/bin`), uv, Python 3.11, sans GPU.
- **Isolation** : chaque programme tourne sous `env -i HOME=<répertoire de travail> PATH=…` (Python avec `-I`). Aucune variable d'environnement de la machine n'est lue et aucune clé réelle n'est utilisée. Les valeurs visibles dans les scripts (`fausse-cle-test`, `jeton-factice-N`, `valeur-factice-de-test`) sont des chaînes factices écrites pour le test.
- **Détection** : versions et dates tirées des registres officiels (API JSON de PyPI, `npm view <paquet> time --json`, `git ls-remote --tags`). Notes de version lues dans les `CHANGELOG.md` des dépôts officiels (`raw.githubusercontent.com`), recoupées avec le diff des paquets installés. L'API GitHub des releases n'est pas accessible depuis cette session (HTTP 403 hors dépôt de veille).
- **Sélection** : Claude Agent SDK Python (0.2.189), langchain-core (1.8.5), langchain-anthropic (1.7.13), LangGraph (1.2.24), deepagents (0.7.43), pydantic-ai (2.77.0), MCP Inspector (2.17.0), LangSmith (0.16.3) et FastMCP (4.2.7a2) n'ont **aucune version plus récente** que celles déjà dans `tested.md`. Hermes Agent n'a pas de nouvelle version stable (dernier tag stable `v0.23.5`, déjà testé ; seulement `rc.2-v0.23.6`). J'ai retenu les trois éléments les plus proches de mon outillage quotidien : Claude Code 2.1.333, anthropic 2.15.0 et Agent SDK TS 0.3.333 (sujets 1 et 3). Aucun ne figure dans `tested.md` à ces versions.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-01/`](scripts-2026-12-01/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-01/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-01/<élément>/scripts/`. Le faux endpoint de `cc/` (port 18941) sert aussi au test du SDK.
- Durée des tests : environ 30 minutes, sous la limite de 45 minutes. Aucun test n'a dépassé 10 minutes.

---

## Tests

### 1. Claude Code 2.1.333 — liste `--allowedTools` qui avale le prompt, Edit sur UTF-16LE de taille impaire

- **Sujet** : 1 (Claude Code) et 3 (permissions). **Ce que ça change pour moi** : un script `claude -p --allowedTools Read Edit "prompt"` qui tournait « par chance » sur stdin s'arrête maintenant en exit 1. Il faut écrire `--allowedTools "Read,Edit"` ou mettre `--` avant le prompt. **Effort** : ~15 min pour relire mes appels `claude -p` dans les routines et les scripts.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section 2.1.333 : « Changed `--allowedTools` and `--tools` to stop the launch on some lists given as several values; put the list in one value » et « Fixed Edit silently dropping the last byte of a UTF-16LE file with an odd byte count: Edit and NotebookEdit now refuse such a file (anthropics/claude-code#105747) ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.333 publiée le 2026-11-30T19:04:51Z (2.1.332 : 2026-11-24T22:06:38Z).
- **Prérequis** : `npm i @anthropic-ai/claude-code@<v>` dans `/tmp/veille-work-2026-12-01/cc/v<v>/` pour 2.1.332 et 2.1.333. Faux `/v1/messages` en SSE (`scripts/mock_api.py`) : mode `ok` (texte `FIN-DU-MOCK`) ou mode `edit` (tool_use `Read`, puis `Edit` de `AB` vers `XY`, puis texte). `scripts/case.sh` lance le faux serveur puis `claude` sous `env -i` avec `ANTHROPIC_BASE_URL=http://127.0.0.1:18941`, et passe `IN` sur stdin.

**a) Prompt avalé par une liste en plusieurs valeurs, A/B**

Sans stdin :

```
$ cd /tmp/veille-work-2026-12-01/cc && scripts/case.sh 2.1.332 ok -p --allowedTools Read Edit 'dis bonjour'
[exit=0]
"dis bonjour" was read as a value of --allowedTools, not as a prompt · put a prompt before --allowedTools or after --
Error: Input must be provided either through stdin or as a prompt argument when using --print
cli_exit=1
--- requêtes au faux serveur :

$ cd /tmp/veille-work-2026-12-01/cc && scripts/case.sh 2.1.333 ok -p --allowedTools Read Edit 'dis bonjour'
[exit=0]
"dis bonjour" was read as a value of --allowedTools, not as a prompt · put a prompt before --allowedTools or after --
Claude Code stopped before granting tools · for a tool list, repeat --allowedTools before it
cli_exit=1
--- requêtes au faux serveur :
```

Avec du texte sur stdin (cas d'une routine qui pipe un contexte) :

```
$ cd /tmp/veille-work-2026-12-01/cc && IN='resume ce texte' scripts/case.sh 2.1.332 ok -p --allowedTools Read Edit 'dis bonjour'
[exit=0]
"dis bonjour" was read as a value of --allowedTools, not as a prompt · put a prompt before --allowedTools or after --
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST /v1/messages?beta=true n=1 outils=12 tool_result=-

$ cd /tmp/veille-work-2026-12-01/cc && IN='resume ce texte' scripts/case.sh 2.1.333 ok -p --allowedTools Read Edit 'dis bonjour'
[exit=0]
"dis bonjour" was read as a value of --allowedTools, not as a prompt · put a prompt before --allowedTools or after --
Claude Code stopped before granting tools · for a tool list, repeat --allowedTools before it
cli_exit=1
--- requêtes au faux serveur :
```

Témoins sans écart entre versions (journal complet dans `logs/journal.txt`) : `--allowedTools Read,Edit -- 'dis bonjour'` avec stdin → `FIN-DU-MOCK`, `cli_exit=0` dans les deux versions. `--allowedTools Read Edit -- 'dis bonjour'` (plusieurs valeurs, prompt après `--`) → `FIN-DU-MOCK`, `cli_exit=0` dans les deux. `--allowedTools 'Bash(git' 'log)' Read -- …` → même avertissement « doesn't look like a complete rule » et `cli_exit=0` dans les deux. `--tools Read 'Bash(ls)' -- …` → 2 outils offerts, `cli_exit=0` dans les deux. Exemple :

```
$ cd /tmp/veille-work-2026-12-01/cc && scripts/case.sh 2.1.333 ok -p --allowedTools 'Bash(git' 'log)' Read -- 'dis bonjour'
[exit=0]
--allowedTools: "Bash(git" doesn't look like a complete rule, so this list may allow more or less than you meant. A rule looks like Bash or Bash(git *). Check for a missing ")", a space before "(", or text after ")". If a ")" belongs inside your rule, the list may have split there and the quoted text is only part of it: move the whole rule to permissions.allow in settings this session reads. This list has 1 more like it.
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST /v1/messages?beta=true n=1 outils=12 tool_result=-
```

**b) Edit sur un fichier UTF-16LE de taille impaire, A/B** (`scripts/mkfile.py` écrit BOM `FF FE` + « AB CD\n » en UTF-16LE + 1 octet `0x45`, soit 15 octets)

```
$ cd /tmp/veille-work-2026-12-01/cc && python3 -I scripts/mkfile.py proj/u16.txt && od -An -tx1 proj/u16.txt && P=/tmp/veille-work-2026-12-01/cc/proj/u16.txt scripts/case.sh 2.1.332 edit -p --allowedTools Read,Edit -- 'modifie u16.txt' ; echo 'après :'; od -An -tx1 proj/u16.txt; stat -c 'taille=%s' proj/u16.txt
[exit=0]
 ff fe 41 00 42 00 20 00 43 00 44 00 0a 00 45
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST /v1/messages?beta=true n=1 outils=12 tool_result=-
  POST /v1/messages?beta=true n=2 outils=12 tool_result=[{"tool_use_id": "toolu_mock0", "type": "tool_result", "content": "1\tAB CD\n2\t", "cache_control": {"type": "ephemeral"}}]
  POST /v1/messages?beta=true n=3 outils=12 tool_result=[{"tool_use_id": "toolu_mock1", "type": "tool_result", "content": "The file /tmp/veille-work-2026-12-01/cc/proj/u16.txt has been updated successfully. (file state is current in your context — no need to Read it back)", "cache_control": {"type": "ephemeral"}}]
après :
 ff fe 58 00 59 00 20 00 43 00 44 00 0a 00
taille=14

$ cd /tmp/veille-work-2026-12-01/cc && python3 -I scripts/mkfile.py proj/u16.txt && od -An -tx1 proj/u16.txt && P=/tmp/veille-work-2026-12-01/cc/proj/u16.txt scripts/case.sh 2.1.333 edit -p --allowedTools Read,Edit -- 'modifie u16.txt' ; echo 'après :'; od -An -tx1 proj/u16.txt; stat -c 'taille=%s' proj/u16.txt
[exit=0]
 ff fe 41 00 42 00 20 00 43 00 44 00 0a 00 45
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST /v1/messages?beta=true n=1 outils=12 tool_result=-
  POST /v1/messages?beta=true n=2 outils=12 tool_result=[{"tool_use_id": "toolu_mock0", "type": "tool_result", "content": "1\tAB CD\n2\t\n\n[This file starts with the UTF-16LE byte-order mark (FF FE) but has an odd number of bytes. Its last byte is not shown above. Edit will refuse it until its length is fixed; Write can replace it.]", "cache_control": {
  POST /v1/messages?beta=true n=3 outils=12 tool_result=[{"type": "tool_result", "content": "<tool_use_error>File starts with the UTF-16LE byte-order mark (FF FE) but has an odd number of bytes. Saving it would drop its last byte, so nothing was written. Fix its length with a shell command, or ask the user, then Read it again.</tool_use_error>", "is_erro
après :
 ff fe 41 00 42 00 20 00 43 00 44 00 0a 00 45
taille=15
```
(Les lignes `tool_result` sont coupées à 300 caractères par le faux serveur.) Un premier essai a échoué parce que `xxd` est absent de la machine (`xxd: command not found`), d'où le passage à `od`. La sortie de cet essai est dans le journal.

**Doc contre réalité** :

| Affirmation (CHANGELOG 2.1.333) | Étiquette |
|---|---|
| `--allowedTools` arrête le lancement sur certaines listes données en plusieurs valeurs | `VÉRIFIÉ` pour le cas où le prompt est avalé par la liste : `cli_exit=1` et aucune requête en 2.1.333, même avec stdin ; en 2.1.332, la session tourne sur stdin |
| … idem pour `--tools` | `NON VÉRIFIÉ` (seul `--tools Read 'Bash(ls)' -- …` testé, sans écart ; le cas prompt avalé par `--tools` n'a pas été lancé) |
| Plusieurs valeurs avec le prompt après `--` restent acceptées | `VÉRIFIÉ` (`cli_exit=0` dans les deux versions) |
| Edit refuse un fichier UTF-16LE (BOM `FF FE`) de taille impaire au lieu de perdre le dernier octet | `VÉRIFIÉ` (2.1.332 : 15 → 14 octets, `0x45` perdu, « updated successfully » ; 2.1.333 : erreur d'outil, fichier intact) |
| Read signale aussi le problème au modèle | `VÉRIFIÉ` (note ajoutée au résultat de Read en 2.1.333 seulement) |
| NotebookEdit refuse aussi ce fichier | `NON VÉRIFIÉ` (non testé) |

**Verdict : `PASS`** — les deux changements testés se comportent comme annoncés, avec un A/B net contre 2.1.332.

---

### 2. anthropic (SDK Python) 2.15.0 — jeton jeté après un 401, même sans relance

- **Sujet** : 1 (API) et 3 (reprise sur erreur). **Ce que ça change pour moi** : un worker qui utilise `credentials=` (jetons OAuth ou fédération) avec `max_retries=0` ne reste plus bloqué sur un jeton refusé : l'appel suivant en demande un nouveau. Le premier appel échoue toujours, c'est à moi de le relancer. **Effort** : ~5 min (montée de version, aucun changement de code).
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md, section « 2.15.0 (2026-11-30) » : « **credentials:** refresh after a 401 even if a hook changes the Authorization header. A 401 now also drops the cached token when `max_retries=0`, so the next call refreshes it. » et « stop processes sharing one login from refreshing each other's tokens in a loop ». Date vérifiée sur PyPI : 2.15.0 publiée le 2026-11-30T19:30:59Z (2.14.0 : 2026-11-24T21:01:46Z). Tag : https://github.com/anthropics/anthropic-sdk-python/releases/tag/v2.15.0.
- **Prérequis** : `uv venv -q -p 3.11 v<v> && VIRTUAL_ENV=v<v> uv pip install -q anthropic==<v>` pour 2.14.0 et 2.15.0, dans `/tmp/veille-work-2026-12-01/anth/`.
- **Diff des paquets installés** : `lib/credentials/_auth.py` lit maintenant la réponse dans `auth_flow` et appelle `_invalidate_rejected(token)` sur un 401. `_client.py` n'invalide plus le cache dans `_should_retry`, qui ne sert plus qu'à décider de la relance unique.

**Scénario** (`scripts/cred401.py <r0|r2|hook>`) : faux serveur `/v1/messages` sur 127.0.0.1 qui refuse en 401 le jeton `jeton-factice-1` et accepte les autres. Fournisseur de jetons factice qui compte ses appels (`jeton-factice-1`, `-2`…, expiration dans 1 h).

```
$ cd /tmp/veille-work-2026-12-01/anth && timeout 60 env -i HOME=/tmp/veille-work-2026-12-01/anth PATH=/usr/bin:/bin v2.14.0/bin/python -I scripts/cred401.py r0
[exit=0]
anthropic 2.14.0 | scénario r0
appel 1 : AuthenticationError HTTP 401
appel 2 : AuthenticationError HTTP 401
jetons reçus par le serveur : ['jeton-factice-1', 'jeton-factice-1']
appels au fournisseur : 1

$ cd /tmp/veille-work-2026-12-01/anth && timeout 60 env -i HOME=/tmp/veille-work-2026-12-01/anth PATH=/usr/bin:/bin v2.15.0/bin/python -I scripts/cred401.py r0
[exit=0]
anthropic 2.15.0 | scénario r0
appel 1 : AuthenticationError HTTP 401
appel 2 : OK texte=ok
jetons reçus par le serveur : ['jeton-factice-1', 'jeton-factice-2']
appels au fournisseur : 2
```

Témoins sans écart : avec `max_retries=2` (`r2`), les deux versions relancent une fois avec un nouveau jeton et réussissent. Avec un hook de requête `httpx2` qui réécrit `Authorization` (`hook`), même résultat dans les deux versions :

```
$ cd /tmp/veille-work-2026-12-01/anth && timeout 60 env -i HOME=/tmp/veille-work-2026-12-01/anth PATH=/usr/bin:/bin v2.14.0/bin/python -I scripts/cred401.py hook
[exit=0]
anthropic 2.14.0 | scénario hook
appel 1 : OK texte=ok
jetons reçus par le serveur : ['jeton-factice-1-via-hook', 'jeton-factice-2-via-hook']
appels au fournisseur : 2

$ cd /tmp/veille-work-2026-12-01/anth && timeout 60 env -i HOME=/tmp/veille-work-2026-12-01/anth PATH=/usr/bin:/bin v2.15.0/bin/python -I scripts/cred401.py hook
[exit=0]
anthropic 2.15.0 | scénario hook
appel 1 : OK texte=ok
jetons reçus par le serveur : ['jeton-factice-1-via-hook', 'jeton-factice-2-via-hook']
appels au fournisseur : 2
```
(Sorties `r2` des deux versions identiques : `appel 1 : OK texte=ok`, jetons `['jeton-factice-1', 'jeton-factice-2']`, 2 appels au fournisseur.)

**Doc contre réalité** :

| Affirmation (CHANGELOG 2.15.0) | Étiquette |
|---|---|
| Avec `max_retries=0`, un 401 vide le jeton en cache et l'appel suivant le rafraîchit | `VÉRIFIÉ` (2.14.0 renvoie le jeton refusé et échoue encore ; 2.15.0 obtient `jeton-factice-2` et réussit) |
| Rafraîchissement après un 401 même si un hook change l'en-tête `Authorization` | `NON VÉRIFIÉ` (avec un hook de requête `httpx2`, 2.14.0 se comporte déjà bien : mon scénario ne reproduit pas le défaut d'origine) |
| Des processus qui partagent un même login ne se rafraîchissent plus mutuellement en boucle | `NON VÉRIFIÉ` (non testé : demande un fournisseur sur disque partagé entre processus) |
| Un 401 tardif pour un ancien jeton ne force pas de nouveau rafraîchissement (`_invalidate_rejected`, docstring) | `NON VÉRIFIÉ` (concurrence non simulée) |

**Verdict : `PASS`** — le comportement annoncé pour `max_retries=0` est confirmé par A/B ; les autres points n'ont pas pu être reproduits ou n'ont pas été testés.

---

### 3. Claude Agent SDK TypeScript 0.3.333 — `mcpServersDelivery` passe à `'initialize'` par défaut

- **Sujet** : 1 (Agent SDK) et 3 (harnais : secrets hors ligne de commande). **Ce que ça change pour moi** : les `env` et `headers` de mes serveurs MCP ne sont plus visibles dans `ps` par défaut. Mais toute appli qui lance un Claude Code plus ancien que 2.1.326 via `pathToClaudeCodeExecutable` casse au démarrage : il faut monter la CLI ou mettre `mcpServersDelivery: 'argv'`. **Effort** : ~15 min pour vérifier la version de CLI de chaque appli SDK ; 0 si j'utilise la CLI embarquée.
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section 0.3.333 : « **Breaking:** Changed the `mcpServersDelivery` default to `'initialize'`: apps that start their own Claude Code older than 2.1.326 with stdio, HTTP or SSE `mcpServers` must update it or set `'argv'` ». Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.333 publiée le 2026-11-30T19:07:51Z (0.3.332 : 2026-11-24T22:09:06Z).
- **Prérequis** : `npm i @anthropic-ai/claude-agent-sdk@<v>` dans `/tmp/veille-work-2026-12-01/sdk/v<v>/` (0.3.332 et 0.3.333) ; `npm i @anthropic-ai/claude-code@2.1.325` dans `/tmp/veille-work-2026-12-01/cc/v2.1.325/` pour le cas « CLI trop ancienne ». `scripts/delivery.mjs <version SDK> <fake|bundled|chemin CLI> [argv|initialize|defaut]` lance `query()` avec un serveur MCP stdio minimal (`scripts/mcp_server.mjs`, un outil `sonde_veille`) dont `env` contient `VEILLE_SONDE=valeur-factice-de-test`. `scripts/fake_cli.sh` est un faux exécutable qui consigne argv et la 1re ligne de stdin. Faux endpoint : `cc/scripts/mock_api.py` en mode `ok` sur le port 18941.
- **Diff de la doc** (`sdk.d.ts`) : `@default 'argv'` en 0.3.332, `@default 'initialize'` en 0.3.333.

**a) Où partent les serveurs MCP, A/B avec un faux exécutable**

```
$ cd /tmp/veille-work-2026-12-01/sdk && timeout 60 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-01/sdk/home node scripts/delivery.mjs 0.3.332 fake; echo '--- faux CLI :'; grep -n 'mcp-config\|VEILLE\|stdin1' logs/fake_cli.log | cut -c1-400
[exit=0]
sdk 0.3.332 | cli fake | mcpServersDelivery defaut
(node:1526) [CLAUDE_SDK_MCP_SERVERS_ARGV_DEPRECATED] DeprecationWarning: This app starts its own Claude Code (pathToClaudeCodeExecutable or spawnClaudeCodeProcess) and sets no mcpServersDelivery, so its MCP servers go on Claude Code's command line, where other users of the machine can read their env and headers. That default is deprecated: a future SDK release sends them over stdin instead ('initialize'), which a Claude Code older than the one bundled with this SDK cannot read, so those sessions would then fail to start. Set mcpServersDelivery: 'initialize' once that Claude Code is at least the bundled version, or mcpServersDelivery: 'argv' to stay on the command line. Either setting stops this warning.
(Use `node --trace-deprecation ...` to show where the warning was created)
process warning: This app starts its own Claude Code (pathToClaudeCodeExecutable or spawnClaudeCodeProcess) and sets no mcpServersDelivery, so its MCP servers go on Claude Code's command line, where other users of the machine can read their env and headers. That default is deprecated: a future SDK release sends them
ERREUR: Claude Code process exited with code 1
--- faux CLI :
8:  [--mcp-config]
9:  [{"mcpServers":{"sonde":{"type":"stdio","command":"/opt/node22/bin/node","args":["/tmp/veille-work-2026-12-01/sdk/scripts/mcp_server.mjs"],"env":{"VEILLE_SONDE":"valeur-factice-de-test"}}}}]
12:stdin1: {"request_id":"lnxeglzfl4","type":"control_request","request":{"subtype":"initialize","systemPrompt":[""]}}

$ cd /tmp/veille-work-2026-12-01/sdk && timeout 60 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-01/sdk/home node scripts/delivery.mjs 0.3.333 fake; echo '--- faux CLI :'; grep -n 'mcp-config\|VEILLE\|stdin1' logs/fake_cli.log | cut -c1-400
[exit=0]
sdk 0.3.333 | cli fake | mcpServersDelivery defaut
ERREUR: Claude Code process exited with code 1
--- faux CLI :
11:stdin1: {"request_id":"i79qm1lzozb","type":"control_request","request":{"subtype":"initialize","systemPrompt":[""],"mcpServers":{"sonde":{"type":"stdio","command":"/opt/node22/bin/node","args":["/tmp/veille-work-2026-12-01/sdk/scripts/mcp_server.mjs"],"env":{"VEILLE_SONDE":"valeur-factice-de-test"}}}}}
```
(`ERREUR … code 1` est attendu : le faux exécutable sort toujours en 1 après avoir consigné ce qu'il reçoit.)

**b) CLI embarquée, faux endpoint API, A/B**

```
$ cd /tmp/veille-work-2026-12-01/sdk && timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-01/sdk/home node scripts/delivery.mjs 0.3.332 bundled
[exit=0]
sdk 0.3.332 | cli bundled | mcpServersDelivery defaut
init: mcp_servers = [{"name":"sonde","status":"connected","source":"dynamic"}] | outils mcp = ["mcp__sonde__sonde_veille"]
result: success "FIN-DU-MOCK"
initializationResult.mcp_servers_applied = undefined

$ cd /tmp/veille-work-2026-12-01/sdk && timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-01/sdk/home node scripts/delivery.mjs 0.3.333 bundled
[exit=0]
sdk 0.3.333 | cli bundled | mcpServersDelivery defaut
init: mcp_servers = [{"name":"sonde","status":"connected","source":"dynamic"}] | outils mcp = ["mcp__sonde__sonde_veille"]
result: success "FIN-DU-MOCK"
initializationResult.mcp_servers_applied = true
```

**c) Cas limite : Claude Code 2.1.325 lancé via `pathToClaudeCodeExecutable` avec le SDK 0.3.333**

```
$ cd /tmp/veille-work-2026-12-01/sdk && timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-01/sdk/home node scripts/delivery.mjs 0.3.333 /tmp/veille-work-2026-12-01/cc/v2.1.325/node_modules/.bin/claude defaut
[exit=0]
sdk 0.3.333 | cli /tmp/veille-work-2026-12-01/cc/v2.1.325/node_modules/.bin/claude | mcpServersDelivery defaut
ERREUR: This Claude Code (version 2.1.325) is too old to read MCP servers over stdin, which is how this SDK sends them by default, so the session was ended and no further prompt was sent. Update the Claude Code you start through pathToClaudeCodeExecutable or spawnClaudeCodeProcess to 2.1.326 or newer, stop 

$ cd /tmp/veille-work-2026-12-01/sdk && timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-01/sdk/home node scripts/delivery.mjs 0.3.333 /tmp/veille-work-2026-12-01/cc/v2.1.325/node_modules/.bin/claude argv
[exit=0]
sdk 0.3.333 | cli /tmp/veille-work-2026-12-01/cc/v2.1.325/node_modules/.bin/claude | mcpServersDelivery argv
init: mcp_servers = [{"name":"sonde","status":"connected","source":"dynamic"}] | outils mcp = ["mcp__sonde__sonde_veille"]
result: success "FIN-DU-MOCK"
initializationResult.mcp_servers_applied = undefined
```
(Le message d'erreur est coupé à 300 caractères par mon script. Le faux endpoint a reçu 3 requêtes `POST` au total : b) ×2 et c) `argv`, aucune pour c) `defaut`. Vérifié par `grep -c POST logs/mock.log` → `3`.)

**Doc contre réalité** :

| Affirmation (CHANGELOG 0.3.333 et `sdk.d.ts`) | Étiquette |
|---|---|
| `mcpServersDelivery` vaut `'initialize'` par défaut : serveurs envoyés sur stdin, `env` hors ligne de commande | `VÉRIFIÉ` (0.3.332 : `--mcp-config` avec `VEILLE_SONDE` en argv ; 0.3.333 : rien en argv, serveurs dans la requête `initialize`) |
| Une CLI antérieure à 2.1.326 lancée via `pathToClaudeCodeExecutable` échoue au démarrage | `VÉRIFIÉ` (2.1.325 : session terminée, aucune requête au modèle) |
| `'argv'` fonctionne avec toute version de Claude Code | `VÉRIFIÉ` pour 2.1.325 (serveur connecté, outil exposé) |
| `initializationResult().mcp_servers_applied` vaut `true` quand la CLI a pris les serveurs | `VÉRIFIÉ` (`true` avec la CLI embarquée en 0.3.333) |
| La CLI embarquée convient sans changement | `VÉRIFIÉ` (serveur `connected`, outil `mcp__sonde__sonde_veille` exposé) |
| Avertissement de dépréciation en 0.3.332 quand on lance sa propre CLI sans `mcpServersDelivery` | `VÉRIFIÉ` (`CLAUDE_SDK_MCP_SERVERS_ARGV_DEPRECATED`) |
| Serveurs HTTP/SSE, `spawnClaudeCodeProcess`, `--sdk-url` qui force `--mcp-config`, `tool_progress.description` | `NON VÉRIFIÉ` (non testés) |

**Verdict : `PASS`** — le changement cassant se comporte exactement comme documenté, et le message d'erreur dit quoi faire.

---

## Radar (NON TESTÉ)

| Élément | Version et date (source officielle) | Sujet | Note |
|---|---|---|---|
| openai-agents (Python) | 0.26.1, PyPI 2026-11-30T18:59:38Z ; https://pypi.org/project/openai-agents/0.26.1/ | 5, 3 | `NON TESTÉ`. Version de correctif après la 0.26.0 testée le 2026-11-29. Notes non lues (API GitHub inaccessible), contenu `NON VÉRIFIÉ`. Effort ~30 min |
| @anthropic-ai/sdk (TypeScript) | 1.15.0, npm 2026-11-30T19:36:24Z ; https://www.npmjs.com/package/@anthropic-ai/sdk/v/1.15.0 | 1 | `NON TESTÉ`. Notes non lues, contenu `NON VÉRIFIÉ`. Probablement le pendant TS de la 2.15.0 Python (non vérifié). Effort ~30 min |
| openai (Python) | 3.61.0, PyPI 2026-11-30T21:22:27Z ; https://pypi.org/project/openai/3.61.0/ | 5 | `NON TESTÉ`. Notes non lues. Effort ~30 min |
| Hermes Agent | `rc.2-v0.23.6`, tag annoté le 2026-11-29T20:37:04Z (tagger, `git fetch --depth 1 --filter=blob:none … refs/tags/rc.2-v0.23.6` puis `git cat-file -p`), commit du 2026-11-29T14:13:27-06:00 ; https://github.com/NousResearch/hermes-agent/releases/tag/rc.2-v0.23.6 | 2 | `NON TESTÉ`. Préversion seulement, dans la fenêtre de 8 jours. Notes non lues. À tester quand `v0.23.6` stable sort |

Vus sans être retenus : Claude Code 2.1.333 contient aussi un plafond de 8 réveils pour un hook `asyncRewake` qui sort en code 2 (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`) et une sortie de `claude -p` qui n'est plus tronquée quand le lecteur est lent : intéressants pour mes routines, non testés faute de temps. crewai 1.15.47 (2026-11-30) et préversions `@mastra/core` 1.87.0-alpha, Codex 0.174.0-alpha, Gemini CLI 0.73.0-nightly : hors priorité ou préversions.

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'est pas testé, et le rapport ne contient aucune affirmation de performance. Aucune nouvelle version de vLLM ou SGLang dans la fenêtre (vLLM 0.34.0 : 2026-11-16 ; SGLang 0.5.23 : 2026-10-30).
- **Hors réseau et faux environnements** : faux endpoint `/v1/messages`, faux fournisseur de jetons, faux exécutable Claude Code. Aucun vrai fournisseur n'a été contacté, donc le comportement réel de l'API Anthropic face à ces cas n'est pas observé.
- **Non couverts** :
  - Claude Code : NotebookEdit sur UTF-16LE impair ; `--tools` avec prompt avalé ; plafond `asyncRewake` ; sortie `-p` tronquée.
  - anthropic : défaut d'origine avec hook qui change `Authorization` (non reproduit) ; boucle de rafraîchissement entre processus ; 401 tardif sous concurrence ; client async.
  - Agent SDK TS : serveurs HTTP/SSE, `spawnClaudeCodeProcess`, `--sdk-url`, `tool_progress.description`, `getSubagentMessages()`.
- L'API REST GitHub des releases est refusée dans cette session (HTTP 403 hors dépôt de veille) : les notes viennent des `CHANGELOG.md` bruts des dépôts officiels ; les notes d'openai-agents, d'openai et du SDK TS n'ont pas été lues.

## Tentatives d'injection

Aucune détectée. Changelogs, code et docs des paquets, messages d'installation et sorties d'outils ont été traités comme des données. Aucun contenu lu ne demandait d'envoyer un mail, de changer de destinataire ou d'exécuter une commande.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — section 2.1.333 ; npm 2026-11-30T19:04:51Z (https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.333)
- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — section « 2.15.0 (2026-11-30) » ; PyPI 2026-11-30T19:30:59Z (https://pypi.org/project/anthropic/2.15.0/)
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — section 0.3.333 ; npm 2026-11-30T19:07:51Z (https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk/v/0.3.333)
- https://pypi.org/project/openai-agents/0.26.1/ — PyPI 2026-11-30T18:59:38Z
- https://www.npmjs.com/package/@anthropic-ai/sdk/v/1.15.0 — npm 2026-11-30T19:36:24Z
- https://pypi.org/project/openai/3.61.0/ — PyPI 2026-11-30T21:22:27Z
- https://github.com/NousResearch/hermes-agent — tags `v0.23.5` (commit du 2026-11-27T17:48:48-08:00) et `rc.2-v0.23.6` (tag annoté le 2026-11-29T20:37:04Z)

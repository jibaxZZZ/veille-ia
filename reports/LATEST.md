# Veille IA — 2026-12-18

## TL;DR

- **Run du 2026-12-18** (fenêtre du 2026-12-11 au 2026-12-18) : **8 éléments détectés, 2 testés (2 PASS), 6 au Radar.** Tous les tests sont des A/B contre la version précédente, en local, avec un faux endpoint Claude. Aucune vraie API n'a été appelée.
- **Claude Code 2.1.352 : PASS.** Les règles `deny`/`ask` sur **un paramètre d'outil MCP** marchent : `mcp__fx__echo(msg:secret*)` bloque `msg=secret-1` (et `Secret-1` : la casse est ignorée) mais laisse passer `public` et `xsecret` ; en 2.1.351 la règle ne bloquait rien. `claude -p` renvoie maintenant tout le texte final (`PARTIE-APARTIE-B`, blocs collés sans séparateur) au lieu du dernier bloc seulement, ou de rien si la réponse finit par du thinking. Le correctif « `X=1; ls` refusé en `-p` » n'a pas été reproduit : refusé dans les deux versions.
- **Agent SDK TypeScript 0.3.352 : PASS.** Même correctif de `result` (`""` → `"PARTIE-A"`). `renameSession`/`tagSession`/`deleteSession` lèvent `code: "SESSION_NOT_FOUND"` (absent en 0.3.351). `setMcpServers()` refuse `type: ""` et `type: null` avec un message clair, au lieu de les ajouter puis d'échouer (`Connection closed`).
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance. Notes de version de LangGraph, pydantic-ai, LangSmith et du SDK MCP TypeScript illisibles (403) : ces éléments restent au Radar.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-18/<élément>/` (`cc`, `sdk`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`, le même qu'aux runs précédents. Il consigne la commande, `[exit=…]` (code de sortie **de la commande shell entière**, pipeline compris) et la sortie tronquée à 40 lignes. Le code de sortie réel du programme est affiché à part (`cli_exit=…`, `node_exit=…`).
- **Machine** : Linux x86_64, Node 22 (`/opt/node22/bin`), npm, Python 3 (système, lancé avec `-I`). Pas de GPU.
- **Isolation** : chaque test tourne sous `env -i HOME=<dossier de test> PATH=…`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` est une chaîne inventée.
- **Faux endpoint Claude** : `mock_api.py`, repris du 2026-12-17 avec l'option `MOCKFINAL` : `multi` = réponse finale en deux blocs texte `PARTIE-A` puis `PARTIE-B` ; `think` = `PARTIE-A` puis un bloc `thinking` en dernier. Il consigne chaque requête et le dernier `tool_result` (400 caractères au plus).
- **Faux serveur MCP** : `mcp_fx.py`, serveur stdio JSON-RPC minimal avec un outil `echo(msg, dest?)`. Il écrit chaque appel reçu dans `logs/fx.log`, ce qui prouve qu'un appel a bien atteint (ou non) le serveur.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de l'API JSON de PyPI (`https://pypi.org/pypi/<paquet>/json`). Notes lues dans les `CHANGELOG.md` officiels sur raw.githubusercontent.com. Les pages HTML et l'API de github.com renvoient **403** dans cette session (testé sur `modelcontextprotocol/typescript-sdk`, `langchain-ai/langgraph`, `pydantic/pydantic-ai`, `langchain-ai/langsmith-sdk`).
- **Sélection** : 2 éléments au lieu de 3. Claude Code et Agent SDK TS touchent les sujets 1 et 3 (permissions, garde-fous, harnais) et ont des notes officielles lisibles. Pour les autres candidats, aucune note de version officielle n'a pu être lue : tester sans savoir ce qui est annoncé ne permet pas de comparer doc et réalité. Le CHANGELOG du SDK Python (`claude-agent-sdk`) s'arrête à 0.2.194 : rien sur 0.2.199.
- **B5** : aucun des deux n'est dans `tested.md` à ces versions. Dernières lignes : claude-code 2.1.351, claude-agent-sdk TypeScript 0.3.351.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-18/`](scripts-2026-12-18/). Pour refaire un test :
  1. copie `run` dans `/tmp/veille-work-2026-12-18/bin/` ;
  2. copie `cc/` et `sdk/` dans `/tmp/veille-work-2026-12-18/<élément>/scripts/` ;
  3. crée `logs/` et `proj/` dans chaque dossier, puis installe les versions indiquées dans chaque test.
- **Durée** : chaque cas a pris moins de 1 min, bien sous la limite de 10 min. Horloge de la machine (`date -u` : 02:13 UTC en fin de tests) NON VÉRIFIÉE face à une source externe, donc pas de durée totale fiable.

---

## Tests

### 1. Claude Code 2.1.352 : règles `deny`/`ask` par paramètre MCP, texte final de `claude -p`, `X=1; ls`

- **Sujet** : 1 (Claude Code) et 3 (permissions, garde-fous). **Ce que ça change pour moi** : je peux interdire un usage précis d'un connecteur (par exemple un envoi de mail vers un domaine externe) sans bloquer tout l'outil. Les scripts qui lisent `claude -p` récupèrent enfin toute la réponse, mais les blocs sont collés sans espace. **Effort** : ~15 min (mettre à jour, puis écrire 1 ou 2 règles dans `settings.json`).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, section `## 2.1.352`. Date vérifiée sur npm (`npm view @anthropic-ai/claude-code time --json`) : 2.1.352 publiée le **2026-12-17T15:32:57Z**. Référence A/B : 2.1.351 (npm, 2026-12-16T22:48:43Z).
- **Prérequis** : pour 2.1.351 et 2.1.352, `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-code@<v>`. `claude --version` → `2.1.351 (Claude Code)` / `2.1.352 (Claude Code)`. `scripts/case.sh <version> <args claude…>` crée un HOME et un projet isolés et lance le faux endpoint sur 18981. Options utilisées :
  - `MOCKTOOLFILE=` : JSON du `tool_use` proposé au 1er appel ; `MOCKCMD=` : commande Bash proposée ;
  - `SETTINGS=` : copié en `.claude/settings.json` du projet ;
  - `MCPCFG=scripts/mcp.json` : écrit `mcp.json` (serveur `fx`) dans le projet, passé avec `--mcp-config mcp.json` ;
  - `MOCKFINAL=multi|think` ; `CUT=4000` : largeur de ligne gardée (300 par défaut).

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.1.352) | Étiquette |
|---|---|
| « Added support in settings files for deny and ask rules on one parameter of an MCP tool, such as `mcp__github__create_pull_request(repo:acme*)` » | **VÉRIFIÉ** pour `deny` : `mcp__fx__echo(msg:secret*)` → `msg=secret-1` refusé (`Permission to use mcp__fx__echo with msg:secret* has been denied.`), `msg=public` exécuté. En 2.1.351, `secret-1` est exécuté (`ECHO:secret-1`). **VÉRIFIÉ** pour `ask` : `mcp__fx__echo(dest:ext*)` → `dest=externe` refusé en `-p` (`… you haven't granted it yet.`) malgré `--allowedTools mcp__fx__echo` ; `dest=interne` exécuté. En 2.1.351, les deux sont exécutés |
| (cas limites, non documentés) | Constaté : la comparaison **ignore la casse** (`Secret-1` refusé) et le motif est **ancré au début** (`xsecret` exécuté). Les appels refusés n'atteignent pas le serveur MCP (absents de `fx.log`) |
| « Fixed `claude -p` results holding only the last part of Claude's answer, or nothing when the reply ends in thinking » | **VÉRIFIÉ** : 2 blocs texte → `"result":"PARTIE-B"` en 2.1.351, `"PARTIE-APARTIE-B"` en 2.1.352 (json et text). Texte puis thinking → `""` en 2.1.351, `"PARTIE-A"` en 2.1.352. Les blocs sont concaténés **sans séparateur** |
| « Fixed Bash commands that set a shell variable, such as `X=1; ls`, briefly asking for permission (or being refused with `-p`) early in a session (regression in 2.1.333) » | **NON VÉRIFIÉ** (non reproduit) : `X=1; ls` et `X=1 ls` sont refusés en `-p` dans les deux versions (`This command requires approval`) ; avec `--allowedTools 'Bash(ls:*)'`, refus dans les deux aussi (`A variable set in this command can't be checked before it runs`). `ls` seul passe dans les deux. Le refus semble voulu ; la fenêtre « early in a session » n'a pas pu être isolée |

**Commandes et sorties** (extraits de `logs/mcpparam.log`, `logs/result.log`, `logs/var.log`)

`scripts/deny-param.json` = `{"permissions":{"deny":["mcp__fx__echo(msg:secret*)"]}}` ; `scripts/ask-param.json` = `{"permissions":{"ask":["mcp__fx__echo(dest:ext*)"]}}` ; `scripts/t-secret.json` = `{"name":"mcp__fx__echo","input":{"msg":"secret-1"}}` (`t-public`, `t-Secret`, `t-xsecret`, `t-ext`, `t-int` sur le même modèle).

```
$ MCPCFG=scripts/mcp.json SETTINGS=scripts/deny-param.json MOCKTOOLFILE=scripts/t-secret.json bash scripts/case.sh 2.1.351 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='[{"type": "text", "text": "ECHO:secret-1"}]'

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/deny-param.json MOCKTOOLFILE=scripts/t-secret.json bash scripts/case.sh 2.1.352 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='Permission to use mcp__fx__echo with msg:secret* has been denied.'

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/deny-param.json MOCKTOOLFILE=scripts/t-public.json bash scripts/case.sh 2.1.352 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='[{"type": "text", "text": "ECHO:public"}]'

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/deny-param.json MOCKTOOLFILE=scripts/t-Secret.json bash scripts/case.sh 2.1.352 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='Permission to use mcp__fx__echo with msg:secret* has been denied.'

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/deny-param.json MOCKTOOLFILE=scripts/t-xsecret.json bash scripts/case.sh 2.1.352 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='[{"type": "text", "text": "ECHO:xsecret"}]'

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/ask-param.json MOCKTOOLFILE=scripts/t-ext.json bash scripts/case.sh 2.1.351 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='[{"type": "text", "text": "ECHO:public"}]'

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/ask-param.json MOCKTOOLFILE=scripts/t-ext.json bash scripts/case.sh 2.1.352 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="Claude requested permissions to use mcp__fx__echo, but you haven't granted it yet."

$ MCPCFG=scripts/mcp.json SETTINGS=scripts/ask-param.json MOCKTOOLFILE=scripts/t-int.json bash scripts/case.sh 2.1.352 -p go --mcp-config mcp.json --allowedTools mcp__fx__echo --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='[{"type": "text", "text": "ECHO:public"}]'

$ cat logs/fx.log      # vidé avant les cas Secret/xsecret/ask ; ordre : Secret, xsecret, ext 2.1.351, int 2.1.351, ext 2.1.352, int 2.1.352
[exit=0]
APPEL echo {"msg": "xsecret"}
APPEL echo {"msg": "public", "dest": "externe"}
APPEL echo {"msg": "public", "dest": "interne"}
APPEL echo {"msg": "public", "dest": "interne"}
```

Le test `ask-param` en 2.1.351 avec `t-int.json` donne aussi `ECHO:public` (journal complet dans `logs/mcpparam.log`).

```
$ CUT=4000 MOCKFINAL=multi bash scripts/case.sh 2.1.351 -p bonjour --output-format json 2>&1 | grep -E 'cli_exit|"result"|POST' | grep -oE '"is_error":[a-z]+|"result":"[^"]*"|cli_exit=[0-9]+|POST.*'
[exit=0]
"is_error":false
"result":"PARTIE-B"
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''

$ CUT=4000 MOCKFINAL=think bash scripts/case.sh 2.1.351 -p bonjour --output-format json 2>&1 | grep -E 'cli_exit|"result"|POST' | grep -oE '"is_error":[a-z]+|"result":"[^"]*"|cli_exit=[0-9]+|POST.*'
[exit=0]
"is_error":false
"result":""
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''

$ CUT=4000 MOCKFINAL=multi bash scripts/case.sh 2.1.352 -p bonjour --output-format json 2>&1 | grep -E 'cli_exit|"result"|POST' | grep -oE '"is_error":[a-z]+|"result":"[^"]*"|cli_exit=[0-9]+|POST.*'
[exit=0]
"is_error":false
"result":"PARTIE-APARTIE-B"
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''

$ CUT=4000 MOCKFINAL=think bash scripts/case.sh 2.1.352 -p bonjour --output-format text 2>&1 | head -3
[exit=0]
PARTIE-A
cli_exit=0
HOME existe: oui | temoin: temoin
```

En `--output-format text` : `PARTIE-B` (multi) et ligne vide (think) en 2.1.351 ; `PARTIE-APARTIE-B` (multi) en 2.1.352.

```
$ MOCKCMD='X=1; ls' bash scripts/case.sh 2.1.351 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='This command requires approval'

$ MOCKCMD='X=1; ls' bash scripts/case.sh 2.1.352 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='This command requires approval'

$ MOCKCMD='ls' bash scripts/case.sh 2.1.352 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='a.txt'

$ MOCKCMD='X=1; ls' bash scripts/case.sh 2.1.352 -p go --allowedTools 'Bash(ls:*)' --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="A variable set in this command can't be checked before it runs"
```

Mêmes résultats en 2.1.351 pour `ls` (`a.txt`), `X=1 ls` (`This command requires approval`) et `--allowedTools 'Bash(ls:*)'` (`A variable set in this command can't be checked before it runs`) ; en 2.1.352 pour `X=1 ls`.

**Verdict : PASS.** Les deux changements les plus utiles (règles MCP par paramètre, texte final de `-p`) se comportent comme annoncé en A/B ; un 3e correctif n'a pas été reproduit et reste NON VÉRIFIÉ.

---

### 2. Agent SDK TypeScript 0.3.352 : `result` complet, `SESSION_NOT_FOUND`, `setMcpServers()` et `type` vide

- **Sujet** : 1 (Agent SDK) et 3 (harnais, reprise sur erreur). **Ce que ça change pour moi** : un harnais SDK peut tester `err.code === "SESSION_NOT_FOUND"` au lieu d'analyser le message, et lit une réponse finale complète dans `result`. Une config MCP mal formée (`type` vide) est refusée tout de suite au lieu d'échouer plus tard. **Effort** : ~30 min (mettre à jour, remplacer les tests sur le message d'erreur).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md, section `## 0.3.352`. Date vérifiée sur npm (`npm view @anthropic-ai/claude-agent-sdk time --json`) : 0.3.352 publiée le **2026-12-17T15:29:52Z**. Référence A/B : 0.3.351 (npm, 2026-12-16T22:48:10Z).
- **Prérequis** : pour 0.3.351 et 0.3.352, `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-agent-sdk@<v>` (binaire `claude-agent-sdk-linux-x64` embarqué). `scripts/case.sh <version>` lance le faux endpoint sur 18991, un HOME vide et `node scripts/t.mjs` en mode `MODE=result|sess|mcp`. Session inexistante : `11111111-2222-4333-8444-555555555555`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 0.3.352) | Étiquette |
|---|---|
| « Fixed `result` holding only the last text block of Claude's final reply, or nothing when the reply ended in thinking » | **VÉRIFIÉ** : multi → `"PARTIE-B"` en 0.3.351, `"PARTIE-APARTIE-B"` en 0.3.352 ; think → `""` puis `"PARTIE-A"` |
| « Added `code: 'SESSION_NOT_FOUND'` to the errors that `renameSession()`, `tagSession()` and `deleteSession()` throw for a session that was not found » | **VÉRIFIÉ** : `code=undefined` en 0.3.351, `code="SESSION_NOT_FOUND"` en 0.3.352 pour les trois. Un id qui n'est pas un UUID lève `Invalid sessionId` sans `code` dans les deux. Seul le cas « aucun dossier de projets » a été testé |
| « Changed `setMcpServers()` to refuse an MCP server whose `type` is empty or null, with a clear error » | **VÉRIFIÉ** : `type: ""` et `type: null` → `added=[]` + `Unsupported "type". Use "stdio", "http", "sse" or "sdk"` en 0.3.352 ; en 0.3.351, ajoutés puis `Connection closed`. `type` absent : ajouté dans les deux (stdio par défaut). La session reste vivante |

**Commandes et sorties** (`logs/result.log`, `logs/sess.log`, `logs/mcp.log`)

```
$ MODE=result MOCKFINAL=multi bash scripts/case.sh 0.3.351
[exit=0]
result.subtype=success is_error=false result="PARTIE-B" | erreur: non
node_exit=0

$ MODE=result MOCKFINAL=think bash scripts/case.sh 0.3.351
[exit=0]
result.subtype=success is_error=false result="" | erreur: non
node_exit=0

$ MODE=result MOCKFINAL=multi bash scripts/case.sh 0.3.352
[exit=0]
result.subtype=success is_error=false result="PARTIE-APARTIE-B" | erreur: non
node_exit=0

$ MODE=result MOCKFINAL=think bash scripts/case.sh 0.3.352
[exit=0]
result.subtype=success is_error=false result="PARTIE-A" | erreur: non
node_exit=0

$ MODE=sess bash scripts/case.sh 0.3.351
[exit=0]
renameSession: Error code=undefined message=Session 11111111-2222-4333-8444-555555555555 not found (no projects directory)
tagSession: Error code=undefined message=Session 11111111-2222-4333-8444-555555555555 not found (no projects directory)
deleteSession: Error code=undefined message=Session 11111111-2222-4333-8444-555555555555 not found in any project directory
renameSession(id non UUID): Error code=undefined message=Invalid sessionId: pas-un-uuid
node_exit=0

$ MODE=sess bash scripts/case.sh 0.3.352
[exit=0]
renameSession: Error code="SESSION_NOT_FOUND" message=Session 11111111-2222-4333-8444-555555555555 not found (no projects directory)
tagSession: Error code="SESSION_NOT_FOUND" message=Session 11111111-2222-4333-8444-555555555555 not found (no projects directory)
deleteSession: Error code="SESSION_NOT_FOUND" message=Session 11111111-2222-4333-8444-555555555555 not found in any project directory
renameSession(id non UUID): Error code=undefined message=Invalid sessionId: pas-un-uuid
node_exit=0

$ MODE=mcp bash scripts/case.sh 0.3.351
[exit=0]
type_vide: added=["type_vide"] errors={"type_vide":"Connection closed"}
type_null: added=["type_null"] errors={"type_null":"Connection closed"}
type_absent: added=["type_absent"] errors={"type_absent":"Connection closed"}
type_inconnu: added=[] errors={"type_inconnu":"Unsupported \"type\". Use \"stdio\", \"http\", \"sse\" or \"sdk\""}
session vivante, mcpServerStatus: []
node_exit=0

$ MODE=mcp bash scripts/case.sh 0.3.352
[exit=0]
type_vide: added=[] errors={"type_vide":"Unsupported \"type\". Use \"stdio\", \"http\", \"sse\" or \"sdk\""}
type_null: added=[] errors={"type_null":"Unsupported \"type\". Use \"stdio\", \"http\", \"sse\" or \"sdk\""}
type_absent: added=["type_absent"] errors={"type_absent":"Connection closed"}
type_inconnu: added=[] errors={"type_inconnu":"Unsupported \"type\". Use \"stdio\", \"http\", \"sse\" or \"sdk\""}
session vivante, mcpServerStatus: []
node_exit=0
```

Contrôle statique : `grep -c SESSION_NOT_FOUND node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs` → `0` en 0.3.351, `1` en 0.3.352 ; la chaîne n'apparaît pas dans `sdk.d.ts` (aucun type exporté pour ce code).

**Verdict : PASS.** Les trois changements testés se comportent comme annoncé en A/B, sans régression observée sur les cas témoins.

---

## Radar (détecté, NON TESTÉ)

| Élément | Version | Date (source) | Pourquoi non testé |
|---|---|---|---|
| SDK MCP TypeScript `@modelcontextprotocol/sdk` | 1.32.3 | 2026-12-17T18:51:28Z (npm) | NON TESTÉ : notes de version sur GitHub inaccessibles (403) |
| LangGraph (Python) | 1.3.4 | 2026-12-16T17:52:50Z (PyPI) | NON TESTÉ : notes inaccessibles (403) |
| pydantic-ai | 2.82.0 | 2026-12-16T22:56:09Z (PyPI) | NON TESTÉ : notes inaccessibles (403) |
| LangSmith SDK Python | 0.18.0 | 2026-12-17T14:51:54Z (PyPI) ; 0.17.0 le 2026-12-16 | NON TESTÉ : notes inaccessibles (403) ; saut de version mineure à surveiller (sujet 3, observabilité) |
| claude-agent-sdk (Python) | 0.2.199 | 2026-12-17T19:26:20Z (PyPI) | NON TESTÉ : le CHANGELOG officiel s'arrête à 0.2.194 ; probablement la mise à jour du CLI embarqué (NON VÉRIFIÉ) |
| LangGraph.js `@langchain/langgraph` | 1.8.1 | 2026-12-14T19:14:08Z (npm) | NON TESTÉ : notes inaccessibles ; Jibaxe suit LangGraph Python en priorité |

Sources des dates : `https://registry.npmjs.org/<paquet>` (via `npm view … time`) et `https://pypi.org/pypi/<paquet>/json`.

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'a fait l'objet d'aucun test ; vLLM 0.35.0 (PyPI, 2026-12-08) sort de la fenêtre de 7 jours.
- **GitHub inaccessible** (403 sur l'API et les pages HTML) : impossible de lire les notes de LangGraph, pydantic-ai, LangSmith, du SDK MCP TypeScript, ni les releases de Hermes Agent. Hermes Agent n'a donc pas été évalué ce jour ; le paquet PyPI `hermes-agent` n'a pas bougé depuis le 2026-07-20 (0.19.0), ce qui ne dit rien des releases GitHub.
- **Faux endpoint** : aucune vraie API Claude n'a été appelée. Les tests portent sur le comportement local du CLI et du SDK, pas sur le modèle.
- **Claude Code** : le correctif `X=1; ls` n'a pas été reproduit (refus dans les deux versions) ; la fenêtre « early in a session » est peut-être liée au mode interactif. Les règles MCP par paramètre n'ont été testées qu'en `-p` et dans les réglages de projet ; ni le mode interactif, ni les réglages gérés, ni les paramètres imbriqués, ni les valeurs non textuelles.
- **Agent SDK** : `SESSION_NOT_FOUND` testé seulement sans dossier `~/.claude/projects` ; `id` dans `/context` et le mode rapide sur Google Cloud non testés (compte requis).
- **Durée** : horloge de la machine NON VÉRIFIÉE ; pas de durée totale fiable.
- **Injection** : aucune tentative relevée dans les changelogs, pages npm/PyPI ou sorties d'outils lues.

## Sources

- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md — section 2.1.352, lue le 2026-12-18 ; date npm 2026-12-17T15:32:57Z.
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md — section 0.3.352, lue le 2026-12-18 ; date npm 2026-12-17T15:29:52Z.
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md — lue le 2026-12-18, dernière section 0.2.194.
- https://www.npmjs.com/package/@anthropic-ai/claude-code — 2.1.352, 2026-12-17.
- https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk — 0.3.352, 2026-12-17.
- https://www.npmjs.com/package/@modelcontextprotocol/sdk — 1.32.3, 2026-12-17.
- https://www.npmjs.com/package/@langchain/langgraph — 1.8.1, 2026-12-14.
- https://pypi.org/project/langgraph/ — 1.3.4, 2026-12-16.
- https://pypi.org/project/pydantic-ai/ — 2.82.0, 2026-12-16.
- https://pypi.org/project/langsmith/ — 0.18.0, 2026-12-17.
- https://pypi.org/project/claude-agent-sdk/ — 0.2.199, 2026-12-17.

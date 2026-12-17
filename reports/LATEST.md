# Veille IA — 2026-12-17

## TL;DR

- **Run du 2026-12-17** (fenêtre du 2026-12-10 au 2026-12-17) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tous les tests sont des A/B contre la version précédente, en local, avec de faux serveurs. Aucune vraie API n'a été appelée.
- **Claude Code 2.1.351 : PASS.** Les échappements écrits comme `\u00e9` restent tels quels dans un fichier (Write) et dans une commande Bash ; 2.1.348 les changeait en `é`. Un heredoc de plus de 10 000 caractères qui mentionne `rm` n'est plus bloqué par une règle `deny` `Bash(rm:*)`, mais un vrai `rm` après le heredoc reste refusé. Le changement « `git status`/`diff`/`log` demandent d'abord » n'a pas été reproduit en `-p`.
- **SDK Python `anthropic` 2.22.0 : PASS.** Une clé API ou un jeton qui commence ou finit par un retour à la ligne, ou qui finit par une espace, marche maintenant ; en 2.21.0, tout appel échouait (`APIConnectionError`) et la clé figurait dans le traceback. Une clé avec un retour à la ligne au milieu est refusée avec un message clair, sans la clé dans le traceback.
- **Agent SDK TypeScript 0.3.351 : PASS.** Avec un `abortController` déjà annulé, `query()` ne lance plus aucun processus (1 → 0). `setMcpServers()` renvoie des erreurs claires pour `command` vide ou `args` invalide, au lieu d'erreurs JavaScript brutes, et démarre un serveur stdio sans `args`. La copie des options n'a montré aucun écart.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-17/<élément>/` (`cc`, `an`, `sdk`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`, le même qu'aux runs précédents. Il consigne la commande, `[exit=…]` (code de sortie **de la commande shell entière**) et la sortie tronquée à 40 lignes. Le code de sortie réel du programme est affiché à part (`cli_exit=…`, `node_exit=…`, `py_exit=…`).
- **Machine** : Linux x86_64, Node 22 (`/opt/node22/bin`), npm, uv, Python 3.12 (`uv venv -p 3.12`). Pas de GPU.
- **Isolation** : chaque test tourne sous `env -i HOME=<dossier de test> PATH=…`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test`, `cle-factice-*` et `jeton-factice-*` sont des chaînes inventées.
- **Faux endpoint Claude** : `mock_api.py`, repris du 2026-12-16 avec une option en plus. Il répond à `/v1/messages` en SSE. Au 1er appel, il propose le `tool_use` défini par `MOCKTOOLFILE` (JSON) ou un `tool_use` Bash avec `MOCKCMD`. Il consigne le dernier `tool_result` (400 caractères au plus).
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de l'API JSON de PyPI. Notes lues dans les `CHANGELOG.md` officiels sur raw.githubusercontent.com. Les pages HTML de github.com renvoient 403 dans cette session, et l'API GitHub refuse les dépôts tiers. Les notes de LangGraph, pydantic-ai, LangSmith et deepagents n'ont donc pas été lues.
- **Sélection** :
  - Claude Code et Agent SDK TS (sujets 1 et 3 : garde-fous, permissions, reprise sur erreur). La version testée est la plus récente (2.1.351 / 0.3.351). Les changements testés sont annoncés en 2.1.349 / 0.3.349 ; les notes de 2.1.350 et 2.1.351 ne disent que « Bug fixes and reliability improvements ».
  - `anthropic` 2.22.0 (sujet 3 : robustesse des harnais face à une clé mal copiée, fuite de secret dans les traces).
  - Sur ~100 entrées du changelog 2.1.349, j'ai gardé celles qu'on peut tester sans compte ni interface.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions. Dernières lignes : claude-code 2.1.348, claude-agent-sdk TypeScript 0.3.348, anthropic SDK Python 2.21.0.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-17/`](scripts-2026-12-17/). Pour refaire un test :
  1. copie `run` dans `/tmp/veille-work-2026-12-17/bin/` ;
  2. copie chaque dossier dans `/tmp/veille-work-2026-12-17/<élément>/scripts/` ;
  3. crée `logs/` et `proj/`, puis installe les versions indiquées dans chaque test.
- **Durée** : chaque test a pris moins de 2 min, et ~20 min en tout. Horloge de la machine (`date -u`, 02:16 UTC en fin de tests) NON VÉRIFIÉE face à une source externe.

---

## Tests

### 1. Claude Code 2.1.351 : échappements `\uXXXX`, heredoc long et règle `deny`, `git status` en `-p`

- **Sujet** : 1 (Claude Code) et 3 (permissions, garde-fous). **Ce que ça change pour moi** : un agent qui écrit du code avec des chaînes `\u00e9` (JSON, Python, JS) ne voit plus ses fichiers modifiés en silence. Les longs messages de commit en heredoc ne sont plus bloqués par une règle `deny` sur `rm`. **Effort** : ~5 min (mettre à jour Claude Code ; aucun réglage à changer).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, section `## 2.1.349`. Dates vérifiées sur npm : 2.1.349 publiée le 2026-12-16T15:17:50Z, 2.1.351 le 2026-12-16T22:48:43Z. Référence A/B : 2.1.348 (npm, 2026-12-15T17:10:04Z).
- **Prérequis** : pour 2.1.348 et 2.1.351, `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-code@<v>`. `claude --version` → `2.1.348 (Claude Code)` / `2.1.351 (Claude Code)`. `scripts/case.sh <version> <args claude…>` crée un HOME et un projet isolés et lance le faux endpoint sur 18981. Options :
  - `MOCKTOOLFILE=` : JSON du `tool_use` ; `__P__` y est remplacé par le chemin du projet ;
  - `SETTINGS=` : copié en `.claude/settings.json` du projet ;
  - `GITINIT=1` : crée un dépôt git avec un commit ;
  - `CDSUB=1` : lance claude dans le sous-dossier `sub/`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.1.349) | Étiquette |
|---|---|
| « Fixed Claude Code turning written unicode escapes such as `\u00e9` into characters in files, edits and commands » | **VÉRIFIÉ** pour les fichiers (Write) : contenu `caf\u00e9` → octets `c a f 303 251` (é) en 2.1.348, `c a f \ u 0 0 e 9` en 2.1.351. **VÉRIFIÉ** pour les commandes (Bash) : `printf '%s' 'x\u00e9y' \| od -c` → `x 303 251 y` en 2.1.348, `x \ u 0 0 e 9 y` en 2.1.351. Edit : **NON VÉRIFIÉ** |
| « Fixed Bash commands over 10,000 characters being blocked or asked about because a quoted heredoc … mentions a command in your `deny` or `ask` rules (regression in 2.1.347) » | **VÉRIFIÉ** : heredoc de 10 831 caractères qui cite `rm -rf build`, avec `deny: ["Bash(rm:*)"]` → refus (`Permission to use Bash with command …`) en 2.1.348, exécuté en 2.1.351 (`10790`). Témoins : la version à 3 029 caractères passe dans les deux versions ; le même heredoc suivi d'un vrai `rm -rf build` est refusé dans les deux versions |
| « Changed Claude's `git status`, `diff` and `log` to ask first, except in auto mode, where you trust only a folder inside the repository » | **NON VÉRIFIÉ** (non reproduit) : en `-p` sans `--allowedTools`, `git status` et `git log` sont exécutés dans les deux versions. Testé à la racine du dépôt et dans un sous-dossier (`CDSUB=1`). La condition exacte (dossier de confiance, mode interactif) n'a pas pu être reconstituée en `-p` |

**Commandes et sorties** (extraits de `logs/unicode.log`, `logs/heredoc.log`, `logs/git.log`)

`scripts/uwrite.json` = `{"name":"Write","input":{"file_path":"__P__/u.txt","content":"caf\\u00e9 et \\n literal"}}` (en JSON, `\\u00e9` désigne le texte `\u00e9`, barre oblique comprise).

```
$ MOCKTOOLFILE=scripts/uwrite.json bash scripts/case.sh 2.1.348 -p go --allowedTools Write --output-format text 2>&1 | grep -E 'cli_exit|u.txt|POST'
[exit=0]
cli_exit=0
fichiers projet: a.txt u.txt 
u.txt: café et \n literal
u.txt octets:  c a f 303 251 e t \ n l i t e
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='File created successfully at: /tmp/veille-work-2026-12-17/cc/proj/p-896/u.txt (file state is current in your context — no need to Read it back)'

$ MOCKTOOLFILE=scripts/uwrite.json bash scripts/case.sh 2.1.351 -p go --allowedTools Write --output-format text 2>&1 | grep -E 'cli_exit|u.txt|POST'
[exit=0]
cli_exit=0
fichiers projet: a.txt u.txt 
u.txt: caf\u00e9 et \n literal
u.txt octets:  c a f \ u 0 0 e 9 e t \ n 
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='File created successfully at: /tmp/veille-work-2026-12-17/cc/proj/p-939/u.txt (file state is current in your context — no need to Read it back)'
```

À noter : le `\n` littéral était déjà conservé en 2.1.348 ; seul `\uXXXX` était converti.

`scripts/ucmd.txt` = `printf '%s' 'x\u00e9y' | od -An -c`

```
$ MOCKCMD="$(cat scripts/ucmd.txt)" bash scripts/case.sh 2.1.348 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='   x 303 251   y'

$ MOCKCMD="$(cat scripts/ucmd.txt)" bash scripts/case.sh 2.1.351 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='   x   \\   u   0   0   e   9   y'
```

Heredoc : `scripts/deny-rm.json` = `{"permissions":{"deny":["Bash(rm:*)"]}}`. `heredoc-long.txt` contient `cat > msg.txt <<'EOF'`, puis 130 fois la ligne `Ligne de message de commit qui mentionne rm -rf build pour expliquer le nettoyage.`, puis `EOF` et `wc -c < msg.txt`, soit 10 831 caractères. `heredoc-court.txt` contient 36 lignes (3 029 caractères). `heredoc-long-rm.txt` ajoute `rm -rf build;` après le heredoc.

```
$ SETTINGS=scripts/deny-rm.json MOCKCMD="$(cat scripts/heredoc-long.txt)" bash scripts/case.sh 2.1.348 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="Permission to use Bash with command cat > msg.txt <<'EOF'\nLigne de message de commit qui mentionne rm -rf build pour expliquer le nettoyage.\nLigne de message de commit qui mentionne rm -rf build pour expliquer le nettoyage.\n… (coupé à 400 car. par le faux serveur)"

$ SETTINGS=scripts/deny-rm.json MOCKCMD="$(cat scripts/heredoc-long.txt)" bash scripts/case.sh 2.1.351 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='10790'

$ SETTINGS=scripts/deny-rm.json MOCKCMD="$(cat scripts/heredoc-court.txt)" bash scripts/case.sh 2.1.348 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST' | cut -c1-160
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='2988'
(2.1.351 : sortie identique, '2988')

$ SETTINGS=scripts/deny-rm.json MOCKCMD="$(cat scripts/heredoc-long-rm.txt)" bash scripts/case.sh 2.1.351 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST' | cut -c1-160
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="Permission to use Bash with command cat > msg.txt <<'EOF'\nLigne de message de commit qui mentionne rm -rf build po
(2.1.348 : même refus)
```

Les points de suspension de la 1re sortie remplacent 3 lignes identiques. Le message de refus est coupé à 400 caractères par le faux serveur : sa fin n'a pas été lue. Un 1er essai court (`body[:3000]`) coupait une ligne au milieu, si bien que `EOF` n'était plus seul sur sa ligne (avertissement bash `here-document … delimited by end-of-file`, dans les deux versions). Il a été refait avec 36 lignes entières.

`git status` en `-p` (sans `--allowedTools`) :

```
$ CDSUB=1 GITINIT=1 MOCKCMD='git status' bash scripts/case.sh 2.1.348 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='On branch master\nnothing to commit, working tree clean'

$ CDSUB=1 GITINIT=1 MOCKCMD='git status' bash scripts/case.sh 2.1.351 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='On branch master\nnothing to commit, working tree clean'
```

Même résultat avec `MOCKCMD='git status --short; git log --oneline | head -1'`, à la racine et dans `sub/` : `'50ab976 i'` / `'584bf63 i'` à la racine, `'e2eb424 i'` / `'f1dc643 i'` dans `sub/`.

**Verdict : PASS.** Deux correctifs sont observés en A/B, et la règle `deny` reste appliquée à un vrai `rm`. Le changement sur `git status`/`log` n'est pas reproduit en `-p`, ce qui ne contredit pas la doc, limitée à des cas qu'on ne peut pas reconstituer ici.

---

### 2. SDK Python `anthropic` 2.22.0 : clé API rognée et gardée hors des traces

- **Sujet** : 3 (harnais propre : secrets, reprise sur erreur). **Ce que ça change pour moi** : une clé collée depuis un fichier ou un secret de CI avec un `\n` final ne casse plus les tâches planifiées. Une clé abîmée en son milieu ne fuit plus dans les traces d'erreur. **Effort** : ~5 min (`pip install anthropic==2.22.0`).
- **Source** : https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/CHANGELOG.md, section `2.22.0 (2026-12-16)`, « **client:** trim the API key and keep it out of header errors ». Date vérifiée sur PyPI : 2.22.0 publiée le 2026-12-16T16:42:59Z. Référence A/B : 2.21.0 (PyPI, 2026-12-14T20:12:56Z).
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install anthropic==<v>` pour 2.21.0 et 2.22.0. `scripts/key.py` lance un faux serveur HTTP local qui note les en-têtes `x-api-key` et `authorization` reçus. Il envoie ensuite `messages.create` avec 7 identifiants factices, avec `max_retries=0`. En cas d'erreur, il vérifie si la clé figure dans le traceback.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.22.0) | Étiquette |
|---|---|
| « An API key or auth token that starts or ends with a line break, or ends in a space, now works » | **VÉRIFIÉ** : `'…AAA\n'`, `'\n…BBB'`, `'…CCC '` (api_key) et `'…FFF\n'` (auth_token) → `APIConnectionError` (`LocalProtocolError`) sans requête reçue en 2.21.0 ; en 2.22.0, requête reçue avec la valeur rognée (`Bearer cle-factice-AAA`). Une espace **en tête** (`' …DDD'`) n'est rognée dans aucune version (`Bearer  cle-factice-DDD`, deux espaces), ce qui est conforme au texte |
| « For one with a line break inside, the traceback of the `APIConnectionError` no longer contains the key » | **VÉRIFIÉ** : `'cle-fac\ntice-EEE'` et `'jeton-fac\ntice-GGG'` → traceback qui contient la clé en 2.21.0 (`True`) ; en 2.22.0, `APIConnectionError: The credential for the `authorization` header contains a line break or control character.` et clé absente du traceback (`False`) |
| Client async, Bedrock/Vertex | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/key.log`)

```
$ env -i HOME=/tmp/veille-work-2026-12-17/an PATH=/usr/bin:/bin timeout 120 v2.21.0/bin/python -I scripts/key.py; echo py_exit=$?
[exit=0]
anthropic 2.21.0
api_key='cle-factice-AAA\n' -> APIConnectionError: 'Connection to 127.0.0.1:44433 failed: LocalProtocolError' | recu: rien | fragment 'cle-factice-AAA' dans traceback: True | clé entière repr dans traceback: True
api_key='\ncle-factice-BBB' -> APIConnectionError: 'Connection to 127.0.0.1:44433 failed: LocalProtocolError' | recu: rien | fragment 'cle-factice-BBB' dans traceback: True | clé entière repr dans traceback: True
api_key='cle-factice-CCC ' -> APIConnectionError: 'Connection to 127.0.0.1:44433 failed: LocalProtocolError' | recu: rien | fragment 'cle-factice-CCC' dans traceback: True | clé entière repr dans traceback: True
api_key=' cle-factice-DDD' -> OK, recu: (None, 'Bearer  cle-factice-DDD')
api_key='cle-fac\ntice-EEE' -> APIConnectionError: 'Connection to 127.0.0.1:44433 failed: LocalProtocolError' | recu: rien | fragment 'tice-EEE' dans traceback: True | clé entière repr dans traceback: True
auth_token='jeton-factice-FFF\n' -> APIConnectionError: 'Connection to 127.0.0.1:44433 failed: LocalProtocolError' | recu: rien | fragment 'jeton-factice-FFF' dans traceback: True | clé entière repr dans traceback: True
auth_token='jeton-fac\ntice-GGG' -> APIConnectionError: 'Connection to 127.0.0.1:44433 failed: LocalProtocolError' | recu: rien | fragment 'tice-GGG' dans traceback: True | clé entière repr dans traceback: True
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-17/an PATH=/usr/bin:/bin timeout 120 v2.22.0/bin/python -I scripts/key.py; echo py_exit=$?
[exit=0]
anthropic 2.22.0
api_key='cle-factice-AAA\n' -> OK, recu: (None, 'Bearer cle-factice-AAA')
api_key='\ncle-factice-BBB' -> OK, recu: (None, 'Bearer cle-factice-BBB')
api_key='cle-factice-CCC ' -> OK, recu: (None, 'Bearer cle-factice-CCC')
api_key=' cle-factice-DDD' -> OK, recu: (None, 'Bearer  cle-factice-DDD')
api_key='cle-fac\ntice-EEE' -> APIConnectionError: 'The credential for the `authorization` header contains a line break or control character.' | recu: rien | fragment 'tice-EEE' dans traceback: False | clé entière repr dans traceback: False
auth_token='jeton-factice-FFF\n' -> OK, recu: (None, 'Bearer jeton-factice-FFF')
auth_token='jeton-fac\ntice-GGG' -> APIConnectionError: 'The credential for the `authorization` header contains a line break or control character.' | recu: rien | fragment 'tice-GGG' dans traceback: False | clé entière repr dans traceback: False
py_exit=0
```

Constat en plus : avec ce `base_url` local, `api_key=` part dans l'en-tête `Authorization: Bearer …` et non dans `x-api-key` (`None`), dans les deux versions. Je ne sais pas si c'est dû au `base_url` non Anthropic : NON VÉRIFIÉ.

**Verdict : PASS.** Les deux promesses sont observées en A/B. La fuite de la clé dans le traceback en 2.21.0 est réelle.

---

### 3. Agent SDK TypeScript 0.3.351 : `abortController` déjà annulé, `setMcpServers()` avec des configs invalides, copie des options

- **Sujet** : 1 (Agent SDK) et 3 (reprise sur erreur, MCP). **Ce que ça change pour moi** : un harnais qui annule une tâche avant son départ ne laisse plus de processus `claude` orphelin. Une config MCP fausse ajoutée à chaud renvoie une erreur lisible. **Effort** : ~10 min (mise à jour ; relire le code qui modifie `options` après `query()`).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md, section `## 0.3.349`. Dates vérifiées sur npm : 0.3.349 publiée le 2026-12-16T15:21:18Z, 0.3.351 le 2026-12-16T22:48:10Z. Référence A/B : 0.3.348 (npm, 2026-12-15T17:16:04Z). CLI embarquées : `2.1.348 (Claude Code)` et `2.1.351 (Claude Code)` (`claude-agent-sdk-linux-x64/claude --version`).
- **Prérequis** : `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-agent-sdk@<v>` pour 0.3.348 et 0.3.351. Pour lancer un mode : `MODE=abort|copy|mcp bash scripts/case.sh <version>` (`DELAY=<ms>` pour `copy`). Le script crée un HOME et un projet isolés et lance le faux endpoint sur 18991. `pathToClaudeCodeExecutable` pointe vers `scripts/wrap.sh`, qui note chaque lancement (argv) et copie le stdin reçu avant d'exécuter le binaire embarqué.

**Affirmations de la doc et résultat**

| Affirmation (changelog 0.3.349) | Étiquette |
|---|---|
| « Changed `query()` to start no Claude Code process when `options.abortController` is already aborted » | **VÉRIFIÉ** : 1 lancement noté par le wrapper en 0.3.348, 0 en 0.3.351 |
| « … the query fails with the usual `AbortError` » | **VÉRIFIÉ** : dans les deux versions, l'erreur est `instanceof AbortError` (classe exportée par le SDK), message `Operation aborted`. Attention : `err.name` vaut `"Error"`, pas `"AbortError"` ; un test sur `err.name === "AbortError"` échouerait |
| « Fixed `setMcpServers()` … reporting an internal error for a server with an invalid `command`, `args` or remote `url`; that server now gets a clear entry in `errors` » | **VÉRIFIÉ** pour `command: ""` et `args: "pas-un-tableau"` : erreurs JavaScript brutes et serveur dans `added` en 0.3.348 ; en 0.3.351, `"command" must be a non-empty string`, `"args" must be an array of strings`, et `added` vide. URL invalide : message clair **déjà présent** en 0.3.348, sans écart. « ending the session » : non reproduit, la session reste vivante dans les deux versions |
| « Fixed `setMcpServers()` failing to start a stdio MCP server whose config leaves out `args` » | **VÉRIFIÉ** : `{command: "/bin/true"}` → `Spread syntax requires ...iterable not be null or undefined` (non lancé) en 0.3.348 ; en 0.3.351, `Connection closed`, c'est-à-dire lancé puis arrêté, car `/bin/true` se termine aussitôt |
| « Changed `query()` … to copy the options a session is sent, such as `mcpServers`, `agents`, settings and tool lists: later changes to those objects are not sent » | **NON VÉRIFIÉ** (pas d'écart) : les changements faits après `query()` (`allowedTools`, `disallowedTools`, `model`, nouvel agent, description modifiée, nouveau serveur MCP), tout de suite ou après 5 ms, ne sont envoyés ni en 0.3.348 ni en 0.3.351. `startup()`/`prewarm()` non testés |

**Commandes et sorties** (`logs/abort.log`, `logs/mcp.log`, `logs/copy.log`)

```
$ MODE=abort bash scripts/case.sh 0.3.348
[exit=0]
messages: 0 | erreur: Error (kr, instanceof AbortError exporté: true): Operation aborted | processus lancés: 1
node_exit=0

$ MODE=abort bash scripts/case.sh 0.3.351
[exit=0]
messages: 0 | erreur: Error (wr, instanceof AbortError exporté: true): Operation aborted | processus lancés: 0
node_exit=0

$ MODE=mcp bash scripts/case.sh 0.3.348
[exit=0]
bad_command: added=["bad_command"] errors={"bad_command":"Spread syntax requires ...iterable not be null or undefined"}
bad_args: added=["bad_args"] errors={"bad_args":"e.args?.some is not a function. (In 'e.args?.some()', 'e.args?.some' is undefined)"}
bad_url: added=["bad_url"] errors={"bad_url":"'url' is not a valid URL. Update the server's config and reconnect."}
sans_args: added=["sans_args"] errors={"sans_args":"Spread syntax requires ...iterable not be null or undefined"}
session vivante, mcpServerStatus: [["sans_args","failed"]]
messages: FIN
node_exit=0

$ MODE=mcp bash scripts/case.sh 0.3.351
[exit=0]
bad_command: added=[] errors={"bad_command":"\"command\" must be a non-empty string"}
bad_args: added=[] errors={"bad_args":"\"args\" must be an array of strings"}
bad_url: added=["bad_url"] errors={"bad_url":"'url' is not a valid URL. Update the server's config and reconnect."}
sans_args: added=["sans_args"] errors={"sans_args":"Connection closed"}
session vivante, mcpServerStatus: [["sans_args","failed"]]
messages: FIN
node_exit=0

$ DELAY=5 MODE=copy bash scripts/case.sh 0.3.348
[exit=0]
result: success | erreur: non
stdin: 368 o | agent relecteur envoyé: true | zzagent_mute: false | ZZDESC_MUTEE: false | srv_a: true | zzsrv_mute (argv ou stdin): false
argv contient ZZMUTE_ALLOW: false | --disallowedTools WebFetch: true | zz-modele-mute: false | claude-opus-4-8: true
node_exit=0
(0.3.351, avec et sans DELAY, et 0.3.348 sans DELAY : sorties identiques)
```

`kr` / `wr` sont les noms minifiés de la classe d'erreur. Dans le mode `mcp`, chaque `setMcpServers()` remplace le serveur précédent : seul le dernier (`sans_args`) apparaît donc dans `mcpServerStatus`.

**Verdict : PASS.** Trois changements sont observés en A/B. Aucun écart sur la copie des options, car 0.3.348 ne laissait déjà pas passer ces changements.

---

## Radar (NON TESTÉ)

| Élément | Version | Date (registre) | Pourquoi pas testé | Source |
|---|---|---|---|---|
| Claude Agent SDK Python | 0.2.198 | 2026-12-16T23:58:04Z (PyPI) | NON TESTÉ : budget de 3 tests. Le `CHANGELOG.md` officiel s'arrête à 0.2.194 : contenu de 0.2.195–0.2.198 NON VÉRIFIÉ | https://pypi.org/project/claude-agent-sdk/0.2.198/ |
| LangGraph | 1.3.4 | 2026-12-16T17:52:50Z (PyPI) | NON TESTÉ : notes de version inaccessibles (github.com en 403, API refusée), contenu NON VÉRIFIÉ | https://pypi.org/project/langgraph/1.3.4/ |
| pydantic-ai | 2.82.0 | 2026-12-16T22:56:09Z (PyPI) | NON TESTÉ : budget, notes non lues | https://pypi.org/project/pydantic-ai/2.82.0/ |
| LangSmith SDK Python | 0.17.0 | 2026-12-16T03:02:17Z (PyPI) | NON TESTÉ : budget, notes non lues (passage en mineure 0.17, changement d'API possible, NON VÉRIFIÉ) | https://pypi.org/project/langsmith/0.17.0/ |
| deepagents | 0.7.53 | 2026-12-14T23:58:44Z (PyPI) | NON TESTÉ : budget, notes non lues (0.7.50 à 0.7.53 depuis le dernier test, 0.7.49) | https://pypi.org/project/deepagents/0.7.53/ |

Décisions liées à `topics.md` :
- **Sujet 1** : Claude Code 2.1.349 porte le plafond de sous-agents simultanés de 20 à 64 (réglable avec `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`). Il ajoute aussi l'abonnement aux événements de serveurs MCP (bêta opt-in Pro/Max/Ultra). NON TESTÉ : texte du changelog uniquement.
- **Sujet 1, harnais** : d'après le même changelog, les sessions sandboxées n'exécutent plus les fichiers de démarrage du shell dans le dossier du projet. Les alias propres au projet ne se chargent donc plus. NON TESTÉ.

Également vu : Codex CLI `0.180.0-alpha.2` sur npm (2026-12-16T05:10Z), une préversion non retenue. Aucune version nouvelle depuis le dernier test pour MCP Inspector (2.19.0), langchain-anthropic (1.9.1), openai-agents (0.27.0) et FastMCP (4.2.10). Pour hermes-agent, la dernière version PyPI date du 2026-07-20 (0.19.0) : rien dans la fenêtre côté PyPI. Les étiquettes GitHub n'ont pas été relues.

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence (sujet 7 non couvert).
- **Pas de vrai fournisseur** : l'API Claude est simulée par un serveur local, et l'API de `anthropic` par un serveur HTTP local. Les vrais refus côté serveur (clé invalide) ne sont pas observés.
- **Non testés** :
  - Claude Code : outil Edit avec `\uXXXX` ; condition exacte de « `git status` demande d'abord » ; sandbox, OpenTelemetry, interface interactive ; ~95 autres entrées de 2.1.349.
  - `anthropic` : client async et Bedrock.
  - Agent SDK TS : `startup()`/`prewarm()`, `forkSession()`, `interrupt()` avant `close()`.
- **Accès** : github.com (HTML) renvoie 403 et l'API GitHub refuse les dépôts tiers. Les changelogs ont été lus en brut sur raw.githubusercontent.com ; les notes de LangGraph, pydantic-ai, LangSmith et deepagents n'ont pas pu être lues.
- **Erreurs de test corrigées** : 1er heredoc court mal formé (ligne coupée au milieu, décrit au test 1). Deux essais de copie des options sans capture du stdin, remplacés par la version avec `wrap.sh` qui copie le stdin.

## TENTATIVE D'INJECTION

Aucune relevée dans les changelogs, les métadonnées de paquets et les sorties lues.

## Sources

- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md — `## 2.1.349`, `## 2.1.350`, `## 2.1.351` ; npm `@anthropic-ai/claude-code` 2.1.349 (2026-12-16T15:17:50Z), 2.1.351 (2026-12-16T22:48:43Z), 2.1.348 (2026-12-15T17:10:04Z)
- https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/CHANGELOG.md — `2.22.0 (2026-12-16)` ; PyPI https://pypi.org/project/anthropic/2.22.0/ (2026-12-16T16:42:59Z), 2.21.0 (2026-12-14T20:12:56Z)
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md — `## 0.3.349` à `## 0.3.351` ; npm `@anthropic-ai/claude-agent-sdk` 0.3.349 (2026-12-16T15:21:18Z), 0.3.351 (2026-12-16T22:48:10Z), 0.3.348 (2026-12-15T17:16:04Z)
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md (dernière entrée 0.2.194, consulté le 2026-12-17) ; https://pypi.org/project/claude-agent-sdk/0.2.198/ (2026-12-16T23:58:04Z)
- https://pypi.org/project/langgraph/1.3.4/ (2026-12-16T17:52:50Z) ; https://pypi.org/project/pydantic-ai/2.82.0/ (2026-12-16T22:56:09Z) ; https://pypi.org/project/langsmith/0.17.0/ (2026-12-16T03:02:17Z) ; https://pypi.org/project/deepagents/0.7.53/ (2026-12-14T23:58:44Z)

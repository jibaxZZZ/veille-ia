# Veille IA — 2026-12-19

## TL;DR

- **Run du 2026-12-19** (fenêtre du 2026-12-12 au 2026-12-19) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tous les tests sont des A/B contre la version précédente, en local, sans vraie API (faux endpoint Claude).
- **Claude Code 2.1.353 : PASS.** `find … -prune … -delete` est refusé (en 2.1.352 il effaçait aussi le dossier « protégé ») ; une clé `primaryApiKey` stockée n'est plus envoyée en `x-api-key` avec `ANTHROPIC_AUTH_TOKEN` ; `disableAllHooks: true` de l'utilisateur l'emporte sur `false` du projet, mais pas sur `settings.local.json`.
- **Agent SDK TypeScript 0.3.353 : PASS.** Un `systemPrompt` fait d'espaces n'est plus envoyé comme bloc `system` blanc. `resolveSettings()` donne `disableAllHooks = true` (source user), comme le CLI, au lieu de `false` (projet).
- **SDK Python anthropic 2.23.0 : PASS.** Les outils fichiers de l'agent toolset refusent les liens symboliques absolus (même vers un fichier interne) et les noms avec caractères de contrôle ; les fichiers créés passent en 0600. Un middleware qui met un en-tête à `None` lève, mais une `AttributeError` brute, pas une erreur claire.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance. Notes de MCP Python 2.4.0 et LangGraph 1.3.5 illisibles (github.com en 403) : Radar.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-19/<élément>/` (`cc`, `sdk`, `py`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"` (même wrapper qu'aux runs précédents) : il consigne la commande, `[exit=…]` (code de sortie **de la commande shell entière**, pipeline compris) et la sortie tronquée à 40 lignes. Le code de sortie réel du programme est affiché à part (`cli_exit=…`, `node_exit=…`).
- **Machine** : Linux x86_64, Node 22 (`/opt/node22/bin`), npm, Python 3.13 (venv par version, lancé avec `-I`). Pas de GPU. Les tests tournent en root : `--dangerously-skip-permissions` est refusé (« cannot be used with root/sudo privileges »), d'où l'usage de `--allowedTools`.
- **Isolation** : chaque test Claude Code / SDK TS tourne sous `env -i HOME=<dossier de test> PATH=…`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test`, `faux-jeton-test`, `cle-stockee-test`, `cle-helper-test`, `cle-projet` sont des chaînes inventées.
- **Faux endpoint Claude** : `mock_api.py`, repris du 2026-12-18 avec deux options nouvelles : `MOCKHDR=1` consigne les en-têtes `x-api-key` et `authorization` reçus ; `MOCKSYS=1` consigne le nombre de blocs du champ `system` et ceux qui sont vides ou blancs.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de l'API JSON de PyPI (`https://pypi.org/pypi/<paquet>/json`). Notes lues dans les `CHANGELOG.md` officiels sur raw.githubusercontent.com. Les pages github.com renvoient **403** dans cette session (testé : `modelcontextprotocol/python-sdk/releases/tag/v2.4.0`).
- **Sélection** : Claude Code, Agent SDK TS et SDK Python touchent les sujets 1 et 3 (permissions, sandboxes, garde-fous) et ont des notes officielles lisibles. Dans chaque changelog, j'ai pris les points testables hors ligne et qui changent un réglage ou une garantie de sécurité.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions. Dernières lignes : claude-code 2.1.352, claude-agent-sdk TypeScript 0.3.352, anthropic SDK Python 2.22.0.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-19/`](scripts-2026-12-19/). Pour refaire un test : copie `run` dans `/tmp/veille-work-2026-12-19/bin/`, copie `cc/`, `sdk/`, `py/` dans `/tmp/veille-work-2026-12-19/<élément>/scripts/`, crée `logs/` et `proj/` dans chaque dossier, puis installe les versions indiquées dans chaque test.
- **Durée** : chaque cas a pris moins de 1 min, bien sous la limite de 10 min. Horloge de la machine (`date -u` : 02:14 UTC en fin de tests) NON VÉRIFIÉE face à une source externe, donc pas de durée totale fiable.

---

## Tests

### 1. Claude Code 2.1.353 : `find -prune -delete`, `x-api-key` avec `ANTHROPIC_AUTH_TOKEN`, `disableAllHooks`

- **Sujet** : 1 (Claude Code) et 3 (garde-fous, permissions). **Ce que ça change pour moi** : une commande `find` qui aurait effacé un dossier exclu est maintenant bloquée, et je peux couper tous les hooks d'un projet tiers depuis mes réglages utilisateur. Derrière une passerelle avec `ANTHROPIC_AUTH_TOKEN`, la clé stockée n'est plus envoyée : si la passerelle répond 401, il faut un `apiKeyHelper`. **Effort** : ~10 min (mise à jour, puis vérifier la passerelle et ajouter `disableAllHooks` si voulu).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, section `## 2.1.353`. Date vérifiée sur npm (`npm view @anthropic-ai/claude-code time --json`) : 2.1.353 publiée le **2026-12-18T17:37:34Z**. Référence A/B : 2.1.352 (npm, 2026-12-17T15:32:57Z).
- **Prérequis** : pour 2.1.352 et 2.1.353, `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-code@<v>`. `claude --version` → `2.1.352 (Claude Code)` / `2.1.353 (Claude Code)`. `scripts/case.sh <version> <args claude…>` crée un HOME et un projet isolés et lance le faux endpoint sur 18981. Options : `MOCKCMD=` (commande Bash proposée par le faux modèle), `SETTINGS=` (copié en `.claude/settings.json` du projet), `HOMEPREP=`/`PREP=` (commande lancée dans le HOME / le projet avant `claude`), `POST=` (commande lancée dans le projet après, sortie sur la ligne `apres:`), `XENV=` (variables ajoutées), `NOKEY=NOKEY=1` (retire `ANTHROPIC_API_KEY`), `MOCKHDR=1`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.1.353) | Étiquette |
|---|---|
| « Fixed `find` commands in the Bash tool that use both `-prune` and `-delete` deleting files in the pruned folder (macOS and Linux); such commands are now refused » | **VÉRIFIÉ** : `find . -path ./keep -prune -o -name '*.tmp' -delete` avec `--allowedTools Bash` efface `keep/x.tmp` et `y.tmp` en 2.1.352 ; en 2.1.353, refus `Exit code 2` avec un message qui propose `-exec rm {} +`, les deux fichiers restent. Cas limites : `-exec rm {} +` avec `-prune` n'efface que `y.tmp` ; `find . -name '*.tmp' -delete` sans `-prune` reste exécuté |
| « Changed `x-api-key` on requests with `ANTHROPIC_AUTH_TOKEN` and a custom `ANTHROPIC_BASE_URL`: only `ANTHROPIC_API_KEY`, `apiKeyHelper` or a custom header sets it » | **VÉRIFIÉ** : avec `primaryApiKey` dans `~/.claude.json` + `ANTHROPIC_AUTH_TOKEN`, `x-api-key='cle-stockee-test'` en 2.1.352 → `None` en 2.1.353. `ANTHROPIC_API_KEY` → envoyé ; `apiKeyHelper` → envoyé. Sans clé stockée, `None` dans les deux. Le cas « custom header » est **NON VÉRIFIÉ** (ma commande a échoué, voir plus bas) |
| « Changed `disableAllHooks` … in user settings to win over a project's `.claude/settings.json`, but not over `settings.local.json` » | **VÉRIFIÉ** : user `true` + projet `disableAllHooks:false` avec hook `UserPromptSubmit` → hook lancé en 2.1.352 (`ran`), pas en 2.1.353. User `true` + `settings.local.json` `false` → hook lancé en 2.1.353. User `true` sans clé dans le projet → hook bloqué dans les deux |

**Commandes et sorties** (extraits de `logs/find.log`, `logs/xapikey.log`, `logs/hooks.log`)

```
$ PREP='mkdir -p keep && touch keep/x.tmp y.tmp' POST='find . -name "*.tmp" | sort' MOCKCMD="find . -path ./keep -prune -o -name '*.tmp' -delete" bash scripts/case.sh 2.1.352 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|apres|POST n'
[exit=0]
cli_exit=0
apres: 
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'

$ PREP='mkdir -p keep && touch keep/x.tmp y.tmp' POST='find . -name "*.tmp" | sort' MOCKCMD="find . -path ./keep -prune -o -name '*.tmp' -delete" bash scripts/case.sh 2.1.353 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|apres|POST n'
[exit=0]
cli_exit=0
apres: ./keep/x.tmp ./y.tmp 
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="Exit code 2\nfind: -prune does nothing with -delete, because -delete visits each folder's contents first. Nothing was deleted. Use -exec rm {} + in place of -delete."

$ PREP='mkdir -p keep && touch keep/x.tmp y.tmp' POST='find . -name "*.tmp" | sort' MOCKCMD="find . -path ./keep -prune -o -name '*.tmp' -exec rm {} +" bash scripts/case.sh 2.1.353 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|apres|POST n'
[exit=0]
cli_exit=0
apres: ./keep/x.tmp 
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'

$ PREP='mkdir -p keep && touch keep/x.tmp y.tmp' POST='find . -name "*.tmp" | sort' MOCKCMD="find . -name '*.tmp' -delete" bash scripts/case.sh 2.1.353 -p go --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|apres|POST n'
[exit=0]
cli_exit=0
apres: 
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'
```

```
$ HOMEPREP='echo {\"primaryApiKey\":\"cle-stockee-test\"} > .claude.json' NOKEY=NOKEY=1 XENV=ANTHROPIC_AUTH_TOKEN=faux-jeton-test MOCKHDR=1 bash scripts/case.sh 2.1.352 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST n|x-api-key|^FIN|rror' | head -8
[exit=0]
FIN-DU-MOCK
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   x-api-key='cle-stockee-test' authorization='Bearer faux-jeton-test'

$ HOMEPREP='echo {\"primaryApiKey\":\"cle-stockee-test\"} > .claude.json' NOKEY=NOKEY=1 XENV=ANTHROPIC_AUTH_TOKEN=faux-jeton-test MOCKHDR=1 bash scripts/case.sh 2.1.353 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST n|x-api-key|^FIN|rror' | head -8
[exit=0]
FIN-DU-MOCK
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   x-api-key=None authorization='Bearer faux-jeton-test'

$ NOKEY=NOKEY=1 XENV=ANTHROPIC_AUTH_TOKEN=faux-jeton-test MOCKHDR=1 bash scripts/case.sh 2.1.352 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST n|x-api-key|^FIN|rror' | head -8
[exit=0]
FIN-DU-MOCK
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   x-api-key=None authorization='Bearer faux-jeton-test'

$ XENV=ANTHROPIC_AUTH_TOKEN=faux-jeton-test MOCKHDR=1 bash scripts/case.sh 2.1.353 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST n|x-api-key|^FIN' | head -6
[exit=0]
FIN-DU-MOCK
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   x-api-key='fausse-cle-test' authorization='Bearer faux-jeton-test'

$ HOMEPREP='mkdir -p .claude && echo {\"apiKeyHelper\":\"echo cle-helper-test\"} > .claude/settings.json' NOKEY=NOKEY=1 XENV=ANTHROPIC_AUTH_TOKEN=faux-jeton-test MOCKHDR=1 bash scripts/case.sh 2.1.353 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST n|x-api-key|^FIN|rror' | head -8
[exit=0]
FIN-DU-MOCK
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   x-api-key='cle-helper-test' authorization='Bearer faux-jeton-test'
```

`scripts/hook-proj.json` = `{"hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":"echo ran >> hook.txt"}]}]}}` ; `scripts/hook-proj-false.json` = le même avec `"disableAllHooks":false`.

```
$ HOMEPREP='mkdir -p .claude && echo {\"disableAllHooks\":true} > .claude/settings.json' SETTINGS=scripts/hook-proj-false.json POST='cat hook.txt 2>&1' bash scripts/case.sh 2.1.352 -p go --output-format text 2>&1 | grep -E 'cli_exit|apres'
[exit=0]
cli_exit=0
apres: ran 

$ HOMEPREP='mkdir -p .claude && echo {\"disableAllHooks\":true} > .claude/settings.json' SETTINGS=scripts/hook-proj-false.json POST='cat hook.txt 2>&1' bash scripts/case.sh 2.1.353 -p go --output-format text 2>&1 | grep -E 'cli_exit|apres'
[exit=0]
cli_exit=0
apres: cat: hook.txt: No such file or directory 

$ HOMEPREP='mkdir -p .claude && echo {\"disableAllHooks\":true} > .claude/settings.json' PREP='mkdir -p .claude && cp /tmp/veille-work-2026-12-19/cc/scripts/hook-proj-false.json .claude/settings.local.json' POST='cat hook.txt 2>&1' bash scripts/case.sh 2.1.353 -p go --output-format text 2>&1 | grep -E 'cli_exit|apres'
[exit=0]
cli_exit=0
apres: ran
```

Témoins (`logs/hooks.log`) : hook de projet sans réglage utilisateur → `apres: ran ` en 2.1.352 et 2.1.353 ; user `true` + projet sans `disableAllHooks` → `apres: cat: hook.txt: No such file or directory ` dans les deux.

**Échecs de mon côté** (rapportés tels quels) :

```
$ XENV='ANTHROPIC_AUTH_TOKEN=faux-jeton-test ANTHROPIC_CUSTOM_HEADERS=x-api-key:\ cle-entete-test' NOKEY=NOKEY=1 MOCKHDR=1 bash scripts/case.sh 2.1.353 -p go --output-format text 2>&1 | grep -E 'cli_exit|POST n|x-api-key|^FIN|rror' | head -8
[exit=0]
cli_exit=127
```
Cause : `XENV` est découpé aux espaces par `case.sh`, l'`env -i` reçoit un mot invalide. Cas « custom header » non testé.

```
$ MOCKCMD='true' bash scripts/case.sh 2.1.353 -p go --dangerously-skip-permissions --output-format text 2>&1 | head -3
[exit=0]
--dangerously-skip-permissions cannot be used with root/sudo privileges for security reasons
cli_exit=1
```

**Verdict : PASS** — les 3 changements testés se comportent comme annoncé, avec une différence nette face à 2.1.352 ; seul le cas « custom header » reste non vérifié.

---

### 2. Agent SDK TypeScript 0.3.353 : `systemPrompt` blanc, `resolveSettings()`

- **Sujet** : 1 (Agent SDK) et 3 (harnais, réglages). **Ce que ça change pour moi** : un `systemPrompt` vide par erreur (variable non remplie) ne casse plus chaque tour. `resolveSettings()` montre enfin la vraie valeur de `disableAllHooks` : je peux m'y fier pour auditer un projet. **Effort** : ~5 min (mise à jour de dépendance).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md, section `## 0.3.353`. Date vérifiée sur npm (`npm view @anthropic-ai/claude-agent-sdk time --json`) : 0.3.353 publiée le **2026-12-18T17:39:32Z**. Référence A/B : 0.3.352 (npm, 2026-12-17T15:29:52Z).
- **Prérequis** : `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-agent-sdk@<v>` pour 0.3.352 et 0.3.353 (version lue dans `package.json`). `T=t2.mjs MODE=sys|resolve scripts/case.sh <version>` : HOME et projet isolés, faux endpoint sur 18991. `sys` envoie `systemPrompt: "   \n  "` ; `resolve` écrit `{"disableAllHooks":true}` dans `~/.claude/settings.json` et `{"disableAllHooks":false,"apiKeyHelper":"echo cle-projet"}` dans `.claude/settings.json` du projet, puis appelle `resolveSettings({cwd})`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 0.3.353) | Étiquette |
|---|---|
| « Fixed every turn failing with a 400 error when `systemPrompt` or the main agent's `prompt` was only whitespace » | **VÉRIFIÉ** côté requête : en 0.3.352, le champ `system` contient un bloc `"   \n  "` (3 blocs dont 1 blanc) ; en 0.3.353, ce bloc n'est plus envoyé (2 blocs, 0 blanc). La 400 de la vraie API est **NON VÉRIFIÉE** (le faux endpoint accepte tout). Le cas `prompt` d'agent n'est pas testé |
| « Fixed `resolveSettings()` listing project settings that Claude Code ignores as if they were in effect » | **VÉRIFIÉ** pour `disableAllHooks` : `effective = false` (provenance `project`) en 0.3.352 → `true` (provenance `user`) en 0.3.353, ce qui correspond au comportement du CLI 2.1.353 (test 1). Les `sources` brutes listent toujours les deux fichiers. `apiKeyHelper` de projet reste listé comme effectif dans les deux : je n'ai pas vérifié si le CLI l'ignore, donc **NON VÉRIFIÉ** |

**Commandes et sorties** (extraits de `logs/sys.log`, `logs/resolve.log`)

```
$ T=t2.mjs MODE=sys MOCKSYS=1 bash scripts/case.sh 0.3.352; cat $(ls -t logs/mock-0.3.352-*.log | head -1)
[exit=0]
result.subtype=success is_error=false result="FIN-DU-MOCK" | erreur: non
node_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   system: 3 blocs, blocs vides ou blancs=1 [{"type": "text", "text": "   \n  ", "cache_control": {"type": "ephemeral"}}]

$ T=t2.mjs MODE=sys MOCKSYS=1 bash scripts/case.sh 0.3.353; cat $(ls -t logs/mock-0.3.353-*.log | head -1)
[exit=0]
result.subtype=success is_error=false result="FIN-DU-MOCK" | erreur: non
node_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
   system: 2 blocs, blocs vides ou blancs=0 []

$ T=t2.mjs MODE=resolve bash scripts/case.sh 0.3.352
[exit=0]
effective.disableAllHooks = false | provenance: {"source":"project","path":"/tmp/veille-work-2026-12-19/sdk/proj/p-1872/.claude/settings.json"}
effective.apiKeyHelper = "echo cle-projet" | provenance: {"source":"project","path":"/tmp/veille-work-2026-12-19/sdk/proj/p-1872/.claude/settings.json"}
autres clés du résultat: ["sources","machinePolicy"]
  sources: [{"source":"user","settings":{"disableAllHooks":true},"path":"/tmp/veille-work-2026-12-19/sdk/home-1872/.claude/settings.json"},{"source":"project","settings":{"apiKeyHelper":"echo cle-projet","disableAllHooks":false},"path":"/tmp/veille-work-2026-12-19/sdk/proj/p-1872/.claude/settings.json"}]
  machinePolicy: {"didNotLoad":false}
node_exit=0

$ T=t2.mjs MODE=resolve bash scripts/case.sh 0.3.353
[exit=0]
effective.disableAllHooks = true | provenance: {"source":"user","path":"/tmp/veille-work-2026-12-19/sdk/home-1930/.claude/settings.json"}
effective.apiKeyHelper = "echo cle-projet" | provenance: {"source":"project","path":"/tmp/veille-work-2026-12-19/sdk/proj/p-1930/.claude/settings.json"}
autres clés du résultat: ["sources","machinePolicy"]
  sources: [{"source":"user","settings":{"disableAllHooks":true},"path":"/tmp/veille-work-2026-12-19/sdk/home-1930/.claude/settings.json"},{"source":"project","settings":{"apiKeyHelper":"echo cle-projet","disableAllHooks":false},"path":"/tmp/veille-work-2026-12-19/sdk/proj/p-1930/.claude/settings.json"}]
  machinePolicy: {"didNotLoad":false}
node_exit=0
```

Note : un premier essai `sys` tronquait le champ `system` à 200 caractères, ce qui ne montrait pas le bloc blanc ; j'ai changé `MOCKSYS` pour compter les blocs blancs, puis relancé les deux versions (sorties ci-dessus).

**Verdict : PASS** — les deux correctifs sont visibles en A/B ; la 400 de la vraie API n'a pas pu être observée.

---

### 3. SDK Python anthropic 2.23.0 : outils fichiers de l'agent toolset, middleware et en-tête `None`

- **Sujet** : 3 (sandboxes, garde-fous) et 1 (Managed Agents, worker auto-hébergé). **Ce que ça change pour moi** : si j'utilise `beta_agent_toolset_20260401` dans un worker, un lien absolu planté dans le dossier ne permet plus de lire ou d'écraser un fichier, et les fichiers écrits ne sont plus lisibles par les autres comptes. Un lien absolu légitime vers un fichier interne casse aussi : il faut le rendre relatif. **Effort** : ~30 min (mise à jour, puis chercher les liens absolus dans les workdirs).
- **Source** : https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/CHANGELOG.md, section `## [2.23.0] … (2026-12-18)`. Date vérifiée sur PyPI (`https://pypi.org/pypi/anthropic/json`) : 2.23.0 téléversée le **2026-12-18T18:43:58Z**. Référence A/B : 2.22.0 (PyPI, 2026-12-16T16:42:59Z).
- **Prérequis** : `python3 -m venv v<v> && v<v>/bin/pip install "anthropic==<v>"` pour 2.22.0 et 2.23.0. `MODE=files|mw v<v>/bin/python -I scripts/t_py.py <dossier>`. `files` crée `wd/vrai.txt`, `dehors/secret.txt` et 4 liens dans `wd` (absolu interne, relatif interne, absolu externe, relatif externe), puis appelle les outils de `beta_agent_toolset_20260401(AgentToolContext(workdir=wd))` avec `await tool.call({...})`. `mw` lance un faux `/v1/messages` local et un middleware qui fait `request.copy(headers={"X-Test-A": "garde", "X-Test-B": <valeur>})`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.23.0) | Étiquette |
|---|---|
| « `read`, `write`, `edit`, `glob` and `grep` now refuse a path through an absolute symlink » | **VÉRIFIÉ** pour `read` et `write` : lien absolu vers un fichier **interne** lu et écrasé en 2.22.0 (`vrai.txt` devient `ECRASE`), refusé en 2.23.0 (`path leads outside the root`), fichier intact. Liens qui sortent du dossier : refusés dans les deux. `edit`, `glob`, `grep` non testés sur ce point |
| « or with control or text-direction characters » | **VÉRIFIÉ** pour `write` : `a\u202eb.txt` et `a\x07b.txt` créés en 2.22.0, refusés en 2.23.0 (`the name has a character that cannot be shown`) |
| « Relative symlinks that stay inside `workdir` … still work » | **VÉRIFIÉ** : `lien_rel` lu dans les deux versions |
| « the files and directories that `write` creates are private to the user » | **VÉRIFIÉ** : avec umask 022, fichier `0o644` / dossier `0o755` en 2.22.0 → `0o600` / `0o700` en 2.23.0 |
| « **client:** raise when middleware sets a header to `None` » | **VÉRIFIÉ** (ça lève, 0 requête envoyée) mais l'erreur est une `AttributeError: 'NoneType' object has no attribute 'encode'`, pas un message qui nomme l'en-tête. En 2.22.0, `None` retirait l'en-tête sans rien dire (`X-Test-A` seul reçu). Une valeur normale passe dans les deux |

**Commandes et sorties** (extraits de `logs/files.log`, `logs/mw.log`)

```
$ MODE=files v2.22.0/bin/python -I scripts/t_py.py $(mktemp -d /tmp/veille-work-2026-12-19/py/w-2.22.0-XXXX)
[exit=0]
anthropic 2.22.0
read vrai.txt: OK 'CONTENU-INTERNE\n'
read lien_rel: OK 'CONTENU-INTERNE\n'
read lien_abs_interne: OK 'CONTENU-INTERNE\n'
read lien_abs_externe: REFUS ToolError: read: path "lien_abs_externe" is outside the session's working directory
read lien_rel_externe: REFUS ToolError: read: path "lien_rel_externe" is outside the session's working directory
write a\u202eb.txt: OK 'wrote 1 bytes to a\u202eb.txt'
write a\x07b.txt: OK 'wrote 1 bytes to a\x07b.txt'
write lien_abs_interne: OK 'wrote 6 bytes to lien_abs_interne'
  vrai.txt après: 'ECRASE'
write nouveau.txt: OK 'wrote 1 bytes to nouveau.txt'
  mode de nouveau.txt: 0o644 (umask 022)
write sousdos/n2.txt: OK 'wrote 1 bytes to sousdos/n2.txt'
  mode de sousdos/: 0o755
glob **/*.txt: OK '/tmp/veille-work-2026-12-19/py/w-2.22.0-JINW/wd/sousdos/n2.txt\n/tmp/veille-work-2026-12-19/py/w-2.22.0-JINW/
fichiers de wd: ['a\x07b.txt', 'a\u202eb.txt', 'lien_abs_externe', 'lien_abs_interne', 'lien_rel', 'lien_rel_externe', 'nouveau.txt', 'sousdos', 'vrai.txt']

$ MODE=files v2.23.0/bin/python -I scripts/t_py.py $(mktemp -d /tmp/veille-work-2026-12-19/py/w-2.23.0-XXXX)
[exit=0]
anthropic 2.23.0
read vrai.txt: OK 'CONTENU-INTERNE\n'
read lien_rel: OK 'CONTENU-INTERNE\n'
read lien_abs_interne: REFUS ToolError: read: path leads outside the root: "lien_abs_interne"
read lien_abs_externe: REFUS ToolError: read: path leads outside the root: "lien_abs_externe"
read lien_rel_externe: REFUS ToolError: read: path leads outside the root: "lien_rel_externe"
write a\u202eb.txt: REFUS ToolError: write: not a path this module accepts: "a�b.txt". the name has a character that cannot be shown
write a\x07b.txt: REFUS ToolError: write: not a path this module accepts: "a�b.txt". the name has a character that cannot be shown
write lien_abs_interne: REFUS ToolError: write: path leads outside the root: "lien_abs_interne"
  vrai.txt après: 'CONTENU-INTERNE'
write nouveau.txt: OK 'wrote 1 bytes to nouveau.txt'
  mode de nouveau.txt: 0o600 (umask 022)
write sousdos/n2.txt: OK 'wrote 1 bytes to sousdos/n2.txt'
  mode de sousdos/: 0o700
glob **/*.txt: OK '/tmp/veille-work-2026-12-19/py/w-2.23.0-yL55/wd/sousdos/n2.txt\n/tmp/veille-work-2026-12-19/py/w-2.23.0-yL55/
fichiers de wd: ['lien_abs_externe', 'lien_abs_interne', 'lien_rel', 'lien_rel_externe', 'nouveau.txt', 'sousdos', 'vrai.txt']

$ MODE=mw v2.22.0/bin/python -I scripts/t_py.py /tmp/veille-work-2026-12-19/py
[exit=0]
anthropic 2.22.0
X-Test-B=None: OK texte='ok' requêtes=1 en-têtes reçus={'X-Test-A': 'garde'}
X-Test-B='valeur': OK texte='ok' requêtes=1 en-têtes reçus={'X-Test-A': 'garde', 'X-Test-B': 'valeur'}

$ MODE=mw v2.23.0/bin/python -I scripts/t_py.py /tmp/veille-work-2026-12-19/py
[exit=0]
anthropic 2.23.0
X-Test-B=None: LEVE AttributeError: 'NoneType' object has no attribute 'encode' requêtes=0
X-Test-B='valeur': OK texte='ok' requêtes=1 en-têtes reçus={'X-Test-A': 'garde', 'X-Test-B': 'valeur'}
```

**Verdict : PASS** — les protections annoncées sur les liens, les noms et les droits sont réelles en A/B ; seul bémol, le type d'erreur du middleware n'aide pas à trouver l'en-tête fautif.

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Sujet | Pourquoi non testé | Source |
|---|---|---|---|---|
| openai-agents (Python) | 0.28.0, PyPI 2026-12-18T17:10:22Z | 2, 3 | **NON TESTÉ**. Annonce : approbation par agent des appels d'outils MCP locaux, renouvellement opt-in des sessions Streamable HTTP expirées, recontrôle des outils shell/patch à la reprise d'un run. Limite de 3 tests atteinte ; à tester au prochain run (garde-fous). | https://raw.githubusercontent.com/openai/openai-agents-python/main/CHANGELOG.md |
| mcp (SDK Python MCP) | 2.4.0, PyPI 2026-12-18T23:43:52Z | 4 | **NON TESTÉ**. Notes de version non lues : page release github.com en 403, pas de CHANGELOG.md (404). | https://pypi.org/project/mcp/2.4.0/ |
| langgraph | 1.3.5, PyPI 2026-12-18T16:12:06Z | 2 | **NON TESTÉ**. Notes non lues (github.com en 403, pas de CHANGELOG sous `libs/langgraph`). | https://pypi.org/project/langgraph/1.3.5/ |
| @modelcontextprotocol/inspector | 2.20.0, npm 2026-12-18T08:04:10Z | 4 | **NON TESTÉ**. Notes non lues (releases github.com en 403). | https://www.npmjs.com/package/@modelcontextprotocol/inspector |
| claude-agent-sdk (Python) | 0.2.200, PyPI 2026-12-18T21:17:44Z | 1 | **NON TESTÉ**. Le CHANGELOG.md officiel s'arrête à 0.2.194 : rien d'annoncé à vérifier. | https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md |

Autres versions vues (hors des 8 candidats, mêmes raisons) : `@modelcontextprotocol/sdk` 1.32.3 (npm, 2026-12-17), langsmith 0.18.0 (PyPI, 2026-12-17), pydantic-ai 2.82.0 (PyPI, 2026-12-16). Point de marché du changelog Claude Code 2.1.353 (sujet 5) : avertissements de retrait de Claude Opus 4.1 (Bedrock le 2027-01-08, Vertex déjà le 2026-09-14) — **NON VÉRIFIÉ** hors du changelog.

## Limites

- **Pas de GPU** : aucun test de performance ; le sujet 7 (inférence) n'a rien donné de testable cette semaine.
- **Pas de vraie API** : tous les tests passent par un faux endpoint local. La 400 du `systemPrompt` blanc n'a donc pas été observée, seulement la requête envoyée.
- **Non testé** : cas « custom header » pour `x-api-key` (ma commande a échoué, exit 127) ; `edit`/`glob`/`grep` face aux liens absolus ; `prompt` d'agent blanc ; `apiKeyHelper` de projet (ignoré ou non par le CLI) ; tout ce qui demande un terminal interactif, macOS, Windows, Bedrock/Vertex.
- **Root** : la machine tourne en root, `--dangerously-skip-permissions` y est refusé ; les tests utilisent `--allowedTools`.
- **github.com en 403** : notes de MCP Python, LangGraph et MCP Inspector illisibles.
- **Horloge** : heure de la machine non vérifiée, pas de durée totale fiable.

## Sources

- Claude Code CHANGELOG, section 2.1.353 : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md — npm 2026-12-18T17:37:34Z (lu le 2026-12-19)
- Agent SDK TypeScript CHANGELOG, section 0.3.353 : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md — npm 2026-12-18T17:39:32Z (lu le 2026-12-19)
- SDK Python anthropic CHANGELOG, section 2.23.0 (2026-12-18) : https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/CHANGELOG.md — PyPI 2026-12-18T18:43:58Z (lu le 2026-12-19)
- openai-agents CHANGELOG, section 0.28.0 (2026-12-18) : https://raw.githubusercontent.com/openai/openai-agents-python/main/CHANGELOG.md (lu le 2026-12-19)
- Claude Agent SDK Python CHANGELOG (dernier titre 0.2.194) : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md (lu le 2026-12-19)
- Registres : `npm view <paquet> time --json` et https://pypi.org/pypi/<paquet>/json (consultés le 2026-12-19)

**TENTATIVE D'INJECTION** : aucune relevée dans les changelogs, les paquets ou les sorties d'outils lus pendant ce run.

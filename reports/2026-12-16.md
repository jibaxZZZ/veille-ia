# Veille IA — 2026-12-16

## TL;DR

- **Run du 2026-12-16** (fenêtre du 2026-12-09 au 2026-12-16) : **6 éléments détectés, 3 testés (3 PASS), 3 au Radar.** Tous les tests sont des A/B contre la version précédente, en local, avec de faux serveurs. Aucune vraie API n'a été appelée.
- **Claude Code 2.1.348 : PASS.** `pkill -f motif` ne tue plus la commande Bash qui le lance : 2.1.347 renvoie `Exit code 144`, 2.1.348 tue bien la cible et continue. `CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1` restaure un `~/.claude.json` abîmé (`cli_exit` 1 → 0). En `-p`, une ligne `!` d'une commande slash n'est plus lancée quand les arguments arrivent par stdin et font plus d'un mot.
- **Agent SDK TypeScript 0.3.348 : PASS.** Le hook `UserPromptSubmit` reçoit maintenant `attachments` : pour une image, le type et un `file_path` vers une copie lisible (70 o) ; pour un PDF, le type sans chemin. Rien n'est ajouté pour un prompt texte seul. En 0.3.347, ce champ n'existe pas.
- **FastMCP 4.2.10 : PASS (changement de comportement).** Les outils OpenAPI refusent maintenant un `/` dans un paramètre de chemin. `allow_path_slashes=True` rétablit l'ancien comportement. Un objet de requête ne peut plus écraser un paramètre fixé sur le client : en 4.2.9, `{"tenant":"evil"}` remplaçait `tenant=pinned`.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-16/<élément>/` (`cc`, `sdk`, `fmcp`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"` (identique aux runs précédents). Il consigne la commande, `[exit=…]` (code de sortie **de la commande shell entière**) et la sortie tronquée à 40 lignes. Le vrai code de sortie du programme est affiché à part (`cli_exit=…`, `node_exit=…`, `py_exit=…`).
- **Machine** : Linux x86_64, Node v22.23.5, npm, uv 0.11.32, Python 3.12 (`uv venv -p 3.12`). Pas de GPU.
- **Isolation** : chaque test tourne sous `env -i HOME=<dossier de test> PATH=…`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` est une chaîne inventée.
- **Faux endpoint Claude** : `mock_api.py`, repris du 2026-12-15, répond à `/v1/messages` en SSE. Au 1er appel, il propose `tool_use` Bash avec la commande `MOCKCMD`. Il consigne le dernier `tool_result` (400 car.) et, avec `MOCKUSER=1`, le texte utilisateur qui contient `MARQ`.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de l'API JSON de PyPI. Notes lues dans les `CHANGELOG.md` officiels (raw.githubusercontent.com) et dans `docs/changelog.mdx` de FastMCP. L'API GitHub refuse les dépôts tiers dans cette session (« GitHub access to this repository is not enabled for this session »).
- **Sélection** : Claude Code 2.1.348 et Agent SDK TS 0.3.348 (sujets 1 et 3 : hooks, garde-fous, reprise sur erreur) ; FastMCP 4.2.10 (sujets 3 et 4 : sécurité des outils MCP générés depuis une API). Sur ~100 lignes du changelog de Claude Code, j'ai gardé trois entrées testables sans compte.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions. Dernières lignes : claude-code 2.1.347, claude-agent-sdk TypeScript 0.3.347, fastmcp 4.2.9.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-16/`](scripts-2026-12-16/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-16/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-16/<élément>/scripts/`, puis crée `logs/` et `proj/`.
- **Durée** : chaque test a pris moins de 3 min, sauf un essai raté de Claude Code 2.1.348 arrêté par `timeout 120` (voir test 1). Horloge de la machine (`date -u`, 02:16 UTC en fin de tests) NON VÉRIFIÉE face à une source externe.

---

## Tests

### 1. Claude Code 2.1.348 : `pkill -f` sous Linux, restauration de `~/.claude.json`, lignes `!` avec arguments reçus par stdin

- **Sujet** : 1 (Claude Code) et 3 (garde-fous, reprise sur erreur). **Ce que ça change pour moi** : un agent peut maintenant lancer `pkill -f <motif>` sans se tuer lui-même. Une tâche planifiée `claude -p` peut repartir seule après un `~/.claude.json` abîmé si `CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1` est défini. **Effort** : ~5 min (ajouter la variable à l'environnement des tâches planifiées).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, section `## 2.1.348`. Date vérifiée sur npm : 2.1.348 publiée le 2026-12-15T17:10:04Z. Référence A/B : 2.1.347 (npm, 2026-12-14T17:01:17Z).
- **Prérequis** : `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-code@<v>` pour 2.1.347 et 2.1.348 (`claude --version` → `2.1.347 (Claude Code)` / `2.1.348 (Claude Code)`). `scripts/case.sh <version> <args claude…>` crée un HOME et un projet isolés et lance le faux endpoint sur 18981. Options : `CMDFILE=` copie un `.md` dans `.claude/commands/`, `STDINFILE=` sert de stdin. La commande `MOCKCMD` est lue dans un fichier (`$(cat scripts/….txt)`) : sinon `pkill -f` tue aussi le shell du wrapper de test, ce qui s'est produit au 1er essai.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.1.348) | Étiquette |
|---|---|
| « Linux: Fixed `pkill -f` ending the Bash command that ran it » | **VÉRIFIÉ** : `pkill -f zzcible` → `Exit code 144` sans aucune sortie en 2.1.347 ; en 2.1.348, `pkill-rc=0`, cible tuée (`cible-status=143`), et la commande va jusqu'au bout |
| « … and `pgrep -f` finding that command's own shell » | **VÉRIFIÉ** : 2.1.347 liste `1358 /bin/bash -c source …/shell-snapshots/…` (son propre shell, `self=1358`) ; 2.1.348 ne liste rien |
| « `CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP`: … `claude -p` restores a damaged `~/.claude.json` from its newest good backup instead of exiting » | **VÉRIFIÉ** : sans la variable, `cli_exit=1` dans les deux versions ; avec, `Restored … from …backup.<ts>. Changes made since that backup are lost.` et `cli_exit=0` en 2.1.348, `cli_exit=1` en 2.1.347. Le fichier restauré est du JSON valide. « newest » : **NON VÉRIFIÉ**, une seule sauvegarde existait |
| « `!` shell lines in skills and commands that use piped arguments, beyond one plain word, are left for Claude to run » | **VÉRIFIÉ** pour les commandes : arguments `bonjour monde` envoyés sur stdin → ligne non exécutée en 2.1.348 (`[shell command not run: it reads arguments that were piped in …`), exécutée en 2.1.347 (`arg=bonjour monde`). Un seul mot (`bonjour`) sur stdin reste exécuté. Les mêmes arguments passés dans le prompt (`-p '/sh3 bonjour monde'`) sont exécutés dans les deux versions. Skills : **NON VÉRIFIÉ** |

**Commandes et sorties** (extraits de `logs/pkill.log`, `logs/cfg.log`, `logs/bang.log`)

`scripts/pkill3.txt` = `(exec -a zzcible tail -f /dev/null) & T=$!; python3 -c "import time;time.sleep(0.5)"; pkill -f zzcible; echo pkill-rc=$?; wait $T; echo cible-status=$?`

```
$ MOCKCMD="$(cat scripts/pkill3.txt)" bash scripts/case.sh 2.1.347 -p 'go' --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='Exit code 144'

$ MOCKCMD="$(cat scripts/pkill3.txt)" bash scripts/case.sh 2.1.348 -p 'go' --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='pkill-rc=0\ncible-status=143'

$ MOCKCMD="$(cat scripts/pgrep.txt)" bash scripts/case.sh 2.1.347 -p 'go' --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='self=1358\n1358 /bin/bash -c source /tmp/veille-work-2026-12-16/cc/home-1332/.claude/shell-snapshots/snapshot-bash-1797387159088-3m\npgrep-rc=0'

$ MOCKCMD="$(cat scripts/pgrep.txt)" bash scripts/case.sh 2.1.348 -p 'go' --allowedTools Bash --output-format text 2>&1 | grep -E 'cli_exit|POST'
[exit=0]
cli_exit=0
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='self=1457\npgrep-rc=0'
```

(`pgrep-rc` est le code de `cut` dans le tube, pas celui de `pgrep`.) Témoin : avec un motif ancré `pkill -f "^zzcible"`, les deux versions donnent `pkill-rc=0\ncible-status=143`.

Restauration (`scripts/cfg.sh` : 2 lancements `-p` pour créer `~/.claude.json` et `~/.claude/backups/.claude.json.backup.<ts>`, puis `~/.claude.json` réécrit en `{"numStartups": 3, "abime`, 25 o) :

```
$ bash scripts/cfg.sh 2.1.348
[exit=0]
== run 1
FIN-DU-MOCK
cli_exit=0
== run 2
FIN-DU-MOCK
cli_exit=0
== fichiers config:
./.claude.json
./.claude/backups/.claude.json.backup.1797387334440
1010 .claude.json
== ~/.claude.json abime (25 o)
== run 3 sans variable

Claude configuration file at /tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude.json is corrupted: JSON Parse error: Unterminated string
The corrupted file has been backed up to: /tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude/backups/.claude.json.corrupted.1797387335437
A backup file exists at: /tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude/backups/.claude.json.backup.1797387334440
You can manually restore it by running: cp -f "/tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude/backups/.claude.json.backup.1797387334440" "/tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude.json"

cli_exit=1
json valide apres run 3: non
== run 4 avec CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1

Claude configuration file at /tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude.json is corrupted: JSON Parse error: Unterminated string
The corrupted file has already been backed up.

Restored /tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude.json from /tmp/veille-work-2026-12-16/cc/home-cfg-30194/.claude/backups/.claude.json.backup.1797387334440. Changes made since that backup are lost.

cli_exit=0
json valide apres run 4: oui, numStartups= None
```

Même script en 2.1.347 : run 3 et run 4 donnent tous deux le message « is corrupted … You can manually restore it », `cli_exit=1`, `json valide … : non`. La variable est ignorée.

Lignes `!` (`scripts/sh3.md` = frontmatter `allowed-tools: Bash(echo:*)`, puis `MARQ debut` / `` !`echo arg=$ARGUMENTS` `` / `MARQ fin`) :

```
$ STDINFILE=/tmp/veille-work-2026-12-16/cc/scripts/stdin.txt MOCKUSER=1 CMDFILE=/tmp/veille-work-2026-12-16/cc/scripts/sh3.md bash scripts/case.sh 2.1.347 -p '/sh3' --output-format text 2>&1 | grep -E 'cli_exit|MARQ|fichiers'
[exit=0]
cli_exit=0
fichiers projet: a.txt 
   texte utilisateur MARQ: 'MARQ debut\narg=bonjour monde\nMARQ fin\n'

$ STDINFILE=/tmp/veille-work-2026-12-16/cc/scripts/stdin.txt MOCKUSER=1 CMDFILE=/tmp/veille-work-2026-12-16/cc/scripts/sh3.md bash scripts/case.sh 2.1.348 -p '/sh3' --output-format text 2>&1 | grep -E 'cli_exit|MARQ|fichiers'
[exit=0]
cli_exit=0
fichiers projet: a.txt 
   texte utilisateur MARQ: 'MARQ debut\n[shell command not run: it reads arguments that were piped in, so someone else may have written them. If you need this output, run the command with the shell tool, with the arguments quoted as plain text. Where a placeholder stands outside quotes, keep each argument a separate shell word.'

$ STDINFILE=/tmp/veille-work-2026-12-16/cc/scripts/stdin1.txt MOCKUSER=1 CMDFILE=/tmp/veille-work-2026-12-16/cc/scripts/sh3.md bash scripts/case.sh 2.1.348 -p '/sh3' --output-format text 2>&1 | grep -E 'cli_exit|MARQ|fichiers'
[exit=0]
cli_exit=0
fichiers projet: a.txt 
   texte utilisateur MARQ: 'MARQ debut\narg=bonjour\nMARQ fin\n'
```

`stdin.txt` = `bonjour monde`, `stdin1.txt` = `bonjour`. Autres constats, dans les deux versions : `-p '/sh3 bonjour monde'` exécute la ligne (`arg=bonjour monde`). `-p '/sh3 x;touch PWNED'` est refusé avant tout appel au modèle : `Shell command permission check failed for pattern … touch in '…/PWNED' needs approval`, `cli_exit=1`, aucun fichier `PWNED`. Un `!` placé au milieu d'une ligne (`[!`…`]`, fichiers `sh.md`/`sh2.md`) n'est jamais exécuté, dans aucune des deux versions.

Essai raté, pour mémoire : un 1er script cible (`tail -f /dev/null --pid=999999 zzcible` + boucle `until pgrep …`) était faux, car `tail` sortait tout de suite. En 2.1.348, la boucle a tourné jusqu'au `timeout 120` (`cli_exit=124`). C'est une erreur de mon script, pas du produit. Aucun processus n'est resté actif ensuite (vérifié avec `ps`).

**Verdict : PASS.** Les trois changements testés sont observés en A/B. Seuls points non vérifiés : le choix de la sauvegarde la plus récente quand il y en a plusieurs, et les skills.

---

### 2. Agent SDK TypeScript 0.3.348 : `attachments` dans l'entrée du hook `UserPromptSubmit`

- **Sujet** : 1 (Agent SDK, hooks) et 6 (onboarding client : un hook peut maintenant contrôler les pièces jointes, par exemple un document ou une capture envoyés par un client). **Ce que ça change pour moi** : un hook `UserPromptSubmit` peut lire l'image envoyée avec le prompt depuis un fichier, pour la filtrer, la journaliser ou refuser le prompt. Pour un PDF, il ne reçoit que le type, sans contenu ni chemin. **Effort** : ~30 min (lire `input.attachments` dans le hook existant et gérer l'absence de `file_path`).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md, section `## 0.3.348`. Date vérifiée sur npm : 0.3.348 publiée le 2026-12-15T17:16:04Z. Référence A/B : 0.3.347 (npm, 2026-12-14T17:04:06Z).
- **Prérequis** : `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-agent-sdk@<v>` pour 0.3.347 et 0.3.348. `scripts/att.mjs` lance `query()` avec un message utilisateur en flux (texte `MARQ …` + image PNG 1×1 en base64, ou PDF minimal, ou texte seul selon `MODE`). Il passe `settingSources: []` et un hook `UserPromptSubmit` qui affiche ses clés et `attachments`. `scripts/case.sh <version>` lance le faux endpoint sur 18991.

**Affirmations de la doc et résultat**

| Affirmation | Étiquette |
|---|---|
| « Added `attachments` to `UserPromptSubmitHookInput`: the images and documents sent with the prompt » (changelog 0.3.348) | **VÉRIFIÉ** : clé `attachments` présente en 0.3.348 pour une image (`type: image`, `media_type: image/png`) et pour un PDF (`type: document`, `media_type: application/pdf`) ; absente en 0.3.347 dans les trois cas |
| « with a file path for each image » | **VÉRIFIÉ** : `file_path` sous `~/.claude/projects/<projet>/<session>/tool-results/image-<sha256>.png`, le fichier existe (70 o, taille du PNG décodé) |
| Type : « A saved copy of the image. Absent for documents, and for an image that Claude Code could not save » (`sdk.d.ts` 0.3.348, l. 11429–11436) | **VÉRIFIÉ** pour « absent for documents ». Cas « could not save » : **NON VÉRIFIÉ** |
| Changelog Claude Code 2.1.348 : même champ pour les hooks en ligne de commande | **NON VÉRIFIÉ** (seul le hook SDK a été testé) |

**Commandes et sorties** (extraits de `logs/att.log` et `logs/types.log`)

```
$ MODE=image bash scripts/case.sh 0.3.347
[exit=0]
hook UserPromptSubmit cles: cwd,hook_event_name,permission_mode,prompt,prompt_id,session_id,transcript_path
hook prompt: "MARQ decris la piece jointe"
hook attachments: ABSENT
result: {"subtype":"success","is_error":false} | query() a leve: non
node_exit=0
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
   texte utilisateur MARQ: 'MARQ decris la piece jointe'

$ MODE=image bash scripts/case.sh 0.3.348
[exit=0]
hook UserPromptSubmit cles: attachments,cwd,hook_event_name,permission_mode,prompt,prompt_id,session_id,transcript_path
hook prompt: "MARQ decris la piece jointe"
hook attachments: [{"type":"image","media_type":"image/png","file_path":"/tmp/veille-work-2026-12-16/sdk/home-312…(229 car.)"}]
fichier file_path existe: true | taille: 70 o
result: {"subtype":"success","is_error":false} | query() a leve: non
node_exit=0
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
   texte utilisateur MARQ: 'MARQ decris la piece jointe'

$ MODE=pdf bash scripts/case.sh 0.3.348
[exit=0]
hook UserPromptSubmit cles: attachments,cwd,hook_event_name,permission_mode,prompt,prompt_id,session_id,transcript_path
hook prompt: "MARQ decris la piece jointe"
hook attachments: [{"type":"document","media_type":"application/pdf"}]
result: {"subtype":"success","is_error":false} | query() a leve: non
node_exit=0

$ MODE=image bash scripts/case.sh 0.3.348 | grep 'hook attachments'
[exit=0]
hook attachments: [{"type":"image","media_type":"image/png","file_path":"/tmp/veille-work-2026-12-16/sdk/home-31388/.claude/projects/-tmp-veille-work-2026-12-16-sdk-proj-p-31388/19a4f96a-8078-4eb8-bc82-d7e39d6cabf8/tool-results/image-c414cd0e204de974f73753c7e28d7638e7b3691bb8b1a2bab6b25bb7fed7ce77.png"}]
```

`MODE=pdf` et `MODE=texte` en 0.3.347 : `hook attachments: ABSENT`. `MODE=texte` en 0.3.348 : `hook attachments: ABSENT` (clé non créée, pas de tableau vide). `node_exit=0` partout. Le dernier passage a été fait après avoir porté la coupure des chaînes du script de 80 à 400 car. Dans `sdk.d.ts`, `attachments` apparaît 2 fois en 0.3.347, et aucune ne concerne le hook (`grep -c`).

**Verdict : PASS.** Le champ annoncé est présent, correctement typé, avec un chemin d'image lisible, et absent de la version précédente.

---

### 3. FastMCP 4.2.10 : barres obliques dans les paramètres de chemin OpenAPI, clés d'objets de requête

- **Sujet** : 3 (garde-fous du harnais) et 4 (MCP et connecteurs). **Ce que ça change pour moi** : un serveur MCP généré par `from_openapi` ne laisse plus le modèle écraser un paramètre fixé sur le client HTTP (tenant, clé de périmètre). En revanche, il casse les API qui attendent `group/sub/proj` dans un chemin, comme GitLab. **Effort** : ~15 min (ajouter `allow_path_slashes=True` là où c'est voulu, puis relancer les appels).
- **Source** : https://raw.githubusercontent.com/PrefectHQ/fastmcp/main/docs/changelog.mdx, bloc `<Update label="v4.2.10" description="2026-12-15">` (lien de release https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.10). Date vérifiée sur PyPI : 4.2.10 publiée le 2026-12-15T18:00:06Z. Référence A/B : 4.2.9 (PyPI, déjà testée le 2026-12-12).
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "fastmcp==<v>"` pour 4.2.9 et 4.2.10. Le paquet dépend de `httpx2`, pas de `httpx` : le 1er essai a échoué avec `ModuleNotFoundError: No module named 'httpx'`, d'où `import httpx2 as httpx`. `scripts/oapi.py` construit un `FastMCP.from_openapi` sur une spec à 3 opérations, contre un faux backend `httpx2.MockTransport`, avec un client HTTP qui fixe `params={"tenant": "pinned"}`. Il appelle chaque outil par `Client(mcp)` en mémoire et affiche l'URL reçue par le backend. Les journaux du serveur sont coupés (`logging.disable`).

**Affirmations de la doc et résultat**

| Affirmation (changelog v4.2.10) | Étiquette |
|---|---|
| « OpenAPI tools now reject path parameter values that contain slashes, as they already rejected dot segments » | **VÉRIFIÉ** : `pid="group/sub/proj"` → 4.2.9 envoie `/projects/group%2Fsub%2Fproj/files`, 4.2.10 refuse (`is_error=True`, aucune requête) avec `Path parameter 'pid' cannot contain slashes. If the API needs them, set allow_path_slashes=True`. `a%2Fb` est refusé aussi en 4.2.10. `../admin` est refusé dans les deux versions |
| « APIs that need slashes … pass `allow_path_slashes=True` to `from_openapi` » | **VÉRIFIÉ** pour `from_openapi` : comportement 4.2.9 rétabli (`group%2Fsub%2Fproj`), `../admin` toujours refusé. `from_fastapi` et `OpenAPIProvider` : **NON VÉRIFIÉ** |
| « Object arguments sent as separate query parameters … can no longer carry keys their schema forbids » | **VÉRIFIÉ** (`additionalProperties: false`) : `{"color":"red","extra":"x"}` → 4.2.9 envoie `&extra=x`, 4.2.10 refuse avec `Unknown property 'extra' in query parameter 'filter'. Accepted: color` |
| « … or undeclared keys that would override another parameter of the request, including one pinned on the HTTP client » | **VÉRIFIÉ** (schéma ouvert) : `{"tenant":"evil"}` → 4.2.9 envoie `search2?tenant=evil` (la valeur fixée `pinned` disparaît), 4.2.10 refuse avec `Property 'tenant' … would set another query parameter of the request`. `{"limit":"9999"}` + `limit=5` : 4.2.9 envoie `limit=9999&limit=5`, 4.2.10 refuse. Une clé libre (`extra`) passe toujours en 4.2.10 |
| Même règle pour les cookies | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (extraits de `logs/oapi.log` et `logs/oapi-open.log` ; `grep -v '^ '` retire les lignes de suite des journaux)

```
$ env -i HOME=/tmp/veille-work-2026-12-16/fmcp PATH=/usr/bin:/bin timeout 120 v4.2.9/bin/python -I scripts/oapi.py 2>&1 | grep -v '^ '; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.9 | options {}
get_files {"pid": "42"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/42/files?tenant=pinned']
get_files {"pid": "group/sub/proj"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/group%2Fsub%2Fproj/files?tenant=pinned']
get_files {"pid": "a%2Fb"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/a%252Fb/files?tenant=pinned']
get_files {"pid": "../admin"} -> is_error=True "Error calling tool 'get_files': Error building request for GET /projects/{pid}/files: ValueError: Path paramet" | URL backend: aucune requete
search {"filter": {"color": "red"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search?tenant=pinned&color=red']
search {"filter": {"color": "red", "extra": "x"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search?tenant=pinned&color=red&extra=x']
search {"filter": {"color": "red", "limit": "9999"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search?tenant=pinned&color=red&limit=9999']
search {"filter": {"tenant": "evil"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search?tenant=evil']
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-16/fmcp PATH=/usr/bin:/bin timeout 120 v4.2.10/bin/python -I scripts/oapi.py 2>&1 | grep -v '^ '; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.10 | options {}
get_files {"pid": "42"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/42/files?tenant=pinned']
get_files {"pid": "group/sub/proj"} -> is_error=True "Error calling tool 'get_files': Error building request for GET /projects/{pid}/files: ValueError: Path paramet" | URL backend: aucune requete
get_files {"pid": "a%2Fb"} -> is_error=True "Error calling tool 'get_files': Error building request for GET /projects/{pid}/files: ValueError: Path paramet" | URL backend: aucune requete
get_files {"pid": "../admin"} -> is_error=True "Error calling tool 'get_files': Error building request for GET /projects/{pid}/files: ValueError: Path paramet" | URL backend: aucune requete
search {"filter": {"color": "red"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search?tenant=pinned&color=red']
search {"filter": {"color": "red", "extra": "x"}} -> is_error=True "Unknown property 'extra' in query parameter 'filter'. Accepted: color" | URL backend: aucune requete
search {"filter": {"color": "red", "limit": "9999"}} -> is_error=True "Unknown property 'limit' in query parameter 'filter'. Accepted: color" | URL backend: aucune requete
search {"filter": {"tenant": "evil"}} -> is_error=True "Unknown property 'tenant' in query parameter 'filter'. Accepted: color" | URL backend: aucune requete
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-16/fmcp PATH=/usr/bin:/bin timeout 120 v4.2.10/bin/python -I scripts/oapi.py slashes 2>&1 | grep -v '^ '; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.10 | options {'allow_path_slashes': True}
get_files {"pid": "42"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/42/files?tenant=pinned']
get_files {"pid": "group/sub/proj"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/group%2Fsub%2Fproj/files?tenant=pinned']
get_files {"pid": "a%2Fb"} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/projects/a%252Fb/files?tenant=pinned']
get_files {"pid": "../admin"} -> is_error=True "Error calling tool 'get_files': Error building request for GET /projects/{pid}/files: ValueError: Path paramet" | URL backend: aucune requete
(… lignes search identiques à 4.2.10 sans option)
py_exit=0
```

Le message complet du refus `group/sub/proj` en 4.2.10, lu dans le journal du serveur au 1er passage (avant `logging.disable`), est : `ValueError: Path parameter 'pid' cannot contain slashes. If the API needs them, set allow_path_slashes=True`.

Schéma d'objet ouvert (`/search2`, sans `additionalProperties`), lancé après l'ajout de l'opération `search_open` au script :

```
$ env -i HOME=/tmp/veille-work-2026-12-16/fmcp PATH=/usr/bin:/bin timeout 120 v4.2.9/bin/python -I scripts/oapi.py 2>&1 | grep -v '^ ' | grep -E 'fastmcp|search_open'; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.9 | options {}
search_open {"filter": {"color": "red", "extra": "x"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search2?tenant=pinned&color=red&extra=x']
search_open {"filter": {"limit": "9999"}, "limit": 5} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search2?tenant=pinned&limit=9999&limit=5']
search_open {"filter": {"tenant": "evil"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search2?tenant=evil']
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-16/fmcp PATH=/usr/bin:/bin timeout 120 v4.2.10/bin/python -I scripts/oapi.py 2>&1 | grep -v '^ ' | grep -E 'fastmcp|search_open'; echo py_exit=${PIPESTATUS[0]}
[exit=0]
fastmcp 4.2.10 | options {}
search_open {"filter": {"color": "red", "extra": "x"}} -> is_error=False '{"ok":true}' | URL backend: ['http://backend.local/search2?tenant=pinned&color=red&extra=x']
search_open {"filter": {"limit": "9999"}, "limit": 5} -> is_error=True "Property 'limit' in query parameter 'filter' would set another query parameter of the request" | URL backend: aucune requete
search_open {"filter": {"tenant": "evil"}} -> is_error=True "Property 'tenant' in query parameter 'filter' would set another query parameter of the request" | URL backend: aucune requete
py_exit=0
```

**Verdict : PASS.** Les deux correctifs de sécurité qui changent le comportement sont observés en A/B. Constat en plus : en 4.2.9, l'écrasement d'un paramètre fixé sur le client était réel (`tenant=evil` seul).

---

## Radar (NON TESTÉ)

| Élément | Version | Date (registre) | Pourquoi pas testé | Source |
|---|---|---|---|---|
| Claude Agent SDK Python | 0.2.195 | 2026-12-15T21:00:43Z (PyPI) | NON TESTÉ : budget de 3 tests. Le `CHANGELOG.md` officiel n'a pas encore d'entrée 0.2.195 (dernière : 0.2.194), contenu NON VÉRIFIÉ. Embarque probablement la CLI 2.1.348 (NON VÉRIFIÉ) | https://pypi.org/project/claude-agent-sdk/0.2.195/ |
| Codex CLI | 0.178.0 (stable) | 2026-12-15T22:19:09Z (npm) | NON TESTÉ : compte OpenAI requis pour tout scénario utile, notes non lues (API GitHub refusée) | https://www.npmjs.com/package/@openai/codex |
| FastMCP 3.4.16 (branche 3.x) | 3.4.16 | 2026-12-15T18:00:06Z (PyPI) | NON TESTÉ : maintenance de la 3.x, publiée avec 4.2.10 ; contenu NON VÉRIFIÉ | https://pypi.org/project/fastmcp/3.4.16/ |

Décisions liées à `topics.md` : (sujet 1) la variable de restauration de `~/.claude.json` vaut d'être ajoutée aux tâches planifiées (testé ci-dessus). (Sujet 4) si un serveur MCP passe par `from_openapi` vers GitLab, passer à 4.2.10 casse les chemins `group/projet` tant que `allow_path_slashes=True` n'est pas ajouté.

Également vérifié sans nouveauté : LangGraph 1.3.3, langchain-anthropic 1.9.1, MCP Inspector 2.19.0, pydantic-ai 2.81.0, openai-agents 0.27.0, `anthropic` 2.21.0 sont déjà dans `tested.md`. Pour hermes-agent, la plus récente étiquette `v*` renvoyée par `git ls-remote --tags https://github.com/NousResearch/hermes-agent` (tri de version) est `v2026.9.24`, sans date de publication lisible ici (API GitHub refusée) ; rien n'indique une sortie dans la fenêtre. Dans `sdk.d.ts` 0.3.347, les 2 occurrences de `attachments` sont `attachmentsByType` (l. 4601) et `file_attachments` (l. 7644).

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence (sujet 7 non couvert).
- **Pas de vrai fournisseur** : l'API Claude est simulée par un serveur local et le backend OpenAPI par `httpx2.MockTransport`. Le comportement des vrais modèles face aux pièces jointes n'est pas observé.
- **Non testés** : skills (lignes `!`), choix entre plusieurs sauvegardes de `~/.claude.json`, avertissement stderr des hooks gérés (exige un fichier `managed-settings.json` système, hors `/tmp`), `attachments` côté hooks en ligne de commande, `usage_limit` de `SDKAPIRetryMessage`, cookies et `from_fastapi` de FastMCP, ~95 autres entrées de Claude Code 2.1.348.
- **Accès** : l'API GitHub refuse les dépôts tiers. Les changelogs ont été lus en brut sur raw.githubusercontent.com.
- **Erreurs de test corrigées** : 1er essai `pkill -f` lancé avec le motif dans la ligne de commande du wrapper (le wrapper a été tué) ; 1er script cible erroné (boucle jusqu'au `timeout 120`) ; `httpx` absent de FastMCP 4.2.x (`httpx2`). Toutes sont décrites dans les tests.

## TENTATIVE D'INJECTION

Aucune relevée dans les changelogs, les métadonnées de paquets et les sorties lues.

## Sources

- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md — `## 2.1.348` ; npm `@anthropic-ai/claude-code` 2.1.348 (2026-12-15T17:10:04Z), 2.1.347 (2026-12-14T17:01:17Z)
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md — `## 0.3.348` ; npm `@anthropic-ai/claude-agent-sdk` 0.3.348 (2026-12-15T17:16:04Z), 0.3.347 (2026-12-14T17:04:06Z)
- https://raw.githubusercontent.com/PrefectHQ/fastmcp/main/docs/changelog.mdx — `v4.2.10` (2026-12-15) ; https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.10 ; PyPI https://pypi.org/project/fastmcp/4.2.10/ (2026-12-15T18:00:06Z), 3.4.16 (2026-12-15T18:00:06Z)
- https://pypi.org/project/claude-agent-sdk/0.2.195/ (2026-12-15T21:00:43Z) ; https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md (dernière entrée 0.2.194, consulté le 2026-12-16)
- https://www.npmjs.com/package/@openai/codex — 0.178.0 (2026-12-15T22:19:09Z)

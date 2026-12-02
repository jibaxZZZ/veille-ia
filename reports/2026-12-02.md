# Veille IA — 2026-12-02

## TL;DR

- **Run du 2026-12-02** (fenêtre du 2026-11-25 au 2026-12-02) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau (faux endpoint API, modèle factice). Aucune vraie API appelée.
- **Claude Code 2.1.334 : PASS.** Un `tool_use` dont l'entrée n'est pas un objet ne casse plus la session : 2.1.333 échoue (exit 1) sur chaque requête suivante, même avec `--continue`. Un 400 réécrit par une passerelle est relancé, puis renvoyé sans les blocs thinking, et la requête réussit. `CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` coupe ce comportement.
- **anthropic (Python) 2.16.0 : PASS.** Un timeout ou une annulation de l'outil `bash` tue maintenant le job lancé en arrière-plan (il survivait en 2.15.0). La sortie est coupée à environ 30 000 caractères, avec le chemin d'un fichier qui contient tout.
- **deepagents 0.7.44 : PASS.** Une règle `FilesystemPermission` mal écrite (`mode="Deny"`, `operations=["Write"]`, `operations=[]`…) est refusée à la construction. En 0.7.43, 4 de ces 5 règles étaient acceptées et **n'interdisaient rien** : l'écriture passait. `read_file` sans limite renvoie 1000 lignes (contre 100 avant).
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- Répertoire de travail : `/tmp/veille-work-2026-12-02/<élément>/` (`cc`, `anth`, `da`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Pour Claude Code, le code de sortie de la CLI elle-même est la ligne `cli_exit=…` écrite par `case.sh`.
- Machine : Linux x86_64, Node v22.23.5 (`/opt/node22/bin`), uv, Python 3.11.18, bash 5.2.21, sans GPU.
- **Isolation** : chaque programme tourne sous `env -i HOME=<répertoire de travail> PATH=…` (Python avec `-I`). Aucune variable d'environnement de la machine n'est lue et aucune clé réelle n'est utilisée. `fausse-cle-test` et `c2lnbmF0dXJlLWZhY3RpY2U=` (« signature-factice » en base64) sont des chaînes factices écrites pour le test.
- **Détection** : versions et dates tirées des registres officiels (API JSON de PyPI, `npm view <paquet> time --json`, `git ls-remote --tags`). Notes de version lues dans les `CHANGELOG.md` des dépôts officiels (`raw.githubusercontent.com`). Pour deepagents, la source est le journal git entre les tags `deepagents==0.7.43` et `deepagents==0.7.44` du dépôt officiel, recoupé avec le diff du commit. L'API GitHub des releases n'est pas accessible depuis cette session.
- **Sélection** : Claude Agent SDK Python (0.2.189), langchain-core (1.8.5), langchain-anthropic (1.7.13), pydantic-ai (2.77.0), MCP Inspector (2.17.0) et FastMCP (4.2.7a2) n'ont **aucune version plus récente** que celles déjà dans `tested.md`. Hermes Agent n'a pas de nouveau tag stable (dernier : `v0.23.5`, déjà testé). J'ai retenu trois éléments liés aux permissions et à la reprise sur erreur (sujets 1, 2, 3) : Claude Code 2.1.334, anthropic 2.16.0 et deepagents 0.7.44. Aucun ne figure dans `tested.md` à ces versions.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-02/`](scripts-2026-12-02/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-02/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-02/<élément>/scripts/`.
- Durée des tests : quelques minutes de calcul effectif (installations et exécutions, d'après les horodatages du répertoire de travail), sous la limite de 45 minutes. Aucun test n'a dépassé 10 minutes.

---

## Tests

### 1. Claude Code 2.1.334 — entrée d'outil non-objet, 400 réécrit par une passerelle

- **Sujet** : 1 (Claude Code) et 3 (reprise sur erreur). **Ce que ça change pour moi** : une session ou une routine ne meurt plus sur un `tool_use` malformé, et Claude Code passe derrière une passerelle qui réécrit les erreurs. Il retire alors le thinking des tours précédents sans le dire. **Effort** : ~10 min pour mettre à jour et décider si je pose `CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` sur les routines qui passent par une passerelle.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section 2.1.334 : « Fixed a session failing on every request after Claude called a tool with an input that is not an object » et « Fixed sessions stuck behind a gateway that rewrites API errors: an unknown 400 or 422 is silently resent, then without earlier thinking; `CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` turns it off ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.334 publiée le 2026-12-01T18:55:49Z (2.1.333 : 2026-11-30T19:04:51Z).
- **Prérequis** : `npm i @anthropic-ai/claude-code@<v>` dans `/tmp/veille-work-2026-12-02/cc/v<v>/` pour 2.1.333 et 2.1.334. Faux `/v1/messages` en SSE (`scripts/mock_api.py`, port 18942). Mode `badinput` : le 1er appel renvoie un `tool_use` Read dont l'entrée JSON est `[1,2]`. Comme l'API réelle, le faux serveur répond ensuite HTTP 400 `invalid_request_error` à toute requête dont l'historique contient une entrée non-objet. Mode `think` : bloc thinking signé + texte. Mode `rej400` : HTTP 400 au corps non-Anthropic `{"error":"upstream rejected request"}` dès que l'historique contient du thinking. `scripts/case.sh` lance `claude -p` sous `env -i` avec `ANTHROPIC_BASE_URL=http://127.0.0.1:18942` et `CLAUDE_CODE_MAX_RETRIES=0`.

**a) Entrée d'outil non-objet, A/B**

```
$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.333 badinput -p 'lis un fichier'
[exit=0]
API Error: 400 messages.1.content.0.tool_use.input: Input should be a valid dictionary
cli_exit=1
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
  POST n=2 messages=4 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=3 messages=4 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=4 messages=4 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=5 messages=5 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=6 messages=5 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=7 messages=5 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error

$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.334 badinput -p 'lis un fichier'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
  POST n=2 messages=4 thinking_hist=0 tool_use_inputs=[{"__unparsedToolInput": {"raw": "[1,2]", "len": 5}}] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 200
```

Tour suivant sur la même session (`--continue`) :

```
$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.333 badinput -p --continue 'continue'
[exit=0]
API Error: 400 messages.1.content.0.tool_use.input: Input should be a valid dictionary
cli_exit=1
--- requêtes au faux serveur :
  POST n=1 messages=4 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=2 messages=4 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=3 messages=4 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=4 messages=5 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=5 messages=5 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error
  POST n=6 messages=5 thinking_hist=0 tool_use_inputs=[[1, 2]] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 400 invalid_request_error

$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.334 badinput -p --continue 'continue'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST n=1 messages=6 thinking_hist=0 tool_use_inputs=[{"__unparsedToolInput": {"raw": "[1,2]", "len": 5}}] tool_result=[{"type": "tool_result", "content": "<tool_use_error>InputValidationError: Read failed due to the following issues:\nThe required parameter `file_path` is missi -> 200
```

- « a session failing on every request after Claude called a tool with an input that is not an object » est corrigé : **VÉRIFIÉ**. 2.1.333 : exit 1, 6 ou 7 requêtes refusées, et le tour suivant échoue aussi. 2.1.334 : exit 0. L'entrée est renvoyée sous la forme d'un objet `{"__unparsedToolInput": {"raw": "[1,2]", "len": 5}}`.
- Observation hors doc : avec `CLAUDE_CODE_MAX_RETRIES=0`, 2.1.333 envoie quand même 6 ou 7 fois la requête refusée. La cause n'est pas identifiée (`NON VÉRIFIÉ`).

**b) 400 réécrit par une passerelle après un tour avec thinking, A/B**

```
$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.333 think -p 'bonjour' && scripts/case.sh 2.1.333 rej400 -p --continue 'suite'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
API Error: 400 {"error":"upstream rejected request"}
cli_exit=1
--- requêtes au faux serveur :
  POST n=1 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=2 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=3 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=4 messages=5 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=5 messages=5 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=6 messages=5 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle

$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.334 think -p 'bonjour' && scripts/case.sh 2.1.334 rej400 -p --continue 'suite'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST n=1 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=2 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=3 messages=4 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200

$ cd /tmp/veille-work-2026-12-02/cc && scripts/case.sh 2.1.334 think -p 'bonjour' && E=CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1 scripts/case.sh 2.1.334 rej400 -p --continue 'suite'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requêtes au faux serveur :
  POST n=1 messages=2 thinking_hist=0 tool_use_inputs=[] tool_result=- -> 200
API Error: 400 {"error":"upstream rejected request"}
cli_exit=1
--- requêtes au faux serveur :
  POST n=1 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=2 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=3 messages=4 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=4 messages=5 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=5 messages=5 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
  POST n=6 messages=5 thinking_hist=1 tool_use_inputs=[] tool_result=- -> 400 passerelle
```

- « an unknown 400 … is silently resent, then without earlier thinking » : **VÉRIFIÉ**. Une relance à l'identique (n=2), puis une relance avec `thinking_hist=0` (n=3) qui réussit. Aucun message n'est affiché, la sortie est seulement `FIN-DU-MOCK`. En 2.1.333 : exit 1.
- « `CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` turns it off » : **VÉRIFIÉ**. Avec la variable, 2.1.334 se comporte comme 2.1.333 (exit 1, thinking jamais retiré).
- 422 : **NON VÉRIFIÉ** (seul le 400 a été testé).
- **Verdict : PASS** — les deux corrections annoncées se reproduisent en A/B et le réglage de désactivation agit.

### 2. anthropic (SDK Python) 2.16.0 — outil `bash` : processus tués, sortie coupée et sauvegardée

- **Sujet** : 3 (sandboxes, reprise sur erreur) et 1 (Managed Agents). **Ce que ça change pour moi** : avec l'outil `bash` du SDK, un timeout ou une annulation ne laisse plus de processus orphelins. Une sortie énorme ne remplit plus le contexte : environ 30 000 caractères, plus un fichier avec tout. **Effort** : ~15 min (mise à jour, et `BashSession.start()` à la place de `BashSession(...)` si je l'instancie moi-même).
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md, section « 2.16.0 (2026-12-01) » : « kill what the `bash` tool's shell started, and save long output to a file — A timeout or a cancellation kills the shell and its background jobs. Once a shell has ended, `bash` refuses calls until one passes `restart`. A command may run for 295 seconds (was 120). Output is stdout and then stderr (stderr first for a failed command), cut after 30,000 characters (was the last 100 KiB), with the path of a file that has the rest. » Date vérifiée sur PyPI : 2.16.0 publiée le 2026-12-01T16:39:39Z (2.15.0 : 2026-11-30T19:30:59Z).
- **Prérequis** : `uv venv -p 3.11 v<v> && uv pip install -p v<v>/bin/python anthropic==<v>` dans `/tmp/veille-work-2026-12-02/anth/` pour 2.15.0 et 2.16.0. Script `scripts/bash_test.py <cas>` : il pilote `anthropic.lib.tools.agent_toolset.BashSession.start(<wd>, env={PATH, HOME})` directement, sans appel API.

**a) Ordre stdout/stderr (quickstart)**

```
$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.15.0/bin/python -I scripts/bash_test.py ordre
[exit=0]
anthropic 2.15.0
'echo OUT; echo ERR >&2' -> 'OUT\nERR' exit 0
'echo OUT; echo ERR >&2; false' -> 'OUT\nERR' exit 1

$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.16.0/bin/python -I scripts/bash_test.py ordre
[exit=0]
anthropic 2.16.0
'echo OUT; echo ERR >&2' -> 'OUT\n\nERR' exit 0
'echo OUT; echo ERR >&2; false' -> 'ERR\n\nOUT' exit 1
```

- « stdout and then stderr (stderr first for a failed command) » : **VÉRIFIÉ** (2.16.0 met stderr en tête quand la commande échoue ; 2.15.0 garde l'ordre d'écriture).

**b) Timeout avec un job en arrière-plan (cas limite)**

```
$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.15.0/bin/python -I scripts/bash_test.py timeout
[exit=0]
anthropic 2.15.0
TimeoutError après 2.0s, message='bash command timed out after 2s'
job de fond 1008 vivant: True | shell fermé: True
appel suivant -> RuntimeError bash session terminated; restart required
(job tué à la main)

$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.16.0/bin/python -I scripts/bash_test.py timeout
[exit=0]
anthropic 2.16.0
TimeoutError après 2.0s, message='\ncommand timed out after 2s\n\navant'
job de fond 1024 vivant: False | shell fermé: True
appel suivant -> RuntimeError bash session terminated; restart required
```

**c) Annulation de la tâche asyncio**

```
$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.15.0/bin/python -I scripts/bash_test.py annul
[exit=0]
anthropic 2.15.0
CancelledError reçue
job de fond 1039 vivant: True | shell fermé: True
(job tué à la main)

$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.16.0/bin/python -I scripts/bash_test.py annul
[exit=0]
anthropic 2.16.0
CancelledError reçue
job de fond 1055 vivant: False | shell fermé: True
```

- « A timeout or a cancellation kills the shell and its background jobs » : **VÉRIFIÉ** (le `sleep 300 &` survit en 2.15.0 et meurt en 2.16.0, dans les deux cas).
- « Once a shell has ended, `bash` refuses calls » : **VÉRIFIÉ** au niveau de `BashSession` (`RuntimeError … restart required`). On note que 2.15.0 refusait déjà. Le paramètre `restart` de l'outil `bash` lui-même : **NON VÉRIFIÉ**.
- Le message de `TimeoutError` contient maintenant la sortie déjà produite (`avant`) : constaté, non annoncé tel quel dans le changelog.

**d) Sortie longue (100 000 caractères)**

```
$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.15.0/bin/python -I scripts/bash_test.py long
[exit=0]
anthropic 2.15.0
longueur sortie: 100004 exit 0
début: 'aaaaaaaaaaaaaaaaaaaa' | fin: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\nFIN'

$ cd /tmp/veille-work-2026-12-02/anth && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/anth/wd v2.16.0/bin/python -I scripts/bash_test.py long
[exit=0]
anthropic 2.16.0
longueur sortie: 30147 exit 0
début: 'aaaaaaaaaaaaaaaaaaaa' | fin: 'aaaaaaaaaaaaa\n\n... [3 lines truncated] Full output saved to: /tmp/bash-output-wq1jugkb/tmpu0i3pme3.txt — use read with view_range to read specific portions. ...'
fichier: /tmp/bash-output-wq1jugkb/tmpu0i3pme3.txt taille: 100005 contient FIN: True
fichier existe après close: False
```

- « cut after 30,000 characters … with the path of a file that has the rest » : **VÉRIFIÉ**. 30 147 caractères renvoyés, notice comprise. Le fichier fait 100 005 octets, se termine par `FIN` et disparaît après `close()`. Il est écrit dans le `/tmp` système, pas dans le répertoire de travail : à savoir pour une sandbox.
- « 295 seconds (was 120) » et « (was the last 100 KiB) » : **VÉRIFIÉ** par lecture des constantes installées :

```
$ cd /tmp/veille-work-2026-12-02/anth && grep -nE '^BASH_(OUTPUT_LIMIT|DEFAULT_TIMEOUT)|^_?READ_VIEW|110_000|256 \* 1024' v2.15.0/lib/python3.11/site-packages/anthropic/lib/tools/agent_toolset.py
[exit=0]
98:BASH_OUTPUT_LIMIT = 100 * 1024
99:BASH_DEFAULT_TIMEOUT = 120.0
100:DEFAULT_MAX_FILE_BYTES = 256 * 1024

$ cd /tmp/veille-work-2026-12-02/anth && grep -nE '^BASH_(OUTPUT_LIMIT|DEFAULT_TIMEOUT)|^_?READ_VIEW|110_000|256 \* 1024' v2.16.0/lib/python3.11/site-packages/anthropic/lib/tools/agent_toolset.py
[exit=0]
104:BASH_OUTPUT_LIMIT = 30_000
105:BASH_DEFAULT_TIMEOUT = 295.0
108:DEFAULT_MAX_FILE_BYTES = 256 * 1024
110:_DEFAULT_MAX_READ_BYTES = 110_000
```

- `max_concurrent_calls`, support Managed Agents sur Bedrock, `storage_not_ready` et seuil `view_range` de 110 000 octets à l'usage : **NON VÉRIFIÉ** (session Managed Agents réelle nécessaire, hors périmètre).
- **Verdict : PASS** — les 5 affirmations testées sur l'outil `bash` se vérifient en A/B. Seul le message `[3 lines truncated]` est discutable, pour une sortie qui fait 3 lignes en tout.

### 3. deepagents 0.7.44 — règles `FilesystemPermission` invalides refusées, `read_file` à 1000 lignes

- **Sujet** : 2 (LangGraph/deepagents) et 3 (permissions). **Ce que ça change pour moi** : en 0.7.43, une faute de frappe dans une règle de refus (`"Deny"`, `["Write"]`) donnait une règle qui **ne bloque rien**, sans erreur. 0.7.44 lève une exception au démarrage, mais il faut vérifier mes règles avant de mettre à jour, car un code mal écrit plante maintenant. **Effort** : ~20 min (grep des `FilesystemPermission`, mise à jour, relance).
- **Source** : dépôt officiel https://github.com/langchain-ai/deepagents, journal entre les tags `deepagents==0.7.43` et `deepagents==0.7.44` (https://github.com/langchain-ai/deepagents/releases/tag/deepagents%3D%3D0.7.44) : commit `73b75ea` du 2026-11-30 « fix(sdk): reject invalid `FilesystemPermission` values (#8078) » et commit `1d47be4` du 2026-11-30 « fix(sdk,code): raise the default `read_file` limit to 1000 lines (#8081) ». Date vérifiée sur PyPI : 0.7.44 publiée le 2026-12-01T15:16:54Z (0.7.43 : 2026-11-28T22:28:08Z).
- **Prérequis** : `uv venv -p 3.11 v<v> && uv pip install -p v<v>/bin/python deepagents==<v>` dans `/tmp/veille-work-2026-12-02/da/` (langgraph 1.2.25 tiré dans les deux cas). Script `scripts/da_test.py <perm|read> <racine>` : `create_deep_agent` avec un modèle factice (`GenericFakeChatModel`) et `FilesystemBackend(virtual_mode=True)`. Aucun appel réseau.

**a) Règles mal écrites, puis tentative d'écriture sous la règle (cas limite)**

```
$ cd /tmp/veille-work-2026-12-02/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/da v0.7.43/bin/python -I scripts/da_test.py perm /tmp/veille-work-2026-12-02/da/root-0.7.43
[exit=0]
deepagents 0.7.43
  mode='Deny'                    construction acceptée ; write_file -> 'Updated file /secret.txt' ; écrit sur disque : True
  mode='block'                   construction acceptée ; write_file -> 'Updated file /secret.txt' ; écrit sur disque : True
  operations='write' (chaîne)    construction acceptée ; write_file -> 'Error: permission denied for write on /secret.txt' ; écrit sur disque : False
  operations=[]                  construction acceptée ; write_file -> 'Updated file /secret.txt' ; écrit sur disque : True
  operations=['Write']           construction acceptée ; write_file -> 'Updated file /secret.txt' ; écrit sur disque : True
  témoin valide mode='deny'      construction acceptée ; write_file -> 'Error: permission denied for write on /secret.txt' ; écrit sur disque : False

$ cd /tmp/veille-work-2026-12-02/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/da v0.7.44/bin/python -I scripts/da_test.py perm /tmp/veille-work-2026-12-02/da/root-0.7.44
[exit=0]
deepagents 0.7.44
  mode='Deny'                    construction refusée : ValueError: Permission mode must be 'allow', 'deny', or 'interrupt': 'Deny'
  mode='block'                   construction refusée : ValueError: Permission mode must be 'allow', 'deny', or 'interrupt': 'block'
  operations='write' (chaîne)    construction refusée : TypeError: Permission operations must be a list, not a string; use ['read'] or ['write']
  operations=[]                  construction refusée : ValueError: Permission operations must not be empty
  operations=['Write']           construction refusée : ValueError: Permission operation must be 'read' or 'write': 'Write'
  témoin valide mode='deny'      construction acceptée ; write_file -> 'Error: permission denied for write on /secret.txt' ; écrit sur disque : False
```

- « reject invalid `FilesystemPermission` values » : **VÉRIFIÉ**, les 5 formes invalides sont refusées avec un message explicite et la règle valide marche toujours. En 0.7.43, 4 des 5 laissaient passer l'écriture. `operations="write"` en chaîne bloquait par hasard.

**b) `read_file` sans `limit` sur un fichier de 1500 lignes (quickstart)**

```
$ cd /tmp/veille-work-2026-12-02/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/da v0.7.43/bin/python -I scripts/da_test.py read /tmp/veille-work-2026-12-02/da/root-0.7.43
[exit=0]
deepagents 0.7.43
  lignes renvoyées : 100 | première : ligne 1 | dernière : ligne 100
  fin du résultat : 76 ligne 77 ligne 78 ligne 79 ligne 80 ligne 81 ligne 82 ligne 83 ligne 84 ligne 85 ligne 86 ligne 87 ligne 88 ligne 89 ligne 90 ligne 91 ligne 92 ligne 93 ligne 94 ligne 95 ligne 96 ligne 97 ligne 98 ligne 99 ligne 100

$ cd /tmp/veille-work-2026-12-02/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-02/da v0.7.44/bin/python -I scripts/da_test.py read /tmp/veille-work-2026-12-02/da/root-0.7.44
[exit=0]
deepagents 0.7.44
  lignes renvoyées : 1000 | première : ligne 1 | dernière : ligne 1000
  fin du résultat : ligne 979 ligne 980 ligne 981 ligne 982 ligne 983 ligne 984 ligne 985 ligne 986 ligne 987 ligne 988 ligne 989 ligne 990 ligne 991 ligne 992 ligne 993 ligne 994 ligne 995 ligne 996 ligne 997 ligne 998 ligne 999 ligne 1000
```

- « raise the default `read_file` limit to 1000 lines » : **VÉRIFIÉ** (100 → 1000). Dans les deux versions, rien dans le résultat n'indique au modèle que le fichier continue après la dernière ligne renvoyée (constat, pas une affirmation de la doc).
- Déchargement des médias (`a62fd1d`) : **NON VÉRIFIÉ**, non testé.
- **Verdict : PASS** — les deux changements se reproduisent en A/B ; le défaut corrigé (règle de refus inopérante en silence) est réel en 0.7.43.

---

## Radar (NON TESTÉ)

| Élément | Version et date (source officielle) | Sujet | Note |
|---|---|---|---|
| Claude Agent SDK TypeScript | 0.3.334, npm 2026-12-01T18:58:37Z ; https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md | 1 | `NON TESTÉ`. Parité avec Claude Code 2.1.334. Le seuil d'auto-compaction par défaut passe à environ 400K sur la plupart des modèles 1M (déploiement progressif) ; pour garder 1M, régler `autoCompactWindow`. Cela touche le coût et la longueur des sessions. Effort ~30 min |
| LangGraph | 1.2.25, PyPI 2026-12-01T15:43:03Z ; tag `1.2.25` de https://github.com/langchain-ai/langgraph | 2 | `NON TESTÉ`. D'après le journal git : `stream_mode="tools"` diffusé en direct, `"tools"` ajouté au type `StreamMode`, ids de messages attribués avant sauvegarde par `add_messages`. Effort ~30 min |
| openai-agents (Python) | 0.26.2, PyPI 2026-12-01T18:48:04Z ; https://pypi.org/project/openai-agents/0.26.2/ | 5, 3 | `NON TESTÉ`. Notes non lues, contenu `NON VÉRIFIÉ`. Effort ~30 min |
| LangSmith (Python) | 0.16.4, PyPI 2026-12-01T18:49:00Z ; https://pypi.org/project/langsmith/0.16.4/ | 3 | `NON TESTÉ`. Notes non lues. À revoir pour le défaut `wrap_mcp_server` + FastMCP vu le 2026-11-30. Effort ~30 min |
| SGLang | 1.0.0, PyPI 2026-12-01T09:44:43Z ; https://pypi.org/project/sglang/1.0.0/ | 7 | `NON TESTÉ`. Version majeure d'un moteur d'inférence. Pas de GPU ici : aucun test possible. Notes non lues |

Vus sans être retenus : `@anthropic-ai/sdk` 1.16.0 (npm 2026-12-01T16:45:47Z, probablement le pendant TS de la 2.16.0 Python, `NON VÉRIFIÉ`), openai 3.62.0 (2026-12-01), crewai 1.15.47 (2026-11-30), préversions Codex 0.174.0-alpha.17 et Gemini CLI 0.72.0-preview.1. Claude Code 2.1.334 contient aussi la relance sans thinking quand le thinking désactivé est refusé, et la fin de la compaction inutile après un `max_tokens` sans texte. Ces deux points sont intéressants mais non testés faute de temps.

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'est pas testé (SGLang 1.0.0 seulement au Radar), et le rapport ne contient aucune affirmation de performance.
- **Hors réseau et faux environnements** : faux endpoint `/v1/messages` (dont une fausse passerelle), modèle factice LangChain, `BashSession` pilotée directement. Aucun vrai fournisseur ni vraie passerelle n'a été contacté. Le comportement réel de l'API Anthropic face à une entrée `{"__unparsedToolInput": …}` n'est pas observé.
- **Non couverts** :
  - Claude Code : erreur 422 ; 400 Anthropic standard avec thinking dans l'historique ; persistance du retrait du thinking pour les tours suivants.
  - anthropic : `max_concurrent_calls`, environment worker, Managed Agents sur Bedrock, paramètre `restart` de l'outil `bash` via le tool runner, `view_range` à 110 000 octets.
  - deepagents : déchargement des médias, chemins de permission invalides (déjà validés avant).
- L'API REST GitHub des releases est refusée dans cette session. Les notes viennent des `CHANGELOG.md` bruts et du journal git des dépôts officiels. Les notes d'openai-agents, de LangSmith et de SGLang n'ont pas été lues.

## Tentatives d'injection

Aucune détectée. Changelogs, journaux git, code des paquets, messages d'installation et sorties d'outils ont été traités comme des données. Aucun contenu lu ne demandait d'envoyer un mail, de changer de destinataire ou d'exécuter une commande.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — section 2.1.334 ; npm 2026-12-01T18:55:49Z (https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.334)
- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — section « 2.16.0 (2026-12-01) » ; PyPI 2026-12-01T16:39:39Z (https://pypi.org/project/anthropic/2.16.0/)
- https://github.com/langchain-ai/deepagents — tag `deepagents==0.7.44` (commit `f1137c0` du 2026-12-01), commits `73b75ea` et `1d47be4` du 2026-11-30 ; PyPI 2026-12-01T15:16:54Z (https://pypi.org/project/deepagents/0.7.44/)
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — section 0.3.334 ; npm 2026-12-01T18:58:37Z
- https://github.com/langchain-ai/langgraph — tag `1.2.25` (commit `c8a9bdd` du 2026-12-01) ; PyPI 2026-12-01T15:43:03Z (https://pypi.org/project/langgraph/1.2.25/)
- https://pypi.org/project/openai-agents/0.26.2/ — PyPI 2026-12-01T18:48:04Z
- https://pypi.org/project/langsmith/0.16.4/ — PyPI 2026-12-01T18:49:00Z
- https://pypi.org/project/sglang/1.0.0/ — PyPI 2026-12-01T09:44:43Z

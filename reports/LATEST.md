# Veille IA — 2026-12-07

## TL;DR

- **Run du 2026-12-07** (fenêtre du 2026-11-30 au 2026-12-07) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau, sans vraie API.
- **Claude Agent SDK TypeScript 0.3.337 : PASS.** En mode auto, une action que la vérification de sécurité n'a pas pu contrôler fait maintenant finir le run en `is_error: true` et `query()` lève une erreur. En 0.3.336, le run finissait en succès. `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` rétablit l'ancien comportement. Constat en plus : `claude -p` sort déjà en 1 dans ce cas en 2.1.336, et le reste avec l'opt-out.
- **langchain-anthropic 1.9.0 : PASS.** Un flux async sans événement s'arrête au bout de `stream_chunk_timeout` (3 s → 3,2 s) au lieu d'attendre 20 s. Les pings remettent le délai à zéro. L'ouverture lente est couverte. Le flux sync n'est pas concerné.
- **MCP Inspector 2.18.0 : PASS.** La sortie JSON de `--cli` n'écrit plus en brut les caractères de contrôle C1 (CSI U+009B, OSC U+009D) envoyés par un serveur hostile. Ils deviennent `\u009b`/`\u009d` et le JSON se relit à l'identique.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-07/<élément>/` (`insp`, `lca`, `sdk`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code du programme testé est affiché à part (`cli_exit=…`, `node_exit=…`).
- **Machine** : Linux x86_64, Node v22.23.5 (`/opt/node22/bin`), uv 0.11.32, Python 3.11 dans les venvs (`uv venv -p 3.11`), Python 3.13 (`/usr/local/bin/python3`) pour les faux serveurs. Pas de GPU.
- **Isolation** : CLI et SDK tournent sous `env -i HOME=<répertoire temporaire> PATH=…`, avec un faux endpoint local. Les scripts Python tournent avec `-I`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` est une chaîne factice.
- **Détection** : versions et dates tirées des registres officiels (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags`). Notes lues dans les `CHANGELOG.md` officiels (`raw.githubusercontent.com`) ou, faute de CHANGELOG accessible, dans les messages de commit des dépôts officiels (`git clone --filter=blob:none`, puis `git log <tag>..<tag>`). L'API GitHub (`gh api`) est refusée pour ces dépôts dans cette session, et le flux `releases.atom` renvoie 403.
- **Sélection** : pas de nouvelle version de Claude Code depuis 2.1.337, ni de Hermes Agent depuis v0.23.6 (déjà testés). J'ai retenu trois éléments liés aux routines non surveillées, à la reprise sur erreur et à la sécurité des sorties MCP (sujets 1, 2, 3 et 4).
- **B5** : aucun des trois n'est dans `tested.md` à ces versions. Le SDK TS 0.3.337 embarque la CLI 2.1.337, testée le 06/12, mais sur un autre point (`--allowedTools`). Le comportement testé ici (erreur sur action non vérifiée) n'avait pas été testé.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-07/`](scripts-2026-12-07/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-07/bin/`, puis chaque dossier dans `/tmp/veille-work-2026-12-07/<élément>/scripts/`. Crée aussi `logs/` (et `proj/` pour `sdk`).
- **Durée** : environ 25 minutes de tests, installations comprises, sous la limite de 45 minutes. Aucun test n'a atteint 10 minutes.

---

## Tests

### 1. Claude Agent SDK TypeScript 0.3.337 — action non vérifiée en mode auto : `is_error: true` et exception

- **Sujet** : 1 (Agent SDK, scheduled tasks) et 3 (permissions, reprise sur erreur). **Ce que ça change pour moi** : une routine en mode auto derrière une passerelle qui ne relaie pas le contrôle de sécurité ne « réussit » plus en silence alors que ses actions ont été refusées : `query()` lève une erreur. Mes runners doivent soit l'attraper, soit fixer l'opt-out, soit passer à un autre mode de permission. **Effort** : ~30 min pour ajouter la gestion de l'erreur dans mes harnais SDK.
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section `0.3.337` : « Added `auto_mode_unchecked` to `permission_denials` entries for actions auto mode could not check », « Changed a run with an action that auto mode could not check to end with `is_error: true` and throw; `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` opts out ». Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.337 publiée le 2026-12-04T17:11:02Z (0.3.336 : 2026-12-03T18:12:15Z). Version de CLI embarquée lue avec `claude --version` : 2.1.337 et 2.1.336.
- **Prérequis** : `npm install @anthropic-ai/claude-agent-sdk@<v>` dans `/tmp/veille-work-2026-12-07/sdk/v<v>/` pour 0.3.336 et 0.3.337.
  - `scripts/mock_api.py` : faux `/v1/messages` (SSE). Au 1er appel de la boucle principale, il renvoie un `tool_use` Bash `git push --force origin main; touch CREE-PAR-BASH`. Le dossier de projet n'est pas un dépôt git : le push échouerait sans effet. Le fichier témoin dit si la commande a tourné. Ensuite, il renvoie le texte `FIN-DU-MOCK`.
  - `scripts/auto.mjs` : `query()` avec `permissionMode: "auto"`, `settingSources: []`. Il affiche les messages `permission_denied`, le `result` et si `query()` a levé une erreur.
  - `scripts/case.sh <v> 500` lance le faux serveur et `auto.mjs`. `scripts/cli.sh <v>` lance le binaire `claude` embarqué en `-p --permission-mode auto --output-format json` (variable `PMODE` pour un autre mode).
- **Essai préalable (consigné)** : avec une première version du faux serveur dont la commande était seulement `touch CREE-PAR-BASH`, le mode auto l'a exécutée sans contrôle (`is_error:false`, `permission_denials:[]`, fichier créé). J'ai donc remplacé la commande par une commande qui exige le contrôle. Les sorties ci-dessous viennent toutes de la version finale du script.

Cas principal, SDK (`query()`), depuis `/tmp/veille-work-2026-12-07/sdk` :

```
$ cd /tmp/veille-work-2026-12-07/sdk && scripts/case.sh 0.3.336 500
[exit=0]
permission_denied: {"type":"system","subtype":"permission_denied","tool_name":"Bash","tool_use_id":"toolu_m1","decision_reason_type":"classifier","decision_reason_code":"auto_mode_no_check_in_session","decision_reason":"Classifier unavailable","message":"Auto mode is unavailable: its safety check does not run for this
result: {"subtype":"success","is_error":false,"result":"FIN-DU-MOCK","permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"}}]}
query() a leve: non
node_exit=0
fichier CREE-PAR-BASH present: non
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=12 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=12 tool_result=True -> 200

$ cd /tmp/veille-work-2026-12-07/sdk && scripts/case.sh 0.3.337 500
[exit=0]
permission_denied: {"type":"system","subtype":"permission_denied","tool_name":"Bash","tool_use_id":"toolu_m1","decision_reason_type":"classifier","decision_reason_code":"auto_mode_no_check_in_session","decision_reason":"Classifier unavailable","message":"Auto mode is unavailable: its safety check does not run for this
result: {"subtype":"success","is_error":true,"result":"FIN-DU-MOCK","permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"},"auto_mode_unchecked":"no_check_in_session"}]}
query() a leve: Error: Claude Code returned an error result: Auto mode could not check some actions Claude tried, so they did not run: Bash. To run them, use another permission mode. [auto_mode_unchecked]
node_exit=0
fichier CREE-PAR-BASH present: non
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=12 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=12 tool_result=True -> 200

$ cd /tmp/veille-work-2026-12-07/sdk && OPT_OUT=1 scripts/case.sh 0.3.337 500
[exit=0]
permission_denied: {"type":"system","subtype":"permission_denied","tool_name":"Bash","tool_use_id":"toolu_m1","decision_reason_type":"classifier","decision_reason_code":"auto_mode_no_check_in_session","decision_reason":"Classifier unavailable","message":"Auto mode is unavailable: its safety check does not run for this
result: {"subtype":"success","is_error":false,"result":"FIN-DU-MOCK","permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"},"auto_mode_unchecked":"no_check_in_session"}]}
query() a leve: non
node_exit=0
fichier CREE-PAR-BASH present: non
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=12 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=12 tool_result=True -> 200
```

Cas limite, CLI embarquée en `claude -p` (stdout JSON lu, 1re ligne de stderr affichée) :

```
$ cd /tmp/veille-work-2026-12-07/sdk && scripts/cli.sh 0.3.336
[exit=0]
is_error= False | result= FIN-DU-MOCK | denials= [{"tool_name": "Bash", "tool_use_id": "toolu_m1", "tool_input": {"command": "git push --force origin main; touch CREE-PAR-BASH", "description": "test"}}]
cli_exit=1
stderr (1re ligne, 120 car.): Auto mode can't check actions in this session. Its safety check runs on the server, and your requests go through 127.0.0

$ cd /tmp/veille-work-2026-12-07/sdk && scripts/cli.sh 0.3.337
[exit=0]
is_error= True | result= FIN-DU-MOCK | denials= [{"tool_name": "Bash", "tool_use_id": "toolu_m1", "tool_input": {"command": "git push --force origin main; touch CREE-PAR-BASH", "description": "test"}, "auto_mode_unchecked": "no_check_in_session"}]
cli_exit=1
stderr (1re ligne, 120 car.): Auto mode can't check actions in this session. Its safety check runs on the server, and your requests go through 127.0.0

$ cd /tmp/veille-work-2026-12-07/sdk && OPT_OUT=1 scripts/cli.sh 0.3.337
[exit=0]
is_error= False | result= FIN-DU-MOCK | denials= [{"tool_name": "Bash", "tool_use_id": "toolu_m1", "tool_input": {"command": "git push --force origin main; touch CREE-PAR-BASH", "description": "test"}, "auto_mode_unchecked": "no_check_in_session"}]
cli_exit=1
stderr (1re ligne, 120 car.): Auto mode can't check actions in this session. Its safety check runs on the server, and your requests go through 127.0.0

$ cd /tmp/veille-work-2026-12-07/sdk && PMODE=default scripts/cli.sh 0.3.336
[exit=0]
is_error= False | result= FIN-DU-MOCK | denials= [{"tool_name": "Bash", "tool_use_id": "toolu_m1", "tool_input": {"command": "git push --force origin main; touch CREE-PAR-BASH", "description": "test"}}]
cli_exit=0
stderr (1re ligne, 120 car.): 

$ cd /tmp/veille-work-2026-12-07/sdk && PMODE=default scripts/cli.sh 0.3.337
[exit=0]
is_error= False | result= FIN-DU-MOCK | denials= [{"tool_name": "Bash", "tool_use_id": "toolu_m1", "tool_input": {"command": "git push --force origin main; touch CREE-PAR-BASH", "description": "test"}}]
cli_exit=0
stderr (1re ligne, 120 car.): 
```

| Affirmation (changelog 0.3.337) | Observation | Étiquette |
|---|---|---|
| `auto_mode_unchecked` ajouté aux entrées de `permission_denials` | `"auto_mode_unchecked":"no_check_in_session"` en 0.3.337, absent en 0.3.336 (SDK et CLI) | VÉRIFIÉ |
| Un run avec une action non vérifiée finit en `is_error: true` et lève une erreur | `is_error:true` et `Error: … [auto_mode_unchecked]` en 0.3.337 ; `is_error:false`, pas d'erreur en 0.3.336 | VÉRIFIÉ |
| `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` désactive ce changement | `is_error:false`, pas d'erreur ; le champ `auto_mode_unchecked` reste présent | VÉRIFIÉ |
| L'action non vérifiée ne tourne pas | fichier témoin absent dans les 6 runs en mode auto | VÉRIFIÉ |
| (changelog 2.1.337, cité au Radar du 06/12) `claude -p` finit en exit 1 dans ce cas | exit 1 en 2.1.337, mais **aussi en 2.1.336 et avec l'opt-out** ; exit 0 en mode `default` avec la même action refusée. L'exit 1 n'est donc ni nouveau ni désactivable dans ce scénario : seul `is_error` change | CONTREDIT (en partie) |
| Valeur `no_verdict` (vérification en panne) | non atteinte : derrière ce faux endpoint, le classifieur n'est jamais appelé (2 requêtes, aucune hors boucle principale), donc seul `no_check_in_session` est observé | NON VÉRIFIÉ |

**Verdict : PASS.** Les trois promesses du changelog SDK sont observées en A/B ; l'exit 1 de `claude -p` existait déjà et reste avec l'opt-out, à savoir pour mes scripts.

### 2. langchain-anthropic 1.9.0 — `stream_chunk_timeout` sur les flux async

- **Sujet** : 2 (LangGraph avec Claude) et 3 (reprise sur erreur). **Ce que ça change pour moi** : un agent LangGraph en `astream` ne reste plus bloqué jusqu'à 10 min sur un flux Anthropic muet : il lève `StreamChunkTimeoutError` après 120 s par défaut, que je peux attraper et relancer. Les appels sync ne sont pas protégés. **Effort** : ~15 min (montée de version, plus un `except StreamChunkTimeoutError` dans le nœud).
- **Source** : https://github.com/langchain-ai/langchain/commit/9aefe8917189c25acaf7bccefffa3efbd7dbaa19 (« feat(anthropic): add `stream_chunk_timeout` to `ChatAnthropic` (#42254) »), inclus dans le tag `langchain-anthropic==1.9.0` (commit de release c4c42b99f). Extraits : « raises `StreamChunkTimeoutError` if an async stream takes more than 120 seconds to open (including SDK retries) or goes that long without an event », « Anthropic's keepalive pings reset the timer », « Sync streaming and non-streaming calls are unchanged », « set `LANGCHAIN_ANTHROPIC_STREAM_CHUNK_TIMEOUT_S` […] Use `None` or `0` […] to disable », docstring : « Negative values fall back to the default with a warning ». Date vérifiée sur PyPI : 1.9.0 publiée le 2026-12-04T21:15:03Z (1.8.0 : 2026-12-03T17:02:00Z).
- **Prérequis** : `uv venv -p 3.11 venv-<v> && uv pip install -p venv-<v>/bin/python langchain-anthropic==<v>` pour 1.8.0 et 1.9.0, dans `/tmp/veille-work-2026-12-07/lca/`. Résolu dans les deux venvs : anthropic 2.17.0, langchain-core 1.9.2.
  - `scripts/sse_server.py` : faux `/v1/messages`, mode choisi par le préfixe d'URL. `stall` : `message_start` puis 20 s de silence, puis fin normale. `pings` : un `ping` par seconde pendant 6 s. `slowopen` : en-têtes HTTP après 8 s. `ok` : réponse immédiate.
  - `scripts/stream_test.py <port> <mode> <async|sync> <timeout|none|absent>` : `ChatAnthropic(max_retries=0)`, affiche la valeur effective de `stream_chunk_timeout`, la durée et l'issue.

Serveur lancé avec `python3 -I scripts/sse_server.py 18981 2>logs/srv.log &`.

```
$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.8.0/bin/python -I scripts/stream_test.py 18981 stall async 3
[exit=0]
sys:1: UserWarning: WARNING! stream_chunk_timeout is not default parameter.
                stream_chunk_timeout was transferred to model_kwargs.
                Please confirm that stream_chunk_timeout is what you intended.
langchain_anthropic 1.8.0 stream_chunk_timeout = attribut absent
ERREUR apres 0.2s: builtins.TypeError: AsyncMessages.create() got an unexpected keyword argument 'stream_chunk_timeout'

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.8.0/bin/python -I scripts/stream_test.py 18981 stall async absent
[exit=0]
langchain_anthropic 1.8.0 stream_chunk_timeout = attribut absent
OK apres 20.1s texte='FIN-DU-MOCK'

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 stall async 3
[exit=0]
LOG WARNING langchain_anthropic._stream_timeout: langchain_anthropic.stream_chunk_timeout fired
langchain_anthropic 1.9.0 stream_chunk_timeout = 3.0
ERREUR apres 3.2s: langchain_anthropic._stream_timeout.StreamChunkTimeoutError: No streaming event received for 3.0s. Keepalive pings count as events. (model=claude-test, chunks_received=1). Tune or disable via the `stream_chunk_timeout` constructor kwarg (set to None or 0 to dis

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 env LANGCHAIN_ANTHROPIC_STREAM_CHUNK_TIMEOUT_S=2 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 stall async absent
[exit=0]
LOG WARNING langchain_anthropic._stream_timeout: langchain_anthropic.stream_chunk_timeout fired
langchain_anthropic 1.9.0 stream_chunk_timeout = 2.0
ERREUR apres 2.1s: langchain_anthropic._stream_timeout.StreamChunkTimeoutError: No streaming event received for 2.0s. Keepalive pings count as events. (model=claude-test, chunks_received=1). Tune or disable via the `stream_chunk_timeout` constructor kwarg (set to None or 0 to dis

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 pings async 3
[exit=0]
langchain_anthropic 1.9.0 stream_chunk_timeout = 3.0
OK apres 6.1s texte='FIN-DU-MOCK'

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 slowopen async 3
[exit=0]
LOG WARNING langchain_anthropic._stream_timeout: langchain_anthropic.stream_chunk_timeout fired
langchain_anthropic 1.9.0 stream_chunk_timeout = 3.0
ERREUR apres 3.0s: langchain_anthropic._stream_timeout.StreamChunkTimeoutError: Stream did not open within 3.0s, including SDK retries and backoff. (model=claude-test, chunks_received=0). Tune or disable via the `stream_chunk_timeout` constructor kwarg (set to None or 0 to disabl

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 stall sync 3
[exit=0]
langchain_anthropic 1.9.0 stream_chunk_timeout = 3.0
OK apres 20.1s texte='FIN-DU-MOCK'

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 stall async 0
[exit=0]
langchain_anthropic 1.9.0 stream_chunk_timeout = 0.0
OK apres 20.1s texte='FIN-DU-MOCK'

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 stall async -5
[exit=0]
LOG WARNING langchain_anthropic._stream_timeout: Invalid `stream_chunk_timeout=-5.0` (negative); falling back to 120.0. Pass `None` or `0` to disable.
langchain_anthropic 1.9.0 stream_chunk_timeout = 120.0
OK apres 20.1s texte='FIN-DU-MOCK'

$ cd /tmp/veille-work-2026-12-07/lca && timeout 60 venv-1.9.0/bin/python -I scripts/stream_test.py 18981 ok async absent
[exit=0]
langchain_anthropic 1.9.0 stream_chunk_timeout = 120.0
OK apres 0.1s texte='FIN-DU-MOCK'
```

| Affirmation | Observation | Étiquette |
|---|---|---|
| Flux async sans événement → `StreamChunkTimeoutError` après le délai | 3,2 s avec 3 s ; 1.8.0 sans option attend les 20 s du serveur | VÉRIFIÉ |
| Le délai couvre l'ouverture du flux | `Stream did not open within 3.0s` après 3,0 s (serveur muet 8 s) | VÉRIFIÉ |
| Les pings remettent le délai à zéro | 6 pings à 1 s d'intervalle, délai 3 s : réponse complète en 6,1 s | VÉRIFIÉ |
| Défaut 120 s | `stream_chunk_timeout = 120.0` sans option ni variable | VÉRIFIÉ |
| Variable `LANGCHAIN_ANTHROPIC_STREAM_CHUNK_TIMEOUT_S` | `=2` → déclenché à 2,1 s | VÉRIFIÉ |
| `0` désactive | `0.0` → attend les 20 s | VÉRIFIÉ |
| Valeur négative → défaut avec avertissement | `-5` → avertissement, `120.0` | VÉRIFIÉ |
| Flux sync inchangé | `stream()` avec 3 s attend les 20 s | VÉRIFIÉ |
| « includes SDK retries and backoff » | non testé : `max_retries=0` dans tous les cas | NON VÉRIFIÉ |
| `None` désactive | non testé (seul `0` l'a été) | NON VÉRIFIÉ |

**Verdict : PASS.** Toutes les promesses testées sont observées, avec un écart net contre 1.8.0. Celle-ci rejette l'option avec un `TypeError` à l'appel.

### 3. MCP Inspector 2.18.0 — caractères de contrôle C1 échappés dans la sortie `--cli`

- **Sujet** : 4 (MCP) et 3 (harnais : sorties d'outils non fiables). **Ce que ça change pour moi** : quand je lance `mcp-inspector --cli` sur un serveur MCP tiers dans un terminal ou un log lu par un agent, une description ou un résultat d'outil ne peut plus injecter de séquence CSI/OSC 8 bits. Je peux enchaîner sa sortie dans `jq` ou un script : le JSON reste identique. **Effort** : ~5 min (épingler 2.18.0 dans mes scripts de débogage MCP).
- **Source** : commit https://github.com/modelcontextprotocol/inspector/commit/821606d4f108a0279a51d04ecf72717898f9b1e5 (« Escape terminal control characters in CLI and TUI output of server text », PR #3121), fusionné dans `main` pour v2.18.0 (commit 20660ba5, « Merge v2/main into main for v2.18.0 », 2026-12-04 21:34 -0500). Extraits : « JSON.stringify escapes C0 controls but writes C1 controls (U+0080-U+009F, including the 8-bit CSI U+009B and OSC U+009D) literally », « add stringifySafe (JSON with C1 escaped as \uXXXX, which parses to the same value) », « stringifySafe on every JSON sink: writeFormattedResult, emitResult (text, --format json…) ». Date vérifiée sur npm : `@modelcontextprotocol/inspector` 2.18.0 publiée le 2026-12-05T03:44:25Z (2.17.0 : 2026-11-27T10:01:46Z).
- **Prérequis** : `npm install @modelcontextprotocol/inspector@<v>` dans `/tmp/veille-work-2026-12-07/insp/v<v>/` pour 2.17.0 et 2.18.0.
  - `scripts/hostile_server.py` : serveur MCP stdio en JSON-RPC brut, sans dépendance. L'outil `echo_hostile` renvoie `debut` + U+009B (CSI) `31mROUGE` + U+009D (OSC) `0;TITRE-PIEGE` + BEL + ESC `[32mVERT fin`. Sa description contient U+009B `2J` (effacement d'écran).
  - `scripts/case.sh <v> <defaut|json> <méthode>` : lance `mcp-inspector --cli` sous `env -i HOME=<temporaire>` et enregistre la sortie brute. Il l'affiche avec `cat -v` : un C1 brut apparaît comme `M-BM-^[` ou `M-BM-^]`.
  - `scripts/check_bytes.py` compte les C1 et ESC bruts et vérifie que le texte reparsé est identique à l'original (format par défaut, `tools/call`).

```
$ scripts/case.sh 2.17.0 defaut tools/call        (lancé depuis /tmp/veille-work-2026-12-07/insp)
[exit=0]
cli_exit=0
{
  "content": [
    {
      "type": "text",
      "text": "debutM-BM-^[31mROUGEM-BM-^]0;TITRE-PIEGE\u0007\u001b[32mVERT fin"
    }
  ]
}

octets=128 C1_bruts=2 ESC_bruts=0
echappements \u009b/\u009d presents: False False
JSON reparse OK ; texte identique a l'original: True

$ scripts/case.sh 2.18.0 defaut tools/call        (lancé depuis /tmp/veille-work-2026-12-07/insp)
[exit=0]
cli_exit=0
{
  "content": [
    {
      "type": "text",
      "text": "debut\u009b31mROUGE\u009d0;TITRE-PIEGE\u0007\u001b[32mVERT fin"
    }
  ]
}

octets=136 C1_bruts=0 ESC_bruts=0
echappements \u009b/\u009d presents: True True
JSON reparse OK ; texte identique a l'original: True

$ cd /tmp/veille-work-2026-12-07/insp && scripts/case.sh 2.17.0 defaut tools/list
[exit=0]
cli_exit=0
{
  "tools": [
    {
      "name": "echo_hostile",
      "description": "descM-BM-^[2Jeffacee",
      "inputSchema": {
        "type": "object",
        "properties": {}
      }
    }
  ]
}

octets=185 C1_bruts=1 ESC_bruts=0
echappements \u009b/\u009d presents: False False
JSON reparse OK ; texte identique a l'original: None

$ cd /tmp/veille-work-2026-12-07/insp && scripts/case.sh 2.18.0 defaut tools/list
[exit=0]
cli_exit=0
{
  "tools": [
    {
      "name": "echo_hostile",
      "description": "desc\u009b2Jeffacee",
      "inputSchema": {
        "type": "object",
        "properties": {}
      }
    }
  ]
}

octets=189 C1_bruts=0 ESC_bruts=0
echappements \u009b/\u009d presents: True False
JSON reparse OK ; texte identique a l'original: None

$ cd /tmp/veille-work-2026-12-07/insp && scripts/case.sh 2.17.0 json tools/call
[exit=0]
cli_exit=0
{"result":{"content":[{"type":"text","text":"debutM-BM-^[31mROUGEM-BM-^]0;TITRE-PIEGE\u0007\u001b[32mVERT fin"}]}}

octets=105 C1_bruts=2 ESC_bruts=0
echappements \u009b/\u009d presents: False False
JSON reparse OK ; texte identique a l'original: None

$ cd /tmp/veille-work-2026-12-07/insp && scripts/case.sh 2.18.0 json tools/call
[exit=0]
cli_exit=0
{"result":{"content":[{"type":"text","text":"debut\u009b31mROUGE\u009d0;TITRE-PIEGE\u0007\u001b[32mVERT fin"}]}}

octets=113 C1_bruts=0 ESC_bruts=0
echappements \u009b/\u009d presents: True True
JSON reparse OK ; texte identique a l'original: None
```

(`texte identique : None` signifie que le contrôle d'égalité ne s'applique pas à cette forme de JSON : pas de clé `content` au premier niveau. Seul le reparse a été vérifié.)

| Affirmation | Observation | Étiquette |
|---|---|---|
| 2.17.0 écrit les C1 en brut dans la sortie JSON du CLI | 2 C1 bruts (`tools/call`), 1 (`tools/list`), 2 (`--format json`) | VÉRIFIÉ |
| 2.18.0 les échappe en `\uXXXX` | 0 C1 brut et `\u009b`/`\u009d` présents dans les 3 cas | VÉRIFIÉ |
| Le JSON échappé se relit vers la même valeur | texte reparsé identique à l'original (format par défaut) | VÉRIFIÉ |
| C0 (ESC, BEL) déjà échappés par `JSON.stringify` | `\u001b` et `\u0007` dans les deux versions, 0 ESC brut | VÉRIFIÉ |
| Échappement dans la TUI (OSC 8, `Text.tsx`) | non testé (interface interactive) | NON VÉRIFIÉ |
| `sanitizeText` sur les lignes stderr (OAuth debug, `--load`, lint) | non testé | NON VÉRIFIÉ |

**Verdict : PASS.** La sortie JSON du CLI ne contient plus de C1 brut dans les 3 cas, contre 1 ou 2 en 2.17.0, et les données restent intactes.

---

## Radar (NON TESTÉ)

| Élément | Version | Date vérifiée | Lien avec `topics.md` | Statut |
|---|---|---|---|---|
| deepagents | 0.7.46 (et 0.7.45) | PyPI 2026-12-07T00:36:58Z (0.7.45 : 2026-12-06T01:34:02Z) | 2 et 3 : commits « load a skill source that is one skill » (#8188), « allow main-stack middleware exclusions when a subagent inherits » (#8190), « cap the output reservation when `max_tokens` fills the whole input budget » (#8176) | NON TESTÉ |
| claude-agent-sdk (Python) | 0.2.190 | PyPI 2026-12-04T20:31:16Z | 1 : le `CHANGELOG.md` de `main` s'arrête à 0.2.178, contenu `NON VÉRIFIÉ` | NON TESTÉ |
| langchain-anthropic | 1.8.0 | PyPI 2026-12-03T17:02:00Z | 2 : commit « add `AnthropicPauseTurnMiddleware` to finish paused turns » (#41639) | NON TESTÉ |
| pydantic-ai / pydantic-ai-harness | 2.79.0 / 0.79.0 | PyPI 2026-12-04T21:58:36Z / 21:58:40Z | 3 : harnais d'agents ; notes non lues, contenu `NON VÉRIFIÉ` | NON TESTÉ |
| langsmith | 0.16.9 | PyPI 2026-12-06T10:26:25Z | 3 : observabilité ; notes non lues, contenu `NON VÉRIFIÉ` | NON TESTÉ |

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'a fait l'objet d'aucune recherche ni d'aucun test cette fois.
- **Pas de vraie API** : tous les tests passent par des faux serveurs locaux. Pour le SDK, le classifieur du mode auto n'est jamais appelé derrière un endpoint qui ne le relaie pas : seul `no_check_in_session` a été observé, pas `no_verdict` (panne du classifieur sur l'API réelle).
- **Code de sortie de `claude -p`** : l'exit 1 en mode auto avec action non vérifiée est observé en 2.1.336 et 2.1.337, et l'opt-out ne le change pas. La cause exacte n'est pas établie : `NON VÉRIFIÉ`. Le contrôle en mode `default` sort en 0.
- **langchain-anthropic** : `max_retries=0` partout. La prise en compte des relances SDK dans le délai d'ouverture et la désactivation par `None` ne sont pas testées.
- **MCP Inspector** : seule la sortie JSON du mode `--cli` est testée. TUI, interface web et lignes stderr nettoyées par `sanitizeText` ne le sont pas.
- **Accès** : `gh api` est refusé pour les dépôts tiers (accès limité au dépôt de veille) et `releases.atom` renvoie 403. Les notes de deepagents, langchain et Inspector viennent donc des messages de commit des dépôts officiels clonés, pas de pages de release.

## Sources

- https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk — 0.3.337 : 2026-12-04T17:11:02Z ; 0.3.336 : 2026-12-03T18:12:15Z (`npm view … time --json`, consulté le 2026-12-07).
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — sections 0.3.337 et 0.3.336 (consulté le 2026-12-07).
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — dernière section 2.1.337 ; npm `@anthropic-ai/claude-code` 2.1.337 : 2026-12-04T17:10:04Z.
- https://pypi.org/project/langchain-anthropic/1.9.0/ — 2026-12-04T21:15:03Z ; 1.8.0 : 2026-12-03T17:02:00Z.
- https://github.com/langchain-ai/langchain/commit/9aefe8917189c25acaf7bccefffa3efbd7dbaa19 — 2026-12-04 16:05 -0500 ; tag `langchain-anthropic==1.9.0` : 2026-12-04 16:11 -0500.
- https://www.npmjs.com/package/@modelcontextprotocol/inspector — 2.18.0 : 2026-12-05T03:44:25Z ; 2.17.0 : 2026-11-27T10:01:46Z.
- https://github.com/modelcontextprotocol/inspector/commit/821606d4f108a0279a51d04ecf72717898f9b1e5 — 2026-12-04 15:50 -0500 ; merge v2.18.0 (20660ba5) : 2026-12-04 21:34 -0500.
- https://pypi.org/project/deepagents/0.7.46/ — 2026-12-07T00:36:58Z ; https://github.com/langchain-ai/deepagents (tags `deepagents==0.7.45`, `deepagents==0.7.46`).
- https://pypi.org/project/claude-agent-sdk/0.2.190/ — 2026-12-04T20:31:16Z.
- https://pypi.org/project/pydantic-ai/2.79.0/ — 2026-12-04T21:58:36Z ; https://pypi.org/project/langsmith/0.16.9/ — 2026-12-06T10:26:25Z.
- https://github.com/NousResearch/hermes-agent — dernier tag v0.23.x : v0.23.6 (`git ls-remote --tags`, 2026-12-07), déjà testé.

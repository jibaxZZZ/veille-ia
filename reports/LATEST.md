# Veille IA — 2026-12-13

## TL;DR

- **Run du 2026-12-13** (fenêtre du 2026-12-06 au 2026-12-13) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, en local, avec de faux serveurs. Aucune vraie API n'a été appelée.
- **SDK Python `anthropic` 2.20.0 (correctifs de la 2.19.0) : PASS.** Avec des identifiants AWS de 15 min, la 2.18.0 signait 3 requêtes Bedrock sur 3 avec une clé d'accès et un jeton de session de générations différentes. En 2.20.0 : 0 sur 3, en sync et en async. `parsed_output` rend maintenant `[]`, `0` et `False` au lieu de `None`. Un flux muet lève `APITimeoutError` après 300 s, contre aucune erreur en 400 s avec la 2.18.0.
- **`openai-agents` 0.27.0 : PASS.** Avec `OPENAI_AGENTS_DONT_LOG_TOOL_DATA=1`, la sortie et les arguments d'un outil apparaissaient encore 3 fois dans les logs DEBUG (0.26.2). En 0.27.0 : 0 fois. `str(MaxTurnsExceeded.run_data)` contenait 4 caractères de contrôle bruts (ESC, BEL, C1) : il en contient 0.
- **LangGraph 1.3.3 : PASS.** Quand la 2e sauvegarde de checkpoint échoue, la 1.3.2 exécutait quand même les 6 nœuds puis levait l'erreur. La 1.3.3 s'arrête après 1 nœud en async, et après 0 en sync (non annoncé).
- Pas de nouvelle version de Claude Code (2.1.346, déjà testée) ni de Hermes Agent (v0.23.6, déjà testée). Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-13/<élément>/` (`anth`, `oa`, `lg`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"` (copie de celui des runs précédents). Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code de sortie de Python est affiché à part (`py_exit=…`).
- **Machine** : Linux x86_64, Python 3.12 dans des venvs `uv venv -p 3.12`, Python 3 système (`python3 -I`) pour les faux serveurs. Pas de GPU.
- **Isolation** : chaque script tourne sous `env -i HOME=<répertoire temporaire> PATH=/usr/bin:/bin`. Aucune variable d'environnement de la machine n'est lue. Les valeurs `fausse-cle-test`, `AKIAFAUXGEN…`, `secret-factice-gen…`, `jeton-factice-gen…`, `RESULTAT-OUTIL-SECRET-42` sont des chaînes inventées pour le test.
- **Détection** : versions et dates tirées des registres (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags` pour Hermes Agent). Notes lues dans les `CHANGELOG.md` officiels via `raw.githubusercontent.com` (anthropic, openai-agents) et sur la page des releases GitHub de LangGraph (lue avec WebFetch). L'API GitHub et `github.com` en curl sont refusés dans cette session (HTTP 403) pour LangGraph, MCP Inspector, pydantic-ai et LangChain.
- **Sélection** : `anthropic` 2.20.0 (sujets 1 et 3 : Bedrock, sorties structurées, flux bloqués). `openai-agents` 0.27.0 (sujets 3 et 5 : fuite de données dans les logs, concurrent des agents de code). LangGraph 1.3.3 (sujets 2 et 3 : reprise sur erreur). Claude Code et l'Agent SDK TS n'ont rien publié depuis les versions testées hier.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions (dernières lignes : anthropic 2.18.0, openai-agents 0.26.0, LangGraph 1.3.0).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-13/`](scripts-2026-12-13/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-13/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-13/<élément>/scripts/`, puis crée `logs/`.
- **Durée** : installations lancées à 02:11:27 UTC, derniers tests vers 02:19 UTC (`date -u` sur la machine ; horloge NON VÉRIFIÉE face à une horloge externe). Le test de flux muet dure 5 à 7 min par construction ; tout reste sous 10 min par test et 45 min au total.

---

## Tests

### 1. SDK Python `anthropic` 2.20.0 : signature Bedrock cohérente, `parsed_output` falsy, délai des flux muets

- **Sujet** : 1 (API Claude, Managed Agents via Bedrock) et 3 (reprise sur erreur). **Ce que ça change pour moi** : si j'appelle Claude via Bedrock avec un rôle assumé à courte durée, passer en ≥ 2.19.0 supprime des 403 intermittents. Un flux bloqué échoue en 5 min au lieu de 10, ce qui raccourcit la détection d'une veille ou d'un agent figé. **Effort** : ~5 min (montée de version) ; ~15 min pour relire le code qui testait `if msg.parsed_output:`.
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md, sections `2.19.0 (2026-12-09)` et `2.20.0 (2026-12-10)`. Dates vérifiées sur PyPI : 2.19.0 publiée le 2026-12-09T18:49:56Z, 2.20.0 le 2026-12-10T18:10:38Z. Version testée : 2.20.0 (la 2.20.0 n'apporte que des ajouts d'API et de docs ; les correctifs testés viennent de la 2.19.0). Référence A/B : 2.18.0.
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "anthropic[bedrock]==<v>"` pour 2.18.0 et 2.20.0 (botocore 1.44.23 dans les deux). Faux serveur `scripts/mock.py 18995 logs/bedrock_headers.jsonl` : `/v1/messages` renvoie un texte choisi par le nom du modèle ; en flux, il envoie `message_start` puis se tait ; `/model/…/invoke` enregistre les en-têtes `Authorization` et `X-Amz-Security-Token`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.19.0) | Étiquette |
|---|---|
| « `AnthropicBedrock`, `AnthropicBedrockMantle` et `AnthropicAWS` could sign a request with an access key, secret key and session token from different renewals » ; corrigé (« sign each request with one snapshot ») | **VÉRIFIÉ** pour `AnthropicBedrock` sync et async (3/3 mélangées → 0/3). `AnthropicBedrockMantle` et `AnthropicAWS` : NON VÉRIFIÉ |
| « AWS refuses with a 403 » | **NON VÉRIFIÉ** (pas de vrai AWS ; seul le mélange des générations est observé) |
| « return an answer that parses to `[]`, `0` or `False` from `parsed_output` instead of `None` » | **VÉRIFIÉ** (`messages.parse`, sync) |
| « a stream that sends nothing for 5 minutes now raises `anthropic.APITimeoutError`. It used to take 10 minutes » | **VÉRIFIÉ** pour 2.20.0 (300,2 s, sync et async). « It used to take 10 minutes » : **NON VÉRIFIÉ** (2.18.0 toujours bloquée à 400 s, arrêtée là) |
| « `DefaultAioHttpClient` is unchanged » ; « Opening the stream still has 10 minutes » | **NON VÉRIFIÉ** (non testés) |

**Quickstart : `parsed_output`, A/B** (journal `logs/parse.log`)

```
$ cd /tmp/veille-work-2026-12-13/anth && env -i HOME=/tmp/veille-work-2026-12-13/anth PATH=/usr/bin:/bin v2.18.0/bin/python -I scripts/parse.py; echo py_exit=$?
[exit=0]
anthropic 2.18.0
m-list   texte='[]'     bloc.parsed_output=[]       message.parsed_output=None
m-zero   texte='0'      bloc.parsed_output=0        message.parsed_output=None
m-false  texte='false'  bloc.parsed_output=False    message.parsed_output=None
m-one    texte='1'      bloc.parsed_output=1        message.parsed_output=1
m-full   texte='[1,2]'  bloc.parsed_output=[1, 2]   message.parsed_output=[1, 2]
py_exit=0

$ cd /tmp/veille-work-2026-12-13/anth && env -i HOME=/tmp/veille-work-2026-12-13/anth PATH=/usr/bin:/bin v2.20.0/bin/python -I scripts/parse.py; echo py_exit=$?
[exit=0]
anthropic 2.20.0
m-list   texte='[]'     bloc.parsed_output=[]       message.parsed_output=[]
m-zero   texte='0'      bloc.parsed_output=0        message.parsed_output=0
m-false  texte='false'  bloc.parsed_output=False    message.parsed_output=False
m-one    texte='1'      bloc.parsed_output=1        message.parsed_output=1
m-full   texte='[1,2]'  bloc.parsed_output=[1, 2]   message.parsed_output=[1, 2]
py_exit=0
```

**Cas d'usage : identifiants AWS renouvelés, A/B** (journal `logs/bedrock.log`). Le profil `veille` de `awshome/config` utilise `credential_process = scripts/creds.sh awshome/gen.txt`. Chaque appel du script rend une nouvelle génération d'identifiants valables 900 s, comme le rôle assumé décrit dans le changelog. botocore les renouvelle donc à chaque lecture. `scripts/check_hdr.py` compare la génération de l'`AccessKeyId` de `Authorization` et celle du jeton de session. Sortie de la 1re et de la 3e commande ; les runs async donnent les mêmes chiffres (2.18.0 : 13 générations, 3 mélangées ; 2.20.0 : 4 générations, 3 cohérentes).

```
$ cd /tmp/veille-work-2026-12-13/anth && rm -f logs/bedrock_headers.jsonl awshome/gen.txt && env -i HOME=/tmp/veille-work-2026-12-13/anth/awshome PATH=/usr/bin:/bin AWS_CONFIG_FILE=/tmp/veille-work-2026-12-13/anth/awshome/config AWS_SHARED_CREDENTIALS_FILE=/dev/null v2.18.0/bin/python -I scripts/bedrock.py 3 sync; echo py_exit=$?; echo generations_emises=$(cat awshome/gen.txt); python3 -I scripts/check_hdr.py logs/bedrock_headers.jsonl
[exit=0]
anthropic 2.18.0 sync
3 requêtes OK
py_exit=0
generations_emises=13
AccessKeyId gen005  jeton gen003  MÉLANGÉ
AccessKeyId gen009  jeton gen007  MÉLANGÉ
AccessKeyId gen013  jeton gen011  MÉLANGÉ
cohérentes=0 mélangées=3

$ cd /tmp/veille-work-2026-12-13/anth && rm -f logs/bedrock_headers.jsonl awshome/gen.txt && env -i HOME=/tmp/veille-work-2026-12-13/anth/awshome PATH=/usr/bin:/bin AWS_CONFIG_FILE=/tmp/veille-work-2026-12-13/anth/awshome/config AWS_SHARED_CREDENTIALS_FILE=/dev/null v2.20.0/bin/python -I scripts/bedrock.py 3 sync; echo py_exit=$?; echo generations_emises=$(cat awshome/gen.txt); python3 -I scripts/check_hdr.py logs/bedrock_headers.jsonl
[exit=0]
anthropic 2.20.0 sync
3 requêtes OK
py_exit=0
generations_emises=4
AccessKeyId gen002  jeton gen002  cohérent
AccessKeyId gen003  jeton gen003  cohérent
AccessKeyId gen004  jeton gen004  cohérent
cohérentes=3 mélangées=0
```

**Cas limite : flux muet après `message_start`, A/B** (sorties `logs/idle_<v>.out`). Lancées en tâche de fond avec un plafond `timeout 400`, sans `timeout` côté client, `max_retries=0`. Ces commandes n'ont pas été passées par `run` : la ligne `timeout_exit` donne le code de sortie de `timeout` (124 = processus tué au bout de 400 s).

```
$ cd /tmp/veille-work-2026-12-13/anth && env -i HOME=/tmp/veille-work-2026-12-13/anth PATH=/usr/bin:/bin timeout 400 v2.18.0/bin/python -I scripts/stream_idle.py 18995 sync > logs/idle_2.18.0.out 2>&1; echo "timeout_exit=$?" >> logs/idle_2.18.0.out
anthropic 2.18.0 sync
    0.1s événement message_start
timeout_exit=124

$ cd /tmp/veille-work-2026-12-13/anth && env -i HOME=/tmp/veille-work-2026-12-13/anth PATH=/usr/bin:/bin timeout 400 v2.20.0/bin/python -I scripts/stream_idle.py 18995 sync > logs/idle_2.20.0.out 2>&1; echo "timeout_exit=$?" >> logs/idle_2.20.0.out
anthropic 2.20.0 sync
    0.1s événement message_start
  300.2s exception anthropic.APITimeoutError: Request to 127.0.0.1:18995 timed out after 300s
timeout_exit=0

$ cd /tmp/veille-work-2026-12-13/anth && env -i HOME=/tmp/veille-work-2026-12-13/anth PATH=/usr/bin:/bin timeout 400 v2.20.0/bin/python -I scripts/stream_idle.py 18995 async > logs/idle_2.20.0_async.out 2>&1; echo "timeout_exit=$?" >> logs/idle_2.20.0_async.out
anthropic 2.20.0 async
    0.1s événement message_start
  300.2s exception anthropic.APITimeoutError: Request to 127.0.0.1:18995 timed out after 300s
timeout_exit=0
```

Lecture : en 2.20.0, `APITimeoutError` arrive à 300,2 s, en sync comme en async (client httpx par défaut). En 2.18.0, rien n'est levé en 400 s. Le délai de 10 min de la 2.18.0 n'est pas mesuré : le test a été arrêté à 400 s pour rester sous la limite de 10 min.

**Verdict : PASS.** Les correctifs Bedrock et `parsed_output` sont observés en A/B ; le flux muet coupé à 300 s est observé en sync et en async.

### 2. `openai-agents` 0.27.0 : données d'outil masquées dans les logs, contrôles échappés dans `RunErrorDetails`

- **Sujet** : 3 (harnais : observabilité sans fuite) et 5 (concurrent des agents de code). **Ce que ça change pour moi** : avec `OPENAI_AGENTS_DONT_LOG_TOOL_DATA=1`, les logs DEBUG du modèle Chat Completions ne recopient plus les sorties d'outils. Mais ils masquent alors aussi la question et la réponse du modèle, même si `DONT_LOG_MODEL_DATA=0`. **Effort** : ~10 min (montée de version, relecture des réglages de logs).
- **Source** : https://github.com/openai/openai-agents-python/blob/main/CHANGELOG.md, section `0.27.0 (2026-12-09)` : « redact mixed provider payloads and handled tool failures in SDK logs (#6605) » ; « escape terminal control characters in run error details (#6395) ». Date vérifiée sur PyPI : 0.27.0 publiée le 2026-12-09T18:31:07Z. Référence A/B : 0.26.2 (dernière avant 0.27.0 d'après le lien de comparaison du changelog).
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "openai-agents==<v>"` (openai 3.68.0 dans les deux). Faux serveur Chat Completions `scripts/mock_cc.py 18996` : le modèle `m-tool` appelle l'outil `lookup` puis répond « réponse finale » ; `m-ansi` répond un texte avec ESC, BEL et C1 ; `m-loop` appelle l'outil sans fin. Tracing désactivé (`set_tracing_disabled(True)`).

| Affirmation (changelog 0.27.0) | Étiquette |
|---|---|
| « redact mixed provider payloads … in SDK logs » | **VÉRIFIÉ** pour `OpenAIChatCompletionsModel` (non streamé) : données d'outil 3 → 0 apparitions. Modèle Responses et streaming : NON VÉRIFIÉ |
| « redact … handled tool failures in SDK logs » | **NON VÉRIFIÉ** (pas d'outil en échec dans le test) |
| « escape terminal control characters in run error details » | **VÉRIFIÉ** : 4 → 0 contrôles bruts dans `str(run_data)` |

**Quickstart : logs DEBUG, A/B** (journal `logs/logs.log`). Le logger `openai.agents` est capturé au niveau DEBUG. Sortie de la commande 0.26.2 puis 0.27.0 avec `MODEL_DATA=0` et `TOOL_DATA=1` :

```
$ cd /tmp/veille-work-2026-12-13/oa && env -i HOME=/tmp/veille-work-2026-12-13/oa PATH=/usr/bin:/bin OPENAI_AGENTS_DONT_LOG_MODEL_DATA=0 OPENAI_AGENTS_DONT_LOG_TOOL_DATA=1 v0.26.2/bin/python -I scripts/logs_test.py; echo py_exit=$?
[exit=0]
openai-agents 0.26.2 MODEL_DATA flag= 0 TOOL_DATA flag= 1
sortie finale: réponse finale
  RESULTAT-OUTIL-SECRET-42   apparitions dans les logs DEBUG = 1
  ARG-OUTIL-7                apparitions dans les logs DEBUG = 2
  question-utilisateur-9     apparitions dans les logs DEBUG = 2
  réponse finale             apparitions dans les logs DEBUG = 1
  lignes 'Calling LLM' sans données = 0 ; 'LLM resp:' = 2
py_exit=0

$ cd /tmp/veille-work-2026-12-13/oa && env -i HOME=/tmp/veille-work-2026-12-13/oa PATH=/usr/bin:/bin OPENAI_AGENTS_DONT_LOG_MODEL_DATA=0 OPENAI_AGENTS_DONT_LOG_TOOL_DATA=1 v0.27.0/bin/python -I scripts/logs_test.py; echo py_exit=$?
[exit=0]
openai-agents 0.27.0 MODEL_DATA flag= 0 TOOL_DATA flag= 1
sortie finale: réponse finale
  RESULTAT-OUTIL-SECRET-42   apparitions dans les logs DEBUG = 0
  ARG-OUTIL-7                apparitions dans les logs DEBUG = 0
  question-utilisateur-9     apparitions dans les logs DEBUG = 0
  réponse finale             apparitions dans les logs DEBUG = 0
  lignes 'Calling LLM' sans données = 2 ; 'LLM resp:' = 0
py_exit=0
```

Témoins (même journal, `py_exit=0` partout, chiffres identiques dans les deux versions) :
- `MODEL_DATA=0 TOOL_DATA=0` : sortie d'outil 2, arguments 4, question 2, réponse 1. Tout est journalisé, comme attendu.
- `MODEL_DATA=1 TOOL_DATA=0` : sortie d'outil 1, arguments 2, question 0, réponse 0. Seuls les logs propres à l'outil restent, comme attendu.

**Cas limite : caractères de contrôle, A/B** (journal `logs/ansi.log`). Un nom d'agent contient `ESC ] 0;…BEL`, `ESC [2J` et le C1 `U+009B`.

```
$ cd /tmp/veille-work-2026-12-13/oa && env -i HOME=/tmp/veille-work-2026-12-13/oa PATH=/usr/bin:/bin v0.26.2/bin/python -I scripts/ansi_test.py; echo py_exit=$?
[exit=0]
openai-agents 0.26.2
1) sortie finale à contrôles : bruts dans final_output = 6 ; dans str(RunResult) = 0
2) nom d'agent à contrôles, str(RunResult) : bruts = 0
    '- Last agent: Agent(name="agent\\x1b]0;titre-pirate\\x07\\x1b[2J\\x9b31m", ...)'
3) MaxTurnsExceeded, str(e.run_data) : bruts = 4
    '- Last agent: Agent(name="agent\x1b]0;titre-pirate\x07\x1b[2J\x9b31m", ...)'
   str(e) : 'Max turns (1) exceeded' bruts = 0
py_exit=0

$ cd /tmp/veille-work-2026-12-13/oa && env -i HOME=/tmp/veille-work-2026-12-13/oa PATH=/usr/bin:/bin v0.27.0/bin/python -I scripts/ansi_test.py; echo py_exit=$?
[exit=0]
openai-agents 0.27.0
1) sortie finale à contrôles : bruts dans final_output = 6 ; dans str(RunResult) = 0
2) nom d'agent à contrôles, str(RunResult) : bruts = 0
    '- Last agent: Agent(name="agent\\x1b]0;titre-pirate\\x07\\x1b[2J\\x9b31m", ...)'
3) MaxTurnsExceeded, str(e.run_data) : bruts = 0
    '- Last agent: Agent(name="agent\\x1b]0;titre-pirate\\x07\\x1b[2J\\x9b31m", ...)'
   str(e) : 'Max turns (1) exceeded' bruts = 0
py_exit=0
```

Lecture : `str(RunResult)` échappait déjà en 0.26.2 (lignes 1 et 2). Seul `RunErrorDetails` change (ligne 3). `final_output` lui-même garde ses 6 contrôles bruts dans les deux versions : l'afficher directement reste risqué.

**Verdict : PASS.** Les deux correctifs testés sont observés en A/B ; effet de bord : `TOOL_DATA=1` coupe aussi les logs de données du modèle.

### 3. LangGraph 1.3.3 : un run s'arrête dès qu'une sauvegarde de checkpoint échoue

- **Sujet** : 2 (LangGraph) et 3 (reprise sur erreur). **Ce que ça change pour moi** : si le checkpointer tombe (base pleine, réseau), le graphe ne continue plus à exécuter des nœuds à effets de bord qui ne seraient jamais enregistrés. En reprise, on ne rejoue plus 5 nœuds déjà exécutés. **Effort** : ~5 min (montée de version) ; ~30 min pour vérifier qu'un nœud n'attend pas la fin du run pour signaler l'erreur.
- **Source** : https://github.com/langchain-ai/langgraph/releases (release `langgraph==1.3.3`, « 12 Dec ») : « fix(langgraph): stop an async run once one of its saves has failed (#10139) ». Date vérifiée sur PyPI : 1.3.3 publiée le 2026-12-12T00:30:12Z. Référence A/B : 1.3.2 (PyPI : 2026-12-10T17:47:57Z). Code lu : `pregel/_loop.py` 1.3.3 ajoute `_put_checkpoint_error`, levée par `tick` avant l'étape suivante.
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "langgraph==<v>"` (langgraph-checkpoint 4.3.2 dans les deux). `scripts/savefail.py <async|sync> <durability>` : chaîne de 6 nœuds (50 ms chacun, effet de bord = ajout à une liste) ; un `InMemorySaver` dont le 2e `put`/`aput` lève `RuntimeError("disque plein (simulé)")`.

| Affirmation | Étiquette |
|---|---|
| « stop an async run once one of its saves has failed » | **VÉRIFIÉ** : `ainvoke`, `durability="async"` : 6 nœuds → 1 nœud exécuté |
| (non annoncé) même comportement en `invoke` sync | Observé : 6 → 0 nœud |

**A/B** (journal `logs/savefail.log` ; 6 commandes, sortie complète des 2 principales) :

```
$ cd /tmp/veille-work-2026-12-13/lg && env -i HOME=/tmp/veille-work-2026-12-13/lg PATH=/usr/bin:/bin timeout 120 v1.3.2/bin/python -I scripts/savefail.py async async; echo py_exit=$?
[exit=0]
langgraph 1.3.2 async durability=async
exception: RuntimeError disque plein (simulé)
nœuds exécutés (effets de bord): [1, 2, 3, 4, 5, 6] ; appels put/aput: 2
py_exit=0

$ cd /tmp/veille-work-2026-12-13/lg && env -i HOME=/tmp/veille-work-2026-12-13/lg PATH=/usr/bin:/bin timeout 120 v1.3.3/bin/python -I scripts/savefail.py async async; echo py_exit=$?
[exit=0]
langgraph 1.3.3 async durability=async
exception: RuntimeError disque plein (simulé)
nœuds exécutés (effets de bord): [1] ; appels put/aput: 2
py_exit=0
```

Autres cas du même journal (`[exit=0]`, `py_exit=0`, `exception: RuntimeError disque plein (simulé)` partout) :

| Cas | 1.3.2 : nœuds exécutés | 1.3.3 : nœuds exécutés |
|---|---|---|
| `async`, `durability="sync"` (témoin) | `[]` | `[]` |
| `sync` (`invoke`), `durability="async"` | `[1, 2, 3, 4, 5, 6]` | `[]` |

**Verdict : PASS.** L'arrêt annoncé est observé en async ; la 1.3.3 arrête aussi le run sync (non annoncé), et l'erreur levée reste la même.

---

## Radar (NON TESTÉ)

| Élément | Version | Date (registre) | Pourquoi pas testé | Source |
|---|---|---|---|---|
| MCP Inspector | 2.19.0 | 2026-12-11T10:09:59Z (npm) | NON TESTÉ : notes de version inaccessibles (GitHub 403), pas de `CHANGELOG.md` dans le paquet | https://www.npmjs.com/package/@modelcontextprotocol/inspector |
| Codex CLI | 0.177.4 | 2026-12-12T22:05:14Z (npm) | NON TESTÉ : notes seulement sur la page des releases GitHub, inaccessible | https://github.com/openai/codex/releases |
| Claude Agent SDK Python | 0.2.193 | 2026-12-11T20:40:19Z (PyPI) | NON TESTÉ : `CHANGELOG.md` de `main` arrêté à 0.2.178 ; contenu NON VÉRIFIÉ | https://pypi.org/project/claude-agent-sdk/ |
| pydantic-ai | 2.81.0 | 2026-12-11T20:50:36Z (PyPI) | NON TESTÉ : `CHANGELOG.md` introuvable (404), releases GitHub inaccessibles | https://pypi.org/project/pydantic-ai/ |
| langchain-anthropic | 1.9.1 | 2026-12-11T23:07:43Z (PyPI) | NON TESTÉ : notes inaccessibles (GitHub 403) | https://pypi.org/project/langchain-anthropic/ |

Également lu dans la release LangGraph 1.3.3, NON TESTÉ : « deprecate v3 event streaming (#10137) ». Si un projet utilise le flux d'événements v3, prévoir la migration.

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence.
- **Pas de vrai fournisseur** : Anthropic, Bedrock et OpenAI sont simulés par des serveurs locaux. Le 403 d'AWS et le comportement d'un vrai flux ne sont pas vérifiés.
- **Non testés** : `AnthropicBedrockMantle` et `AnthropicAWS` ; `DefaultAioHttpClient` ; le délai d'ouverture d'un flux ; le modèle Responses et le streaming d'`openai-agents` ; les échecs d'outils dans les logs ; la reprise d'un thread LangGraph après l'échec de sauvegarde.
- **Incident** : la 1re version de `ansi_test.py` appelait `asyncio.run` deux fois avec le même client et a planté (`RuntimeError: Event loop is closed`, `[exit=0]` mais trace Python). Bug de mon script, corrigé ; le journal `logs/ansi.log` a été vidé avant la 2e série. Les 3 `ConnectionResetError` dans `logs/mock_cc.log` viennent de ce premier essai.
- **Accès** : l'API GitHub et `github.com` (curl) renvoient 403 pour la plupart des dépôts tiers ; la page des releases LangGraph a été lue via WebFetch.

## TENTATIVE D'INJECTION

Aucune relevée dans les changelogs, pages et sorties lus.

## Sources

- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — 2.19.0 (2026-12-09), 2.20.0 (2026-12-10) ; PyPI https://pypi.org/project/anthropic/2.20.0/ (2026-12-10T18:10:38Z), https://pypi.org/project/anthropic/2.19.0/ (2026-12-09T18:49:56Z)
- https://github.com/openai/openai-agents-python/blob/main/CHANGELOG.md — 0.27.0 (2026-12-09) ; PyPI https://pypi.org/project/openai-agents/0.27.0/ (2026-12-09T18:31:07Z)
- https://github.com/langchain-ai/langgraph/releases — langgraph==1.3.3 (« 12 Dec ») ; PyPI https://pypi.org/project/langgraph/1.3.3/ (2026-12-12T00:30:12Z)
- https://www.npmjs.com/package/@modelcontextprotocol/inspector — 2.19.0 (2026-12-11T10:09:59Z)
- https://www.npmjs.com/package/@openai/codex — 0.177.4 (2026-12-12T22:05:14Z)
- https://pypi.org/project/claude-agent-sdk/0.2.193/ (2026-12-11T20:40:19Z)
- https://pypi.org/project/pydantic-ai/2.81.0/ (2026-12-11T20:50:36Z)
- https://pypi.org/project/langchain-anthropic/1.9.1/ (2026-12-11T23:07:43Z)
- https://www.npmjs.com/package/@anthropic-ai/claude-code — dernière version 2.1.346 (2026-12-11T18:45:41Z), déjà testée
- https://github.com/NousResearch/hermes-agent — dernier tag v0.23.6, déjà testé

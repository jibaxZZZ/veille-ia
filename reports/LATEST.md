# Veille IA — 2026-12-22

## TL;DR

- **Run du 2026-12-22** (fenêtre du 2026-12-15 au 2026-12-22) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Fait marquant : **Opus 5.6 et Sonnet 5.6** sortent, et deviennent les modèles par défaut de Claude Code 2.1.354.
- **Claude Code 2.1.354 : PASS (A/B 2.1.353).** Sans réglage, `-p` envoie `claude-opus-5-6` (avant `claude-opus-5-5`), `--model sonnet` → `claude-sonnet-5-6`. `ANTHROPIC_DEFAULT_OPUS_MODEL` ramène bien à 5.5. Le coût que le CLI calcule pour 5.6 est le même que pour 5.5 (24 $ / 12 $ pour 1 M jetons en entrée + 1 M en sortie). Correctif `grep -vE` VÉRIFIÉ. Le correctif `--json-schema` + filtre n'a pas été reproduit.
- **anthropic SDK Python 2.24.0 : PASS (A/B 2.23.0).** Il ajoute `schema_enforcement_failed` et les modèles 5.6 aux types. Le tool runner s'arrête sans lancer l'outil, comme en 2.23.0. ⚠ `messages.parse()` **rend quand même `parsed_output`** quand le JSON passe, malgré la consigne « Discard the response » : c'est à mon code de tester `stop_reason`.
- **openai-agents 0.29.0 : PASS (A/B 0.28.0).** `apply_diff` garde les fins de ligne mixtes (avant, tout passait en CRLF). Le refus des ancres ambiguës n'a pas pu être déclenché : dans 4 cas ambigus, le 1er bloc est modifié sans erreur dans les deux versions (NON VÉRIFIÉ).
- Aucune tentative d'injection. Tous les appels de modèle visaient un faux serveur local : aucun appel réel consommé. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-22/<élément>/` (`cc`, `py`, `oa`). Commandes lancées via `bin/run <journal> "<commande>"` (même wrapper qu'aux runs précédents). Il consigne la commande, `[exit=…]` (code de sortie de toute la ligne shell, donc du dernier élément d'un tube) et la sortie tronquée à 40 lignes. Dans les scripts `case.sh`, `cli_exit` / `py_exit` donnent le code du programme testé lui-même.
- **Machine** : Linux x86_64, Python 3.13.18, Node 22.24.0 (`/opt/node22/bin`). Un dossier npm ou un venv par version. Pas de GPU.
- **Pas d'appel réel** : Claude Code tourne sous `env -i` avec `ANTHROPIC_BASE_URL=http://127.0.0.1:18990`, la fausse clé `fausse-cle-test` et `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`. Chaque cas montre ses requêtes dans le journal du faux serveur. Le SDK Python vise `http://127.0.0.1:18991`. Le test `apply_diff` ne fait aucun appel réseau.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de `https://pypi.org/pypi/<paquet>/json`. Les notes viennent des `CHANGELOG.md` officiels (raw.githubusercontent.com) : l'API GitHub `releases` de ces dépôts est refusée à cette session (HTTP 403, dépôt hors périmètre).
- **Sélection** : (1) Claude Code 2.1.354, sujets 1 et 5 : nouveaux modèles par défaut, donc une décision de coût et de modèle. (2) anthropic 2.24.0, sujets 3 et 5 : nouveau `stop_reason` qui touche la reprise sur erreur d'un harnais. (3) openai-agents 0.29.0, sujet 3 : `apply_diff` est l'outil d'édition de fichiers d'un agent de code. L'annulation coopérative (#6778) de cette version aurait été plus centrale, mais je n'ai trouvé ni API publique ni doc pour la tester en moins de 10 min (code interne `run_internal/run_cancellation.py`). J'ai donc pris les 2 correctifs `apply-diff` (#6889, #6861).
- **B5** : la dernière ligne de `tested.md` pour chaque élément porte claude-code 2.1.353, anthropic 2.23.0 et openai-agents 0.28.0. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-22/`](scripts-2026-12-22/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-22/bin/` et les scripts dans `/tmp/veille-work-2026-12-22/<élément>/scripts/`, créer `logs/`, installer les versions indiquées, puis lancer les commandes ci-dessous depuis `/tmp/veille-work-2026-12-22/<élément>/`.
- **Durée** : chaque commande a pris moins de 15 s, et l'ensemble des tests environ 30 min. Aucun test n'a approché la limite de 10 min.

---

## Tests

### 1. Claude Code 2.1.354 (A/B 2.1.353) : modèles 5.6 par défaut, `--json-schema` + filtre, `grep -vE`

- **Sujets** : 1 et 5. **Ce que ça change pour moi** : mes tâches `claude -p` sans `--model` passent sur Opus 5.6 dès la mise à jour, au même coût affiché que 5.5. Pour rester sur 5.5, il faut `ANTHROPIC_DEFAULT_OPUS_MODEL=claude-opus-5-5` (VÉRIFIÉ). **Effort** : 5 min pour épingler le modèle dans les tâches planifiées, ou rien si 5.6 convient.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (section 2.1.354). Dates npm : 2.1.354 **2026-12-21T18:16:34Z**, 2.1.353 2026-12-18T17:37:34Z.
- **Prérequis** : `npm i @anthropic-ai/claude-code@2.1.353` dans `v2.1.353/` et `@2.1.354` dans `v2.1.354/`. Les deux `claude --version` répondent `2.1.353 (Claude Code)` et `2.1.354 (Claude Code)`.
- **Montage** : `scripts/case.sh <version> <args>` lance `mock_api.py`, un faux `/v1/messages` en SSE. Il consigne le modèle demandé, l'effort, le nombre d'outils, la présence de `StructuredOutput` et le dernier `tool_result`. Le CLI tourne dans un HOME et un projet jetables (`f.txt` de test). `resume.py` réduit le JSON de sortie aux clés utiles. `MOCKMODE` : `text` (réponse texte), `refusal` (texte + `stop_reason: "refusal"`), `so` (appel `StructuredOutput {"ok": true}`), `bash` (appel Bash `MOCKCMD`). `MOCKIN` / `MOCKOUT` fixent les jetons annoncés.

**Affirmations du changelog et résultat**

| Affirmation | Étiquette |
|---|---|
| « Added Claude Opus 5.6 (`claude-opus-5-6`), now the default Opus model on most plans and providers » | **VÉRIFIÉ** (clé API, 1re partie) : sans `--model`, 2.1.353 envoie `claude-opus-5-5`, 2.1.354 envoie `claude-opus-5-6`. Même chose avec `--model opus` |
| « Added Claude Sonnet 5.6 … now the default Sonnet model » | **VÉRIFIÉ** : `--model sonnet` → `claude-sonnet-5-5` en 2.1.353, `claude-sonnet-5-6` en 2.1.354 |
| « $4/$20 per Mtok » (Opus 5.6), « $2/$10 » (Sonnet 5.6) | **VÉRIFIÉ** dans le calcul du CLI : 1 M jetons en entrée + 1 M en sortie → `total_cost_usd` 24 (Opus) et 12 (Sonnet). Le CLI calcule **les mêmes montants pour 5.5**. Tarif réel facturé : NON VÉRIFIÉ |
| « to stay on Opus 5.5, set `ANTHROPIC_DEFAULT_OPUS_MODEL` » | **VÉRIFIÉ** : avec `claude-opus-5-5`, la requête part en `claude-opus-5-5`, avec ou sans `--model opus` |
| « Changed effort to start at medium on Opus 5.6 and Sonnet 5.6 » | **VÉRIFIÉ** (cas sans réglage) : `output_config` = `{"effort": "medium"}` dans les deux versions. Le report d'un effort enregistré pour 5.5 n'a pas été testé (NON VÉRIFIÉ) |
| « Fixed `claude -p --json-schema` … reporting success when the content filter stopped the reply (regression in 2.1.353) » | **NON VÉRIFIÉ** (non reproduit) : avec `stop_reason: "refusal"`, les deux versions rendent `is_error: true`, `terminal_reason: "api_error"` et `cli_exit=1`, après 2 requêtes. Le filtre réel stoppe peut-être autrement que mon faux serveur |
| « Fixed `grep` in the Bash tool hiding lines or keeping blank ones with filters such as `grep -vE '(^#|^\s*$)'` » | **VÉRIFIÉ** : en 2.1.353, l'outil renvoie `ligne-A\n\nligne-B\nligne-C` (une ligne vide gardée). En 2.1.354, il renvoie `ligne-A\nligne-B\nligne-C`, comme bash lancé directement |

**Commandes et sorties** (`logs/cc.log`, extraits verbatim). Ma première relance du cas `--json-schema` a échoué à cause d'un bug de **mon** faux serveur (`MOCKIN` vide → `ValueError` → `ECONNRESET`, `cli_exit=1` dans les deux versions). Je l'ai corrigé (`or 10`) puis relancé. L'échec est noté dans le journal et n'est pas compté comme un résultat.

```
$ scripts/case.sh 2.1.353 -p bonjour --output-format json
[exit=0]
{"duration_api_ms":10,"stop_reason":"end_turn",…  (sortie coupée à 400 car. par la 1re version du script)
cli_exit=0
--- requetes faux serveur:
POST n=1 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''

$ scripts/case.sh 2.1.354 -p bonjour --output-format json
[exit=0]
…
cli_exit=0
--- requetes faux serveur:
POST n=1 model=claude-opus-5-6 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''

$ scripts/case.sh 2.1.354 -p bonjour --output-format json --model sonnet
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "end_turn", "terminal_reason": "completed", "result": "FIN-DU-MOCK", "modelUsage": ["claude-sonnet-5-6"]}
cli_exit=0
--- requetes faux serveur:
POST n=1 model=claude-sonnet-5-6 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''

$ XENV='ANTHROPIC_DEFAULT_OPUS_MODEL=claude-opus-5-5' scripts/case.sh 2.1.354 -p bonjour --output-format json --model opus
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "end_turn", "terminal_reason": "completed", "result": "FIN-DU-MOCK", "modelUsage": ["claude-opus-5-5"]}
cli_exit=0
--- requetes faux serveur:
POST n=1 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''
```

En 2.1.353, `--model sonnet` donne `claude-sonnet-5-5` et `--model opus` donne `claude-opus-5-5`. Sans `--model`, avec la variable, 2.1.354 donne `claude-opus-5-5` (`logs/cc.log`).

```
$ MOCKIN=1000000 MOCKOUT=1000000 scripts/case.sh 2.1.353 -p bonjour --output-format json --model opus 2>&1 | grep -E 'total_cost|model='
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "end_turn", "terminal_reason": "completed", "result": "FIN-DU-MOCK", "total_cost_usd": 24, "modelUsage": ["claude-opus-5-5"]}
POST n=1 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''

$ MOCKIN=1000000 MOCKOUT=1000000 scripts/case.sh 2.1.354 -p bonjour --output-format json --model opus 2>&1 | grep -E 'total_cost|model='
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "end_turn", "terminal_reason": "completed", "result": "FIN-DU-MOCK", "total_cost_usd": 24, "modelUsage": ["claude-opus-5-6"]}
POST n=1 model=claude-opus-5-6 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''

$ MOCKIN=1000000 MOCKOUT=1000000 scripts/case.sh 2.1.354 -p bonjour --output-format json --model sonnet 2>&1 | grep -E 'total_cost|model='
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "end_turn", "terminal_reason": "completed", "result": "FIN-DU-MOCK", "total_cost_usd": 12, "modelUsage": ["claude-sonnet-5-6"]}
POST n=1 model=claude-sonnet-5-6 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''
```

En 2.1.353, `--model sonnet` donne `total_cost_usd: 12` (`logs/cc.log`).

```
$ MOCKMODE=refusal scripts/case.sh 2.1.353 -p bonjour --output-format json --json-schema '{"type":"object","properties":{"ok":{"type":"boolean"}},"required":["ok"]}'
[exit=0]
{"type": "result", "subtype": "success", "is_error": true, "stop_reason": "refusal", "terminal_reason": "api_error", "result": "API Error: Opus 5.5's safeguards flagged this message (https://www.anthropic.com/legal/aup). This sometimes happens with safe, normal conversations. Claude Code can't respond to this message with Opus 5.5.\n\nTry rephrasing the request in a new session or change your model.\n\nLearn more: https://support.claude.com/en/articles/8106465\n\nMessage ID: msg_m2", "total_cost_usd": 0.0002, "modelUsage": ["claude-opus-5-5"]}
cli_exit=1
--- requetes faux serveur:
POST n=1 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=13 StructuredOutput=True tool_results=0 dernier_tool_result=''
POST n=2 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=13 StructuredOutput=True tool_results=0 dernier_tool_result=''

$ MOCKMODE=refusal scripts/case.sh 2.1.354 -p bonjour --output-format json --json-schema '{"type":"object","properties":{"ok":{"type":"boolean"}},"required":["ok"]}'
[exit=0]
{"type": "result", "subtype": "success", "is_error": true, "stop_reason": "refusal", "terminal_reason": "api_error", "result": "API Error: Opus 5.6's safeguards flagged this message (…même texte…) Message ID: msg_m2", "total_cost_usd": 0.0002, "modelUsage": ["claude-opus-5-6"]}
cli_exit=1
--- requetes faux serveur:
POST n=1 model=claude-opus-5-6 effort={"effort": "medium"} nb_outils=13 StructuredOutput=True tool_results=0 dernier_tool_result=''
POST n=2 model=claude-opus-5-6 effort={"effort": "medium"} nb_outils=13 StructuredOutput=True tool_results=0 dernier_tool_result=''

$ MOCKMODE=so scripts/case.sh 2.1.354 -p bonjour --output-format json --json-schema '{"type":"object","properties":{"ok":{"type":"boolean"}},"required":["ok"]}'
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "tool_use", "terminal_reason": "completed", "result": "{\"ok\":true}", "structured_output": {"ok": true}, "total_cost_usd": 0.0001, "modelUsage": ["claude-opus-5-6"]}
cli_exit=0
```

Le cas `so` donne la même sortie en 2.1.353, avec `claude-opus-5-5`. À noter dans les deux versions : un refus donne `subtype: "success"` avec `is_error: true`. Un script qui ne lit que `subtype` le prend pour un succès.

```
$ MOCKMODE=bash MOCKCMD="grep -vE '(^#|^\s*$)' f.txt" scripts/case.sh 2.1.353 -p bonjour --output-format json --allowedTools Bash
[exit=0]
{"type": "result", "subtype": "success", "is_error": false, "stop_reason": "end_turn", "terminal_reason": "completed", "result": "FIN-DU-MOCK", "total_cost_usd": 0.0002, "modelUsage": ["claude-opus-5-5"]}
cli_exit=0
--- requetes faux serveur:
POST n=1 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=0 dernier_tool_result=''
POST n=2 model=claude-opus-5-5 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=1 dernier_tool_result='ligne-A\n\nligne-B\nligne-C'

$ MOCKMODE=bash MOCKCMD="grep -vE '(^#|^\s*$)' f.txt" scripts/case.sh 2.1.354 -p bonjour --output-format json --allowedTools Bash
[exit=0]
…
POST n=2 model=claude-opus-5-6 effort={"effort": "medium"} nb_outils=12 StructuredOutput=False tool_results=1 dernier_tool_result='ligne-A\nligne-B\nligne-C'

$ grep -vE '(^#|^\s*$)' f-ref.txt
[exit=0]
ligne-A
ligne-B
ligne-C
```

**Verdict : PASS.** Bascule vers 5.6, retour à 5.5 par variable et correctif `grep` sont conformes, avec A/B. Le correctif `--json-schema` + filtre n'a pas été reproduit et n'est pas compté.

---

### 2. anthropic SDK Python 2.24.0 (A/B 2.23.0) : `schema_enforcement_failed`, modèles 5.6, `display: "titles"`

- **Sujets** : 3 et 5. **Ce que ça change pour moi** : un harnais qui utilise `messages.parse()` doit tester `stop_reason == "schema_enforcement_failed"` lui-même. Le SDK rend `parsed_output` quand le JSON passe, et lève une `ValidationError` générique quand il ne passe pas. **Effort** : ~15 min, une garde par appel structuré.
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md (2.24.0, « add claude-opus-5-6, claude-sonnet-5-6, the schema_enforcement_failed stop reason, and thinking titles (beta) »). Date PyPI : **2026-12-21T19:32:26Z** (2.23.0 : 2026-12-18T18:43:58Z).
- **Prérequis** : `python3 -m venv v2.24.0 && v2.24.0/bin/pip install anthropic==2.24.0`, et pareil pour 2.23.0. Le faux serveur `scripts/mock.py` (JSON, port 18991) rend au 1er appel `MOCKRESP` (`tool` = `tool_use add(2,3)`, `goodjson` = `{"ok": true}`, `badjson` = `{"ok": "pas-un-bool"`) avec `stop_reason = MOCKSTOP` (par défaut `schema_enforcement_failed`), puis `FIN` en `end_turn`. `scripts/t.py` est lancé sous `env -i` avec `python -I`.

| Affirmation (changelog, docstring de `types/message.py`) | Étiquette |
|---|---|
| `schema_enforcement_failed` et `claude-opus-5-6` ajoutés aux types | **VÉRIFIÉ** : `True/True` en 2.24.0, `False/False` en 2.23.0 (`typing.get_args`) |
| « Discard the response, and don't run its tool calls » (tool runner, mapping `"schema_enforcement_failed": "stop"`) | **VÉRIFIÉ** : 1 tour, outil non exécuté (`[]`) en 2.24.0. **Même résultat en 2.23.0** (valeur inconnue → `stop`, code commenté « forward-compatible »). Témoin `tool_use` : outil exécuté `[(2, 3)]`, 2 tours |
| Le SDK écarte la réponse (« Discard the response ») | **CONTREDIT** pour `messages.parse()`, qui n'écarte rien : avec un JSON valide, `parsed_output: ok=True` est rendu alors que `stop_reason: schema_enforcement_failed`. Avec un JSON invalide, c'est une `ValidationError` pydantic, la même qu'en `end_turn`. Identique en 2.23.0. La docstring s'adresse sans doute à l'appelant, mais aucune garde n'est fournie |
| `thinking.display: "titles"` (bêta) | **VÉRIFIÉ** (transmission seulement) : `{"type": "adaptive", "display": "titles"}` arrive tel quel au serveur. **2.23.0 l'envoie aussi**, c'est donc un ajout de type seulement. Le format des titres renvoyés : NON VÉRIFIÉ (pas d'API réelle) |

**Commandes et sorties** (`logs/py.log`, extraits verbatim)

```
$ scripts/case.sh 2.23.0 types
[exit=0]
anthropic 2.23.0 cas types
schema_enforcement_failed dans StopReason: False
claude-opus-5-6 dans Model: False
py_exit=0

$ scripts/case.sh 2.24.0 types
[exit=0]
anthropic 2.24.0 cas types
schema_enforcement_failed dans StopReason: True
claude-opus-5-6 dans Model: True
py_exit=0

$ scripts/case.sh 2.24.0 runner
[exit=0]
anthropic 2.24.0 cas runner
tours: 1 stop_reasons: ['schema_enforcement_failed'] outil exécuté: []
py_exit=0
--- requetes:
POST n=1 model=claude-opus-5-6 thinking=null output_config=null anthropic-beta=message-threads-2026-08-12

$ scripts/case.sh 2.23.0 runner
[exit=0]
anthropic 2.23.0 cas runner
tours: 1 stop_reasons: ['schema_enforcement_failed'] outil exécuté: []
py_exit=0

$ MOCKSTOP=tool_use scripts/case.sh 2.24.0 runner
[exit=0]
anthropic 2.24.0 cas runner
tours: 2 stop_reasons: ['tool_use', 'end_turn'] outil exécuté: [(2, 3)]
py_exit=0

$ MOCKRESP=goodjson scripts/case.sh 2.24.0 parse
[exit=0]
anthropic 2.24.0 cas parse
stop_reason: schema_enforcement_failed parsed_output: ok=True
py_exit=0
POST n=1 model=claude-opus-5-6 thinking=null output_config={"format": {"schema": {"type": "object", "title": "O", "properties": {"ok": {"type": "boolean", "title": "Ok"}}, "additi anthropic-beta=None

$ MOCKRESP=badjson scripts/case.sh 2.24.0 parse
[exit=0]
anthropic 2.24.0 cas parse
EXCEPTION ValidationError 1 validation error for O
  Invalid JSON: EOF while parsing an object at line 1 column 20 [type=json_invalid, input_value='{"ok": "pas-un-bool"', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/json_invalid
py_exit=0

$ MOCKRESP=goodjson MOCKSTOP=end_turn scripts/case.sh 2.23.0 titles
[exit=0]
anthropic 2.23.0 cas titles
stop_reason: end_turn
py_exit=0
POST n=1 model=claude-opus-5-6 thinking={"type": "adaptive", "display": "titles"} output_config=null anthropic-beta=None
```

En 2.23.0, `parse` donne les mêmes sorties (`goodjson` → `parsed_output: ok=True`, `badjson` → même `ValidationError`), et le témoin `MOCKSTOP=tool_use` du runner aussi (`logs/py.log`). `py_exit=0` sur une exception : elle est attrapée et affichée par `t.py`.

**Verdict : PASS.** Les ajouts annoncés sont présents et le runner n'exécute pas l'outil. Le changement réel par rapport à 2.23.0 se limite aux types. Point d'attention : `parse()` ne bloque pas une réponse `schema_enforcement_failed`.

---

### 3. openai-agents 0.29.0 (A/B 0.28.0) : `apply_diff`, fins de ligne mixtes et ancres ambiguës

- **Sujet** : 3 (harnais d'agents de code). **Ce que ça change pour moi** : l'outil d'édition V4A ne réécrit plus tout un fichier CRLF/LF mixte en CRLF, donc moins de diffs parasites. En revanche, un patch ambigu modifie encore la 1re occurrence sans rien dire dans les cas que j'ai essayés. **Effort** : 10 min pour mettre à jour ; garder une revue de diff si j'utilise `apply_patch`.
- **Source** : https://github.com/openai/openai-agents-python/blob/main/CHANGELOG.md (0.29.0 : « apply-diff: preserve mixed line endings in file updates (#6889) », « apply-diff: reject ambiguous matches across repeated anchors (#6861) »). Date PyPI : **2026-12-21T21:17:40Z** (0.28.0 : 2026-12-18T17:10:22Z).
- **Prérequis** : `python3 -m venv v0.29.0 && v0.29.0/bin/pip install openai-agents==0.29.0`, et pareil pour 0.28.0. `scripts/t_diff.py <cas>` appelle `agents.apply_diff.apply_diff(entrée, diff)` et affiche `repr` de l'entrée et de la sortie. Pas de réseau.

| Affirmation | Étiquette |
|---|---|
| « preserve mixed line endings in file updates » | **VÉRIFIÉ** : entrée `l1\r\nl2\nl3\r\nl4\n`, ligne `l2` remplacée. 0.28.0 → `l1\r\nL2\r\nl3\r\nl4\r\n` (tout en CRLF). 0.29.0 → `l1\r\nL2\nl3\r\nl4\n` (fins d'origine gardées) |
| « reject ambiguous matches across repeated anchors » / docstring « A repeated header with equally strong competing context matches can raise `ValueError` » | **NON VÉRIFIÉ** : 4 cas ambigus construits (`ambig`, `ambig2`, `ambig3`). Aucun ne lève d'erreur : les deux versions modifient la 1re occurrence. Le code (`_parse_update_diff`) ne lève que si une ancre a une correspondance concurrente « prior », que je n'ai pas su produire. Témoin `unique` (deux ancres empilées `class B:` + `def run():`) : bon bloc modifié dans les deux versions |

**Commandes et sorties** (`logs/oa.log`, verbatim)

```
$ v0.28.0/bin/python -I scripts/t_diff.py mixed
[exit=0]
openai-agents 0.28.0 cas mixed
entrée : 'l1\r\nl2\nl3\r\nl4\n'
sortie : 'l1\r\nL2\r\nl3\r\nl4\r\n'

$ v0.29.0/bin/python -I scripts/t_diff.py mixed
[exit=0]
openai-agents 0.29.0 cas mixed
entrée : 'l1\r\nl2\nl3\r\nl4\n'
sortie : 'l1\r\nL2\nl3\r\nl4\n'

$ v0.29.0/bin/python -I scripts/t_diff.py ambig
[exit=0]
openai-agents 0.29.0 cas ambig
entrée : 'class A:\n    def run():\n        return 1\nclass B:\n    def run():\n        return 1\n'
sortie : 'class A:\n    def run():\n        return 2\nclass B:\n    def run():\n        return 1\n'

$ v0.29.0/bin/python -I scripts/t_diff.py unique
[exit=0]
openai-agents 0.29.0 cas unique
entrée : 'class A:\n    def run():\n        return 1\nclass B:\n    def run():\n        return 1\n'
sortie : 'class A:\n    def run():\n        return 1\nclass B:\n    def run():\n        return 2\n'

$ v0.29.0/bin/python -I scripts/t_diff.py ambig2
[exit=0]
openai-agents 0.29.0 cas ambig2
entrée : 'x = 0\n# bloc\ny = 1\nz = 9\n# bloc\ny = 1\nz = 9\n'
sortie : 'x = 0\n# bloc\ny = 2\nz = 9\n# bloc\ny = 1\nz = 9\n'

$ v0.29.0/bin/python -I scripts/t_diff.py ambig3
[exit=0]
openai-agents 0.29.0 cas ambig3
entrée : 'class A:\n    def run():\n        return 1\n    def run():\n        return 1\n'
sortie : 'class A:\n    def run():\n        return 2\n    def run():\n        return 1\n'
```

0.28.0 donne exactement les mêmes sorties pour `ambig`, `unique`, `ambig2` et `ambig3` (`logs/oa.log`). Le cas `ambig3` a été ajouté à `t_diff.py` après la 1re série. La copie dans `scripts-2026-12-22/oa/` est la version finale.

**Verdict : PASS.** Le correctif des fins de ligne est conforme (A/B). Le refus des ancres ambiguës n'a pas été déclenché, ce qui laisse NON VÉRIFIÉ, mais aucun comportement annoncé n'a été contredit.

---

## Radar (NON TESTÉ)

| Élément | Version, date (source) | Pourquoi pas testé |
|---|---|---|
| Claude Agent SDK TypeScript | 0.3.354, npm 2026-12-21T18:19:03Z ; https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md | NON TESTÉ. Même lot que le CLI 2.1.354 (parité, sortie structurée + filtre, `outputFormat` avec agent à `tools`). À noter : `persistSession: false` efface maintenant l'`output_file` des tâches de fond à la sortie du processus. Ça touche mes harnais qui lisent ces fichiers après coup. |
| claude-agent-sdk (Python) | 0.2.201, PyPI 2026-12-21T20:18:20Z ; https://github.com/anthropics/claude-agent-sdk-python/blob/main/CHANGELOG.md | NON TESTÉ. Le CHANGELOG de `main` s'arrête à 0.2.194, donc pas de notes officielles trouvées pour 0.2.201. Probablement la mise à jour du CLI embarqué (NON VÉRIFIÉ). |
| langchain-anthropic | 1.9.2, PyPI 2026-12-21T06:51:15Z ; https://pypi.org/project/langchain-anthropic/1.9.2/ | NON TESTÉ, notes de version non lues (quota de 3 tests atteint). |
| deepagents | 0.7.54, PyPI 2026-12-21T07:09:45Z ; https://pypi.org/project/deepagents/0.7.54/ | NON TESTÉ, notes de version non lues (quota de 3 tests atteint). |
| fastmcp | 4.2.11a1, PyPI 2026-12-21T19:26:44Z ; https://pypi.org/project/fastmcp/4.2.11a1/ | NON TESTÉ : pré-version alpha. J'attends la version stable. |

## Limites

- **Pas de GPU** : aucun test de performance. Le sujet 7 (inférence) n'a rien donné de testable cette semaine.
- **Faux serveurs** : tous les tests de modèles passent par des serveurs locaux. Rien ne vérifie donc le comportement réel d'Opus 5.6 ou de Sonnet 5.6 (qualité, refus réels, titres de réflexion), ni le tarif réellement facturé. Le coût cité est celui que le CLI calcule.
- **Claude Code** : seul le fournisseur « clé API 1re partie » a été testé. Abonnement, Enterprise (5.6 désactivés par défaut), Bedrock, Vertex, Foundry et passerelle : NON VÉRIFIÉ. Le correctif `--json-schema` + filtre n'a pas été reproduit, et le vrai signal du filtre de contenu est peut-être différent de `stop_reason: "refusal"`. `sandbox.filesystem.ask`, les transferts de fichiers vers les connecteurs et les correctifs de `-p` avec sous-agents de fond n'ont pas été testés (interactif ou trop long pour la fenêtre).
- **openai-agents** : l'annulation coopérative (#6778) et l'exécuteur A2A n'ont pas été testés (API non trouvée dans le temps imparti, voir Contexte). Le refus des ancres ambiguës n'a pas pu être déclenché.
- **Accès** : l'API GitHub `releases` est refusée pour les dépôts hors périmètre (HTTP 403). Les notes viennent des `CHANGELOG.md` bruts et les dates des registres npm et PyPI.
- **Horloge** : les heures viennent de l'horloge de la machine, NON VÉRIFIÉE face à une source externe.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md : section 2.1.354, lue le 2026-12-22. Date npm `@anthropic-ai/claude-code` 2.1.354 : 2026-12-21T18:16:34Z.
- https://www.npmjs.com/package/@anthropic-ai/claude-code : `npm view … time`, 2.1.353 publié le 2026-12-18T17:37:34Z.
- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md : 2.24.0 (2026-12-21). https://pypi.org/project/anthropic/2.24.0/ : 2026-12-21T19:32:26Z.
- https://github.com/openai/openai-agents-python/blob/main/CHANGELOG.md : 0.29.0 (2026-12-21). https://pypi.org/project/openai-agents/0.29.0/ : 2026-12-21T21:17:40Z.
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md : 0.3.354. npm : 2026-12-21T18:19:03Z.
- https://pypi.org/project/claude-agent-sdk/0.2.201/ : 2026-12-21T20:18:20Z.
- https://pypi.org/project/langchain-anthropic/1.9.2/ : 2026-12-21T06:51:15Z.
- https://pypi.org/project/deepagents/0.7.54/ : 2026-12-21T07:09:45Z.
- https://pypi.org/project/fastmcp/4.2.11a1/ : 2026-12-21T19:26:44Z.

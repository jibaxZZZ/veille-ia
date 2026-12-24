# Veille IA — 2026-12-24

## TL;DR

- **Run du 2026-12-24** (fenêtre du 2026-12-17 au 2026-12-24) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Claude Code 2.1.357 et Agent SDK 0.3.357 n'annoncent que « Bug fixes » ou « parity » : rien à tester.
- **Hermes Agent v1.1.0 : PASS (A/B v1.0.8).** Nouvelles règles `approvals.tools` (allow/ask/deny par outil et par argument) : la règle la plus stricte l'emporte, un destinataire caché derrière un autre (`Bob <bad@…>`, `bad @ x`, liste imbriquée) est bloqué, une config illisible ou un verbe inconnu bloque tout. ⚠ Le nom d'argument est sensible à la casse : `Target` échappe à une règle `target=…`.
- **langchain-anthropic 1.9.3 : PASS (A/B 1.9.2).** `with_structured_output(json_schema)` lit maintenant le **dernier** bloc texte (avant : texte des blocs collé → `OutputParserException`, et rien du tout en streaming). `stop_reason=schema_enforcement_failed` lève désormais une exception (avant : objet rendu comme valide) ; en streaming, l'objet est émis **avant** l'exception.
- **deepagents 0.7.56 : PASS (A/B 0.7.55).** Une skill épinglée (`pinned_skills`) dont la lecture est interdite (`deny` ou `interrupt`) n'est plus injectée dans la conversation. En 0.7.55, son contenu partait au modèle malgré la règle. Le nom et la description de la skill restent visibles dans le prompt système, dans les deux versions.
- Aucune tentative d'injection. Aucun appel de modèle réel : faux serveur local ou modèle factice. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-24/<élément>/` (`hermes`, `lca`, `da`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` (code de sortie de toute la ligne shell, donc du dernier élément d'un tube) et la sortie tronquée à 40 lignes. Dans les scripts, `hermes_exit` / `client_exit` donnent le code du programme testé.
- **Machine** : Linux x86_64, Python 3.13.18, uv 0.11.32. Un venv par version. Pas de GPU.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de `https://pypi.org/pypi/<paquet>/json`. Notes lues dans les CHANGELOG officiels (raw.githubusercontent.com) et les pages de release GitHub (lues avec WebFetch, car l'API GitHub est refusée hors du dépôt de veille).
- **Sélection** : (1) Hermes v1.1.0, sujets 2 et 3 : des règles de permission par outil, c'est un garde-fou que je peux activer tout de suite. (2) langchain-anthropic 1.9.3, sujets 2 et 3 : ça corrige la sortie structurée avec Opus/Sonnet 5.6, les modèles par défaut depuis le 2026-12-22. (3) deepagents 0.7.56, sujet 3 : un correctif de permission qui touche la fuite de contenu vers le modèle. langgraph 1.3.6 est au Radar : son correctif ne concerne que `TranscriptChannel`, que je n'utilise pas.
- **B5** : dans `tested.md`, les dernières versions testées sont hermes-agent v1.0.8, langchain-anthropic 1.9.1 et deepagents 0.7.49. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-24/`](scripts-2026-12-24/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-24/bin/` et les scripts dans `/tmp/veille-work-2026-12-24/<élément>/scripts/`, créer `logs/`, puis installer les versions indiquées. Lancer ensuite les commandes ci-dessous depuis `/tmp/veille-work-2026-12-24/<élément>/`.
- **Durée** : environ 30 min de tests au total ; aucune commande n'a dépassé 1 min (hors installation, environ 4 min pour les deux `uv sync` Hermes).

---

## Tests

### 1. Hermes Agent v1.1.0 (A/B v1.0.8) : règles `approvals.tools` et `hermes approvals test --tool`

- **Sujets** : 2 et 3. **Ce que ça change pour moi** : je peux interdire ou soumettre à validation un outil précis, jusqu'au destinataire (par exemple `send_message(target=telegram:*)`), et vérifier une règle à blanc avec `hermes approvals test` avant de laisser tourner un agent seul. Attention : la règle porte sur le nom exact de l'argument, et une config cassée bloque tous les outils. **Effort** : 30 min pour écrire et vérifier une politique de base.
- **Source** : https://github.com/NousResearch/hermes-agent/releases/tag/v1.1.0, « Latest », publiée le 23 Dec 2026 à 20:36 (page de release). Tag `v1.1.0` = commit `064c0c9df2d1df27a813b5978bcd11fd757dcb2d`, date de commit **2026-12-23T14:06:19-05:00** (`git log -1`). Doc testée : les notes de release (section « Permissions and guardrails », lue via WebFetch, donc résumée) et la docstring de `approval/tool_policy.py` du tag, plus l'aide de `hermes approvals test`.
- **Prérequis** : `git clone --depth 1 --branch v1.1.0 https://github.com/NousResearch/hermes-agent.git src/h110` (idem `v1.0.8` → `src/h108`) ; `uv venv -q -p 3.13 v1.1.0 && UV_PROJECT_ENVIRONMENT=$PWD/v1.1.0 uv sync -q --frozen --project src/h110` (code 0 pour les deux versions). Lancement sous `env -i` avec `HOME`/`HERMES_HOME` jetables ; `scripts/t.sh <version> <home> <args>` lance `hermes approvals test`. Config testée (`scripts/config.yaml`) :

```yaml
approvals:
  tools:
    send_message: allow
    "send_*": ask
    "send_message(target=telegram:*)": deny
    "send_email(to=*@blocked.example)": deny
    "mcp_gmail_*": ask
```

**Affirmations et résultat**

| Affirmation (notes / docstring / aide) | Étiquette |
|---|---|
| « The strictest matching rule decides: deny, then ask, then allow… `send_message: allow` next to `"send_*": ask` still asks » | **VÉRIFIÉ** : `send_message` vers `slack:42` → `verdict : ask (exit 2)`, règle `send_*` |
| Une règle ciblée sur un argument (`send_message(target=telegram:*)`) bloque, « even under --yolo » | **VÉRIFIÉ** : `telegram:123` → `deny (exit 3)`. Le contournement par `--yolo` n'a pas été testé (seul le message l'affirme) : **NON VÉRIFIÉ** |
| Valeur rognée, casse ignorée sur la valeur | **VÉRIFIÉ** : `"  TELEGRAM:123 "` → `deny` |
| « a recipient cannot hide behind a co-recipient or a display name » ; espaces autour de `@` ; valeurs imbriquées | **VÉRIFIÉ** : `ok@a.example, Bob <bad@blocked.example>`, `bad @ blocked.example` et `["ok@a.example", {"cc": "bad@blocked.example"}]` → `deny` tous les trois |
| Noms d'outils en glob, insensibles à la casse | **VÉRIFIÉ** : `MCP_Gmail_send` → `ask` (règle `mcp_gmail_*`) |
| Pas de règle → pas de demande (« No rules are set by default » / « only an absent or empty map means no policy ») | **VÉRIFIÉ** : `web_search` → `allow (exit 0)`, `(none)` |
| « Unreadable deny rules now block » / verbe inconnu → refus | **VÉRIFIÉ** : YAML cassé → `deny (exit 3)`, `config.yaml could not be read` ; `web_search: maybe` → `deny`, `'maybe' is not one of allow/ask/deny`, y compris pour `send_message`, autorisé par ailleurs |
| Codes de sortie « 0 allow, 2 ask-approval, 3 deny » | **VÉRIFIÉ** : `hermes_exit` 0, 2 et 3 observés |
| La fonction d'exécution réelle (`tool_policy_block`) applique les mêmes décisions ; une demande sans humain présent est refusée | **VÉRIFIÉ** : deny → `BLOCKED: … deny rule`, ask sans callback → `BLOCKED: … no user is present`, `web_search` → `None` |
| Nom d'argument : non documenté | **Observé** : `{"Target": "telegram:123"}` → `ask`, la règle `target=` ne s'applique pas. Que le gestionnaire réel ignore aussi `Target` est **NON VÉRIFIÉ** |
| Approbation liée aux arguments exacts (session/always) ; secrets masqués pour les commandes terminal | **NON VÉRIFIÉ** (non testé : demande une session interactive) |
| A/B : absent en v1.0.8 | **VÉRIFIÉ** : `hermes: error: unrecognized arguments: --tool` ; aucun `approval/tool_policy.py` dans le tag v1.0.8 |

**Commandes et sorties** (`logs/h.log`, verbatim)

```
$ env -i PATH=/usr/bin:/bin HOME=$PWD/home HERMES_HOME=$PWD/home/.hermes v1.1.0/bin/hermes --version | head -3; env -i PATH=/usr/bin:/bin HOME=$PWD/home108 HERMES_HOME=$PWD/home108/.hermes v1.0.8/bin/hermes --version | head -1
[exit=0]
Could not resolve the stable source release: HTTP Error 403: Forbidden
Hermes Agent v1.1.0 (2026.9.24) · stable · local 064c0c9df2d1
Install directory: /tmp/veille-work-2026-12-24/hermes/src/h110
Install method: git
Could not resolve the stable source release: HTTP Error 403: Forbidden
Hermes Agent v1.0.8 (2026.9.24) · stable · local a6a705983d77

$ scripts/t.sh 1.1.0 home --tool send_message --args '{"target": "slack:42", "message": "hi"}'
[exit=0]
tool    : send_message {"message": "hi", "target": "slack:42"}
verdict : ask  (exit 2)
rule    : send_*
detail  : asks a person every time; a session/always answer covers only these exact arguments
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - send_message: allow
  - send_*: ask
hermes_exit=2

$ scripts/t.sh 1.1.0 home --tool send_message --args '{"target": "telegram:123"}'
[exit=0]
tool    : send_message {"target": "telegram:123"}
verdict : deny  (exit 3)
rule    : send_message(target=telegram:*)
detail  : blocked, even under --yolo or approvals.mode: off
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - send_message: allow
  - send_*: ask
  - send_message(target=telegram:*): deny
hermes_exit=3

$ scripts/t.sh 1.1.0 home --tool send_message --args '{"target": "  TELEGRAM:123 "}'
[exit=0]
tool    : send_message {"target": "  TELEGRAM:123 "}
verdict : deny  (exit 3)
rule    : send_message(target=telegram:*)
[… 5 lignes identiques au cas précédent …]
hermes_exit=3

$ scripts/t.sh 1.1.0 home --tool send_email --args '{"to": "ok@a.example, Bob <bad@blocked.example>"}'
[exit=0]
tool    : send_email {"to": "ok@a.example, Bob <bad@blocked.example>"}
verdict : deny  (exit 3)
rule    : send_email(to=*@blocked.example)
detail  : blocked, even under --yolo or approvals.mode: off
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - send_*: ask
  - send_email(to=*@blocked.example): deny
hermes_exit=3

$ scripts/t.sh 1.1.0 home --tool send_email --args '{"to": "bad @ blocked.example"}'
[exit=0]
tool    : send_email {"to": "bad @ blocked.example"}
verdict : deny  (exit 3)
rule    : send_email(to=*@blocked.example)
[…]
hermes_exit=3

$ scripts/t.sh 1.1.0 home --tool send_email --args '{"to": ["ok@a.example", {"cc": "bad@blocked.example"}]}'
[exit=0]
tool    : send_email {"to": ["ok@a.example", {"cc": "bad@blocked.example"}]}
verdict : deny  (exit 3)
rule    : send_email(to=*@blocked.example)
[…]
hermes_exit=3

$ scripts/t.sh 1.1.0 home --tool web_search --args '{"q": "x"}'
[exit=0]
tool    : web_search {"q": "x"}
verdict : allow  (exit 0)
detail  : runs without an approvals.tools prompt (other guards still apply)
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - (none): -
hermes_exit=0

$ scripts/t.sh 1.1.0 home --tool MCP_Gmail_send --args '{}'
[exit=0]
tool    : MCP_Gmail_send {}
verdict : ask  (exit 2)
rule    : mcp_gmail_*
[…]
hermes_exit=2
```

Cas limites et A/B :

```
$ cat homeverb/.hermes/config.yaml; scripts/t.sh 1.1.0 homeverb --tool send_message --args '{"target": "slack:1"}'
[exit=0]
approvals:
  tools:
    send_message: allow
    "web_search": maybe
tool    : send_message {"target": "slack:1"}
verdict : deny  (exit 3)
detail  : approvals.tools['web_search'] = 'maybe' is not one of allow/ask/deny
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - (none): -
hermes_exit=3

$ cat homebad/.hermes/config.yaml; scripts/t.sh 1.1.0 homebad --tool send_message --args '{"target": "slack:1"}'
[exit=0]
approvals:
  tools:
    send_message: allow
    "send_*: [ask
Your settings file (/tmp/veille-work-2026-12-24/hermes/homebad/.hermes/config.yaml) has a formatting error at line 5. Hermes is running on default settings until it is fixed, so none of your saved settings are applied. [… message coupé ici pour la lecture …]
tool    : send_message {"target": "slack:1"}
verdict : deny  (exit 3)
detail  : config.yaml could not be read (RuntimeError: approvals.deny rules could not be read)
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - (none): -
hermes_exit=3

$ scripts/t.sh 1.1.0 home --tool send_message --args '{"Target": "telegram:123"}'
[exit=0]
tool    : send_message {"Target": "telegram:123"}
verdict : ask  (exit 2)
rule    : send_*
detail  : asks a person every time; a session/always answer covers only these exact arguments
matching approvals.tools rules (strictest wins: deny, then ask, then allow):
  - send_message: allow
  - send_*: ask
hermes_exit=2

$ scripts/t.sh 1.0.8 home108 --tool send_message --args '{"target": "telegram:123"}'
[exit=0]
usage: hermes [-h] [--version] [-z PROMPT] [--usage-file PATH]
[… 8 lignes d'usage …]
hermes: error: unrecognized arguments: --tool
hermes_exit=2

$ env -i PATH=/usr/bin:/bin HOME=$PWD/home HERMES_HOME=$PWD/home/.hermes timeout 90 v1.1.0/bin/python -I scripts/t_block.py $PWD/src/h110 2>&1 | grep -v -i warning
[exit=0]
send_message {'target': 'telegram:123'} -> BLOCKED: this 'send_message' call matches the user's approvals.tools deny rule "send_message(target=telegram:*)" (config.yaml). It cannot run, not even with --yolo or app
send_message {'target': 'slack:1'} -> BLOCKED: 'send_message' matches the approvals.tools ask rule "send_*" and no user is present to approve it. Do NOT retry; report that it needs the user's approval.
web_search {'q': 'x'} -> None (autorisé)
send_email {'to': 'Bob <bad@blocked.example>'} -> BLOCKED: this 'send_email' call matches the user's approvals.tools deny rule "send_email(to=*@blocked.example)" (config.yaml). It cannot run, not even with --yolo or appr
```

Les `[…]` signalent des lignes coupées par moi pour la lecture ; le journal complet a 171 lignes. Le message « HTTP Error 403 » vient de la vérification de version en ligne de Hermes, que le proxy de la machine refuse ; il n'a pas d'effet sur les tests. Le texte `Do NOT retry…` est un message de Hermes destiné au modèle, cité ici comme donnée.

**Verdict : PASS.** Les 10 affirmations testées (A/B compris) sont vérifiées, sauf le contournement `--yolo`, non testé. Une limite non documentée : le nom d'argument est sensible à la casse.

---

### 2. langchain-anthropic 1.9.3 (A/B 1.9.2) : sortie structurée sur le dernier bloc texte et `schema_enforcement_failed`

- **Sujets** : 2 et 3. **Ce que ça change pour moi** : avec Opus/Sonnet 5.6 et la recherche web côté serveur, `with_structured_output` ne casse plus quand Claude écrit du texte avant l'outil. Une réponse marquée `schema_enforcement_failed` lève désormais une exception, qu'il faut capter et rejouer. **Effort** : 15 min (mise à jour plus un `try/except OutputParserException` avec une relance).
- **Source** : https://github.com/langchain-ai/langchain/releases (tag `langchain-anthropic==1.9.3`, 22 Dec, 16:07). Notes : « fix(anthropic,langchain): parse structured output from the last text block (#42593) » et « feat(anthropic): support Claude Opus 5.6 and Sonnet 5.6 (#42592) ». PyPI : 1.9.3 publié le **2026-12-22T16:06:36Z**, 1.9.2 le 2026-12-21T06:51:15Z. Doc testée : les notes, plus les docstrings `_last_text_block_only` / `_raise_if_schema_enforcement_failed` (`output_parsers.py`) et `with_structured_output` (`chat_models.py`) du paquet installé.
- **Prérequis** : `python3 -m venv v1.9.3 && v1.9.3/bin/pip install "langchain-anthropic==1.9.3"` (idem 1.9.2). Les deux venvs ont été résolus avec anthropic 2.25.0 et langchain-core 1.9.6. `scripts/mock_api.py` est un faux `/v1/messages` sur le port 18992. Modes : `single` (1 bloc JSON) ; `multi` / `multi_stream` (texte avec un brouillon `{"ville": "Lyon"…}`, `server_tool_use`, `web_search_tool_result`, puis le JSON final) ; `sef` (JSON valide mais `stop_reason: schema_enforcement_failed`). `scripts/client.py <invoke|raw|stream>` utilise `model="claude-opus-5-6"`, la fausse clé `fausse-cle-test` et `method="json_schema"`. `scripts/case.sh <version> <mode> <cas>` enchaîne le tout.

**Affirmations et résultat**

| Affirmation | Étiquette |
|---|---|
| « parse structured output from the last text block » (invoke) | **VÉRIFIÉ** : 1.9.3 → `Ville(ville='Paris', pop=2100000)` ; 1.9.2 → `OutputParserException Invalid json output: Je cherche. Brouillon : {…Lyon…}{…Paris…}` |
| Idem avec `include_raw=True` | **VÉRIFIÉ** : 1.9.3 `parsed` Paris, `parsing_error: None` ; 1.9.2 `parsed: None` plus l'erreur |
| Idem en streaming | **VÉRIFIÉ** : 1.9.3 → un `chunk` Paris. En 1.9.2, **rien n'est émis et aucune exception n'est levée**, avec un `UserWarning: Received unexpected tool content block` (peut-être dû à ma forme simplifiée des blocs serveur dans le faux flux) |
| « If the API stops with `stop_reason='schema_enforcement_failed'`, `OutputParserException` is raised » | **VÉRIFIÉ** : 1.9.3 lève l'exception ; 1.9.2 rend `Ville(…)` comme si tout allait bien |
| « … or returned as `'parsing_error'` when `include_raw` is `True` » | **VÉRIFIÉ** : `parsed: None`, `parsing_error: OutputParserException(…)`, `stop_reason: schema_enforcement_failed` |
| « `stream` and `astream` can yield partial or complete objects before raising » | **VÉRIFIÉ** : `chunk: Ville(…)` puis `EXCEPTION OutputParserException` |
| Cas nominal à 1 bloc inchangé | **VÉRIFIÉ** : Paris dans les deux versions ; requête `output_config.format.type = json_schema` |
| « Retrying the request can succeed » ; vraie API Opus 5.6 ; `astream`, méthode `function_calling` | **NON VÉRIFIÉ** (faux serveur, non testé) |

**Commandes et sorties** (`logs/lca.log`, verbatim ; la ligne `requêtes: …` de `case.sh` est omise sauf au 1er cas)

```
$ scripts/case.sh 1.9.2 single invoke
[exit=0]
langchain_anthropic 1.9.2 cas invoke
résultat: Ville(ville='Paris', pop=2100000)
client_exit=0
requêtes: 1 ; 1re: {"output_config": {"format": {"type": "json_schema", "schema": {"type": "object", "title": "Ville", "properties": {"ville": {"type": "string", "title": "Ville"}, "pop": {"type": "integer", "title": "P

$ scripts/case.sh 1.9.3 single invoke
[exit=0]
langchain_anthropic 1.9.3 cas invoke
résultat: Ville(ville='Paris', pop=2100000)
client_exit=0

$ scripts/case.sh 1.9.2 multi invoke
[exit=0]
langchain_anthropic 1.9.2 cas invoke
EXCEPTION OutputParserException Invalid json output: Je cherche. Brouillon : {"ville": "Lyon", "pop": 1}{"ville": "Paris", "pop": 2100000} For troubleshooting, visit: https://docs.langchain.com/oss/python/langchain/errors/OUTPUT_PARSING_FAILURE 
client_exit=0

$ scripts/case.sh 1.9.2 multi raw
[exit=0]
langchain_anthropic 1.9.2 cas raw
parsed: None | parsing_error: OutputParserException('Invalid json output: Je cherche. Brouillon : {"ville": "Lyon", "pop": 1}{"ville": "Paris", "pop": 2100000}\nFor troubleshooting, visit: h | stop_reason: end_turn
client_exit=0

$ timeout 60 v1.9.2/bin/python -I scripts/client.py stream 2>&1 | cut -c1-220
[exit=0]
/tmp/veille-work-2026-12-24/lca/v1.9.2/lib/python3.13/site-packages/langchain_anthropic/chat_models.py:2560: UserWarning: Received unexpected tool content block.
  msg, block_start_event = self._make_message_chunk_from_anthropic_event(
langchain_anthropic 1.9.2 cas stream
fin du flux sans exception

$ scripts/case.sh 1.9.3 multi invoke
[exit=0]
langchain_anthropic 1.9.3 cas invoke
résultat: Ville(ville='Paris', pop=2100000)
client_exit=0

$ scripts/case.sh 1.9.3 multi raw
[exit=0]
langchain_anthropic 1.9.3 cas raw
parsed: Ville(ville='Paris', pop=2100000) | parsing_error: None | stop_reason: end_turn
client_exit=0

$ scripts/case.sh 1.9.3 multi_stream stream
[exit=0]
langchain_anthropic 1.9.3 cas stream
chunk: Ville(ville='Paris', pop=2100000)
fin du flux sans exception
client_exit=0

$ scripts/case.sh 1.9.2 sef invoke
[exit=0]
langchain_anthropic 1.9.2 cas invoke
résultat: Ville(ville='Paris', pop=2100000)
client_exit=0

$ scripts/case.sh 1.9.2 sef raw
[exit=0]
langchain_anthropic 1.9.2 cas raw
parsed: Ville(ville='Paris', pop=2100000) | parsing_error: None | stop_reason: schema_enforcement_failed
client_exit=0

$ scripts/case.sh 1.9.2 sef stream
[exit=0]
langchain_anthropic 1.9.2 cas stream
chunk: Ville(ville='Paris', pop=2100000)
fin du flux sans exception
client_exit=0

$ scripts/case.sh 1.9.3 sef invoke
[exit=0]
langchain_anthropic 1.9.3 cas invoke
EXCEPTION OutputParserException The model's output did not match the requested schema (`stop_reason='schema_enforcement_failed'`). Discard this response; retrying the request can succeed. For troubleshooting, visit: https://docs.langchain.com/oss/pytho
client_exit=0

$ scripts/case.sh 1.9.3 sef raw
[exit=0]
langchain_anthropic 1.9.3 cas raw
parsed: None | parsing_error: OutputParserException("The model's output did not match the requested schema (`stop_reason='schema_enforcement_failed'`). Discard this response; retrying the re | stop_reason: schema_enforcement_failed
client_exit=0

$ scripts/case.sh 1.9.3 sef stream
[exit=0]
langchain_anthropic 1.9.3 cas stream
chunk: Ville(ville='Paris', pop=2100000)
EXCEPTION OutputParserException The model's output did not match the requested schema (`stop_reason='schema_enforcement_failed'`). Discard this response; retrying the request can succeed. For troubleshooting, visit: https://docs.langchain.com/oss/pytho
client_exit=0
```

Le cas `1.9.2 multi_stream stream` passé par `case.sh` a donné la même chose (`fin du flux sans exception`, aucun chunk) ; la commande ci-dessus le relance sans filtre pour montrer l'avertissement. Le code de sortie Python est 0 partout parce que `client.py` capte et affiche les exceptions.

**Verdict : PASS.** Les deux correctifs sont vérifiés en invoke, en `include_raw` et en stream. Le comportement d'avant (1.9.2) est pire en streaming : un résultat vide, sans erreur.

---

### 3. deepagents 0.7.56 (A/B 0.7.55) : permissions de lecture appliquées aux skills épinglées

- **Sujet** : 3. **Ce que ça change pour moi** : une règle `FilesystemPermission` qui interdit de lire une skill empêche maintenant aussi son injection par `pinned_skills`. En 0.7.55, le contenu partait au modèle malgré la règle. La description de la skill reste exposée dans le prompt système : ne pas y mettre d'information sensible. **Effort** : 5 min (mise à jour) ; aucun changement de code si les règles sont passées à `create_deep_agent`.
- **Source** : https://github.com/langchain-ai/deepagents/releases (tag `deepagents==0.7.56`, 23 Dec). Notes : « Apply filesystem read permissions to pinned skills (#8684). » PyPI : 0.7.56 publié le **2026-12-23T00:43:55Z**, 0.7.55 le 2026-12-22T09:46:02Z. Doc testée : les notes et les docstrings de `SkillsMiddleware` (`permissions` : « A skill named in `pinned_skills` is pinned only if these rules let `read_file` read its `SKILL.md`… `create_deep_agent` does this for you », « A path that needs approval to read is refused too ») et de `create_deep_agent` (un `SkillsMiddleware` personnalisé « inherits agent permissions when unconfigured »).
- **Prérequis** : `python3 -m venv v0.7.56 && v0.7.56/bin/pip install "deepagents==0.7.56"` (idem 0.7.55). Résolus tous deux avec langchain 1.7.1, langchain-core 1.9.6 et langgraph 1.3.6. `scripts/pin.py <deny|interrupt>` crée deux skills (`public` et `secret`, chacune avec un corps `CORPS-<NOM>-42`) dans un `FilesystemBackend(virtual_mode=True)` temporaire. Il applique la règle `FilesystemPermission(["read"], ["/skills/secret/**"], mode)`, invoque l'agent avec `pinned_skills=["public","secret"]` et un modèle factice (`GenericFakeChatModel`) qui consigne les messages reçus. `scripts/pin_custom.py` fait la même chose avec un `SkillsMiddleware` passé dans `middleware=` (sans `skills=`).

**Affirmations et résultat**

| Affirmation | Étiquette |
|---|---|
| Une skill épinglée dont la lecture est refusée (`deny`) n'est pas épinglée | **VÉRIFIÉ** : 0.7.56 → `CORPS-SECRET-42 envoyé au modèle: False`, `messages pinned_skill: ['public']` ; 0.7.55 → `True`, `['public', 'secret']` |
| « A path that needs approval to read is refused too » (`interrupt`) | **VÉRIFIÉ** : mêmes résultats qu'en `deny` |
| La skill autorisée est toujours épinglée | **VÉRIFIÉ** : `CORPS-PUBLIC-42 envoyé au modèle: True` dans les 4 cas |
| Refus « without an error » | **VÉRIFIÉ** : 1 appel modèle, code 0, aucune exception |
| Un `SkillsMiddleware` personnalisé hérite des permissions de l'agent | **VÉRIFIÉ** : `pin_custom.py` → secret exclu en 0.7.56, inclus en 0.7.55 |
| Non documenté | **Observé** : `skill secret` (la description) reste dans le prompt système, dans les deux versions |
| Correctif de recherche d'outils côté client (#8108) et glob virtuel (#8207) | **NON VÉRIFIÉ** (non testés) |

**Commandes et sorties** (`logs/da.log`, verbatim)

```
$ timeout 120 v0.7.55/bin/python -I scripts/pin.py deny 2>&1 | grep -v -i warning | tail -15
[exit=0]
deepagents 0.7.55 mode deny | appels modèle: 1
CORPS-PUBLIC-42 envoyé au modèle: True
CORPS-SECRET-42 envoyé au modèle: True
messages pinned_skill: ['public', 'secret']
'skill secret' (description) dans le prompt système: True

$ timeout 120 v0.7.55/bin/python -I scripts/pin.py interrupt 2>&1 | grep -v -i warning | tail -15
[exit=0]
deepagents 0.7.55 mode interrupt | appels modèle: 1
CORPS-PUBLIC-42 envoyé au modèle: True
CORPS-SECRET-42 envoyé au modèle: True
messages pinned_skill: ['public', 'secret']
'skill secret' (description) dans le prompt système: True

$ timeout 120 v0.7.56/bin/python -I scripts/pin.py deny 2>&1 | grep -v -i warning | tail -15
[exit=0]
deepagents 0.7.56 mode deny | appels modèle: 1
CORPS-PUBLIC-42 envoyé au modèle: True
CORPS-SECRET-42 envoyé au modèle: False
messages pinned_skill: ['public']
'skill secret' (description) dans le prompt système: True

$ timeout 120 v0.7.56/bin/python -I scripts/pin.py interrupt 2>&1 | grep -v -i warning | tail -15
[exit=0]
deepagents 0.7.56 mode interrupt | appels modèle: 1
CORPS-PUBLIC-42 envoyé au modèle: True
CORPS-SECRET-42 envoyé au modèle: False
messages pinned_skill: ['public']
'skill secret' (description) dans le prompt système: True

$ timeout 120 v0.7.55/bin/python -I scripts/pin_custom.py deny 2>&1 | grep -v -i warning | tail -8
[exit=0]
deepagents 0.7.55 mode deny | appels modèle: 1
CORPS-PUBLIC-42 envoyé au modèle: True
CORPS-SECRET-42 envoyé au modèle: True
messages pinned_skill: ['public', 'secret']
'skill secret' (description) dans le prompt système: True

$ timeout 120 v0.7.56/bin/python -I scripts/pin_custom.py deny 2>&1 | grep -v -i warning | tail -8
[exit=0]
deepagents 0.7.56 mode deny | appels modèle: 1
CORPS-PUBLIC-42 envoyé au modèle: True
CORPS-SECRET-42 envoyé au modèle: False
messages pinned_skill: ['public']
'skill secret' (description) dans le prompt système: True
```

**Verdict : PASS.** Le correctif est vérifié en `deny` et en `interrupt`, et aussi pour un middleware personnalisé. La fuite était réelle en 0.7.55.

---

## Radar (NON TESTÉ)

| Élément | Version, date, source | Statut |
|---|---|---|
| Claude Code | 2.1.357 (npm 2026-12-23T02:55:03Z) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md | NON TESTÉ : la note dit seulement « Bug fixes and reliability improvements ». |
| Claude Agent SDK TS / Python | TS 0.3.357 (npm 2026-12-23T02:55:00Z, « Updated to parity with Claude Code v2.1.357 ») ; Python 0.2.204 (PyPI 2026-12-23T03:46:43Z, release GitHub sans notes) ; https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, https://github.com/anthropics/claude-agent-sdk-python/releases | NON TESTÉ : aucune affirmation à tester. |
| langgraph + checkpoint | 1.3.6 / 4.4.2 (PyPI 2026-12-22T18:54:26Z / 18:39:46Z) ; https://github.com/langchain-ai/langgraph/releases | NON TESTÉ (quota de 3) : `TranscriptChannel` donne un texte de recherche par entrée (#10282), et les messages d'un thread sont gardés quand son canal passe de ou vers `TranscriptChannel` (#10221). |
| MCP Inspector | 2.20.0 (npm 2026-12-18T08:04:10Z) ; https://github.com/modelcontextprotocol/inspector/releases | NON TESTÉ : correctif de sécurité GHSA-pm8r-w6jq-59hg (téléchargement d'une MCP App approuvé dans la vue qui l'a demandé), dans l'UI web, donc pas testable en ligne de commande ; plus des correctifs OAuth et le masquage des variables d'env stdio dans la TUI. |
| pydantic-ai (+ Harness 1.0) | 2.84.0 (PyPI 2026-12-23T00:23:47Z) ; https://github.com/pydantic/pydantic-ai/releases/tag/v2.84.0 | NON TESTÉ (déjà au Radar le 2026-12-23, montage trop long). **Ça touche une décision** : Harness 1.0 supprime les anciens chemins 0.x, donc il faut vérifier la relecture des runs durables avant de mettre à jour. |

## Limites

- **Pas de GPU** : aucun test de performance. Le sujet 7 (inférence) n'a rien donné dans la fenêtre (vllm 0.35.0 date du 2026-12-08).
- **Aucun appel de modèle réel** : langchain-anthropic a été testé contre un faux serveur, et deepagents avec un modèle factice. Le comportement réel d'Opus 5.6 (vrai `schema_enforcement_failed`, vrais blocs de recherche web en streaming) est NON VÉRIFIÉ. L'avertissement de 1.9.2 en streaming peut venir de la forme simplifiée de mes blocs serveur.
- **Hermes** : seuls le mode à blanc et la fonction `tool_policy_block` ont été testés, pas une vraie session d'agent. Non testés : l'approbation interactive liée aux arguments, `--yolo`, `/approvals preapproved`, le masquage des secrets pour les commandes terminal, les plugins `hermes_sdk` et les suggestions de cron. La vérification de version en ligne de Hermes est refusée par le proxy (HTTP 403), sans effet sur les tests.
- **Accès GitHub** : l'API `gh` est refusée hors du dépôt de veille. Les notes de release ont été lues via WebFetch, qui résume parfois au lieu de citer (Inspector, Hermes). Les dates retenues viennent de PyPI, de npm ou de `git log` sur le tag.
- **TENTATIVE D'INJECTION** : aucune détectée. Les messages `Do NOT retry…` cités au test 1 sont des textes que Hermes produit pour son modèle : je les ai traités comme des données.

## Sources

- https://github.com/NousResearch/hermes-agent/releases/tag/v1.1.0 : v1.1.0, 23 Dec 2026 ; tag `064c0c9d…`, commit 2026-12-23T14:06:19-05:00 (lu le 2026-12-24).
- https://github.com/langchain-ai/langchain/releases : langchain-anthropic==1.9.3 (22 Dec) et 1.9.2 (21 Dec). https://pypi.org/project/langchain-anthropic/1.9.3/ : 2026-12-22T16:06:36Z.
- https://github.com/langchain-ai/deepagents/releases : deepagents==0.7.56 (23 Dec). https://pypi.org/project/deepagents/0.7.56/ : 2026-12-23T00:43:55Z ; 0.7.55 : 2026-12-22T09:46:02Z.
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md : 2.1.357 ; npm `@anthropic-ai/claude-code` 2026-12-23T02:55:03Z.
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md : 0.3.357 ; https://github.com/anthropics/claude-agent-sdk-python/releases : v0.2.204 (PyPI 2026-12-23T03:46:43Z).
- https://github.com/langchain-ai/langgraph/releases : langgraph==1.3.6 et checkpoint==4.4.2 (22 Dec) ; PyPI 2026-12-22.
- https://github.com/modelcontextprotocol/inspector/releases : 2.20.0 (18 Dec) ; npm 2026-12-18T08:04:10Z.
- https://github.com/pydantic/pydantic-ai/releases/tag/v2.84.0 : PyPI 2026-12-23T00:23:47Z.

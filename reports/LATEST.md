# Veille IA — 2026-12-20

## TL;DR

- **Run du 2026-12-20** (fenêtre du 2026-12-13 au 2026-12-20) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Pas de nouvelle version de Claude Code ni de l'Agent SDK TS depuis 2.1.353 / 0.3.353 (testées hier). Tous les tests sont des A/B locaux, sans vraie API.
- **pydantic-ai(-harness) 2.83.0 / 0.83.0 : PASS.** En 2.82.0, une règle `PermissionRule('deny', args=…)` dont le nom d'argument est faux, ou qui vise un paramètre `Path` ou `int`, **laissait passer l'appel en silence**. En 2.83.0 : refus (nom faux, `Path`) ou `UserError` (`int`).
- **mcp (SDK Python) 2.4.0 : PASS.** `Host: 127.0.0.1:1.evil.com` et `Origin: http://127.0.0.1:9.evil.com` passaient la garde anti-DNS-rebinding en 2.3.0 (200), refusés en 2.4.0 (421 / 403). Origin en double → 403. Casse ignorée, `validate_host=False` marche.
- **openai-agents 0.28.0 : PASS.** `OPENAI_AGENTS_DONT_LOG_TOOL_DATA` vide, `yes`, `on` ou `no` coupait le caviardage en 0.27.0 ; il reste actif en 0.28.0 (seuls `0`/`false` le coupent). Erreur de validation d'outil : traceback 28 → 6 frames, arguments absents des variables locales.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-20/<élément>/` (`pai`, `mcp`, `oa`). Commandes lancées via `bin/run <journal> "<commande>"` (même wrapper qu'aux runs précédents) : il consigne la commande, `[exit=…]` (code de sortie de la commande shell entière) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, Python 3.13.18, un venv par version (`python3 -m venv v<version>`, `pip install <paquet>==<version>`), scripts lancés avec `python -I`. Pas de GPU.
- **Isolation** : aucun appel réseau sortant pendant les tests. Faux modèles en mémoire (`FunctionModel` pour pydantic-ai, sous-classe de `agents.models.interface.Model` pour openai-agents) ; serveur MCP local sur 127.0.0.1. `SECRET-1/2/3` sont des marqueurs inventés.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de `https://pypi.org/pypi/<paquet>/json`. Notes lues dans le CHANGELOG officiel (openai-agents) et sur les pages de release GitHub (pydantic-ai, mcp), lues via WebFetch (`curl` vers github.com renvoie 403 dans cette session).
- **Sélection** : les trois éléments touchent des garde-fous (permissions, garde réseau, caviardage), testables hors ligne. Claude Code / Agent SDK : rien de nouveau depuis le dernier run. `ClaudeAgentModel` (pydantic-ai 2.83.0, sujet 1) non retenu : il faudrait le CLI Claude Code + un faux endpoint, trop long pour la fenêtre ; il est au Radar.
- **B5** : `tested.md` contient openai-agents 0.27.0 (2026-12-13), pydantic-ai 2.81.0 (2026-12-14), aucune ligne pour le SDK Python `mcp`. Aucune des versions testées ici n'y figure.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-20/`](scripts-2026-12-20/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-20/bin/`, le script dans `/tmp/veille-work-2026-12-20/<élément>/scripts/`, créer `logs/`, installer les venvs indiqués, puis lancer les commandes ci-dessous depuis `/tmp/veille-work-2026-12-20/<élément>/`.
- **Durée** : chaque commande a pris moins de 1 min. Horloge machine (`date -u` : 02:16 UTC en fin de tests) NON VÉRIFIÉE face à une source externe.

---

## Tests

### 1. pydantic-ai 2.83.0 + pydantic-ai-harness 0.83.0 : règles `Permissions` avec `args`

- **Sujet** : 2/3 (garde-fous d'agents, permissions). **Ce que ça change pour moi** : une règle `deny` mal écrite (argument mal nommé, paramètre `Path`) bloquait zéro appel sans rien dire en 2.82.0 ; en 2.83.0 elle bloque, ou lève `UserError` si elle ne peut rien bloquer. À vérifier : une règle mal nommée bloque désormais **tous** les appels de l'outil. **Effort** : ~30 min (mise à jour + relire les règles `args`).
- **Source** : https://github.com/pydantic/pydantic-ai/releases/tag/v2.83.0 (PR #18436). Dates vérifiées sur PyPI : pydantic-ai 2.83.0 **2026-12-19T14:22:20Z**, pydantic-ai-harness 0.83.0 **2026-12-19T14:22:23Z**. Référence A/B : pydantic-ai 2.82.0 (2026-12-16T22:56:09Z) + harness 0.82.0 (2026-12-16T22:56:12Z).
- **Prérequis** : `python3 -m venv v2.82.0 && v2.82.0/bin/pip install pydantic-ai-slim==2.82.0 pydantic-ai-harness==0.82.0` (idem 2.83.0 / 0.83.0). `Permissions` est dans `pydantic-ai-harness`, pas dans `pydantic-ai-slim`. Le script `t_pai.py` monte un agent `FunctionModel` qui appelle l'outil `deploy` une fois, avec `Permissions("full", rules=[PermissionRule("deny", tools=["deploy"], args=…)])`.

**Affirmations de la doc et résultat**

| Affirmation (release 2.83.0, #18436) | Étiquette |
|---|---|
| « An `'ask'` or `'deny'` rule now fails with `UserError` if a tool types one of the rule's `args` as non-string » | **VÉRIFIÉ** (cas D, `count: int`) : 2.82.0 exécute l'outil ; 2.83.0 lève `UserError` (« …takes as something other than a string, so the rule would match none of its calls »). Moment exact (construction ou `run_sync`) NON VÉRIFIÉ : les deux sont dans le même `try` |
| « If none of the rule's tools has the named argument, the rule now asks about or denies every call to that tool » | **VÉRIFIÉ** (cas B, F) : `args={'enviro': …}` sur `deploy(env)` → outil exécuté en 2.82.0, refusé en 2.83.0, même avec `env='staging'` hors motif. Le volet `ask` NON VÉRIFIÉ |
| « Non-`str` values such as `Path` … match by their text » | **VÉRIFIÉ** (cas C, E) : `target: Path = 'prod/x'` → exécuté en 2.82.0, refusé en 2.83.0 ; `'staging/x'` exécuté dans les deux (pas de sur-blocage). URL et enum NON VÉRIFIÉS |
| Cas de base : règle `deny` correcte sur un `str` | **VÉRIFIÉ** (cas A) : refus dans les deux versions |

**Commandes et sorties** (`logs/pai.log`, colonnes coupées à 230 caractères pour la lisibilité)

```
$ for c in A B C D E F; do CASE=$c v2.82.0/bin/python -I scripts/t_pai.py 2>&1 | tail -2; done
[exit=0]
pydantic-ai 2.82.0 / harness 0.82.0 — cas A : deny tools=['deploy'] args={'env': 'prod*'} ; deploy(env: str) appelé avec {'env': 'prod-eu'}
   outil exécuté=False ; résultat vu par le modèle=['A permission rule denied this tool call, so it did not run. Do not retry it. Reason: inter'] ; sortie=str
pydantic-ai 2.82.0 / harness 0.82.0 — cas B : deny tools=['deploy'] args={'enviro': 'prod*'} ; deploy(env: str) appelé avec {'env': 'prod-eu'}
   outil exécuté=True ; résultat vu par le modèle=['déployé'] ; sortie=str
pydantic-ai 2.82.0 / harness 0.82.0 — cas C : deny tools=['deploy'] args={'target': 'prod*'} ; deploy(target: Path) appelé avec {'target': 'prod/x'}
   outil exécuté=True ; résultat vu par le modèle=['déployé'] ; sortie=str
pydantic-ai 2.82.0 / harness 0.82.0 — cas D : deny tools=['deploy'] args={'count': '1*'} ; deploy(count: int) appelé avec {'count': 12}
   outil exécuté=True ; résultat vu par le modèle=['déployé'] ; sortie=str
pydantic-ai 2.82.0 / harness 0.82.0 — cas E : deny tools=['deploy'] args={'target': 'prod*'} ; deploy(target: Path) appelé avec {'target': 'staging/x'}
   outil exécuté=True ; résultat vu par le modèle=['déployé'] ; sortie=str
pydantic-ai 2.82.0 / harness 0.82.0 — cas F : deny tools=['deploy'] args={'enviro': 'prod*'} ; deploy(env: str) appelé avec {'env': 'staging'}
   outil exécuté=True ; résultat vu par le modèle=['déployé'] ; sortie=str

$ for c in A B C D E F; do CASE=$c v2.83.0/bin/python -I scripts/t_pai.py 2>&1 | tail -2; done
[exit=0]
pydantic-ai 2.83.0 / harness 0.83.0 — cas A : deny tools=['deploy'] args={'env': 'prod*'} ; deploy(env: str) appelé avec {'env': 'prod-eu'}
   outil exécuté=False ; résultat vu par le modèle=['A permission rule denied this tool call, so it did not run. Do not retry it. Reason: inter'] ; sortie=str
pydantic-ai 2.83.0 / harness 0.83.0 — cas B : deny tools=['deploy'] args={'enviro': 'prod*'} ; deploy(env: str) appelé avec {'env': 'prod-eu'}
   outil exécuté=False ; résultat vu par le modèle=['A permission rule denied this tool call, so it did not run. Do not retry it. Reason: inter'] ; sortie=str
pydantic-ai 2.83.0 / harness 0.83.0 — cas C : deny tools=['deploy'] args={'target': 'prod*'} ; deploy(target: Path) appelé avec {'target': 'prod/x'}
   outil exécuté=False ; résultat vu par le modèle=['A permission rule denied this tool call, so it did not run. Do not retry it. Reason: inter'] ; sortie=str
pydantic-ai 2.83.0 / harness 0.83.0 — cas D : deny tools=['deploy'] args={'count': '1*'} ; deploy(count: int) appelé avec {'count': 12}
   LEVE UserError: A permission rule that denies calls to `deploy` globs `count`, which `deploy` takes as something other than a string, so the rule would match none of its calls.
pydantic-ai 2.83.0 / harness 0.83.0 — cas E : deny tools=['deploy'] args={'target': 'prod*'} ; deploy(target: Path) appelé avec {'target': 'staging/x'}
   outil exécuté=True ; résultat vu par le modèle=['déployé'] ; sortie=str
pydantic-ai 2.83.0 / harness 0.83.0 — cas F : deny tools=['deploy'] args={'enviro': 'prod*'} ; deploy(env: str) appelé avec {'env': 'staging'}
   outil exécuté=False ; résultat vu par le modèle=['A permission rule denied this tool call, so it did not run. Do not retry it. Reason: inter'] ; sortie=str
```

**Verdict : PASS** — les trois comportements annoncés pour #18436 sont observés en A/B ; la 2.82.0 laissait passer en silence les appels qu'une règle `deny` mal écrite devait bloquer.

### 2. mcp (SDK Python MCP) 2.4.0 : contrôles `Host` / `Origin` du transport Streamable HTTP

- **Sujet** : 4 (MCP) et 3 (garde-fous). **Ce que ça change pour moi** : un serveur MCP local avec `allowed_hosts=["127.0.0.1:*"]` acceptait en 2.3.0 un `Host` ou un `Origin` du type `127.0.0.1:1.evil.com`, ce qui ouvre la porte au DNS rebinding ; 2.4.0 ferme ce trou. Passer en 2.4.0 impose Python ≥ 3.11. **Effort** : ~15 min (mise à jour, vérifier la version de Python).
- **Source** : https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0 (PR #3867, #4045, #4163, #4044…). Date vérifiée sur PyPI : mcp 2.4.0 **2026-12-18T23:43:52Z**. Référence A/B : mcp 2.3.0 (2026-10-02T22:06:52Z). Les deux venvs ont uvicorn 0.58.0, h11 0.16.0, starlette 1.11.2.
- **Prérequis** : `python3 -m venv v2.3.0 && v2.3.0/bin/pip install mcp==2.3.0` (idem 2.4.0). `t_mcp.py <port> [off]` lance `MCPServer(...).streamable_http_app(json_response=True, stateless_http=True, transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=["127.0.0.1:*","localhost:*"], allowed_origins=["http://127.0.0.1:*","moz-extension://*","http://*"]))` sous uvicorn sur 127.0.0.1, envoie des `POST /mcp` `initialize` bruts par socket, puis appelle `TransportSecurityMiddleware.validate_request` directement pour les en-têtes en double. `off` ajoute `validate_host=False`.

**Affirmations de la doc et résultat**

| Affirmation (release 2.4.0) | Étiquette |
|---|---|
| « Wildcard `:*` entries now require a numeric port » | **VÉRIFIÉ** : `Host: 127.0.0.1:1.evil.com` → 200 en 2.3.0, 421 en 2.4.0 ; `Origin: http://127.0.0.1:9.evil.com` → 200 en 2.3.0, 403 en 2.4.0 |
| « duplicate `Host` (421) or `Origin` (403) headers are rejected » | **VÉRIFIÉ** au niveau du middleware : Host en double → accepté en 2.3.0, 421 en 2.4.0 ; Origin en double → accepté en 2.3.0, 403 en 2.4.0. Par HTTP réel : Origin en double 200 → 403 ; Host en double → **400 dans les deux**, refusé par uvicorn/h11 avant le SDK, donc le 421 n'est pas observable derrière uvicorn |
| Comparaison insensible à la casse (docstring 2.4.0 : « compared case-insensitively ») | **VÉRIFIÉ** : `Host: LOCALHOST:<port>` 421 → 200 ; `Origin: HTTP://127.0.0.1:<port>` 403 → 200 |
| « separate `validate_host`/`validate_origin` toggles » | **VÉRIFIÉ** pour `validate_host` : `False` → `Host: evil.com` 200 en 2.4.0. En 2.3.0 le champ est **accepté sans erreur mais ignoré** (`evil.com` toujours 421). `validate_origin` NON VÉRIFIÉ |
| « `<scheme>://*` origin wildcards » ; docstring : `http://*` n'est pas un joker | **VÉRIFIÉ** : `moz-extension://abc` 403 → 200 ; `http://evil.com` avec `http://*` dans la liste → 403 dans les deux |
| Python 3.10 abandonné | **VÉRIFIÉ** dans les métadonnées : `Requires-Python: >=3.10` (2.3.0) → `>=3.11` (2.4.0). Installation sous 3.10 NON VÉRIFIÉE (pas de 3.10 ici) |

**Commandes et sorties** (`logs/mcp.log`)

```
$ v2.3.0/bin/python -I scripts/t_mcp.py 18941
[exit=0]
mcp 2.3.0 réglages acceptés 
  Host normal                                  -> HTTP/1.1 200 OK
  Host evil.com                                -> HTTP/1.1 421 Misdirected Request
  Host 127.0.0.1:1.evil.com (port non numérique) -> HTTP/1.1 200 OK
  Host en double (bon puis evil.com)           -> HTTP/1.1 400 Bad Request
  Host LOCALHOST:<port> (casse)                -> HTTP/1.1 421 Misdirected Request
  Origin http://127.0.0.1:9.evil.com           -> HTTP/1.1 200 OK
  Origin en double (bon puis evil)             -> HTTP/1.1 200 OK
  Origin HTTP://127.0.0.1:<port> (casse)       -> HTTP/1.1 403 Forbidden
  Origin moz-extension://abc                   -> HTTP/1.1 403 Forbidden
  Origin http://evil.com (liste contient http://*) -> HTTP/1.1 403 Forbidden
  direct Host en double (bon puis evil.com)    -> accepté (None)
  direct Origin en double (bon puis evil)      -> accepté (None)

$ v2.4.0/bin/python -I scripts/t_mcp.py 18942
[exit=0]
mcp 2.4.0 réglages acceptés 
  Host normal                                  -> HTTP/1.1 200 OK
  Host evil.com                                -> HTTP/1.1 421 Misdirected Request
  Host 127.0.0.1:1.evil.com (port non numérique) -> HTTP/1.1 421 Misdirected Request
  Host en double (bon puis evil.com)           -> HTTP/1.1 400 Bad Request
  Host LOCALHOST:<port> (casse)                -> HTTP/1.1 200 OK
  Origin http://127.0.0.1:9.evil.com           -> HTTP/1.1 403 Forbidden
  Origin en double (bon puis evil)             -> HTTP/1.1 403 Forbidden
  Origin HTTP://127.0.0.1:<port> (casse)       -> HTTP/1.1 200 OK
  Origin moz-extension://abc                   -> HTTP/1.1 200 OK
  Origin http://evil.com (liste contient http://*) -> HTTP/1.1 403 Forbidden
  direct Host en double (bon puis evil.com)    -> 421
  direct Origin en double (bon puis evil)      -> 403

$ v2.3.0/bin/python -I scripts/t_mcp.py 18943 off | sed -n "1,4p"; v2.4.0/bin/python -I scripts/t_mcp.py 18944 off | sed -n "1,4p"
[exit=0]
mcp 2.3.0 réglages acceptés {'validate_host': False}
  Host normal                                  -> HTTP/1.1 200 OK
  Host evil.com                                -> HTTP/1.1 421 Misdirected Request
  Host 127.0.0.1:1.evil.com (port non numérique) -> HTTP/1.1 200 OK
mcp 2.4.0 réglages acceptés {'validate_host': False}
  Host normal                                  -> HTTP/1.1 200 OK
  Host evil.com                                -> HTTP/1.1 200 OK
  Host 127.0.0.1:1.evil.com (port non numérique) -> HTTP/1.1 200 OK
```

```
$ grep -n "Requires-Python" v2.*/lib/python3.13/site-packages/mcp-*.dist-info/METADATA
[exit=0]
v2.3.0/lib/python3.13/site-packages/mcp-2.3.0.dist-info/METADATA:23:Requires-Python: >=3.10
v2.4.0/lib/python3.13/site-packages/mcp-2.4.0.dist-info/METADATA:23:Requires-Python: >=3.11
```

**Verdict : PASS** — les contournements par port non numérique et par en-tête en double sont fermés en 2.4.0 ; seul écart, un Host en double est arrêté par uvicorn (400) avant que le SDK ne réponde 421.

### 3. openai-agents 0.28.0 : caviardage par défaut et erreurs de validation d'outil

- **Sujet** : 2/3 (harnais, observabilité sans fuite). **Ce que ça change pour moi** : si j'avais mis `OPENAI_AGENTS_DONT_LOG_TOOL_DATA=` (vide), `yes` ou `on`, les données d'outil n'étaient **pas** caviardées en 0.27.0 ; en 0.28.0 seules `0`/`false` coupent le caviardage. Une erreur d'arguments d'outil ne garde plus les arguments dans les frames du traceback, utile si Sentry capture les variables locales. **Effort** : ~10 min (mise à jour, vérifier la variable).
- **Source** : https://raw.githubusercontent.com/openai/openai-agents-python/main/CHANGELOG.md, section `0.28.0 (2026-12-18)` : « honor tool data redaction on validation errors (#6675) », « logging: keep redaction enabled for unrecognized settings (#6633) ». Date vérifiée sur PyPI : **2026-12-18T17:10:22Z**. Référence A/B : 0.27.0 (2026-12-09T18:31:07Z).
- **Prérequis** : `python3 -m venv v0.27.0 && v0.27.0/bin/pip install openai-agents==0.27.0` (idem 0.28.0 ; openai 3.74.1, pydantic 2.14.4). `t_oa.py` : `MODE=env` affiche `agents._debug.DONT_LOG_TOOL_DATA` ; `MODE=val` lance un `Runner.run` avec un faux modèle qui appelle l'outil `calc(x: int)` avec `ARGS`, `RAISE=1` passe `failure_error_function=None` pour que l'erreur remonte, puis compte `SECRET` dans les logs DEBUG, dans le traceback formaté et dans les variables locales des frames de toute la chaîne d'exceptions (`WHERE=1` nomme ces frames).

**Affirmations de la doc et résultat**

| Affirmation (CHANGELOG 0.28.0) | Étiquette |
|---|---|
| « keep redaction enabled for unrecognized settings » (#6633) | **VÉRIFIÉ** : `""`, `yes`, `on`, `no` → `DONT_LOG_TOOL_DATA=False` en 0.27.0, `True` en 0.28.0. `0`/`false` → `False` dans les deux ; `1` et variable absente → `True` dans les deux. Note : `no` garde le caviardage, ce qui peut surprendre |
| « honor tool data redaction on validation errors » (#6675) | **VÉRIFIÉ** (caviardage actif par défaut) : JSON invalide, tableau au lieu d'objet, type faux → traceback de 27–28 frames dont 9–10 contiennent l'argument en 0.27.0 ; 6 frames en 0.28.0, la seule restante étant le `<module>` de mon script (qui contient `ARGS`). Message, traceback formaté et logs DEBUG : 0 fuite dans les deux versions |
| Caviardage coupé (`=0`) : comportement inchangé | **VÉRIFIÉ** : 28 frames / 10 dans les deux versions |
| Approbation par agent des outils MCP locaux, renouvellement des sessions HTTP expirées (#6660, #6658) | **NON VÉRIFIÉ** (non testé, voir Limites) |

**Commandes et sorties** (`logs/oa.log`)

```
$ for v in 0.27.0 0.28.0; do for t in "" 1 yes on 0 false no; do OPENAI_AGENTS_DONT_LOG_TOOL_DATA="$t" MODE=env v$v/bin/python -I scripts/t_oa.py; done; env -u OPENAI_AGENTS_DONT_LOG_TOOL_DATA MODE=env v$v/bin/python -I scripts/t_oa.py; done
[exit=0]
openai-agents 0.27.0 TOOL_DATA=''         -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='1'        -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='yes'      -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='on'       -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='0'        -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='false'    -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='no'       -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.27.0 TOOL_DATA='<absente>' -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA=''         -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='1'        -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='yes'      -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='on'       -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='0'        -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='false'    -> DONT_LOG_TOOL_DATA=False DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='no'       -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
openai-agents 0.28.0 TOOL_DATA='<absente>' -> DONT_LOG_TOOL_DATA=True DONT_LOG_MODEL_DATA=True
```

Erreurs de validation, 0.27.0 (sortie du wrapper tronquée à 40 lignes, 53 au total ; extrait : fin du cas `SECRET-2` et cas `SECRET-3`) :

```
$ for v in 0.27.0 0.28.0; do for A in "{\"x\": \"SECRET-1\"" "[\"SECRET-2\"]" "{\"x\": \"SECRET-3\"}"; do RAISE=1 WHERE=1 ARGS="$A" MODE=val v$v/bin/python -I scripts/t_oa.py; done; done
[exit=0]
…
   frame avec SECRET: tool.py _prepare_arguments
   frame avec SECRET: tool.py _parse_function_tool_json_input
openai-agents 0.27.0 TOOL_DATA=<absente> ARGS='["SECRET-2"]'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc: expected a JSON object
   chaîne=ModelBehaviorError frames=28 ; 'SECRET' dans les variables locales des frames=10
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
   frame avec SECRET: t_oa.py <module>
   frame avec SECRET: turn_resolution.py execute_tools_and_side_effects
   frame avec SECRET: tool_execution.py execute_function_tool_calls
   frame avec SECRET: tool_execution.py _record_completed_function_tool_tasks
   frame avec SECRET: tool.py _invoke_function_tool_with_metadata
   frame avec SECRET: tool.py __call__
   frame avec SECRET: tool.py _on_invoke_tool_impl
   frame avec SECRET: tool.py _prepare_arguments
openai-agents 0.27.0 TOOL_DATA=<absente> ARGS='{"x": "SECRET-3"}'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc
   chaîne=ModelBehaviorError frames=27 ; 'SECRET' dans les variables locales des frames=10
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
```

Même chose en 0.28.0 (commande relancée seule pour avoir la sortie complète) :

```
$ for A in "{\"x\": \"SECRET-1\"" "[\"SECRET-2\"]" "{\"x\": \"SECRET-3\"}"; do RAISE=1 WHERE=1 ARGS="$A" MODE=val v0.28.0/bin/python -I scripts/t_oa.py; done
[exit=0]
   frame avec SECRET: t_oa.py <module>
openai-agents 0.28.0 TOOL_DATA=<absente> ARGS='{"x": "SECRET-1"'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc
   chaîne=ModelBehaviorError frames=6 ; 'SECRET' dans les variables locales des frames=1
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
   frame avec SECRET: t_oa.py <module>
openai-agents 0.28.0 TOOL_DATA=<absente> ARGS='["SECRET-2"]'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc: expected a JSON object
   chaîne=ModelBehaviorError frames=6 ; 'SECRET' dans les variables locales des frames=1
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
   frame avec SECRET: t_oa.py <module>
openai-agents 0.28.0 TOOL_DATA=<absente> ARGS='{"x": "SECRET-3"}'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc
   chaîne=ModelBehaviorError frames=6 ; 'SECRET' dans les variables locales des frames=1
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
```

Témoin caviardage coupé et chemin par défaut (`failure_error_function` par défaut) :

```
$ for v in 0.27.0 0.28.0; do RAISE=1 OPENAI_AGENTS_DONT_LOG_TOOL_DATA=0 ARGS="[\"SECRET-2\"]" MODE=val v$v/bin/python -I scripts/t_oa.py; ARGS="[\"SECRET-2\"]" MODE=val v$v/bin/python -I scripts/t_oa.py; done
[exit=0]
openai-agents 0.27.0 TOOL_DATA=0 ARGS='["SECRET-2"]'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc: expected a JSON object
   chaîne=ModelBehaviorError frames=28 ; 'SECRET' dans les variables locales des frames=10
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
openai-agents 0.27.0 TOOL_DATA=<absente> ARGS='["SECRET-2"]'
   terminé, sortie='fin' ; résultat d'outil renvoyé au modèle='An error occurred while running the tool.'
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
openai-agents 0.28.0 TOOL_DATA=0 ARGS='["SECRET-2"]'
   LEVE ModelBehaviorError: Invalid JSON input for tool calc: expected a JSON object
   chaîne=ModelBehaviorError frames=28 ; 'SECRET' dans les variables locales des frames=10
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
openai-agents 0.28.0 TOOL_DATA=<absente> ARGS='["SECRET-2"]'
   terminé, sortie='fin' ; résultat d'outil renvoyé au modèle='An error occurred while running the tool.'
   'SECRET' dans les logs DEBUG=0 ; dans l'exception/traceback complet ou résultat d'outil=0
```

**Verdict : PASS** — les deux correctifs testés sont réels en A/B ; le gain concerne les variables locales du traceback et la lecture de la variable d'environnement, pas les messages ni les logs, déjà propres en 0.27.0 dans ces cas.

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Sujet | Pourquoi non testé | Source |
|---|---|---|---|---|
| pydantic-ai `ClaudeAgentModel` | 2.83.0, PyPI 2026-12-19T14:22:20Z | 1, 2 | **NON TESTÉ**. « run Pydantic AI agents through Claude Code » (#14712). Demande le CLI Claude Code + un faux endpoint ; limite de 3 tests. À tester au prochain run : c'est le seul point qui touche la compatibilité avec Claude Code. | https://github.com/pydantic/pydantic-ai/releases/tag/v2.83.0 |
| openai-agents : approbation MCP par agent, renouvellement de session HTTP | 0.28.0, PyPI 2026-12-18T17:10:22Z | 2, 4 | **NON TESTÉ** (autres points de la même version que le test 3 ; demandent un serveur MCP et une session expirée). | https://raw.githubusercontent.com/openai/openai-agents-python/main/CHANGELOG.md |
| langgraph | 1.3.5, PyPI 2026-12-18T16:12:06Z | 2 | **NON TESTÉ**. Notes non lues (pas de CHANGELOG sous `libs/langgraph`, 404). | https://pypi.org/project/langgraph/1.3.5/ |
| @modelcontextprotocol/inspector | 2.20.0, npm 2026-12-18T08:04:10Z | 4 | **NON TESTÉ**. Notes non lues (pas de CHANGELOG.md, 404). | https://www.npmjs.com/package/@modelcontextprotocol/inspector |
| claude-agent-sdk (Python) | 0.2.200, PyPI 2026-12-18T21:17:44Z | 1 | **NON TESTÉ**. Le CHANGELOG.md officiel s'arrête à 0.2.194 : rien d'annoncé à vérifier. | https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md |

Autres versions vues (hors des 8 candidats) : `@modelcontextprotocol/sdk` 1.32.3 (npm, 2026-12-17T18:51:28Z), langsmith 0.18.0 (PyPI, 2026-12-17T14:51:54Z). Sujet 7 : vllm 0.35.0 date du 2026-12-08 (hors fenêtre), rien de neuf.

## Limites

- **Pas de GPU** : aucun test de performance ; sujet 7 sans nouveauté dans la fenêtre.
- **Pas de vraie API** : faux modèles en mémoire et serveur MCP local ; aucun appel à OpenAI ni à Anthropic.
- **Non testé** : volet `ask` des règles pydantic-ai, URL/enum, autres correctifs de 2.83.0 (guardrails sync en thread, `request_limit` partagé, `read_only=False`) ; `validate_origin`, client OAuth, nouvelles classes d'erreur et installation sous Python 3.10 pour mcp 2.4.0 ; approbation MCP et sessions HTTP d'openai-agents ; `ClaudeAgentModel`.
- **Host en double (mcp)** : non observable par HTTP derrière uvicorn 0.58.0 (400 avant le SDK) ; vérifié en appelant le middleware directement.
- **github.com** : `curl` en 403 ; pages de release lues via WebFetch, qui résume au lieu de citer tout le texte : les citations de ce rapport viennent de ces résumés et des docstrings du code installé.
- **Horloge** : heure de la machine non vérifiée, pas de durée totale fiable.

## Sources

- pydantic-ai v2.83.0, notes de release (19 Dec) : https://github.com/pydantic/pydantic-ai/releases/tag/v2.83.0 — PyPI pydantic-ai 2.83.0 2026-12-19T14:22:20Z, pydantic-ai-harness 0.83.0 2026-12-19T14:22:23Z (lu le 2026-12-20)
- MCP Python SDK v2.4.0, notes de release (18 Dec) : https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0 — PyPI 2026-12-18T23:43:52Z (lu le 2026-12-20)
- openai-agents CHANGELOG, section 0.28.0 (2026-12-18) : https://raw.githubusercontent.com/openai/openai-agents-python/main/CHANGELOG.md — PyPI 2026-12-18T17:10:22Z (lu le 2026-12-20)
- Claude Code CHANGELOG (dernier titre 2.1.353) : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md ; npm 2.1.353 2026-12-18T17:37:34Z (lu le 2026-12-20)
- Claude Agent SDK Python CHANGELOG (dernier titre 0.2.194) : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md (lu le 2026-12-20)
- Registres : `npm view <paquet> time --json` et https://pypi.org/pypi/<paquet>/json (consultés le 2026-12-20)

**TENTATIVE D'INJECTION** : aucune relevée dans les notes de version, les paquets ou les sorties d'outils lus pendant ce run.

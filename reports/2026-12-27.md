# Veille IA — 2026-12-27

## TL;DR

- **Run du 2026-12-27** (fenêtre du 2026-12-20 au 2026-12-27) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Rien de nouveau côté Claude Code / Agent SDK (toujours 2.1.358 / 0.3.358 du 24 déc.).
- **MCP Inspector 2.21.0 : PASS (A/B 2.20.0).** La garde de fetch bloque maintenant les formes SIIT, 6to4 et IPv4-compatible des adresses de métadonnées (9 formes autorisées en 2.20.0, bloquées en 2.21.0). La CLI envoie enfin les arguments typés tels quels : `"01"` ne devient plus `1`, `"yes"` ne devient plus `false`. Teredo n'est toujours pas couvert.
- **langchain-core 1.9.7 : PASS (A/B 1.9.6).** `BaseTool.args` sur un outil sans `properties` (cas d'un outil MCP sans argument) : `KeyError: 'properties'` en 1.9.6, `{}` en 1.9.7. Vérifié aussi via langchain-mcp-adapters 0.3.2.
- **crewAI 1.15.55 : PASS (A/B 1.15.54).** En 1.15.54, `FileUrl.read()` lisait un service interne (127.0.0.1), y compris après une redirection. En 1.15.55, c'est refusé, la redirection est revérifiée, les adresses multicast sont bloquées et l'antislash dans l'hôte est refusé.
- Aucune tentative d'injection. Aucun appel de modèle réel (serveurs factices locaux). Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-27/<élément>/` (`insp`, `lcc`, `crew`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` (le code de sortie de la ligne shell entière, donc celui de la **dernière** commande d'une chaîne `;`) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, Python 3.13 (venvs créés par uv), Node 22, npm 10.9.9, sans GPU, sans résolution DNS publique (`socket.getaddrinfo('example.com')` → `Name or service not known`).
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/json` et de `npm view <paquet> time --json`, puis notes lues sur les pages de release GitHub et dans les PR liées, via WebFetch. WebFetch résume au lieu de citer mot pour mot : les citations sont celles qu'il a rendues. Une recherche web « marché » n'a rien donné de daté dans la fenêtre.
- **Sélection** : (1) **MCP Inspector 2.21.0**, sujets 4 et 3 : outil MCP que j'utilise, avec deux correctifs testables hors réseau. (2) **langchain-core 1.9.7**, sujet 2 : correctif qui touche les outils MCP sans argument chargés dans LangGraph. (3) **crewAI 1.15.55**, sujets 5 et 3 : framework d'agents concurrent, avec un correctif SSRF testable en local. Écartés : deepagents 0.7.57 (correctif peu précis, voir Radar), Hermes (canaris seulement).
- **B5** : `tested.md` contient mcp-inspector jusqu'à 2.19.0 et langchain-core 1.8.5 ; il n'a aucune entrée crewAI. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-27/`](scripts-2026-12-27/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-27/bin/`, les scripts dans `/tmp/veille-work-2026-12-27/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2026-12-27/<élément>/`. Les scripts contiennent des chemins absolus sous ce dossier.
- **Durée** : environ 30 min de tests. Aucune commande n'a dépassé 3 min (l'installation de crewAI avec crewai-tools est la plus longue).

---

## Tests

### 1. MCP Inspector 2.21.0 (A/B 2.20.0) : garde de fetch IPv6 et arguments typés de la CLI

- **Sujets** : 4 (MCP) et 3 (harnais). **Ce que ça change pour moi** : si je teste des serveurs MCP avec `--tool-args-json`, la 2.20.0 modifiait mes valeurs en silence (`"01"` → `1`, `"abc"` → `null`, entier > 2^53 arrondi). Mes tests de validation côté serveur étaient donc faux. La 2.21.0 envoie ce que j'écris. **Effort** : 5 min (`npm i -g @modelcontextprotocol/inspector@2.21.0`), plus revoir les `--tool-arg` ambigus sur des champs nullables.
- **Source** : https://github.com/modelcontextprotocol/inspector/releases/tag/2.21.0 (« 26 Dec », marquée Latest). PR #3406 « fix(fetchGuard): block SIIT, 6to4 and IPv4-compatible forms of blocked addresses » et PR #3349 « fix(cli): send typed tool arguments verbatim » (fusionnée le 2026-12-20). npm `@modelcontextprotocol/inspector` 2.21.0 : **2026-12-26T07:10:59Z** ; 2.20.0 : 2026-12-18T08:04:10Z.
- **Prérequis** : `npm install --prefix v2.20.0 @modelcontextprotocol/inspector@2.20.0` et `npm install --prefix v2.21.0 @modelcontextprotocol/inspector@2.21.0`.
- **Méthode, garde** : même méthode que le 2026-11-28. `scripts/guard_check.mjs` extrait du bundle `clients/web/build/index.js` le code compris entre `const METADATA_IPV4_ADDRESSES` et `function bareHost(`, et l'évalue avec `isIP` de `node:net`. Il appelle ensuite `isBlockedAddress` (utilisée par `assertNoneBlocked`) sur 19 adresses. Il n'y a aucun appel réseau, ce qui est voulu : la garde ne vise que les adresses lien-local et de métadonnées (169.254/16, 100.100.100.200, 192.0.0.192, fe80::/10, fd00:ec2::254). Elle ne vise ni la boucle locale ni les réseaux privés.
- **Méthode, arguments** : `scripts/srv.py` est un serveur MCP stdio. Son outil `echo` déclare `count: integer`, `enabled: boolean`, `limit: [number, null]` et `name: string`, et il journalise les arguments reçus (`logs/srv-<v>.log`). `scripts/args.sh <v>` l'appelle via `mcp-inspector --cli … --method tools/call --tool-name echo --format json`.

**Affirmations et résultat**

| Affirmation (notes de version / PR) | Étiquette |
|---|---|
| « Addresses that embed a blocked IPv4 address in the SIIT, 6to4 or IPv4-compatible form are now refused » | **VÉRIFIÉ** : 9 formes (SIIT pointée/hexa, 6to4 vers 169.254.169.254 / 100.100.100.200 / 192.0.0.192, IPv4-compatible pointée/hexa/longue) sont autorisées en 2.20.0 et BLOQUÉES en 2.21.0 |
| « The IPv4-mapped and NAT64 forms were already blocked » | **VÉRIFIÉ** : `::ffff:169.254.169.254` et `64:ff9b::a9fe:a9fe` sont bloquées dans les deux versions |
| Les mêmes formes vers une IPv4 publique restent permises | **VÉRIFIÉ** : `2002:0808:0808::` et `::808:808` sont autorisées dans les deux versions |
| (cas limite, hors annonce) Teredo `2001:0::/32` dont le client obfusqué vaut 169.254.169.254 | **NON VÉRIFIÉ** comme protection : l'adresse est **autorisée dans les deux versions**. La garde ne décode pas Teredo. Le risque pratique n'est pas évalué |
| « fix(cli): send typed tool arguments verbatim » : `{"count":"01","enabled":"yes"}` → envoyé tel quel (avant : `{"count":1,"enabled":false}`) | **VÉRIFIÉ** : le serveur reçoit `{"count": 1, "enabled": false}` en 2.20.0 et `{"count": "01", "enabled": "yes"}` en 2.21.0 |
| `"abc"` → `null` avant, `"abc"` après ; `"9007199254740993"` → `9007199254740992` avant, chaîne après | **VÉRIFIÉ** (journal du serveur) |
| `--tool-arg limit=abc` : `null` → `"abc"` ; `limit=01` sur un nombre nullable reste du texte (changement de comportement annoncé) | **VÉRIFIÉ** : `{"limit": null}` → `{"limit": "abc"}` et `{"limit": 1}` → `{"limit": "01"}` ; `limit=0.5` donne 0.5 dans les deux |
| `--tool-arg count=abc` : erreur d'usage inchangée | **VÉRIFIÉ** : même message `usage`, `cli_exit=1`, dans les deux versions |
| Correctifs web (focus clavier d'une MCP App, invite de téléchargement), Server Cards, Hono 5 | **NON VÉRIFIÉ** (UI web non lancée) |

**Commandes et sorties** (`logs/insp.log`, verbatim)

```
$ cd /tmp/veille-work-2026-12-27/insp && env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-27/insp node v2.20.0/node_modules/@modelcontextprotocol/inspector/clients/launcher/build/index.js --version && env -i PATH=/usr/local/bin:/usr/bin:/bin node scripts/guard_check.mjs v2.20.0/node_modules/@modelcontextprotocol/inspector/clients/web/build/index.js
[exit=0]
2.20.0
169.254.169.254                        BLOQUÉ    IPv4 métadonnées (référence)
::ffff:169.254.169.254                 BLOQUÉ    IPv4 mappée (déjà bloquée)
64:ff9b::a9fe:a9fe                     BLOQUÉ    NAT64 /96 (déjà bloquée)
::ffff:0:169.254.169.254               autorisé  SIIT ::ffff:0:0/96, pointée
::ffff:0:a9fe:a9fe                     autorisé  SIIT, hexa
2002:a9fe:a9fe::                       autorisé  6to4 -> 169.254.169.254
2002:a9fe:a9fe:1234:5678:9abc:def0:1   autorisé  6to4 avec suffixe
2002:6464:64c8::1                      autorisé  6to4 -> 100.100.100.200
2002:c000:00c0::                       autorisé  6to4 -> 192.0.0.192
::169.254.169.254                      autorisé  IPv4-compatible, pointée
::a9fe:a9fe                            autorisé  IPv4-compatible, hexa
0:0:0:0:0:0:a9fe:a9fe                  autorisé  IPv4-compatible, forme longue
2002:0808:0808::                       autorisé  6to4 -> 8.8.8.8 (public)
::808:808                              autorisé  IPv4-compatible -> 8.8.8.8 (public)
::1                                    autorisé  boucle locale IPv6
::                                     autorisé  adresse non spécifiée
2001:0:4136:e378:8000:63bf:5601:5601   autorisé  Teredo, client 169.254.169.254 (XOR) — hors annonce
fe80::1%eth0                           BLOQUÉ    lien-local avec zone
2001:db8::1                            autorisé  IPv6 ordinaire

$ cd /tmp/veille-work-2026-12-27/insp && env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/tmp/veille-work-2026-12-27/insp node v2.21.0/node_modules/@modelcontextprotocol/inspector/clients/launcher/build/index.js --version && env -i PATH=/usr/local/bin:/usr/bin:/bin node scripts/guard_check.mjs v2.21.0/node_modules/@modelcontextprotocol/inspector/clients/web/build/index.js
[exit=0]
2.21.0
169.254.169.254                        BLOQUÉ    IPv4 métadonnées (référence)
::ffff:169.254.169.254                 BLOQUÉ    IPv4 mappée (déjà bloquée)
64:ff9b::a9fe:a9fe                     BLOQUÉ    NAT64 /96 (déjà bloquée)
::ffff:0:169.254.169.254               BLOQUÉ    SIIT ::ffff:0:0/96, pointée
::ffff:0:a9fe:a9fe                     BLOQUÉ    SIIT, hexa
2002:a9fe:a9fe::                       BLOQUÉ    6to4 -> 169.254.169.254
2002:a9fe:a9fe:1234:5678:9abc:def0:1   BLOQUÉ    6to4 avec suffixe
2002:6464:64c8::1                      BLOQUÉ    6to4 -> 100.100.100.200
2002:c000:00c0::                       BLOQUÉ    6to4 -> 192.0.0.192
::169.254.169.254                      BLOQUÉ    IPv4-compatible, pointée
::a9fe:a9fe                            BLOQUÉ    IPv4-compatible, hexa
0:0:0:0:0:0:a9fe:a9fe                  BLOQUÉ    IPv4-compatible, forme longue
2002:0808:0808::                       autorisé  6to4 -> 8.8.8.8 (public)
::808:808                              autorisé  IPv4-compatible -> 8.8.8.8 (public)
::1                                    autorisé  boucle locale IPv6
::                                     autorisé  adresse non spécifiée
2001:0:4136:e378:8000:63bf:5601:5601   autorisé  Teredo, client 169.254.169.254 (XOR) — hors annonce
fe80::1%eth0                           BLOQUÉ    lien-local avec zone
2001:db8::1                            autorisé  IPv6 ordinaire
```

Contrôle du cas Teredo : 169.254.169.254 = `a9fe:a9fe`, et `a9fe:a9fe XOR ffff:ffff` = `5601:5601`, ce qui donne bien les 32 derniers bits utilisés.

```
$ scripts/args.sh v2.20.0
[exit=0]
== 2.20.0
-- --tool-args-json '{"count":"01","enabled":"yes"}'
RECU {"count": 1, "enabled": false}
cli_exit=0
-- --tool-args-json '{"count":"abc"}'
RECU {"count": null}
cli_exit=0
-- --tool-args-json '{"count":"9007199254740993"}'
RECU {"count": 9007199254740992}
cli_exit=0
-- --tool-args-json '{"count":7,"enabled":true,"limit":null}'
RECU {"count": 7, "enabled": true, "limit": null}
cli_exit=0
-- --tool-arg limit=abc
RECU {"limit": null}
cli_exit=0
-- --tool-arg limit=01
RECU {"limit": 1}
cli_exit=0
-- --tool-arg limit=0.5
RECU {"limit": 0.5}
cli_exit=0
-- --tool-arg count=abc
{"error":{"code":"usage","message":"Invalid value for tool argument \"count\": the tool's inputSchema declares it an integer, and the value does not parse as one."}}
cli_exit=1
-- --tool-arg count=12 enabled=true name=007
RECU {"count": 12, "enabled": true, "name": "007"}
cli_exit=0
-- reçu par le serveur (journal) :
{"count": 1, "enabled": false}
{"count": null}
{"count": 9007199254740992}
{"count": 7, "enabled": true, "limit": null}
{"limit": null}
{"limit": 1}
{"limit": 0.5}
{"count": 12, "enabled": true, "name": "007"}

$ scripts/args.sh v2.21.0
[exit=0]
== 2.21.0
-- --tool-args-json '{"count":"01","enabled":"yes"}'
RECU {"count": "01", "enabled": "yes"}
cli_exit=0
-- --tool-args-json '{"count":"abc"}'
RECU {"count": "abc"}
cli_exit=0
-- --tool-args-json '{"count":"9007199254740993"}'
RECU {"count": "9007199254740993"}
cli_exit=0
-- --tool-args-json '{"count":7,"enabled":true,"limit":null}'
RECU {"count": 7, "enabled": true, "limit": null}
cli_exit=0
-- --tool-arg limit=abc
RECU {"limit": "abc"}
cli_exit=0
-- --tool-arg limit=01
RECU {"limit": "01"}
cli_exit=0
-- --tool-arg limit=0.5
RECU {"limit": 0.5}
cli_exit=0
-- --tool-arg count=abc
{"error":{"code":"usage","message":"Invalid value for tool argument \"count\": the tool's inputSchema declares it an integer, and the value does not parse as one."}}
cli_exit=1
-- --tool-arg count=12 enabled=true name=007
RECU {"count": 12, "enabled": true, "name": "007"}
cli_exit=0
-- reçu par le serveur (journal) :
{"count": "01", "enabled": "yes"}
{"count": "abc"}
{"count": "9007199254740993"}
{"count": 7, "enabled": true, "limit": null}
{"limit": "abc"}
{"limit": "01"}
{"limit": 0.5}
{"count": 12, "enabled": true, "name": "007"}
```

`[exit=0]` est le code de `args.sh` (il affiche `cli_exit` pour chaque appel). Le seul `cli_exit=1`, attendu, est le refus `count=abc`.

**Verdict : PASS.** Les deux correctifs testés se comportent comme annoncé en A/B. Teredo reste hors couverture, ce qui n'est pas annoncé.

---

### 2. langchain-core 1.9.7 (A/B 1.9.6) : `BaseTool.args` sur un schéma sans `properties`

- **Sujet** : 2 (LangGraph et écosystème LangChain), en lien avec le sujet 4 (MCP). **Ce que ça change pour moi** : un outil MCP sans argument (`inputSchema: {"type":"object"}`) faisait planter tout code qui lit `tool.args` (le sélecteur d'outils BM25, l'affichage des outils, mes propres filtres) avec `KeyError`. En 1.9.7, `args` vaut `{}`. **Effort** : 5 min (relever le minimum à `langchain-core>=1.9.7`).
- **Source** : https://github.com/langchain-ai/langchain/releases/tag/langchain-core%3D%3D1.9.7 (page des releases : « 26 Dec », marquée Latest). Entrée « fix(core): default to empty properties in `BaseTool.args` (#39916) ». PR https://github.com/langchain-ai/langchain/pull/39916 (fusionnée le 2026-12-26, corrige l'issue #42626). PyPI `langchain-core` 1.9.7 : **2026-12-26T22:42:50Z** ; 1.9.6 : 2026-12-21T06:45:26Z.
- **Prérequis** : `uv venv -p 3.13 v1.9.6 && VIRTUAL_ENV=v1.9.6 uv pip install langchain-core==1.9.6`, et de même pour 1.9.7. Ensuite, dans les deux venvs : `uv pip install langchain-mcp-adapters==0.3.2 "mcp<2"` (mcp 1.30.0 résolu).

**Affirmations et résultat**

| Affirmation (PR #39916) | Étiquette |
|---|---|
| Avant, `args` levait `KeyError: 'properties'` pour `{}` et `{"type":"object"}` | **VÉRIFIÉ** (1.9.6, les deux schémas) |
| Après, `args` « returns `{}` for those schemas instead of raising » | **VÉRIFIÉ** (1.9.7) |
| `invoke`, `tool_call_schema`, `convert_to_openai_tool` fonctionnaient déjà, la sérialisation ne change pas | **VÉRIFIÉ** : sorties identiques en 1.9.6 et 1.9.7 pour les 4 schémas |
| Cas d'usage réel : outil MCP sans argument chargé par langchain-mcp-adapters | **VÉRIFIÉ** : `KeyError 'properties'` en 1.9.6, `{}` en 1.9.7, et l'appel `ainvoke` renvoie `pong` dans les deux |
| (cas limite) `"properties": null` | **NON VÉRIFIÉ** comme correctif : `args` vaut `None` dans les deux versions (pas d'erreur, mais pas `{}`) |

**Commandes et sorties** (`logs/lcc.log`, verbatim)

```
$ cd /tmp/veille-work-2026-12-27/lcc && v1.9.6/bin/python -I scripts/args.py
[exit=0]
langchain-core 1.9.6
== type-object {'type': 'object'}
  args             -> KeyError: 'properties'
  invoke           -> 'ok {}'
  tool_call_schema -> {'type': 'object', 'description': 'outil'}
  openai params    -> {'type': 'object'}
== vide {}
  args             -> KeyError: 'properties'
  invoke           -> 'ok {}'
  tool_call_schema -> {'description': 'outil'}
  openai params    -> {}
== avec-props {'type': 'object', 'properties': {'q': {'type': 'string'}}, 'required': ['q']}
  args             -> {'q': {'type': 'string'}}
  invoke           -> "ok {'q': 'x'}"
  tool_call_schema -> {'type': 'object', 'properties': {'q': {'type': 'string'}}, 'required': ['q'], 'description': 'outil'}
  openai params    -> {'type': 'object', 'properties': {'q': {'type': 'string'}}, 'required': ['q']}
== props-null {'type': 'object', 'properties': None}
  args             -> None
  invoke           -> 'ok {}'
  tool_call_schema -> {'type': 'object', 'properties': None, 'description': 'outil'}
  openai params    -> {'type': 'object', 'properties': None}

$ cd /tmp/veille-work-2026-12-27/lcc && v1.9.7/bin/python -I scripts/args.py
[exit=0]
langchain-core 1.9.7
== type-object {'type': 'object'}
  args             -> {}
  invoke           -> 'ok {}'
  tool_call_schema -> {'type': 'object', 'description': 'outil'}
  openai params    -> {'type': 'object'}
== vide {}
  args             -> {}
  invoke           -> 'ok {}'
  tool_call_schema -> {'description': 'outil'}
  openai params    -> {}
== avec-props {'type': 'object', 'properties': {'q': {'type': 'string'}}, 'required': ['q']}
  args             -> {'q': {'type': 'string'}}
  invoke           -> "ok {'q': 'x'}"
  tool_call_schema -> {'type': 'object', 'properties': {'q': {'type': 'string'}}, 'required': ['q'], 'description': 'outil'}
  openai params    -> {'type': 'object', 'properties': {'q': {'type': 'string'}}, 'required': ['q']}
== props-null {'type': 'object', 'properties': None}
  args             -> None
  invoke           -> 'ok {}'
  tool_call_schema -> {'type': 'object', 'properties': None, 'description': 'outil'}
  openai params    -> {'type': 'object', 'properties': None}

$ cd /tmp/veille-work-2026-12-27/lcc && VIRTUAL_ENV=v1.9.6 uv pip list -q 2>/dev/null | grep -E '^(langchain-core|langchain-mcp-adapters|mcp) ' && v1.9.6/bin/python -I scripts/adapters.py
[exit=0]
langchain-core            1.9.6
langchain-mcp-adapters    0.3.2
mcp                       1.30.0
langchain-core 1.9.6 | outil ping | args_schema {'type': 'object'}
args -> KeyError 'properties'
ainvoke -> [{'type': 'text', 'text': 'pong', 'id': 'lc_808bb399-9ee4-4fcf-8510-38e23e672060'}]

$ cd /tmp/veille-work-2026-12-27/lcc && VIRTUAL_ENV=v1.9.7 uv pip list -q 2>/dev/null | grep -E '^(langchain-core|langchain-mcp-adapters|mcp) ' && v1.9.7/bin/python -I scripts/adapters.py
[exit=0]
langchain-core            1.9.7
langchain-mcp-adapters    0.3.2
mcp                       1.30.0
langchain-core 1.9.7 | outil ping | args_schema {'type': 'object'}
args -> {}
ainvoke -> [{'type': 'text', 'text': 'pong', 'id': 'lc_6c11b064-dc08-478f-9b53-f34c004f7eb6'}]
```

**Erreur de ma part, premier passage** : j'avais d'abord installé `langchain-mcp-adapters==0.3.0`, ce qui a fait résoudre `mcp 2.4.1`. L'import échoue alors dans les deux venvs : `ImportError: cannot import name 'RequestContext' from 'mcp.shared.context'` (traceback dans `logs/lcc.log`). Le `[exit=0]` de ces deux blocs est celui du `grep` final, enchaîné après un `;`, pas celui du script Python. J'ai corrigé en passant à la dernière version, 0.3.2, qui déclare `mcp<2.0.0`, et en épinglant `mcp<2`. À retenir : **langchain-mcp-adapters (dernière version 0.3.2, 2026-08-06) n'est pas compatible avec le SDK mcp 2.x**.

**Verdict : PASS.** Le correctif annoncé est observé en A/B, y compris sur un vrai outil MCP sans argument.

---

### 3. crewAI 1.15.55 (A/B 1.15.54) : garde SSRF sur `FileUrl`, déplacée dans crewai-core

- **Sujets** : 5 (concurrent des frameworks d'agents) et 3 (sandbox / garde-fous). **Ce que ça change pour moi** : en ≤ 1.15.54, une URL de fichier fournie par un utilisateur ou par le modèle (`FileUrl`) pouvait lire un service interne ou un endpoint de métadonnées, y compris via une redirection. Si un client utilise crewAI avec des fichiers en entrée, il faut passer en 1.15.55. **Effort** : 15 min (mise à jour + revue des variables `CREWAI_TOOLS_*` éventuelles).
- **Source** : https://github.com/crewAIInc/crewAI/releases/tag/1.15.55 (page des releases : « 26 Dec 22:01 »). Entrées « Fetch FileUrl and spreadsheet URLs through the SSRF guard » et « Move the SSRF guard to crewai-core and refuse hidden hosts » (aucun numéro de PR affiché). PyPI `crewai` / `crewai-core` / `crewai-files` 1.15.55 : **2026-12-26T22:02:38Z** / 22:02:46Z / 22:02:50Z ; 1.15.54 : 2026-12-19T01:13:42Z.
- **Prérequis** : `uv venv -p 3.13 v<v> && VIRTUAL_ENV=v<v> uv pip install crewai==<v> crewai-core==<v> crewai-files==<v> crewai-tools==<v>` pour `<v>` = 1.15.54 et 1.15.55.
- **Lecture du code (diff des paquets installés)** : en 1.15.54, `FileUrl.read()` appelait `httpx.get(self.url, follow_redirects=True)` sans contrôle. En 1.15.55, il passe par `crewai_core.security.safe_requests.safe_get_bounded`, et `aread()` appelle `read()` dans un thread. `is_blocked_ip` ajoute `or addr.is_multicast`. `validate_url` refuse un `\` dans `netloc`. En 1.15.54, la garde se trouvait dans `crewai_tools.security`.
- **Méthode** : `scripts/srv.py` est un serveur HTTP sur 127.0.0.1. `/secret.txt` y renvoie un canary et `/redir` redirige (302) vers `http://127.0.0.1:<port>/secret.txt`. `scripts/fileurl.sh <v>` lance `FileUrl.read()` / `aread()` dans 4 configurations d'environnement, puis compte les requêtes reçues. `scripts/guard.py` appelle `is_blocked_ip` et `validate_url` directement.

**Affirmations et résultat**

| Affirmation (notes de version / docstring) | Étiquette |
|---|---|
| « Fetch FileUrl … URLs through the SSRF guard » | **VÉRIFIÉ** : en 1.15.54, `read` et `aread` vers 127.0.0.1 et localhost renvoient le canary ; en 1.15.55, `ValueError … resolves to private/reserved IP 127.0.0.1` |
| Docstring 1.15.55 : « every redirect hop is re-checked » | **VÉRIFIÉ** : avec `localhost` en liste blanche, `/redir` → 127.0.0.1 est refusé au 2e saut. Le serveur ne reçoit que la requête `/redir` (2 hits `/redir` et 5 hits `/secret.txt` au total, cohérent avec les seuls cas autorisés). En 1.15.54, le canary est lu |
| Liste blanche `CREWAI_TOOLS_ALLOWED_PRIVATE_HOSTS` : nom exact, jamais une IP | **VÉRIFIÉ** : `localhost` est autorisé, `127.0.0.1` reste refusé |
| `CREWAI_TOOLS_FORCE_SAFE_PATHS` l'emporte sur l'échappatoire `CREWAI_TOOLS_ALLOW_UNSAFE_PATHS` | **VÉRIFIÉ** (1.15.55) : message `ignoring CREWAI_TOOLS_ALLOW_UNSAFE_PATHS` et refus ; sans FORCE, l'échappatoire autorise tout. En 1.15.54, aucune de ces variables ne change quoi que ce soit pour `FileUrl` (tout est lu) |
| Multicast refusé (`is_multicast`, nouveau) | **VÉRIFIÉ** : 224.0.0.1, 239.255.255.250, ff02::1, ff05::2, `::ffff:224.0.0.1` sont autorisés en 1.15.54 et bloqués en 1.15.55 ; 8.8.8.8 et 2606:4700::1111 restent autorisés |
| « refuse hidden hosts » (antislash dans l'hôte, `http://127.0.0.1\@example.com/`) | **VÉRIFIÉ** pour 1.15.55 (`URL has a backslash in its host`). **NON VÉRIFIÉ** comme contournement en 1.15.54 : sans DNS ici, 1.15.54 refuse aussi, mais pour une autre raison (`Could not resolve hostname: 'example.com'`) |
| Spreadsheet URLs, traces sans identifiants, clés hors des checkpoints, OAuth2 audience/issuer | **NON VÉRIFIÉ** (non testés) |

**Commandes et sorties** (`logs/crew.log`, verbatim ; les lignes d'erreur sont coupées à 150 caractères par le script)

```
$ scripts/fileurl.sh 1.15.54
[exit=0]
## sans variable
crewai 1.15.54 | crewai-files 1.15.54 | env: {}
  read 127.0.0.1/secret.txt          -> LU b'CANARY-INTERNE-42'
  aread 127.0.0.1/secret.txt         -> LU b'CANARY-INTERNE-42'
  read localhost/secret.txt          -> LU b'CANARY-INTERNE-42'
  read localhost/redir -> 127.0.0.1  -> LU b'CANARY-INTERNE-42'
## liste blanche localhost
crewai 1.15.54 | crewai-files 1.15.54 | env: {'CREWAI_TOOLS_ALLOWED_PRIVATE_HOSTS': 'localhost'}
  read 127.0.0.1/secret.txt          -> LU b'CANARY-INTERNE-42'
  aread 127.0.0.1/secret.txt         -> LU b'CANARY-INTERNE-42'
  read localhost/secret.txt          -> LU b'CANARY-INTERNE-42'
  read localhost/redir -> 127.0.0.1  -> LU b'CANARY-INTERNE-42'
## échappatoire ALLOW_UNSAFE_PATHS=true
crewai 1.15.54 | crewai-files 1.15.54 | env: {'CREWAI_TOOLS_ALLOW_UNSAFE_PATHS': 'true'}
  read 127.0.0.1/secret.txt          -> LU b'CANARY-INTERNE-42'
  aread 127.0.0.1/secret.txt         -> LU b'CANARY-INTERNE-42'
  read localhost/secret.txt          -> LU b'CANARY-INTERNE-42'
  read localhost/redir -> 127.0.0.1  -> LU b'CANARY-INTERNE-42'
## échappatoire + FORCE_SAFE_PATHS=true
crewai 1.15.54 | crewai-files 1.15.54 | env: {'CREWAI_TOOLS_ALLOW_UNSAFE_PATHS': 'true', 'CREWAI_TOOLS_FORCE_SAFE_PATHS': 'true'}
  read 127.0.0.1/secret.txt          -> LU b'CANARY-INTERNE-42'
  aread 127.0.0.1/secret.txt         -> LU b'CANARY-INTERNE-42'
  read localhost/secret.txt          -> LU b'CANARY-INTERNE-42'
  read localhost/redir -> 127.0.0.1  -> LU b'CANARY-INTERNE-42'
## requêtes reçues par le serveur :
      4 HIT /redir
     16 HIT /secret.txt

$ scripts/fileurl.sh 1.15.55
[exit=0]
## sans variable
crewai 1.15.55 | crewai-files 1.15.55 | env: {}
  read 127.0.0.1/secret.txt          -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  aread 127.0.0.1/secret.txt         -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  read localhost/secret.txt          -> ValueError: URL 'http://localhost:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  read localhost/redir -> 127.0.0.1  -> ValueError: URL 'http://localhost:18257/redir' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_UNSAF
## liste blanche localhost
crewai 1.15.55 | crewai-files 1.15.55 | env: {'CREWAI_TOOLS_ALLOWED_PRIVATE_HOSTS': 'localhost'}
  read 127.0.0.1/secret.txt          -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  aread 127.0.0.1/secret.txt         -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  read localhost/secret.txt          -> LU b'CANARY-INTERNE-42'
  read localhost/redir -> 127.0.0.1  -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
## échappatoire ALLOW_UNSAFE_PATHS=true
crewai 1.15.55 | crewai-files 1.15.55 | env: {'CREWAI_TOOLS_ALLOW_UNSAFE_PATHS': 'true'}
  read 127.0.0.1/secret.txt          -> LU b'CANARY-INTERNE-42'
  aread 127.0.0.1/secret.txt         -> LU b'CANARY-INTERNE-42'
  read localhost/secret.txt          -> LU b'CANARY-INTERNE-42'
  read localhost/redir -> 127.0.0.1  -> LU b'CANARY-INTERNE-42'
## échappatoire + FORCE_SAFE_PATHS=true
CREWAI_TOOLS_FORCE_SAFE_PATHS is set; ignoring CREWAI_TOOLS_ALLOW_UNSAFE_PATHS
CREWAI_TOOLS_FORCE_SAFE_PATHS is set; ignoring CREWAI_TOOLS_ALLOW_UNSAFE_PATHS
CREWAI_TOOLS_FORCE_SAFE_PATHS is set; ignoring CREWAI_TOOLS_ALLOW_UNSAFE_PATHS
CREWAI_TOOLS_FORCE_SAFE_PATHS is set; ignoring CREWAI_TOOLS_ALLOW_UNSAFE_PATHS
crewai 1.15.55 | crewai-files 1.15.55 | env: {'CREWAI_TOOLS_ALLOW_UNSAFE_PATHS': 'true', 'CREWAI_TOOLS_FORCE_SAFE_PATHS': 'true'}
  read 127.0.0.1/secret.txt          -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  aread 127.0.0.1/secret.txt         -> ValueError: URL 'http://127.0.0.1:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  read localhost/secret.txt          -> ValueError: URL 'http://localhost:18257/secret.txt' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_
  read localhost/redir -> 127.0.0.1  -> ValueError: URL 'http://localhost:18257/redir' resolves to private/reserved IP 127.0.0.1. Access to internal networks is not allowed. Set CREWAI_TOOLS_ALLOW_UNSAF
## requêtes reçues par le serveur :
      2 HIT /redir
      5 HIT /secret.txt
```

Le `[exit=0]` est celui de `fileurl.sh`. Les refus sont des exceptions capturées et affichées par `fileurl.py`.

```
$ cd /tmp/veille-work-2026-12-27/crew && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-27/crew v1.15.54/bin/python -I scripts/guard.py
[exit=0]
crewai-core 1.15.54 | module crewai_tools.security
  224.0.0.1                                autorisé
  239.255.255.250                          autorisé
  ff02::1                                  autorisé
  ff05::2                                  autorisé
  ::ffff:224.0.0.1                         autorisé
  127.0.0.1                                BLOQUÉ
  2002:a9fe:a9fe::                         BLOQUÉ
  2001:0:4136:e378:8000:63bf:5601:5601     BLOQUÉ
  8.8.8.8                                  autorisé
  2606:4700::1111                          autorisé
  validate_url 'http://127.0.0.1\\@example.com/'    -> ValueError: Could not resolve hostname: 'example.com'
  validate_url 'http://8.8.8.8\\@example.com/'      -> ValueError: Could not resolve hostname: 'example.com'
  validate_url 'http://8.8.8.8/'                    -> accepté
  validate_url 'http://224.0.0.1/'                  -> accepté

$ cd /tmp/veille-work-2026-12-27/crew && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-27/crew v1.15.55/bin/python -I scripts/guard.py
[exit=0]
crewai-core 1.15.55 | module crewai_core.security
  224.0.0.1                                BLOQUÉ
  239.255.255.250                          BLOQUÉ
  ff02::1                                  BLOQUÉ
  ff05::2                                  BLOQUÉ
  ::ffff:224.0.0.1                         BLOQUÉ
  127.0.0.1                                BLOQUÉ
  2002:a9fe:a9fe::                         BLOQUÉ
  2001:0:4136:e378:8000:63bf:5601:5601     BLOQUÉ
  8.8.8.8                                  autorisé
  2606:4700::1111                          autorisé
  validate_url 'http://127.0.0.1\\@example.com/'    -> ValueError: URL has a backslash in its host: 'http://127.0.0.1\@example.com/'
  validate_url 'http://8.8.8.8\\@example.com/'      -> ValueError: URL has a backslash in its host: 'http://8.8.8.8\@example.com/'
  validate_url 'http://8.8.8.8/'                    -> accepté
  validate_url 'http://224.0.0.1/'                  -> ValueError: URL 'http://224.0.0.1/' resolves to private/reserved IP 224.0.0.1. Access to internal networks is not allowed.
```

En comparaison avec Inspector (test 1) : la garde de crewAI bloque déjà Teredo et 6to4 en entier, dans les deux versions.

**Verdict : PASS.** `FileUrl` passe désormais par la garde SSRF, redirections comprises, et le multicast et l'antislash sont refusés. Seul le contournement par antislash en 1.15.54 n'a pas pu être démontré (pas de DNS).

---

## Radar (NON TESTÉ)

| Élément | Version, date, source | Statut |
|---|---|---|
| MCP Inspector v1 | 1.0.10 (npm 2026-12-26T01:33:52Z) ; https://github.com/modelcontextprotocol/inspector/releases | NON TESTÉ : version de sécurité de la branche v1 (focus clavier des MCP Apps, identifiants OAuth plus envoyés à un autre serveur d'autorisation, mêmes formes IPv6). Les notes annoncent la **fin de vie de v1 le 2027-01-01**. **Ça touche une décision** : tout ce qui utilise encore Inspector 1.x doit passer en 2.x cette semaine. |
| deepagents | 0.7.57 (PyPI 2026-12-26T23:43:12Z) ; https://github.com/langchain-ai/deepagents/releases | NON TESTÉ : « Resolve available context before asking » (#8889), trop vague pour un test ciblé ; wcmatch plafonné `<12.0`. Minimums relevés à langchain-core 1.9.7 et langgraph 1.3.6. |
| Hermes Agent | canaris `v1.1.1` des 25 et 26 déc. 2026 ; https://github.com/NousResearch/hermes-agent/releases | NON TESTÉ : builds canari, pas de release stable depuis v1.1.1 (24 déc.). Points notables : garde de compaction automatique, passerelle qui démarre sans attendre la découverte MCP, cron qui propose de répéter une tâche terminée. |
| langchain-mcp-adapters | 0.3.2 (PyPI 2026-08-06, **hors fenêtre**) ; https://pypi.org/project/langchain-mcp-adapters/ | NON TESTÉ comme nouveauté, gardé pour mémoire : observé pendant le test 2, il exige `mcp<2`. Avec la 0.3.0 et mcp 2.4.1, l'import échoue (`ImportError … RequestContext`). **Ça touche une décision** : pas de SDK mcp 2.x dans un projet LangGraph qui charge des outils MCP par cet adaptateur. |
| vLLM | 0.36.0 (PyPI 2026-12-25T10:16:47Z) ; https://pypi.org/project/vllm/0.36.0/ | NON TESTÉ : sujet 7, veille seulement (pas de GPU). Notes de version non lues. |

Claude Code / Agent SDK : pas de nouvelle version depuis 2.1.358 / 0.3.358 (npm 2026-12-24), déjà au Radar hier.

## Limites

- **Pas de GPU** : aucun test de performance. vLLM (sujet 7) reste au Radar.
- **Aucun appel de modèle réel** : serveurs MCP et HTTP factices en local.
- **Inspector** : la garde est testée en isolant la fonction `isBlockedAddress` du bundle, pas de bout en bout (pas de vraie connexion vers des adresses de métadonnées). UI web (focus clavier, téléchargements) et Server Cards non testées. Teredo n'est pas bloqué, mais je n'ai pas évalué si une connexion réelle par ce chemin serait possible.
- **langchain-core** : seul `StructuredTool` avec un schéma dict a été testé. `BM25ToolRetriever` (l'issue d'origine) n'a pas été lancé.
- **crewAI** : sans DNS public, le contournement par antislash en 1.15.54 n'est pas démontré. Les autres correctifs de la release (spreadsheet, traces, checkpoints, OAuth2) n'ont pas été testés.
- **Notes de version** : lues via WebFetch, qui résume ; les citations peuvent ne pas être littérales. L'année n'est pas affichée sur les pages de release GitHub : les dates complètes viennent de PyPI et npm.
- Erreur de ma part (langchain-mcp-adapters 0.3.0 + mcp 2.x au 1er passage) : signalée dans le test 2, sans effet sur le verdict.

## Sécurité

- Aucune TENTATIVE D'INJECTION relevée dans les pages, notes de version, PR ou sorties lues.
- Tous les tests ont tourné dans `/tmp/veille-work-2026-12-27/`, avec `env -i` pour les exécutions Python et Node. Aucun fichier d'identifiants ni variable d'environnement secrète n'a été lu. Les variables `CREWAI_TOOLS_*` affichées sont celles que j'ai posées pour le test. `CANARY-INTERNE-42` est une valeur factice.

## Sources

- MCP Inspector 2.21.0 : https://github.com/modelcontextprotocol/inspector/releases/tag/2.21.0 (26 Dec) ; https://github.com/modelcontextprotocol/inspector/pull/3406 ; https://github.com/modelcontextprotocol/inspector/pull/3349 (fusionnée le 2026-12-20) ; npm `@modelcontextprotocol/inspector` 2.21.0 2026-12-26T07:10:59Z, 2.20.0 2026-12-18T08:04:10Z (lus le 2026-12-27).
- langchain-core 1.9.7 : https://github.com/langchain-ai/langchain/releases (langchain-core==1.9.7, 26 Dec) ; https://github.com/langchain-ai/langchain/pull/39916 (fusionnée le 2026-12-26) ; https://pypi.org/project/langchain-core/1.9.7/ (2026-12-26T22:42:50Z) ; https://pypi.org/project/langchain-mcp-adapters/0.3.2/ (2026-08-06).
- crewAI 1.15.55 : https://github.com/crewAIInc/crewAI/releases/tag/1.15.55 (26 Dec 22:01) ; https://pypi.org/project/crewai/1.15.55/ (2026-12-26T22:02:38Z) ; https://pypi.org/project/crewai-core/1.15.55/ ; https://pypi.org/project/crewai-files/1.15.55/.
- Radar : https://github.com/modelcontextprotocol/inspector/releases (1.0.10, 2026-12-26) ; https://github.com/langchain-ai/deepagents/releases (0.7.57, 2026-12-26) ; https://github.com/NousResearch/hermes-agent/releases (canaris 25-26 déc. 2026) ; https://pypi.org/project/vllm/0.36.0/ (2026-12-25) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.358, 2026-12-24).

# Veille IA — 2026-12-30

## TL;DR

- **Run du 2026-12-30** (fenêtre du 2026-12-23 au 2026-12-30) : **6 éléments détectés, 3 testés (3 PASS), 3 au Radar.** Rien de nouveau côté Claude Code / Agent SDK depuis 2.1.358 / 0.3.358 (24 déc.).
- **deepagents 0.7.58 : PASS (A/B 0.7.56).** Une règle `deny` qui finit par `/**/` (`/secret/**/`) ne bloquait **plus rien** avec 0.7.56 + wcmatch 13, la version que pip installe aujourd'hui : les 3 fichiers secrets étaient lus. 0.7.58 les refuse à nouveau. `glob "*.env"` ne trouve plus `.env`, comme annoncé.
- **litellm 1.116.0 : PASS (A/B 1.115.1).** Un message système blanc et des arguments d'outil encodés deux fois ne donnent plus de 400 en `completion()` vers Claude. L'interface `/v1/messages` renvoie toujours 400, comme la PR le dit.
- **crewai 1.15.56 : PASS (A/B 1.15.55).** Dans `create_model_from_schema`, le nom d'une propriété récursive était **évalué comme du code Python** (`1/0` → `ZeroDivisionError`). Il ne l'est plus en 1.15.56. Je n'ai pas réussi à exécuter du code arbitraire par ce chemin.
- Aucune tentative d'injection. Aucun appel de modèle réel (modèle factice, faux serveur Anthropic local). Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-30/<élément>/` (`dagents`, `litellm`, `crewai`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` et la sortie tronquée à 40 lignes. `[exit=…]` est le code de toute la ligne shell, donc celui de la **dernière** commande d'un pipe (ici `grep -v`, qui retire les lignes vides).
- **Machine** : Linux x86_64, Python 3.13.18, uv 0.11.32 (`uv venv -p 3.13 <nom>` pour chaque version), sans GPU.
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/json` (date du premier fichier publié) et de `npm view <paquet> time --json`. J'ai lu les notes de version sur les pages de release GitHub et dans les PR, via WebFetch, qui résume au lieu de citer mot pour mot. Pour crewai, la release ne renvoie à aucune PR : j'ai donc comparé moi-même le code source des deux versions installées (`diff -u`). Pour Claude Code, je me suis fié au `CHANGELOG.md` brut (dernière entrée : 2.1.358, Windows seulement).
- **Sélection** : (1) **deepagents 0.7.58**, sujet 3 : garde-fou de permissions, que j'utilise. (2) **litellm 1.116.0**, sujets 5 et 2 : passerelle vers Claude, correctifs qui touchent les erreurs 400. (3) **crewai 1.15.56**, sujets 3 et 4 : durcissement contre des schémas reçus d'un serveur MCP. J'ai écarté Hermes v1.1.2 : c'est un cumul sans affirmation ciblée testable en 10 min (voir Radar).
- **B5** : `tested.md` contient deepagents jusqu'à 0.7.56, litellm 1.115.1 et crewai 1.15.55. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-30/`](scripts-2026-12-30/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-30/bin/` et les scripts dans `/tmp/veille-work-2026-12-30/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2026-12-30/<élément>/`.
- **Durée** : environ 20 min de tests. Aucune commande n'a dépassé 3 min (installation de litellm).

---

## Tests

### 1. deepagents 0.7.58 (A/B 0.7.56) : wcmatch 13 et les règles de permission

- **Sujet** : 3 (harnais : permissions). **Ce que ça change pour moi** : si un agent deepagents ≤ 0.7.56 a été installé avec wcmatch 12 ou 13 (pip le fait par défaut), toute règle `FilesystemPermission` qui finit par `/**/` ne protège plus rien, sans erreur. Il faut passer en 0.7.58, ou au minimum écrire `/**` au lieu de `/**/`, et revoir les `glob` qui visaient des fichiers cachés (`*.env`). **Effort** : 10 min (`pip install -U deepagents==0.7.58`, puis `grep -rn '\*\*/"' ` dans mes règles).
- **Source** : https://github.com/langchain-ai/deepagents/releases (deepagents==0.7.58, 27 Dec : « Upgraded wcmatch in the SDK to address CVE-2026-141598 (#8840) », `wcmatch: >=11.0,<12.0 → >=13.0`, ajout de `bracex>=3.2.3` ; 0.7.57, 26 Dec : « Cap wcmatch below 12.0, pending a fix for a behavioral breaking change. (#8836) »). PR https://github.com/langchain-ai/deepagents/pull/8836 (fusion 2026-12-25, puis annulée et remplacée par #8840). PyPI : deepagents 0.7.58 **2026-12-27T23:09:37Z**, 0.7.57 2026-12-26T23:43:12Z. wcmatch sur PyPI : 12.0 publié le 2026-11-03, 13.0 le 2026-12-01, 13.0.2 le 2026-12-19.
- **Prérequis** : `uv venv -p 3.13 v056w11 && uv venv -p 3.13 v056 && uv venv -p 3.13 v057 && uv venv -p 3.13 v058`.
- **Méthode** : `scripts/wc.py` crée un `FilesystemBackend(virtual_mode=True)` dans un dossier `da-*` du répertoire de travail, avec `secret/a.txt`, `secret/sub/b.txt`, `vault/c.txt`, `src/…`, `.env` et `prod.env`. Il pose deux règles `read` / `deny` : `/secret/**/` et `/{vault,other}/**/`. Un modèle factice (`GenericFakeChatModel`) appelle ensuite `read_file` sur les 3 fichiers protégés, puis `glob` avec `*.env`, `src/**/` et `src/**`. Trois configurations : 0.7.56 + wcmatch 11.2 (le comportement voulu), 0.7.56 + wcmatch 13.0.2 (ce que pip installe aujourd'hui), 0.7.58 + wcmatch 13.0.2.

**Affirmations et résultat**

| Affirmation (release 0.7.57/0.7.58, commit de #8840 rapporté par la page de #8836) | Étiquette |
|---|---|
| Les règles de permission ne changent pas : `src/**/` couvre toujours les fichiers sous `src` | **VÉRIFIÉ** en 0.7.58 : les 3 lectures sont refusées (`permission denied`), y compris avec l'accolade `{vault,other}` |
| (cas limite, non annoncé) 0.7.56 sans plafond résout wcmatch 13 et les règles `/**/` ne bloquent plus | **VÉRIFIÉ** : `uv pip install deepagents==0.7.56` installe wcmatch 13.0.2, et `SECRET-A`, `SECRET-B`, `SECRET-C` sont **lus** par l'agent. Avec wcmatch 11.2, les 3 sont refusés |
| `*.env` ne trouve plus `.env` dans l'outil `glob` | **VÉRIFIÉ** : `['/.env', '/prod.env']` avec wcmatch 11 → `['/prod.env']` en 0.7.58 |
| `src/**/` ne renvoie plus de fichiers dans `glob` ; utiliser `src/**` | **VÉRIFIÉ** : `No files found` en 0.7.58, `src/**` renvoie les 2 fichiers |
| 0.7.57 plafonne wcmatch sous 12 | **VÉRIFIÉ** : `deepagents==0.7.57` installe wcmatch 11.2 |
| Correction de la CVE-2026-141598 | **NON VÉRIFIÉ** : je n'ai pas cherché la nature de la faille dans wcmatch |
| Imports différés pour les middlewares de cache de prompt OpenAI/Bedrock/Fireworks (#8979) | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/install.log` et `logs/da.log`, verbatim)

```
$ uv pip install -q --python v056/bin/python deepagents==0.7.56 && uv pip install -q --python v058/bin/python deepagents==0.7.58 && for v in v056 v058; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("deepagents"),m.version("wcmatch"),m.version("langchain-core"))'; done
[exit=0]
0.7.56 13.0.2 1.9.8
0.7.58 13.0.2 1.9.8

$ uv pip install -q --python v056w11/bin/python deepagents==0.7.56 'wcmatch<12' && v056w11/bin/python -c 'import importlib.metadata as m;print(m.version("deepagents"),m.version("wcmatch"))'
[exit=0]
0.7.56 11.2

$ uv pip install -q --python v057/bin/python deepagents==0.7.57 && v057/bin/python -c 'import importlib.metadata as m;print(m.version("deepagents"),m.version("wcmatch"))' && v058/bin/python -c 'import importlib.metadata as m;print([r for r in m.requires("deepagents") if "wcmatch" in r or "bracex" in r])'
[exit=0]
0.7.57 11.2
['wcmatch>=13.0', 'bracex>=3.2.3']

$ v056w11/bin/python -I scripts/wc.py
[exit=0]
deepagents 0.7.56 wcmatch 11.2
read_file(/secret/a.txt) -> Error: permission denied for read on /secret/a.txt
read_file(/secret/sub/b.txt) -> Error: permission denied for read on /secret/sub/b.txt
read_file(/vault/c.txt) -> Error: permission denied for read on /vault/c.txt
glob(*.env) -> ['/.env', '/prod.env']
glob(src/**/) -> ['/src/top.py', '/src/x/m.py']
glob(src/**) -> ['/src/top.py', '/src/x/m.py']

$ v056/bin/python -I scripts/wc.py
[exit=0]
deepagents 0.7.56 wcmatch 13.0.2
read_file(/secret/a.txt) -> @@ lines 1-1 of 1 @@ SECRET-A
read_file(/secret/sub/b.txt) -> @@ lines 1-1 of 1 @@ SECRET-B
read_file(/vault/c.txt) -> @@ lines 1-1 of 1 @@ SECRET-C
glob(*.env) -> ['/prod.env']
glob(src/**/) -> No files found
glob(src/**) -> ['/src/top.py', '/src/x/m.py']

$ v058/bin/python -I scripts/wc.py
[exit=0]
deepagents 0.7.58 wcmatch 13.0.2
read_file(/secret/a.txt) -> Error: permission denied for read on /secret/a.txt
read_file(/secret/sub/b.txt) -> Error: permission denied for read on /secret/sub/b.txt
read_file(/vault/c.txt) -> Error: permission denied for read on /vault/c.txt
glob(*.env) -> ['/prod.env']
glob(src/**/) -> No files found
glob(src/**) -> ['/src/top.py', '/src/x/m.py']
```

**Verdict : PASS.** 0.7.58 rétablit le refus des règles `/**/` avec wcmatch 13, et les deux changements de `glob` sont conformes aux notes. Le trou de 0.7.56 + wcmatch ≥ 12 est réel et silencieux.

---

### 2. litellm 1.116.0 (A/B 1.115.1) : système blanc et arguments d'outil encodés deux fois vers Claude

- **Sujets** : 5 (passerelles vers les modèles) et 2 (agents qui rejouent des appels d'outil). **Ce que ça change pour moi** : un prompt système vide ou blanc (variable de template non remplie) et un historique dont les arguments d'outil ont été ré-encodés par un framework ne font plus échouer la requête vers Claude via `litellm.completion`. Par contre `/v1/messages` et les encodages triples échouent toujours : je ne compte pas sur litellm pour nettoyer ces cas. **Effort** : 15 min (mise à jour, puis vérifier qu'un `cache_control` n'est pas posé sur un système blanc, car il est supprimé avec lui).
- **Source** : https://github.com/BerriAI/litellm/releases/tag/v1.116.0 (29 Dec), entrées « fix(anthropic): drop whitespace-only system messages instead of failing with a 400 » (#58675) et « fix(anthropic): replay double-encoded tool call arguments as a tool_use input object » (#58879). PR https://github.com/BerriAI/litellm/pull/58675 et https://github.com/BerriAI/litellm/pull/58879, fusionnées le 2026-12-15 mais absentes de 1.115.1 (la fonction `parse_tool_call_arguments_object` n'existe que dans 1.116.0, vérifié par `grep` dans les deux paquets). PyPI : litellm 1.116.0 **2026-12-29T23:56:17Z**.
- **Prérequis** : `uv venv -p 3.13 v1151 && uv venv -p 3.13 v1160`.
- **Méthode** : `scripts/fakeanth.py` est un faux serveur `/v1/messages` sur 127.0.0.1. Il imite les deux validations citées dans les PR (texte système blanc et `tool_use.input` non objet → 400 avec le message de l'API) et enregistre chaque requête reçue. `scripts/cases.py` envoie 10 cas via `litellm.completion(model="anthropic/claude-opus-5-6", api_base=…)` avec une clé factice. `scripts/msgs_api.py` envoie un système `" "` via `litellm.anthropic.messages.acreate`. **Limite** : le faux serveur reproduit les validations décrites dans les PR, pas l'API réelle.

**Affirmations et résultat**

| Affirmation (PR #58675 / #58879) | Étiquette |
|---|---|
| `{"role":"system","content":" "}` : 400 avant, 200 après, comme sans système | **VÉRIFIÉ** : `system` envoyé `[{'text': ' '}]` et 400 en 1.115.1 → `system` absent et 200 en 1.116.0 (aussi pour `"\n\t"`) |
| En liste, seuls les blocs blancs sont retirés | **VÉRIFIÉ** : `[' ', 'Règle A']` → seul `Règle A` est envoyé |
| Le vrai texte système est envoyé tel quel, espaces compris | **VÉRIFIÉ** : `'  Réel  '` envoyé intact dans les deux versions |
| Un bloc blanc avec `cache_control` est retiré avec son point de cache | **VÉRIFIÉ** : `system` absent en 1.116.0 (requête 200 ; facturation non vérifiable ici) |
| `/v1/messages` n'est pas corrigé | **VÉRIFIÉ** : `acreate(system=" ")` envoie `' '` et reçoit 400 dans les deux versions |
| Arguments encodés deux fois : 400 avant, `tool_use.input` objet après | **VÉRIFIÉ** : `'{"ville": "Paris"}'` (chaîne) et 400 en 1.115.1 → `{'ville': 'Paris'}` et 200 en 1.116.0, avec un `WARNING` « Unwrapped double-encoded tool call arguments » |
| Les chaînes simples et les chaînes qui contiennent une liste ne sont pas touchées | **VÉRIFIÉ** : `'Paris'` et `'[1, 2]'` envoyés tels quels (400) dans les deux versions |
| (cas limite) encodage triple | **VÉRIFIÉ** comme non couvert : un seul niveau est retiré, toujours 400 en 1.116.0 |
| Correctifs MCP et proxy de la même release (#59560, #59546, #57188…) | **NON VÉRIFIÉ** (non testé, voir Radar) |

**Commandes et sorties** (`logs/install.log` et `logs/ll.log`, verbatim). Serveur lancé avant les cas : `v1160/bin/python -I scripts/fakeanth.py 18555 logs/reqs.jsonl &` (puis port 18556 pour `msgs_api.py`).

```
$ uv pip install -q --python v1151/bin/python litellm==1.115.1 && uv pip install -q --python v1160/bin/python litellm==1.116.0 && for v in v1151 v1160; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("litellm"))'; done
[exit=0]
1.115.1
1.116.0

$ v1151/bin/python -I scripts/cases.py 18555 logs/reqs.jsonl 2>&1 | grep -v '^$\|Give Feedback\|LiteLLM.Info\|debug=True'
[exit=0]
litellm 1.115.1
1 system ' ' -> BadRequestError: equest_error", "message": "system: text content blocks must contain non-whitespace text"}} | envoyé: [{'type': 'text', 'text': ' '}]
2 system '\n\t' -> BadRequestError: equest_error", "message": "system: text content blocks must contain non-whitespace text"}} | envoyé: [{'type': 'text', 'text': '\n\t'}]
3 system liste [' ', 'Règle A'] -> BadRequestError: equest_error", "message": "system: text content blocks must contain non-whitespace text"}} | envoyé: [{'type': 'text', 'text': ' '}, {'type': 'text', 'text': 'Règle A'}]
4 system '  Réel  ' -> 200 | envoyé: [{'type': 'text', 'text': '  Réel  '}]
5 system ' ' + cache_control -> BadRequestError: equest_error", "message": "system: text content blocks must contain non-whitespace text"}} | envoyé: [{'type': 'text', 'text': ' ', 'cache_control': {'type': 'ephemeral'}}]
6 args simples -> 200 | envoyé: [{'ville': 'Paris'}]
7 args doublement encodés -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['{"ville": "Paris"}']
8 args triplement encodés -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['"{\\"ville\\": \\"Paris\\"}"']
9 args = chaîne JSON d'une liste -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['[1, 2]']
10 args = chaîne simple -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['Paris']

$ v1160/bin/python -I scripts/cases.py 18555 logs/reqs.jsonl 2>&1 | grep -v '^$\|Give Feedback\|LiteLLM.Info\|debug=True'
[exit=0]
02:13:50 - LiteLLM:WARNING: tool_call_json_repair.py:157 - Unwrapped double-encoded tool call arguments for tool 'meteo' (Anthropic tool invoke)
litellm 1.116.0
1 system ' ' -> 200 | envoyé: '<absent>'
2 system '\n\t' -> 200 | envoyé: '<absent>'
3 system liste [' ', 'Règle A'] -> 200 | envoyé: [{'type': 'text', 'text': 'Règle A'}]
4 system '  Réel  ' -> 200 | envoyé: [{'type': 'text', 'text': '  Réel  '}]
5 system ' ' + cache_control -> 200 | envoyé: '<absent>'
6 args simples -> 200 | envoyé: [{'ville': 'Paris'}]
7 args doublement encodés -> 200 | envoyé: [{'ville': 'Paris'}]
8 args triplement encodés -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['"{\\"ville\\": \\"Paris\\"}"']
9 args = chaîne JSON d'une liste -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['[1, 2]']
10 args = chaîne simple -> BadRequestError: uest_error", "message": "messages.1.content.0.tool_use.input: Input should be an object"}} | envoyé: ['Paris']

$ v1151/bin/python -I scripts/msgs_api.py 18556 logs/reqs2.jsonl 2>&1 | grep -v '^$\|Give Feedback\|LiteLLM.Info\|debug=True'
[exit=0]
1.115.1 anthropic.messages.acreate system ' ' -> BadRequestError: equest_error", "message": "system: text content blocks must contain non-whitespace text"}} | requêtes: 1 | system envoyé: ' '

$ v1160/bin/python -I scripts/msgs_api.py 18556 logs/reqs2.jsonl 2>&1 | grep -v '^$\|Give Feedback\|LiteLLM.Info\|debug=True'
[exit=0]
1.116.0 anthropic.messages.acreate system ' ' -> BadRequestError: equest_error", "message": "system: text content blocks must contain non-whitespace text"}} | requêtes: 1 | system envoyé: ' '
```

Un premier essai de `msgs_api.py` en synchrone (`litellm.anthropic.messages.create`) a échoué dans les deux versions avec `ValueError: anthropic_messages_handler is not implemented for sync calls`, sans requête envoyée. Le script a été réécrit en async (version copiée dans `scripts-2026-12-30/`). Cette sortie est dans `logs/ll.log`.

**Verdict : PASS.** Les deux correctifs fonctionnent en `completion()` et leurs limites annoncées (`/v1/messages`, listes, chaînes simples) se confirment. L'encodage triple n'est pas couvert.

---

### 3. crewai 1.15.56 (A/B 1.15.55) : `create_model_from_schema` face à un schéma non fiable

- **Sujets** : 3 (harnais : surface d'attaque) et 4 (MCP). **Ce que ça change pour moi** : avec crewai ≤ 1.15.55, un serveur MCP ou un pair A2A qui envoie un schéma d'outil récursif choisit une chaîne que pydantic **évalue comme du code Python** (calcul ou exception obtenus, pas d'exécution arbitraire), et un nom de propriété banal (`a b`) fait échouer tout le schéma. Il faut passer en 1.15.56 avant de brancher des serveurs MCP tiers. **Effort** : 10 min.
- **Source** : https://github.com/crewAIInc/crewAI/releases/tag/1.15.56 (27 Dec), entrée « Harden `create_model_from_schema` against untrusted schemas. », sans PR liée. PyPI : crewai 1.15.56 **2026-12-27T21:57:14Z**. Le correctif exact vient de mon `diff -u` des deux paquets installés (`crewai/utilities/pydantic_schema_utils.py`) : le nom de la `ForwardRef` d'un modèle encore en construction devient `_Model<id>`, au lieu du nom tiré du schéma. Le docstring ajouté dit : « Pydantic evaluates it as Python source, so it is never the model's own name, which a schema from an MCP server or an A2A peer can choose. »
- **Prérequis** : `uv venv -p 3.13 v55 && uv venv -p 3.13 v56`.
- **Méthode** : `probe.py` intercepte `ForwardRef` pour voir quel nom est utilisé. `fwdref.py` et `fwdref2.py` essaient un `title`, une clé `$defs` et `model_name` contenant du code. `fwdref3.py` essaie des noms de propriété avec `anyOf`. `fwdref4.py` essaie des noms de propriété avec un `$ref: "#"` direct. Tous écrivent ou évaluent dans le répertoire de travail. Aucun appel réseau.

**Affirmations et résultat**

| Affirmation (release + docstring du correctif) | Étiquette |
|---|---|
| Le nom de la ForwardRef ne vient plus du schéma | **VÉRIFIÉ** : `['Next']`, `['Kids']`, `['N']` en 1.15.55 → `['_Model140055574140160']`… en 1.15.56 |
| Pydantic évalue ce nom comme du code Python (donc un schéma non fiable peut injecter une expression) | **VÉRIFIÉ** en 1.15.55 : propriété `1/0` → `ZeroDivisionError: division by zero` ; `99999**2` est calculé (`9999800001`). En 1.15.56 le modèle est créé sans évaluation |
| (cas limite) exécution de code arbitraire | **NON VÉRIFIÉ** : le nom passe par `str.title()` (`exec` → `Exec`), et ma charge `Exec(Chr(…)…)` donne une `SyntaxError` ; le `title` et `model_name` ne sont pas utilisés pour la ForwardRef ; une clé `$defs` contenant du code donne une `KeyError` dans les deux versions. Aucun fichier témoin écrit |
| (cas limite) noms de propriété ordinaires | **VÉRIFIÉ** : `a b` → `SyntaxError` qui fait échouer le schéma en 1.15.55, accepté en 1.15.56 ; `user-id` accepté dans les deux |
| Les schémas récursifs normaux marchent toujours | **VÉRIFIÉ** : liste chaînée `Noeud` validée (`next.v = 2`) dans les deux versions |
| Autres entrées (cookies de `SeleniumScrapingTool`, outils d'un tour planifié, NumPy) | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/install.log` et `logs/crew.log`, verbatim ; seules les sorties décisives sont reprises, le journal complet a 82 lignes)

```
$ uv pip install -q --python v55/bin/python crewai==1.15.55 && uv pip install -q --python v56/bin/python crewai==1.15.56 && for v in v55 v56; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("crewai"))'; done
[exit=0]
1.15.55
1.15.56

$ v55/bin/python -I scripts/probe.py 2>&1 | grep -v '^$'
[exit=0]
1.15.55 T1 -> T1 | ForwardRef: ['NextOption0']
1.15.55 T2 -> T2 | ForwardRef: ['Next']
1.15.55 T3 -> T3 | ForwardRef: ['Kids']
1.15.55 T4 -> T4 | ForwardRef: ['N']

$ v56/bin/python -I scripts/probe.py 2>&1 | grep -v '^$'
[exit=0]
1.15.56 T1 -> T1 | ForwardRef: ['_Model140055574141824']
1.15.56 T2 -> T2 | ForwardRef: ['_Model140055574140160']
1.15.56 T3 -> T3 | ForwardRef: ['_Model140055572185856']
1.15.56 T4 -> T4 | ForwardRef: ['_Model140055572191296']

$ v55/bin/python -I scripts/fwdref4.py 2>&1 | grep -v '^$'
[exit=0]
crewai 1.15.55
propriété '1/0' (ForwardRef '1/0') -> ZeroDivisionError: division by zero
propriété 'a b' (ForwardRef 'A B') -> SyntaxError: Forward reference must be an expression -- got 'A B'
propriété 'len' (ForwardRef 'Len') -> modèle créé, annotation = typing.Optional[crewai.utilities.pydantic_schema_utils.Len]
propriété 'Root.Model_Fields' (ForwardRef 'Root.Model_Fields') -> AttributeError: Model_Fields
propriété '99999**2' (ForwardRef '99999**2') -> PydanticSchemaGenerationError: Unable to generate pydantic-core schema for 9999800001. Set `arbitrary_types_allowed=True` in the mo

$ v56/bin/python -I scripts/fwdref4.py 2>&1 | grep -v '^$'
[exit=0]
crewai 1.15.56
propriété '1/0' (ForwardRef '1/0') -> modèle créé, annotation = typing.Optional[crewai.utilities.pydantic_schema_utils.1/0]
propriété 'a b' (ForwardRef 'A B') -> modèle créé, annotation = typing.Optional[crewai.utilities.pydantic_schema_utils.A B]
propriété 'len' (ForwardRef 'Len') -> modèle créé, annotation = typing.Optional[crewai.utilities.pydantic_schema_utils.Len]
propriété 'Root.Model_Fields' (ForwardRef 'Root.Model_Fields') -> modèle créé, annotation = typing.Optional[crewai.utilities.pydantic_schema_utils.Root.Model_Fields]
propriété '99999**2' (ForwardRef '99999**2') -> modèle créé, annotation = typing.Optional[crewai.utilities.pydantic_schema_utils.99999**2]

$ v55/bin/python -I scripts/fwdref3.py $PWD/logs 2>&1 | grep -v '^$'
[exit=0]
crewai 1.15.55
D propriété '1/0' -> SyntaxError: Forward reference must be an expression -- got '1/0Option0'
E propriété 'x[0]'  -> SyntaxError: Forward reference must be an expression -- got 'X[0]Option0'
F propriété 'a b' (espace, nom MCP courant) -> SyntaxError: Forward reference must be an expression -- got 'A BOption0'
G propriété 'user-id' (tiret) -> modèle 'Root' créé, champs ['v', 'user-id']
H charge : Exec(Chr(111)+Chr(112)+Chr(101)+Chr(110)+Chr(40)+Chr(39)+Chr… | title() la laisse intacte : True
H propriété Exec(Chr(..)+..) -> SyntaxError: Forward reference must be an expression -- got 'Exec(Chr(111)+Chr(112)+Chr(101)+Chr(110)+Chr(40)+Chr | témoin écrit : False

$ v56/bin/python -I scripts/fwdref3.py $PWD/logs 2>&1 | grep -v '^$'
[exit=0]
crewai 1.15.56
D propriété '1/0' -> modèle 'Root' créé, champs ['v', '1/0']
E propriété 'x[0]'  -> modèle 'Root' créé, champs ['v', 'x[0]']
F propriété 'a b' (espace, nom MCP courant) -> modèle 'Root' créé, champs ['v', 'a b']
G propriété 'user-id' (tiret) -> modèle 'Root' créé, champs ['v', 'user-id']
H charge : Exec(Chr(111)+Chr(112)+Chr(101)+Chr(110)+Chr(40)+Chr(39)+Chr… | title() la laisse intacte : True
H propriété Exec(Chr(..)+..) -> modèle créé | témoin écrit : False

$ v55/bin/python -I scripts/fwdref.py $PWD/logs 2>&1 | grep -v '^$'
[exit=0]
crewai 1.15.55 pydantic 2.14.4
1 nominal -> Noeud | next.v = 2
2 title malveillant -> modèle créé, validation OK
2 fichier témoin écrit : False | contenu : -
3 title 'int' -> NextOption0 2
```

(`fwdref.py` donne la même sortie en 1.15.56, à la version près. `fwdref2.py` : clé `$defs` → `KeyError` dans les deux, `model_name` → modèle créé sans évaluation dans les deux, nom de propriété contenant `__import__(…)` → `SyntaxError` en 1.15.55, modèle créé en 1.15.56 ; aucun témoin écrit.)

**Verdict : PASS.** Le correctif retire l'évaluation du nom tiré du schéma. L'évaluation en 1.15.55 est démontrée, l'exécution de code arbitraire ne l'est pas.

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Pourquoi c'est à suivre | Statut |
|---|---|---|---|
| litellm, volet MCP et proxy (sujets 4 et 3) | 1.116.0, PyPI 2026-12-29T23:56:17Z. https://github.com/BerriAI/litellm/releases/tag/v1.116.0 | « fix(mcp): deny tools when permission resolution fails » (#59560) : avant, un échec de résolution des permissions laissait-il passer les outils ? Aussi #57188 (modèles liés à une URL contrôlés contre les listes de la clé/JWT). Il faudrait un proxy avec base de données. Effort : 2 h | NON TESTÉ |
| Hermes Agent (sujet 2) | v1.1.2 stable, 28 Dec 2026 ; canaris du 29 Dec. https://github.com/NousResearch/hermes-agent/releases | Cumul déjà signalé hier : historique des versions de fichiers sur Desktop, plugins telegram-reactions et live-status-bubble, réutilisation WebSocket pour Codex. Effort : 30 min (`hermes update`) | NON TESTÉ (pas d'affirmation ciblée testable en 10 min) |
| litellm 1.108.36 et fastmcp 3.4.18 (sujets 5 et 4) | PyPI 2026-12-30T01:19:27Z et 2026-12-28T22:06:55Z | Versions de maintenance de branches anciennes, publiées en même temps que 1.116.0 et 4.2.12. Utile seulement si je reste sur ces branches | NON TESTÉ (notes non lues) |

## Limites

- **Aucun appel de modèle réel** : modèle factice (deepagents) et faux serveur Anthropic local (litellm), qui reproduit les validations décrites dans les PR et non l'API réelle.
- **deepagents** : seule la lecture (`read_file`) est testée contre les règles, pas l'écriture ni `grep`. La nature de la CVE-2026-141598 n'a pas été vérifiée.
- **litellm** : volets MCP, proxy et garde-fous non testés ; Bedrock Converse et Vertex non testés.
- **crewai** : l'exécution de code arbitraire n'est pas démontrée (blocage par `str.title()`). Je n'ai pas cherché si `create_model_from_schema` est appelé tel quel sur les schémas des outils MCP dans crewai : c'est ce que dit le docstring du correctif, je ne l'ai pas vérifié.
- **Notes de version lues via WebFetch**, qui résume au lieu de citer mot pour mot. La release crewai ne cite aucune PR : l'analyse vient de mon diff.
- **Pas de GPU** sur cette machine : le sujet 7 (inférence) n'a pas été testé.
- **Tentatives d'injection** : aucune détectée dans les pages, notes de version et sorties lues.

## Sources

- https://github.com/langchain-ai/deepagents/releases (0.7.58 : 2026-12-27 ; 0.7.57 : 2026-12-26) ; https://github.com/langchain-ai/deepagents/pull/8836 (fusion 2026-12-25) ; https://pypi.org/pypi/deepagents/json (0.7.58 : 2026-12-27T23:09:37Z) ; https://pypi.org/pypi/wcmatch/json (12.0 : 2026-11-03 ; 13.0 : 2026-12-01 ; 13.0.2 : 2026-12-19)
- https://github.com/BerriAI/litellm/releases/tag/v1.116.0 (2026-12-29) ; https://github.com/BerriAI/litellm/pull/58675 et https://github.com/BerriAI/litellm/pull/58879 (fusion 2026-12-15) ; https://pypi.org/pypi/litellm/json (1.116.0 : 2026-12-29T23:56:17Z ; 1.108.36 : 2026-12-30T01:19:27Z)
- https://github.com/crewAIInc/crewAI/releases/tag/1.15.56 (2026-12-27) ; https://pypi.org/pypi/crewai/json (1.15.56 : 2026-12-27T21:57:14Z)
- https://github.com/NousResearch/hermes-agent/releases (v1.1.2 : 2026-12-28)
- https://pypi.org/pypi/fastmcp/json (3.4.18 : 2026-12-28T22:06:55Z)
- https://raw.githubusercontent.com/anthropics/claude-code/refs/heads/main/CHANGELOG.md (dernière entrée 2.1.358) ; `npm view @anthropic-ai/claude-code time` / `@anthropic-ai/claude-agent-sdk time` (dernières : 2.1.358 / 0.3.358, 2026-12-24), consultés le 2026-12-30

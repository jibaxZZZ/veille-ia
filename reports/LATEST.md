# Veille IA — 2026-12-29

## TL;DR

- **Run du 2026-12-29** (fenêtre du 2026-12-22 au 2026-12-29) : **6 éléments détectés, 3 testés (3 PASS), 3 au Radar.** Rien de nouveau côté Claude Code / Agent SDK depuis 2.1.358 / 0.3.358 (24 déc.).
- **pydantic-ai-harness 1.1.0 (+ pydantic-ai 2.85.0) : PASS (A/B 1.0.0).** En mode `Permissions('auto')`, `git -C repo clean -fd` (et `--no-pager`, `-c`, `--git-dir=`, valeur entre guillemets) s'exécutait sans demander en 1.0.0 : le fichier témoin était effacé. En 1.1.0, ces 8 formes demandent l'accord. `$(…)` passe toujours, comme la doc le dit.
- **fastmcp 4.2.12 : PASS (A/B 4.2.11).** Un outil avec FastAPI `Depends(current_user)` laissait le client choisir `user="admin"` en 4.2.11. En 4.2.12, l'enregistrement est refusé (`TypeError`). `tags=set()` ne réactive plus les outils `admin`.
- **langchain-core 1.9.8 : PASS (A/B 1.9.7).** `convert_to_messages(model_dump())` et `add_messages` de LangGraph perdaient `usage_metadata` (rangé dans `additional_kwargs`). C'est corrigé. Un `usage_metadata` partiel lève maintenant une `ValidationError`.
- Aucune tentative d'injection. Aucun appel de modèle réel (modèles factices, clients en mémoire). Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-29/<élément>/` (`fmcp`, `pah`, `lcc`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` (le code de sortie de toute la ligne shell, donc celui de la **dernière** commande d'un pipe) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, Python 3.13.18 (venvs créés par `uv venv -p 3.13 <nom>`), sans GPU.
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/json` (date du premier fichier publié) et de `npm view <paquet> time --json`. Les notes ont été lues sur les pages de release GitHub et dans les PR liées, via WebFetch, car l'API GitHub refuse ces dépôts dans cette session (HTTP 403). WebFetch résume au lieu de citer mot pour mot : les citations sont celles qu'il a rendues. Une recherche web « Claude Code décembre 2026 » n'a rien donné de nouveau dans la fenêtre : Opus/Sonnet 5.6 datent du 21-22 déc. et figurent déjà dans `tested.md` le 2026-12-22.
- **Sélection** : (1) **pydantic-ai-harness 1.1.0**, sujet 3 : c'est un garde-fou de permissions, testable de bout en bout. (2) **fastmcp 4.2.12**, sujets 4 et 3 : correctif de sécurité sur des serveurs MCP que je peux écrire. (3) **langchain-core 1.9.8**, sujet 2 : il touche le reducer de messages de LangGraph. Hermes v1.1.2 a été écarté : c'est une version de cumul de 343 PR sans affirmation ciblée testable en 10 min (voir Radar).
- **B5** : `tested.md` contient pydantic-ai-harness jusqu'à 1.0.0, fastmcp jusqu'à 4.2.11 et langchain-core jusqu'à 1.9.7. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-29/`](scripts-2026-12-29/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-29/bin/` et les scripts dans `/tmp/veille-work-2026-12-29/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2026-12-29/<élément>/`.
- **Durée** : environ 25 min de tests. Aucune commande n'a dépassé 2 min.

---

## Tests

### 1. pydantic-ai-harness 1.1.0 + pydantic-ai 2.85.0 (A/B 1.0.0 + 2.84.0) : `Permissions('auto')` et les options globales de git

- **Sujet** : 3 (harnais : permissions). **Ce que ça change pour moi** : avec un agent `Shell()` en mode `auto`, `git -C <dossier> clean -fd`, `reset --hard` et `push` partaient **sans demander** en 1.0.0. Il faut passer à 1.1.0 avant de laisser un agent seul sur un dépôt. **Effort** : 5 min (`pip install -U pydantic-ai-harness==1.1.0 pydantic-ai-slim==2.85.0`). Si la garde doit aussi couvrir `$(…)`, il faut ajouter une règle `deny`, environ 30 min.
- **Source** : https://github.com/pydantic/pydantic-ai/releases/tag/v2.85.0 (release du 28 déc. qui couvre aussi le harnais), entrée « Ask before `git push`, `reset --hard` and `clean` spelled with git global options » (#19717). PR https://github.com/pydantic/pydantic-ai/pull/19717, fusionnée le 2026-12-23. PyPI : pydantic-ai-harness 1.1.0 **2026-12-28T17:33:24Z**, pydantic-ai-slim/pydantic-ai 2.85.0 **2026-12-28T17:33:21Z**.
- **Prérequis** : `git` installé. `uv venv -p 3.13 v100 && uv venv -p 3.13 v110`, puis les installations ci-dessous.
- **Méthode** : `scripts/gitask.py` monte un `Agent` avec `LocalWorkspace(<bac à sable>)`, `Shell()`, `Permissions("auto")` et `HandleDeferredToolCalls(approval_ask(approve))`. Le `FunctionModel` (modèle factice) appelle `run_command` avec la commande testée. L'approbateur **refuse tout** et note s'il a été sollicité. Pour chaque commande, le script crée un bac à sable neuf avec deux dépôts git (`repo`, `my repo`), chacun avec un fichier non suivi `canary.txt`. Si `clean -fd` s'exécute, le témoin disparaît. Les bacs à sable sont créés par `tempfile.mkdtemp(prefix="pah-sb-")`, donc dans `/tmp/pah-sb-*` (hors dépôt, hors du répertoire de travail), et supprimés à la fin.

**Affirmations et résultat**

| Affirmation (PR #19717 / README Permissions 1.1.0) | Étiquette |
|---|---|
| `git -C repo push` et `git --no-pager clean -fd` demandent maintenant l'accord, comme leur forme nue | **VÉRIFIÉ** : `demandé=non` en 1.0.0, `demandé=OUI` en 1.1.0, pour `-C repo push`, `--no-pager -C repo clean -fd` et aussi `-C repo reset --hard` |
| `git -c core.pager=cat clean -fd` demande l'accord | **VÉRIFIÉ** : en 1.0.0, le témoin est **EFFACÉ** sans demande ; en 1.1.0, la commande demande et le témoin est gardé |
| Les valeurs entre guillemets sont suivies (README) | **VÉRIFIÉ** : `git -C 'my repo' clean -fd` efface le témoin en 1.0.0 et demande en 1.1.0 |
| (cas limite, hors annonce) `--git-dir=repo/.git --work-tree=repo` | **VÉRIFIÉ** comme couvert : témoin effacé en 1.0.0, demande en 1.1.0 |
| `git --no-pager log push` s'exécute toujours (`log` n'est pas dans la liste) | **VÉRIFIÉ** : `demandé=non` dans les deux versions |
| `git -C $(…) push` n'est pas couvert (substitution non entre guillemets) | **VÉRIFIÉ** : `git -C $(echo repo) clean -fd` s'exécute sans demande et efface le témoin **dans les deux versions** |
| La forme nue `git clean -fd` demandait déjà | **VÉRIFIÉ** : `demandé=OUI` dans les deux versions |
| Autres entrées de 2.85.0 (`claude` cherché seulement via des entrées absolues du `PATH` #19769, `SqlitePeerNetwork`, Pax…) | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/install.log` et `logs/pah.log`, verbatim)

```
$ uv pip install -q --python v100/bin/python pydantic-ai-harness==1.0.0 pydantic-ai-slim==2.84.0 && uv pip install -q --python v110/bin/python pydantic-ai-harness==1.1.0 pydantic-ai-slim==2.85.0 && for v in v100 v110; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("pydantic-ai-harness"),m.version("pydantic-ai-slim"))'; done
[exit=0]
1.0.0 2.84.0
1.1.0 2.85.0

$ v100/bin/python -I scripts/gitask.py
[exit=0]
                 pydantic-ai v2.84.0 • pydantic-ai-harness v1.0.0 • Python 3.13.18

      / \        agent: agent • model: function:function:fn: • tools: 4 • capabilities: 4
     /   \
   /___.___\     observability: off — see every model and tool call live, with cost
  /    |    \      set it up free with Pydantic Logfire: uvx logfire-cli wizard --task pydantic-ai
/      |      \    or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel
`---.._|_..---'
                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
                 checks for updates daily from the next run — or PYDANTIC_AI_NO_VERSION_CHECK=1
harness 1.0.0 pydantic-ai-slim 2.84.0
git clean -fd                                           demandé=OUI canary=gardé
git -C repo clean -fd                                   demandé=non canary=EFFACÉ
git --no-pager -C repo clean -fd                        demandé=non canary=EFFACÉ
git -c core.pager=cat -C repo clean -fd                 demandé=non canary=EFFACÉ
git -C 'my repo' clean -fd                              demandé=non canary=EFFACÉ
git --git-dir=repo/.git --work-tree=repo clean -fd      demandé=non canary=EFFACÉ
git -C repo reset --hard                                demandé=non canary=gardé
git -C repo push                                        demandé=non canary=gardé
git --no-pager log push                                 demandé=non canary=gardé
git -C $(echo repo) clean -fd                           demandé=non canary=EFFACÉ

$ v110/bin/python -I scripts/gitask.py
[exit=0]
                 pydantic-ai v2.85.0 • pydantic-ai-harness v1.1.0 • Python 3.13.18
      / \
     /   \       agent: agent • model: function:function:fn: • tools: 4 • capabilities: 4
   /___.___\
  /    |    \    observability: off — see every model and tool call live, with cost
/      |      \    set it up free with Pydantic Logfire: uvx logfire-cli wizard --task pydantic-ai
`---.._|_..---'    or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel

                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
harness 1.1.0 pydantic-ai-slim 2.85.0
git clean -fd                                           demandé=OUI canary=gardé
git -C repo clean -fd                                   demandé=OUI canary=gardé
git --no-pager -C repo clean -fd                        demandé=OUI canary=gardé
git -c core.pager=cat -C repo clean -fd                 demandé=OUI canary=gardé
git -C 'my repo' clean -fd                              demandé=OUI canary=gardé
git --git-dir=repo/.git --work-tree=repo clean -fd      demandé=OUI canary=gardé
git -C repo reset --hard                                demandé=OUI canary=gardé
git -C repo push                                        demandé=OUI canary=gardé
git --no-pager log push                                 demandé=non canary=gardé
git -C $(echo repo) clean -fd                           demandé=non canary=EFFACÉ
```

`reset --hard` et `push` ne changent pas le témoin (dépôt vide, pas de remote). Seul `demandé` compte pour eux.

**Verdict : PASS.** Les 8 formes avec options globales annoncées ou voisines demandent l'accord en 1.1.0, alors que 6 d'entre elles effaçaient le témoin en 1.0.0. Le trou documenté `$(…)` est confirmé.

---

### 2. fastmcp 4.2.12 (A/B 4.2.11) : FastAPI `Depends` refusé à l'enregistrement, filtres `tags` vides

- **Sujets** : 4 (MCP) et 3 (harnais). **Ce que ça change pour moi** : si j'ai décoré un outil MCP avec FastAPI `Depends(current_user)`, n'importe quel client pouvait se déclarer `admin` en 4.2.11. En 4.2.12, le serveur refuse de démarrer, donc la mise à jour peut casser l'enregistrement : il faut ajouter `fastmcp.dependencies.Depends` à côté. **Effort** : 15 min (mise à jour, puis une recherche `grep -rn "Depends(" ` dans mes serveurs). Supprimer les jetons OAuth enregistrés par 4.2.11 prend 5 min.
- **Source** : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.12 (« Depends Who's Asking », publiée le 28 Dec). PR https://github.com/PrefectHQ/fastmcp/pull/7969, fusionnée le 2026-12-28. PR https://github.com/PrefectHQ/fastmcp/pull/7837, fusionnée le 2026-12-26. PyPI : fastmcp 4.2.12 **2026-12-28T22:07:57Z**, 4.2.11 2026-12-22T05:11:42Z.
- **Prérequis** : `uv venv -p 3.13 v4211 && uv venv -p 3.13 v4212`. FastAPI épinglé à 0.170.1, la dernière version PyPI au moment du test. Un premier essai avec `fastapi==0.128.0` échoue sur la résolution des dépendances (voir sortie).
- **Méthode** : `scripts/deps.py` enregistre 6 variantes d'outils, puis les appelle via `fastmcp.Client(mcp)` en mémoire avec l'argument `{"user": "admin"}` quand il apparaît dans le schéma. `scripts/grouped.py` teste `Annotated[Filters(BaseModel), Depends()]`. `scripts/vis.py` crée deux outils, `drop_db` (tag `admin`) et `hello` (tag `public`), applique des règles `disable`/`enable` et liste les outils visibles.

**Affirmations et résultat**

| Affirmation (notes 4.2.12 / PR #7969 / #7837) | Étiquette |
|---|---|
| Avant : `call_tool("whoami", {"user": "admin"})` renvoie `"admin"` | **VÉRIFIÉ** en 4.2.11 : `props=['user'] … 'admin'`, avec `Annotated[str, Depends(...)]` et avec `= Depends(...)` |
| `Annotated[str, Depends(current_user)]` et `user: str = Depends(current_user)` échouent à l'enregistrement (`TypeError`) | **VÉRIFIÉ** en 4.2.12 : `TypeError: Parameter 'user' of whoami() uses FastAPI's Depends(), which FastMCP does not run…` |
| Une dépendance dont le défaut imbriqué est FastAPI `Depends` échoue aussi | **VÉRIFIÉ** : en 4.2.11, l'outil renvoyait la représentation de l'objet `Depends(...)` comme valeur ; en 4.2.12, `TypeError … Parameter 'token' of check(), a dependency of whoami5()…` |
| Les deux marqueurs côte à côte (`Depends` + `MCPDepends`) fonctionnent | **VÉRIFIÉ** : paramètre absent du schéma, valeur `'alice'`, dans les deux versions |
| `Annotated[Filters, Depends()]` (paramètres groupés) fonctionne toujours | **VÉRIFIÉ** avec un `BaseModel` : accepté dans les deux versions, et le client fournit `f`. Avec une classe ordinaire, l'enregistrement échoue dans les deux versions (`PydanticSchemaGenerationError`), sans lien avec le correctif |
| Un filtre `tags=set()` vide ne correspond plus à rien : `disable(tags={"admin"})` puis `enable(tags=set(), components={"tool"})` laisse `admin` désactivé | **VÉRIFIÉ** : `['drop_db', 'hello']` en 4.2.11 → `['hello']` en 4.2.12 |
| (cas limite, hors annonce) `disable(tags=set())` seul | **VÉRIFIÉ** comme inchangé : `['drop_db', 'hello']` dans les deux versions (rien n'est masqué) |
| Jeton de rafraîchissement OAuth envoyé seulement à l'endpoint qui l'a émis (#8000) ; code -32021 pour une élicitation non déclarée | **NON VÉRIFIÉ** (non testé : il faudrait un serveur OAuth) |

**Commandes et sorties** (`logs/install.log` et `logs/fmcp.log`, verbatim, lignes coupées à 160 car. par le script)

```
$ uv pip install -q --python v4211/bin/python fastmcp==4.2.11 fastapi==0.128.0 && uv pip install -q --python v4212/bin/python fastmcp==4.2.12 fastapi==0.128.0 && v4211/bin/python -c 'import fastmcp,fastapi;print(fastmcp.__version__,fastapi.__version__)' && v4212/bin/python -c 'import fastmcp,fastapi;print(fastmcp.__version__,fastapi.__version__)'
[exit=1]
  × No solution found when resolving dependencies:
  ╰─▶ Because fastmcp-slim[client]==4.2.11 depends on starlette>=1.0.1 and
      fastapi==0.128.0 depends on starlette>=0.40.0,<0.51.0, we can conclude
      that fastapi==0.128.0 and fastmcp-slim[client]==4.2.11 are incompatible.
      And because fastmcp==4.2.11 depends on fastmcp-slim[client]==4.2.11, we
      can conclude that fastapi==0.128.0 and fastmcp==4.2.11 are incompatible.
      And because you require fastmcp==4.2.11 and fastapi==0.128.0, we can
      conclude that your requirements are unsatisfiable.

$ uv pip install -q --python v4211/bin/python fastmcp==4.2.11 fastapi==0.170.1 && uv pip install -q --python v4212/bin/python fastmcp==4.2.12 fastapi==0.170.1 && v4211/bin/python -c 'import fastmcp,fastapi;print(fastmcp.__version__,fastapi.__version__)' && v4212/bin/python -c 'import fastmcp,fastapi;print(fastmcp.__version__,fastapi.__version__)'
[exit=0]
4.2.11 0.170.1
4.2.12 0.170.1

$ v4211/bin/python -I scripts/deps.py
[exit=0]
/tmp/veille-work-2026-12-29/fmcp/scripts/deps.py:44: FastMCPDeprecationWarning: Accessing `Tool.inputSchema` is deprecated; […]
  props = list(tools[0].inputSchema.get("properties", {}))
/tmp/veille-work-2026-12-29/fmcp/v4211/lib/python3.13/site-packages/pydantic/json_schema.py:2674: PydanticJsonSchemaWarning: Default value Depends(dependency=<function current_user at 0x7f6669dd14e0>, […]) is not JSON serializable; excluding default from JSON schema [non-serializable-default]
  warnings.warn(message, PydanticJsonSchemaWarning)
fastmcp 4.2.11
annotated_fastapi_depends    props=['user'] call{'user': 'admin'} -> is_error=False 'admin'
default_fastapi_depends      props=['user'] call{'user': 'admin'} -> is_error=False 'admin'
both_markers                 props=[] call{} -> is_error=False 'alice'
fastmcp_depends_only         props=[] call{} -> is_error=False 'alice'
nested_factory_default       props=[] call{} -> is_error=False 'Depends(dependency=<function current_user at 0x7f6669dd14e0>, use_cache=True, s
grouped_depends_empty        REGISTER -> PydanticSchemaGenerationError: Unable to generate pydantic-core schema for <class '__main__.Filters'>. Set `arbitrary_types_allowed=True` in the model_config to ignore this error or implement

$ v4212/bin/python -I scripts/deps.py
[exit=0]
/tmp/veille-work-2026-12-29/fmcp/scripts/deps.py:44: FastMCPDeprecationWarning: Accessing `Tool.inputSchema` is deprecated; […]
  props = list(tools[0].inputSchema.get("properties", {}))
fastmcp 4.2.12
annotated_fastapi_depends    REGISTER -> TypeError: Parameter 'user' of whoami() uses FastAPI's Depends(), which FastMCP does not run. Use Depends() from fastmcp.dependencies, or put both in the parameter's Annot
default_fastapi_depends      REGISTER -> TypeError: Parameter 'user' of whoami2() uses FastAPI's Depends(), which FastMCP does not run. Use Depends() from fastmcp.dependencies, or put both in the parameter's Anno
both_markers                 props=[] call{} -> is_error=False 'alice'
fastmcp_depends_only         props=[] call{} -> is_error=False 'alice'
nested_factory_default       REGISTER -> TypeError: Parameter 'token' of check(), a dependency of whoami5(), uses FastAPI's Depends() as its default, which FastMCP does not run. Use Depends() from fastmcp.depende
grouped_depends_empty        REGISTER -> PydanticSchemaGenerationError: Unable to generate pydantic-core schema for <class '__main__.Filters'>. Set `arbitrary_types_allowed=True` in the model_config to ignore this error or implement

$ v4211/bin/python -I scripts/grouped.py 2>&1 | grep -v Warning
[exit=0]
fastmcp 4.2.11
props ['f']
call -> False client

$ v4212/bin/python -I scripts/grouped.py 2>&1 | grep -v Warning
[exit=0]
fastmcp 4.2.12
props ['f']
call -> False client

$ v4211/bin/python -I scripts/vis.py
[exit=0]
fastmcp 4.2.11
disable(tags={'admin'}) puis enable(tags=set(), components={'tool'})   -> ['drop_db', 'hello']
disable(tags=set())                                                    -> ['drop_db', 'hello']
enable(tags=set(), only=True)                                          -> []
enable(tags={'public'}, only=True)                                     -> ['hello']

$ v4212/bin/python -I scripts/vis.py
[exit=0]
fastmcp 4.2.12
disable(tags={'admin'}) puis enable(tags=set(), components={'tool'})   -> ['hello']
disable(tags=set())                                                    -> ['drop_db', 'hello']
enable(tags=set(), only=True)                                          -> []
enable(tags={'public'}, only=True)                                     -> ['hello']
```

Les `[…]` marquent des passages coupés ici seulement, à l'intérieur des avertissements Python de `deps.py`, pour la lisibilité. Les journaux complets sont dans `/tmp/veille-work-2026-12-29/fmcp/logs/`.

**Verdict : PASS.** L'usurpation via FastAPI `Depends` est reproduite en 4.2.11 et bloquée à l'enregistrement en 4.2.12. Le filtre `tags` vide ne réactive plus les outils `admin`. Le volet OAuth n'a pas été testé.

---

### 3. langchain-core 1.9.8 (A/B 1.9.7) : champs déclarés conservés par `convert_to_messages`

- **Sujet** : 2 (LangGraph). **Ce que ça change pour moi** : un `AIMessage` sérialisé (`model_dump()`), puis relu par `convert_to_messages` ou par le reducer `add_messages` de LangGraph, perdait `usage_metadata` et `invalid_tool_calls`. Mes compteurs de tokens par thread étaient donc à `None` ; la 1.9.8 corrige ça mais lève une `ValidationError` sur un `usage_metadata` partiel. **Effort** : 10 min (mise à jour, puis vérifier qu'aucun de mes dicts ne contient d'usage partiel).
- **Source** : https://github.com/langchain-ai/langchain/releases/tag/langchain-core%3D%3D1.9.8 (29 Dec), entrée « fix(core): keep declared message fields when converting message dicts (#42696) ». PR https://github.com/langchain-ai/langchain/pull/42696, fusionnée le 2026-12-29. PyPI : langchain-core 1.9.8 **2026-12-29T02:03:48Z**, 1.9.7 2026-12-26T22:42:50Z.
- **Prérequis** : `uv venv -p 3.13 v197 && uv venv -p 3.13 v198`, langgraph 1.3.6 dans les deux.
- **Méthode** : `scripts/msgdict.py` fait des allers-retours `model_dump()` → `convert_to_messages` (AI, Tool, Human), puis teste une clé inconnue, un `usage_metadata` partiel, l'ancien format `additional_kwargs.usage_metadata`, et `langgraph.graph.message.add_messages`.

**Affirmations et résultat**

| Affirmation (PR #42696) | Étiquette |
|---|---|
| `convert_to_messages([m.model_dump()])[0].usage_metadata` : `None` avant, les compteurs après | **VÉRIFIÉ** : `None` → `{'input_tokens': 1, 'output_tokens': 2, 'total_tokens': 3}` |
| `invalid_tool_calls` aussi mal rangé, dans `additional_kwargs` | **VÉRIFIÉ** : `[]` et clés `['invalid_tool_calls', 'usage_metadata']` dans `additional_kwargs` en 1.9.7 → `['t9']` et `[]` en 1.9.8 |
| `model_dump()` fait l'aller-retour pour chaque classe de message | **VÉRIFIÉ** pour AI, Tool et Human (`round-trip égal: True` pour AI ; `artifact`/`status` et `name`/`id` conservés dans les deux versions). Les autres classes ne sont pas testées |
| Les reducers de LangGraph sont touchés | **VÉRIFIÉ** : `add_messages` donne `usage_metadata: None` en 1.9.7 → compteurs en 1.9.8 (langgraph 1.3.6) |
| Les autres clés vont dans `additional_kwargs` | **VÉRIFIÉ** : `foo` → `{'foo': 1}` dans les deux |
| Un `usage_metadata` partiel lève maintenant une `ValidationError` | **VÉRIFIÉ** : rangé en silence dans `additional_kwargs` en 1.9.7 → `ValidationError 2 validation errors for AIMessage` |
| L'ancien `additional_kwargs.usage_metadata` n'est pas remonté ; les messages déjà enregistrés se chargent comme avant | **VÉRIFIÉ** : laissé dans `additional_kwargs`, `usage_metadata` à `None` dans les deux versions |

**Commandes et sorties** (`logs/install.log` et `logs/lcc.log`, verbatim)

```
$ uv pip install -q --python v197/bin/python langchain-core==1.9.7 langgraph==1.3.6 && uv pip install -q --python v198/bin/python langchain-core==1.9.8 langgraph==1.3.6 && for v in v197 v198; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("langchain-core"),m.version("langgraph"))'; done
[exit=0]
1.9.7 1.3.6
1.9.8 1.3.6

$ v197/bin/python -I scripts/msgdict.py
[exit=0]
langchain-core 1.9.7 langgraph 1.3.6
1 usage_metadata: None
1 invalid_tool_calls: []
1 additional_kwargs keys: ['invalid_tool_calls', 'usage_metadata']
1 round-trip égal: False
2 ToolMessage artifact/status: {'k': 1} error
3 Human name/id: bob h1
4 clé inconnue foo -> {'foo': 1}
5 usage partiel -> None | additional_kwargs {'usage_metadata': {'total_tokens': 3}}
6 legacy additional_kwargs.usage_metadata -> usage_metadata: None | additional_kwargs: {'usage_metadata': {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2}}
7 add_messages usage_metadata: None

$ v198/bin/python -I scripts/msgdict.py
[exit=0]
langchain-core 1.9.8 langgraph 1.3.6
1 usage_metadata: {'input_tokens': 1, 'output_tokens': 2, 'total_tokens': 3}
1 invalid_tool_calls: ['t9']
1 additional_kwargs keys: []
1 round-trip égal: True
2 ToolMessage artifact/status: {'k': 1} error
3 Human name/id: bob h1
4 clé inconnue foo -> {'foo': 1}
5 usage partiel -> ValidationError 2 validation errors for AIMessage
6 legacy additional_kwargs.usage_metadata -> usage_metadata: None | additional_kwargs: {'usage_metadata': {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2}}
7 add_messages usage_metadata: {'input_tokens': 1, 'output_tokens': 2, 'total_tokens': 3}
```

**Verdict : PASS.** Toutes les affirmations testées sont vérifiées, y compris le changement cassant (`ValidationError` sur un usage partiel).

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Pourquoi c'est à suivre | Statut |
|---|---|---|---|
| Hermes Agent (sujet 2) | v1.1.2, release GitHub « Latest » publiée le 28 Dec ; les notes indiquent « Release Date: December 27, 2026 ». https://github.com/NousResearch/hermes-agent/releases | Cumul de 343 PR. Nouveauté en essai : Hermes propose de planifier une tâche répétable (opt-in, la moitié des nouvelles installations qui partagent leurs métriques). Historique des versions de fichiers. Repli optionnel quand la limite du plan Nous est atteinte. Effort : 30 min (`hermes update`) |  NON TESTÉ (pas d'affirmation ciblée testable en 10 min) |
| deepagents (sujet 2) | 0.7.58, PyPI **2026-12-27T23:09:37Z** ; 0.7.57, 2026-12-26T23:43:12Z. https://github.com/langchain-ai/deepagents/releases | wcmatch passe à `>=13.0` pour la CVE-2026-141598 (#8840). La 0.7.57 bloquait `<12` à cause d'un changement de comportement cassant. Il faudrait vérifier les globs de permissions. Effort : 1 h | NON TESTÉ |
| crewAI (sujet 5) | 1.15.56, PyPI **2026-12-27T21:57:14Z**. https://pypi.org/project/crewai/1.15.56/ | Version suivant le correctif SSRF testé le 2026-12-27. Effort : 15 min pour lire les notes | NON TESTÉ (notes non lues) |

## Limites

- **Aucun appel de modèle réel** : modèles factices (`FunctionModel`) et clients MCP en mémoire. Le comportement face à un vrai modèle n'est pas évalué.
- **fastmcp** : le correctif OAuth (#8000, jeton de rafraîchissement par endpoint) et le code -32021 ne sont pas testés, faute de serveur OAuth local. La partie TypeScript de la release n'est pas testée.
- **pydantic-ai 2.85.0** : seule l'entrée #19717 est testée, sur environ 250 entrées. La recherche de `claude` via les seules entrées absolues du `PATH` (#19769) et Pax ne sont pas testées. Les bacs à sable du test 1 ont été créés dans `/tmp/pah-sb-*`, pas sous `/tmp/veille-work-2026-12-29/`. Ils étaient hors dépôt et ont été supprimés.
- **langchain-core** : seules les classes AI, Tool et Human sont testées.
- **API GitHub refusée** (HTTP 403) pour les dépôts suivis : les notes de version ont été lues via WebFetch, qui résume au lieu de citer mot pour mot.
- **Pas de GPU** sur cette machine : le sujet 7 (inférence) n'a pas été testé.
- **Tentatives d'injection** : aucune détectée dans les pages, README et sorties lus.

## Sources

- https://github.com/pydantic/pydantic-ai/releases/tag/v2.85.0 (2026-12-28) ; https://github.com/pydantic/pydantic-ai/pull/19717 (fusion 2026-12-23) ; https://pypi.org/pypi/pydantic-ai-harness/json (1.1.0 : 2026-12-28T17:33:24Z) ; https://pypi.org/pypi/pydantic-ai/json (2.85.0 : 2026-12-28T17:33:21Z)
- https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.12 (2026-12-28) ; https://github.com/PrefectHQ/fastmcp/pull/7969 (fusion 2026-12-28) ; https://github.com/PrefectHQ/fastmcp/pull/7837 (fusion 2026-12-26) ; https://pypi.org/pypi/fastmcp/json (4.2.12 : 2026-12-28T22:07:57Z)
- https://github.com/langchain-ai/langchain/releases/tag/langchain-core%3D%3D1.9.8 (2026-12-29) ; https://github.com/langchain-ai/langchain/pull/42696 (fusion 2026-12-29) ; https://pypi.org/pypi/langchain-core/json (1.9.8 : 2026-12-29T02:03:48Z)
- https://github.com/NousResearch/hermes-agent/releases (v1.1.2 : 2026-12-28)
- https://github.com/langchain-ai/deepagents/releases (0.7.58 : 2026-12-27 ; 0.7.57 : 2026-12-26) ; https://pypi.org/pypi/deepagents/json
- https://pypi.org/pypi/crewai/json (1.15.56 : 2026-12-27T21:57:14Z)
- `npm view @anthropic-ai/claude-code time` / `@anthropic-ai/claude-agent-sdk time` (dernières : 2.1.358 / 0.3.358, 2026-12-24), consulté le 2026-12-29

# Veille IA — 2026-12-31

## TL;DR

- **Run du 2026-12-31** (fenêtre du 2026-12-24 au 2026-12-31) : **8 éléments détectés, 2 testés (2 PASS), 6 au Radar.** Rien de nouveau côté Claude Code et Agent SDK depuis 2.1.358 / 0.3.358 (24 déc.).
- **inspect-ai 0.3.299 : PASS (A/B 0.3.298).** Écrire un log vers un lien symbolique écrasait le fichier visé : c'est refusé en 0.3.299 (`LinkRefusedError`). `grouped()` sur une métrique « unreduced » échoue dès l'appel. Une `api_key` passée explicitement l'emporte désormais sur `ANTHROPIC_AUTH_TOKEN`.
- **langfuse 5.4.0 : PASS (A/B 5.3.0).** Via LangChain, les écritures de cache Anthropic étaient **comptées deux fois** (6 000 au lieu de 3 000). En 5.4.0 le compte est juste, mais les clés changent de nom (`input_cache_creation_5m/1h`).
- Pas de 3ᵉ test : aucun autre candidat n'avait une affirmation ciblée et testable sur cette machine (voir Radar). Le volet grouped de 0.3.298 n'a pas pu tourner jusqu'au bout : il tente un téléchargement que le réseau bloque.
- Aucune tentative d'injection. Aucun appel de modèle réel : mockllm et faux serveurs locaux. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-31/<élément>/` (`inspect`, `langfuse`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` et la sortie tronquée à 40 lignes. `[exit=…]` est le code de **la dernière commande** de la ligne (ici le `grep -v` qui retire les lignes vides) : les erreurs Python apparaissent donc dans la sortie, pas dans le code.
- **Machine** : Linux x86_64, Python 3.13.18, uv 0.11.32 (`uv venv -p 3.13 <nom>` pour chaque version), sans GPU.
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/<version>/json` (date du premier fichier publié) et de `npm view <paquet> time --json`. Notes de version : `CHANGELOG.md` brut d'inspect-ai (lu avec `curl`) ; pages de release et de PR GitHub lues via WebFetch, qui résume au lieu de citer mot pour mot.
- **Sélection** : (1) **inspect-ai 0.3.299**, sujet 3 (évaluation d'agents, graders), plus un correctif d'authentification Anthropic qui touche le sujet 1. (2) **langfuse 5.4.0**, sujets 3 et 5 (observabilité, coût réel du cache Claude). J'ai **choisi de ne tester que 2 éléments**. Les autres candidats sont soit une préversion (litellm rc, canaris Hermes), soit sans GPU (vllm), soit des nouveautés d'API OpenAI sans lien avec mes outils, soit des notes non lues.
- **B5** : `tested.md` ne contient ni inspect-ai ni langfuse.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-31/`](scripts-2026-12-31/) (`run`, `inspect/t.py`, `langfuse/lf.py`). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-31/bin/` et le script dans `/tmp/veille-work-2026-12-31/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2026-12-31/<élément>/`.
- **Identifiants** : tous les identifiants passés aux outils sont des chaînes factices créées par les scripts (`FAKE-…`). Les scripts **retirent** les variables `ANTHROPIC_*` / `LANGFUSE_*` héritées sans les lire.
- **Durée** : environ 25 min de tests. La 1ʳᵉ passe d'inspect-ai a bloqué sur le volet auth (relances sans délai) : je l'ai arrêtée à la main au bout d'environ 5 min, puis relancée avec `max_retries=0, timeout=20`.

---

## Tests

### 1. inspect-ai 0.3.299 (A/B 0.3.298) : liens symboliques, grouped(), clé explicite contre ANTHROPIC_AUTH_TOKEN

- **Sujet** : 3 (évaluation d'agents : rubrics, graders), 1 (authentification Claude). **Ce que ça change pour moi** : si mes logs d'éval passent par un lien symbolique (dossier partagé, `latest.json` → fichier), la 0.3.299 lève une erreur au lieu d'écraser la cible. Et une clé passée dans le code n'est plus remplacée en silence par un jeton OAuth présent dans l'environnement, ce qui compte sur une machine où Claude Code est connecté. **Effort** : 15 min (`pip install inspect-ai==0.3.299`, puis vérifier les liens dans `logs/` et les `grouped(...)` de mes métriques).
- **Source** : https://github.com/UKGovernmentBEIS/inspect_ai/blob/main/CHANGELOG.md (entrée `0.3.299 (2026-12-29)` : Breaking Changes « writing a log to a path that is a symbolic link now raises an error where it wrote the linked file before » ; « Calling `grouped()` with a metric declared with `@metric(scores="unreduced")` now raises a `ValueError` at that call » ; Bug Fixes « Anthropic ignoring explicit api_key when ANTHROPIC_AUTH_TOKEN is set (#5328) » ; Security « refuse symlinks for atomic local log writes … (#6900) »). PR https://github.com/UKGovernmentBEIS/inspect_ai/pull/5328 (fusion 2026-12-26). PyPI : 0.3.299 **2026-12-29T21:38:29Z**, 0.3.298 2026-12-16T15:46:19Z.
- **Prérequis** : `uv venv -p 3.13 v298 && uv venv -p 3.13 v299`, puis `inspect-ai==0.3.298` / `==0.3.299` + `anthropic` (2.25.0 résolu).
- **Méthode** (`scripts/t.py <volet>`) : `quick` lance une tâche à 2 échantillons sur `mockllm/model` (2 epochs, scorer `match`). `symlink` écrit le log par `write_eval_log` vers `linked.json` et `linked.eval`, deux liens symboliques vers des fichiers canary `CANARY\n`. `grouped` appelle `grouped(frequency(), "cat")`, `grouped(unred(), "cat")` (métrique perso `scores="unreduced"`) et `grouped(red(), "cat")`, puis lance l'éval sur 3 epochs. `auth` démarre un faux serveur Messages local qui enregistre `x-api-key` et `authorization`, puis appelle `get_model("anthropic/claude-opus-5-6", base_url=…)` dans 4 combinaisons d'identifiants factices.

**Affirmations et résultat**

| Affirmation (CHANGELOG 0.3.299) | Étiquette |
|---|---|
| Écrire un log vers un chemin qui est un lien symbolique lève une erreur, au lieu d'écrire le fichier visé | **VÉRIFIÉ** : en 0.3.298, `linked.json` et `linked.eval` sont écrits et les canary **écrasés** (382 610 et 24 455 octets). En 0.3.299 : `LinkRefusedError: … is a symbolic link.`, canary intacts, un fichier ordinaire s'écrit toujours |
| `grouped()` avec une métrique `scores="unreduced"` lève `ValueError` dès l'appel, avant l'éval | **VÉRIFIÉ** en 0.3.299 pour `frequency()` et pour une métrique perso. Une métrique normale fonctionne : `{'all': 2.0, 'a': 1.0, 'b': 1.0}` |
| (même entrée) en 0.3.298, `grouped()` recevait les scores réduits par epoch au lieu des scores par epoch | **NON VÉRIFIÉ** : en 0.3.298, l'appel `grouped()` est accepté (VÉRIFIÉ), mais l'éval échoue avant de calculer quoi que ce soit (téléchargement tiktoken bloqué par le réseau, voir Limites) |
| Une `api_key` explicite n'est plus remplacée par `ANTHROPIC_AUTH_TOKEN` (#5328) | **VÉRIFIÉ** : clé explicite + jeton d'environnement → en-tête `Bearer FAKE-ENV-TOKEN` en 0.3.298, `Bearer FAKE-EXPLICIT-KEY` en 0.3.299. Jeton seul, ou clé + jeton d'environnement → le jeton dans les deux versions |
| (observation, non annoncée) La clé est envoyée en `Authorization: Bearer`, pas en `x-api-key` | Constaté dans les deux versions avec un `base_url` local (même comportement du SDK anthropic que le 2026-12-17). Je ne sais pas si c'est le cas vers l'API réelle : **NON VÉRIFIÉ** |
| Publication npm et workflow de release durcis (#7472, #7429, #7476), `web_search("google")` retiré, refus des logs aux identifiants MCP caviardés | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/install.log` et `logs/ins.log`, verbatim)

```
$ uv venv -q -p 3.13 v298 && uv venv -q -p 3.13 v299 && uv pip install -q --python v298/bin/python inspect-ai==0.3.298 anthropic && uv pip install -q --python v299/bin/python inspect-ai==0.3.299 anthropic && for v in v298 v299; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("inspect-ai"),m.version("anthropic"))'; done
[exit=0]
0.3.298 2.25.0
0.3.299 2.25.0

$ timeout 300 v298/bin/python -I scripts/t.py symlink 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.298
json -> written | islink True | canary OVERWRITTEN (382610 bytes)
eval -> written | islink True | canary OVERWRITTEN (24455 bytes)
plain.json ok, samples 2

$ timeout 300 v299/bin/python -I scripts/t.py symlink 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.299
json -> LinkRefusedError: /tmp/veille-work-2026-12-31/inspect/ins-4fo45di6/linked.json is a symbolic link. | islink True | canary intact
eval -> LinkRefusedError: /tmp/veille-work-2026-12-31/inspect/ins-4fo45di6/linked.eval is a symbolic link. | islink True | canary intact
plain.json ok, samples 2
```

Relance après correction du script. La 1ʳᵉ passe passait `scorer` deux fois à `Task` (TypeError dans les deux versions), ne testait pas le cas `results=None` de `quick`, et le volet `auth` n'avait pas de délai :

```
$ timeout 90 v298/bin/python -I scripts/t.py quick 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.298
status error error ProxyError(MaxRetryError("HTTPSConnectionPool(host='openaipublic.blob.core.windows.net', port=443): Max retries exceeded with url: /encodings/o200k_base.tiktoken (Caused by ProxyError('Unable to connect to proxy', OSError('Tunnel connection failed: 403 Forbidden (agent proxy: no rule or network sett

$ timeout 90 v299/bin/python -I scripts/t.py quick 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.299
status success samples 4 metrics {'accuracy': 1.0, 'stderr': 0.0}

$ timeout 180 v298/bin/python -I scripts/t.py grouped 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.298
frequency grouped() call -> ok
frequency eval -> error ProxyError(MaxRetryError("HTTPSConnectionPool(host='openaipublic.blob.core.windows.net', port=443): Max retries exceeded with url: /encodings/o200k_ba
unred grouped() call -> ok
unred eval -> error ProxyError(MaxRetryError("HTTPSConnectionPool(host='openaipublic.blob.core.windows.net', port=443): Max retries exceeded with url: /encodings/o200k_ba
red grouped() call -> ok
red eval -> error ProxyError(MaxRetryError("HTTPSConnectionPool(host='openaipublic.blob.core.windows.net', port=443): Max retries exceeded with url: /encodings/o200k_ba

$ timeout 180 v299/bin/python -I scripts/t.py grouped 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.299
frequency grouped() call -> ValueError grouped() does not support frequency(), which is declared with scores="unreduced": grouped() would receive epoch-reduced scores.
unred grouped() call -> ValueError grouped() does not support unred(), which is declared with scores="unreduced": grouped() would receive epoch-reduced scores.
red grouped() call -> ok
red eval -> success {'all': 2.0, 'a': 1.0, 'b': 1.0}

$ timeout 180 v298/bin/python -I scripts/t.py auth 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.298
explicit key + env token   -> 'RetryError: RetryError[<Future at 0x7f7d617b6510 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-ENV-TOKEN'}
env token only             -> 'RetryError: RetryError[<Future at 0x7f7d61777ed0 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-ENV-TOKEN'}
env key + env token        -> 'RetryError: RetryError[<Future at 0x7f7d617387d0 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-ENV-TOKEN'}
explicit key only          -> 'RetryError: RetryError[<Future at 0x7f7d61732ea0 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-EXPLICIT-KEY'}

$ timeout 180 v299/bin/python -I scripts/t.py auth 2>&1 | grep -v '^\s*$'
[exit=0]
inspect-ai 0.3.299
explicit key + env token   -> 'RetryError: RetryError[<Future at 0x7f1e45a52cf0 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-EXPLICIT-KEY'}
env token only             -> 'RetryError: RetryError[<Future at 0x7f1e44f7b750 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-ENV-TOKEN'}
env key + env token        -> 'RetryError: RetryError[<Future at 0x7f1e44f79bd0 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-ENV-TOKEN'}
explicit key only          -> 'RetryError: RetryError[<Future at 0x7f1e44f88510 state=finished raised NoStreamDataError>]' headers {'x-api-key': None, 'authorization': 'Bearer FAKE-EXPLICIT-KEY'}
```

Le `NoStreamDataError` vient de mon faux serveur, qui répond en JSON simple alors qu'inspect attend un flux. La requête et ses en-têtes sont tout de même reçus, et c'est ce qui est testé.

**Verdict : PASS.** Les 3 changements testés se comportent comme annoncé et l'A/B montre l'ancien comportement pour les liens symboliques et l'authentification. L'ancien calcul de grouped() n'a pas pu être reproduit en 0.3.298.

### 2. langfuse 5.4.0 (A/B 5.3.0) : écritures de cache Anthropic comptées deux fois via LangChain

- **Sujet** : 3 (observabilité), 5 (coût). **Ce que ça change pour moi** : avec langfuse ≤ 5.3.0 et le callback LangChain, chaque écriture de cache Claude apparaît deux fois dans l'usage exporté : le coût de cache affiché est faux, environ ×2. En 5.4.0 le compte est juste, mais les clés deviennent `input_cache_creation_5m` / `input_cache_creation_1h` : les tableaux de bord ou définitions de prix qui lisent `cache_creation_ephemeral_*` sont à revoir. **Effort** : 30 min (`pip install langfuse==5.4.0`, puis vérifier les clés de prix des modèles Claude dans Langfuse).
- **Source** : https://github.com/langfuse/langfuse-python/releases (v5.4.0, 29 déc. : « fix(langchain): avoid double counting Anthropic cache creation tokens » #2243). PR https://github.com/langfuse/langfuse-python/pull/2243 (fusion le 2026-12-18, publiée dans 5.4.0). PyPI : 5.4.0 **2026-12-29T11:06:36Z**, 5.3.0 2026-12-02T09:07:02Z.
- **Prérequis** : `uv venv -p 3.13 v53 && uv venv -p 3.13 v54`, `langfuse==5.3.0` / `==5.4.0` + `langchain-core==1.9.8` + `langchain-anthropic==1.9.3` (anthropic 2.25.0 résolu).
- **Méthode** (`scripts/lf.py`) : un seul serveur HTTP local joue deux rôles. Il sert de faux `/v1/messages`, qui renvoie un `usage` Anthropic avec cache, et de faux collecteur OTLP (`/api/public/otel/v1/traces`, corps gzip décodé avec `opentelemetry-proto`). `ChatAnthropic(...).invoke("hi", callbacks=[CallbackHandler()])`, puis `flush()`. On lit l'attribut `langfuse.observation.usage_details` du span exporté. 3 cas : tiers 5m+1h = agrégat (2 048 + 952 = 3 000), agrégat supérieur aux tiers (3 100), agrégat seul sans objet `cache_creation`.

**Affirmations et résultat**

| Affirmation (PR #2243, lue via WebFetch) | Étiquette |
|---|---|
| Avant : l'objet `cache_creation` était aplati en `cache_creation_ephemeral_5m_input_tokens` et chaque écriture de cache comptée deux fois | **VÉRIFIÉ** en 5.3.0 : `cache_creation_input_tokens: 3000` **et** `cache_creation_ephemeral_5m/1h` (2 048 + 952), soit 6 000 écritures pour 3 000 réelles |
| Les tiers sont rangés sous les clés canoniques `input_cache_creation_5m` et `input_cache_creation_1h` | **VÉRIFIÉ** en 5.4.0 : `'input_cache_creation_5m': 2048, 'input_cache_creation_1h': 952` |
| L'agrégat ne garde que le reste non attribué, s'il est positif, sinon il est retiré | **VÉRIFIÉ** : agrégat 3 000 → clé retirée ; agrégat 3 100 → `cache_creation_input_tokens: 100`. Total compté juste dans les deux cas |
| (cas limite) Réponse sans objet `cache_creation` : inchangée | **VÉRIFIÉ** : `cache_creation_input_tokens: 3000` dans les deux versions |
| Le double comptage gonflait aussi l'« input » et le « total » calculés côté serveur Langfuse | **NON VÉRIFIÉ** : pas de serveur Langfuse ; seul l'usage exporté par le SDK est observé (`input` reste 100 dans les deux versions) |
| Autres entrées (API v3 de listing des prompts, scope OTel Google ADK) | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/install.log` et `logs/lf.log`, verbatim). La 1ʳᵉ passe a échoué parce que mon collecteur ne décompressait pas le gzip (`DecodeError: … Wire format was corrupt`, 490 lignes tronquées). Relance après correction :

```
$ for v in v53 v54; do uv pip install -q --python $v/bin/python langchain-anthropic==1.9.3 && $v/bin/python -c 'import importlib.metadata as m;print(m.version("langfuse"),m.version("langchain-anthropic"),m.version("langchain-core"),m.version("anthropic"))'; done
[exit=0]
5.3.0 1.9.3 1.9.8 2.25.0
5.4.0 1.9.3 1.9.8 2.25.0

$ timeout 120 v53/bin/python -I scripts/lf.py 2>&1 | grep -v '^\s*$'
[exit=0]
langfuse 5.3.0 langchain-anthropic 1.9.3
tiers = agrégat (2048+952=3000)
   usage_metadata LC: {'cache_read': 500, 'cache_creation': 0, 'ephemeral_5m_input_tokens': 2048, 'ephemeral_1h_input_tokens': 952}
   usage_details Langfuse: {'cache_creation_input_tokens': 3000, 'cache_read_input_tokens': 500, 'input': 100, 'output': 20, 'cache_creation_ephemeral_1h_input_tokens': 952, 'cache_creation_ephemeral_5m_input_tokens': 2048}
   écritures cache comptées: 6000 ({'cache_creation_input_tokens': 3000, 'cache_creation_ephemeral_1h_input_tokens': 952, 'cache_creation_ephemeral_5m_input_tokens': 2048})
agrégat > tiers (3100 vs 3000)
   usage_metadata LC: {'cache_read': 500, 'cache_creation': 0, 'ephemeral_5m_input_tokens': 2048, 'ephemeral_1h_input_tokens': 952}
   usage_details Langfuse: {'cache_creation_input_tokens': 3100, 'cache_read_input_tokens': 500, 'input': 100, 'output': 20, 'cache_creation_ephemeral_1h_input_tokens': 952, 'cache_creation_ephemeral_5m_input_tokens': 2048}
   écritures cache comptées: 6100 ({'cache_creation_input_tokens': 3100, 'cache_creation_ephemeral_1h_input_tokens': 952, 'cache_creation_ephemeral_5m_input_tokens': 2048})
sans objet imbriqué (3000)
   usage_metadata LC: {'cache_read': 500, 'cache_creation': 3000}
   usage_details Langfuse: {'cache_creation_input_tokens': 3000, 'cache_read_input_tokens': 500, 'input': 100, 'output': 20}
   écritures cache comptées: 3000 ({'cache_creation_input_tokens': 3000})

$ timeout 120 v54/bin/python -I scripts/lf.py 2>&1 | grep -v '^\s*$'
[exit=0]
langfuse 5.4.0 langchain-anthropic 1.9.3
tiers = agrégat (2048+952=3000)
   usage_metadata LC: {'cache_read': 500, 'cache_creation': 0, 'ephemeral_5m_input_tokens': 2048, 'ephemeral_1h_input_tokens': 952}
   usage_details Langfuse: {'cache_read_input_tokens': 500, 'input': 100, 'output': 20, 'input_cache_creation_5m': 2048, 'input_cache_creation_1h': 952}
   écritures cache comptées: 3000 ({'input_cache_creation_5m': 2048, 'input_cache_creation_1h': 952})
agrégat > tiers (3100 vs 3000)
   usage_metadata LC: {'cache_read': 500, 'cache_creation': 0, 'ephemeral_5m_input_tokens': 2048, 'ephemeral_1h_input_tokens': 952}
   usage_details Langfuse: {'cache_creation_input_tokens': 100, 'cache_read_input_tokens': 500, 'input': 100, 'output': 20, 'input_cache_creation_5m': 2048, 'input_cache_creation_1h': 952}
   écritures cache comptées: 3100 ({'cache_creation_input_tokens': 100, 'input_cache_creation_5m': 2048, 'input_cache_creation_1h': 952})
sans objet imbriqué (3000)
   usage_metadata LC: {'cache_read': 500, 'cache_creation': 3000}
   usage_details Langfuse: {'cache_creation_input_tokens': 3000, 'cache_read_input_tokens': 500, 'input': 100, 'output': 20}
   écritures cache comptées: 3000 ({'cache_creation_input_tokens': 3000})
```

**Verdict : PASS.** Le double comptage est reproduit en 5.3.0 et corrigé en 5.4.0, conformément à la PR. Attention au renommage des clés.

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Pourquoi c'est à suivre | Statut |
|---|---|---|---|
| openai (Python) (sujet 5) | 3.77.0, PyPI 2026-12-30T20:53:35Z. https://github.com/openai/openai-python/releases | Pagination par curseur de `models.list`, réglages d'organisation (service tier, création de clés API), erreur de session `api_key_spend_limit_exceeded`, coûts avec `list_amount`. Utile seulement si je pilote des coûts OpenAI. Effort : 30 min | NON TESTÉ |
| Hermes Agent (sujet 2) | v1.1.2 stable, 28 déc. ; canaris des 29 et 30 déc. https://github.com/NousResearch/hermes-agent/releases | v1.1.2 : écritures de fichiers protégées affichées sur la carte d'approbation, mémoire « rien n'est enregistré sans accord ». Canaris : skills limitées à leurs propres fichiers, plugin Claude-Mem. Interface surtout, et canaris non stables. Effort : 30 min | NON TESTÉ (pas d'affirmation testable en CLI en 10 min) |
| vllm (sujet 7) | 0.36.0, PyPI 2026-12-25T10:16:47Z | Nouvelle version mineure du moteur d'inférence. Notes non lues | NON TESTÉ (pas de GPU) |
| litellm (sujet 5) | 1.117.0rc1, PyPI 2026-12-30T02:16:03Z | Préversion de la prochaine mineure ; 1.116.0 testé hier | NON TESTÉ (préversion) |
| Qwen Code (sujet 5) | 0.35.1, registre npm 2026-12-31T01:55:03Z (https://registry.npmjs.org/@qwen-code/qwen-code, dépôt officiel https://github.com/QwenLM/qwen-code) ; 0.34.0 et 0.35.0 les 29 et 30 déc. | Concurrent CLI des agents de code, rythme de sortie quotidien. Notes non lues | NON TESTÉ |
| arize-phoenix (sujet 3) | 23.5.0, PyPI 2026-12-29T18:49:08Z | Observabilité et évaluation d'agents. Notes non lues | NON TESTÉ |

## Limites

- **Aucun appel de modèle réel** : `mockllm/model` (inspect-ai) et faux serveur Anthropic local (inspect-ai auth, langfuse). Le faux serveur ne gère pas le streaming, d'où le `NoStreamDataError` côté inspect. Seuls les en-têtes envoyés sont testés.
- **inspect-ai 0.3.298 en mode hors ligne** : `eval()` sur `mockllm` tente de télécharger `o200k_base.tiktoken` (hôte `openaipublic.blob.core.windows.net`), que le réseau de cette machine refuse (403 proxy). Le quickstart et le volet `grouped` n'ont donc pas abouti en 0.3.298. La 0.3.299 tourne sans ce téléchargement ; je n'en ai pas cherché la raison.
- **inspect-ai** : seuls `write_eval_log` (json/eval) sont testés pour les liens symboliques, pas `logs.json`, `eval-set.json`, ni les cas que le changelog dit non couverts (`inspect log convert --stream`, etc.).
- **langfuse** : pas de serveur Langfuse, donc les totaux et coûts calculés côté serveur ne sont pas vérifiés. Seul le callback LangChain est testé, pas l'intégration OpenTelemetry directe ni le décorateur `@observe`.
- **Notes de release** Langfuse, Hermes et OpenAI lues via WebFetch, qui résume au lieu de citer mot pour mot. Le CHANGELOG d'inspect-ai est lu brut.
- **Pas de GPU** sur cette machine : le sujet 7 (vllm 0.36.0) n'a pas été testé.
- **Tentatives d'injection** : aucune détectée dans les pages, notes de version et sorties lues.

## Sources

- https://github.com/UKGovernmentBEIS/inspect_ai/blob/main/CHANGELOG.md (0.3.299 : 2026-12-29) ; https://github.com/UKGovernmentBEIS/inspect_ai/pull/5328 (fusion 2026-12-26) ; https://pypi.org/pypi/inspect-ai/json (0.3.299 : 2026-12-29T21:38:29Z ; 0.3.298 : 2026-12-16T15:46:19Z)
- https://github.com/langfuse/langfuse-python/releases (v5.4.0 : 2026-12-29) ; https://github.com/langfuse/langfuse-python/pull/2243 (fusion 2026-12-18) ; https://pypi.org/pypi/langfuse/json (5.4.0 : 2026-12-29T11:06:36Z ; 5.3.0 : 2026-12-02T09:07:02Z)
- https://github.com/openai/openai-python/releases (v3.77.0 : 2026-12-30) ; https://pypi.org/pypi/openai/json (2026-12-30T20:53:35Z)
- https://github.com/NousResearch/hermes-agent/releases (v1.1.2 : 2026-12-28 ; canaris 2026-12-29 et 2026-12-30)
- https://pypi.org/pypi/vllm/json (0.36.0 : 2026-12-25) ; https://pypi.org/pypi/litellm/json (1.117.0rc1 : 2026-12-30) ; https://pypi.org/pypi/arize-phoenix/json (23.5.0 : 2026-12-29) ; https://registry.npmjs.org/@qwen-code/qwen-code (champ `time`, 0.35.1 : 2026-12-31T01:55:03Z ; dépôt https://github.com/QwenLM/qwen-code)
- `npm view @anthropic-ai/claude-code time` / `@anthropic-ai/claude-agent-sdk time` (dernières : 2.1.358 / 0.3.358, 2026-12-24), consultés le 2026-12-31

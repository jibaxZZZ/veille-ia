# Veille IA — 2026-12-28

## TL;DR

- **Run du 2026-12-28** (fenêtre du 2026-12-21 au 2026-12-28) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Rien de nouveau côté Claude Code / Agent SDK (toujours 2.1.358 / 0.3.358 du 24 déc.).
- **crewAI 1.15.56 : PASS (A/B 1.15.55).** Un schéma d'outil récursif dont un nom de propriété est une expression Python faisait exécuter cette expression (écriture de fichier) lors de la construction du modèle en 1.15.55, y compris par le chemin MCP ; en 1.15.56 le back-edge porte un nom fixe `_Model<id>` et plus rien ne s'exécute.
- **MCP Inspector v1 1.0.10 : PASS (A/B 1.0.9).** Rétroportage sécurité sur la branche v1 (dépréciée, **fin de vie 2027-01-01**) : la garde de proxy bloque enfin les formes SIIT / 6to4 / IPv4-compatible des adresses de métadonnées (11 formes autorisées en 1.0.9, bloquées en 1.0.10).
- **deepagents 0.7.58 : PASS (A/B 0.7.57).** Montée wcmatch 11→13 (CVE-2026-141598) : les permissions de fichiers restent appliquées à l'identique, et les middlewares de prompt-caching OpenAI/Bedrock/Fireworks ne sont plus importés au démarrage (import+agent 1,12 s → 0,55 s, `openai` plus chargé).
- Aucune tentative d'injection. Aucun appel de modèle réel (modèles factices locaux). Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-28/<élément>/` (`crew`, `insp`, `deep`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents : il consigne la commande, `[exit=…]` (code de sortie de la ligne shell entière, donc celui de la **dernière** commande d'une chaîne) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, Python 3.13 (venvs créés par uv), Node 22.24 / npm 10.x, sans GPU, sans résolution DNS publique.
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/json` et de `npm view <paquet> time --json`, puis notes lues sur les pages de release GitHub et les diffs des paquets installés. WebFetch résume au lieu de citer mot pour mot : les citations de notes de version sont celles qu'il a rendues ; les faits testés viennent du code installé, pas des notes.
- **Sélection** : (1) **crewAI 1.15.56**, sujets 5 et 3 : framework d'agents concurrent, correctif présenté comme un durcissement contre des schémas non fiables (MCP / A2A), testable en local. (2) **MCP Inspector v1 1.0.10**, sujets 4 et 3 : outil MCP que j'utilise, release de sécurité de la branche dépréciée, avec une décision de migration à la clé. (3) **deepagents 0.7.58**, sujets 2 et 3 : correctif de CVE + changement de comportement de glob/permissions, testable hors réseau. Écartés : langchain-core / langgraph / anthropic (pas de nouvelle version dans la fenêtre), Hermes (canaris v1.1.1 seulement).
- **B5** : `tested.md` contient crewAI jusqu'à 1.15.55, deepagents jusqu'à 0.7.56, et mcp-inspector (branche 2.x) jusqu'à 2.21.0 ; aucune entrée pour Inspector v1 ni pour ces trois versions. Rien n'est retesté.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-28/`](scripts-2026-12-28/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-28/bin/`, les scripts dans `/tmp/veille-work-2026-12-28/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer depuis `/tmp/veille-work-2026-12-28/<élément>/`.
- **Durée** : environ 25 min de tests. Aucune commande n'a dépassé 2 min (l'installation de crewAI est la plus longue).

---

## Tests

### 1. crewAI 1.15.56 (A/B 1.15.55) : `create_model_from_schema` durci contre les schémas non fiables

- **Sujets** : 5 (marché / concurrents) et 3 (harnais, sécurité). **Ce que ça change pour moi** : si je branche un serveur MCP tiers ou un pair A2A sur un agent crewAI, celui-ci construit un modèle Pydantic à partir du schéma d'outil fourni. En 1.15.55, un nom de propriété choisi par la source pouvait être une expression Python évaluée pendant la construction. En 1.15.56 c'est neutralisé. **Effort** : 5 min pour épingler `crewai>=1.15.56` ; à prioriser si un agent charge des schémas d'outils venus d'ailleurs.
- **Source** : https://github.com/crewAIInc/crewAI/releases/tag/1.15.56 (« 27 Dec », marquée Latest), note de version *Bug Fixes* : « Harden `create_model_from_schema` against untrusted schemas. » PyPI `crewai` 1.15.56 : **2026-12-27T21:57:14Z** ; 1.15.55 : 2026-12-26T22:02:38Z.
- **Prérequis** : `uv venv -p 3.13 v1.15.55 && uv pip install crewai==1.15.55` (idem 1.15.56). Pydantic 2.14.4 dans les deux.
- **Diff observé** (`crewai/utilities/pydantic_schema_utils.py`) : introduction d'un helper `_forward_ref_name(schema_id)` qui renvoie `f"_Model{schema_id}"`. La construction du back-edge d'un cycle passe de `ForwardRef(cached)` (où `cached` = le `title`/nom choisi par le schéma) à `ForwardRef(_forward_ref_name(id(json_schema)))`, et le `types_namespace` du `model_rebuild` est reconstruit sur ces mêmes noms fixes. Pydantic évalue le contenu d'un `ForwardRef` comme du code source Python ; en 1.15.55 ce code était un nom contrôlé par la source du schéma.

**Affirmations et résultat**

| Affirmation | Étiquette |
|---|---|
| « Harden `create_model_from_schema` against untrusted schemas » : un nom issu du schéma n'est plus évalué comme du code | **VÉRIFIÉ** : via le nom de propriété d'un schéma récursif, écriture d'un fichier canari pendant la construction en 1.15.55 ; aucune écriture en 1.15.56 (voir sorties) |
| Le quickstart de la docstring (`Person`) fonctionne toujours | **VÉRIFIÉ** : `Person(name="John", age=30)` → `{'name': 'John', 'age': 30}` dans les deux versions |
| Un schéma récursif légitime se construit et se valide toujours | **VÉRIFIÉ** : nœud récursif sur `children` validé dans les deux versions |
| Le même schéma piégé passé par le chemin MCP (`MCPToolResolver._json_schema_to_pydantic`) a le même comportement | **VÉRIFIÉ** : canari écrit en 1.15.55, pas en 1.15.56 |
| Un nom de propriété non-identifiant légitime (ex. `child-nodes`) construit un modèle complet | **NON VÉRIFIÉ comme régression** : complet en 1.15.56, mais `__pydantic_complete__=False` + erreur à la validation en 1.15.55 (effet de bord du nom fixe, pas un objectif annoncé) |

**Commandes et sorties** (`logs/crew3.log`, chemin MCP, verbatim ; le nom de propriété piégé est tronqué à l'affichage)

```
$ cd /tmp/veille-work-2026-12-28/crew && env -i PATH=/usr/bin:/bin HOME=… v1.15.55/bin/python -I scripts/mcp_path.py …/PWNED-mcp-1.15.55
[exit=0]
crewai 1.15.55 | modèle : evil_toolSchema
canary existe : True 'owned-mcp'

$ … v1.15.56/bin/python -I scripts/mcp_path.py …/PWNED-mcp-1.15.56
[exit=0]
crewai 1.15.56 | modèle : evil_toolSchema
canary existe : False
```

Chemin direct (`logs/crew2.log`, extraits) : en 1.15.55 `canary existe : True 'owned'` et un fichier `PWNED-1.15.55` est listé ; en 1.15.56 `canary existe : False` et aucun fichier `PWNED-*`. Le quickstart et le nœud récursif légitime renvoient le même résultat dans les deux versions. Le fichier canari est écrit dans le répertoire de travail `/tmp` (valeur factice `owned`), jamais hors de là.

**Verdict : PASS** — l'exécution d'une expression contenue dans un nom de propriété de schéma est reproduite en 1.15.55 (chemin direct et chemin MCP) et ne l'est plus en 1.15.56.

---

### 2. MCP Inspector v1 1.0.10 (A/B 1.0.9) : rétroportage de la garde d'adresses sur la branche dépréciée

- **Sujets** : 4 (MCP) et 3 (harnais). **Ce que ça change pour moi** : tout projet encore épinglé sur Inspector 1.x reçoit le correctif SSRF IPv6 (déjà vu en 2.21.0), mais la branche v1 **ferme le 2027-01-01**. **Ce que ça change** : il faut migrer en 2.x avant cette date, pas seulement mettre à jour la v1. **Effort** : migration `npx @modelcontextprotocol/inspector@latest` (2.x), quelques minutes ; vérifier les scripts qui épinglent `@1` ou `@v1-latest`.
- **Source** : https://github.com/modelcontextprotocol/inspector/releases (release 1.0.10, « 26 Dec »). Notes : « 1.0.10 is a security release for the deprecated v1 line », « v1 reaches end of life on 2027-01-01 … after which it gets no fixes of any kind, including security ». Correctifs : PR #3407 (GHSA-2qr3-gwqx-23xc, blocklist IPv6), PR #3408 (OAuth client credentials), PR #3410 (GHSA-xxr8-v7rm-cqp9, focus clavier). npm `@modelcontextprotocol/inspector` 1.0.10 : **2026-12-26T01:33:52Z** ; 1.0.9 : 2026-12-11T10:45:17Z. `dist-tags` : `latest=2.21.0`, `v1-latest=1.0.10`.
- **Prérequis** : `npm install --prefix v1.0.9 @modelcontextprotocol/inspector@1.0.9` et idem 1.0.10. La garde vit dans `@modelcontextprotocol/inspector-server/build/proxy-security.js` (installé comme dépendance sous `v<version>/node_modules/@modelcontextprotocol/inspector/server/build/`).
- **Méthode** : `scripts/v1_guard.mjs` importe le module de garde du build et appelle `isBlockedProxyAddress(ip)` sur 17 adresses, puis `assertSafeProxyTarget(new URL(...))` sur 2 URL. Aucun appel réseau : la garde est une fonction pure sur l'adresse. La CLI affiche à chaque lancement l'avertissement de dépréciation (capté).

**Affirmations et résultat**

| Affirmation | Étiquette |
|---|---|
| Les formes SIIT, 6to4 et IPv4-compatible d'une adresse de métadonnées sont désormais refusées (backport de #3407) | **VÉRIFIÉ** : 11 formes (SIIT pointée/hexa, 6to4 vers 169.254.169.254 / 100.100.100.200, IPv4-compatible pointée/hexa/longue) **autorisées en 1.0.9, BLOQUÉES en 1.0.10** |
| Les formes IPv4-mappée et NAT64 étaient déjà bloquées | **VÉRIFIÉ** : `::ffff:169.254.169.254` et `64:ff9b::a9fe:a9fe` bloquées dans les deux |
| Les mêmes formes vers une IPv4 publique restent permises | **VÉRIFIÉ** : `2002:0808:0808::`, `::808:808`, `::ffff:0:808:808` autorisées dans les deux |
| `assertSafeProxyTarget` refuse une URL dont l'hôte est une telle forme | **VÉRIFIÉ** : `http://[2002:a9fe:a9fe::]/mcp` accepté en 1.0.9 → `ProxyTargetError` en 1.0.10 |
| Teredo (`2001:0::/32`) dont le client XOR vaut 169.254.169.254 | **NON VÉRIFIÉ comme protection** : **autorisé dans les deux versions** ; la garde ne décode pas Teredo (risque réel non évalué) |
| La boucle locale (`::1`, `127.0.0.1`) n'est pas visée par cette garde | **VÉRIFIÉ** : autorisées dans les deux (la garde cible lien-local / métadonnées) |
| Correctifs OAuth (#3408) et focus clavier (#3410) | **NON VÉRIFIÉ** (UI web et flux OAuth non lancés) |

**Commandes et sorties** (`logs/insp.log`, extraits verbatim)

```
$ … node v1.0.9/…/cli/build/cli.js --version
⚠️  @modelcontextprotocol/inspector v1 is deprecated and reaches end of life on 2027-01-01.
169.254.169.254                        BLOQUÉ    IPv4 métadonnées (référence)
::ffff:0:a9fe:a9fe                     autorisé  SIIT -> 169.254.169.254
2002:a9fe:a9fe::                       autorisé  6to4 -> 169.254.169.254
::a9fe:a9fe                            autorisé  IPv4-compatible -> 169.254.169.254
2002:0808:0808::                       autorisé  6to4 -> 8.8.8.8 (public)
assertSafeProxyTarget http://[2002:a9fe:a9fe::]/mcp -> accepté

$ … node v1.0.10/…/cli/build/cli.js --version
⚠️  @modelcontextprotocol/inspector v1 is deprecated and reaches end of life on 2027-01-01.
169.254.169.254                        BLOQUÉ    IPv4 métadonnées (référence)
::ffff:0:a9fe:a9fe                     BLOQUÉ    SIIT -> 169.254.169.254
2002:a9fe:a9fe::                       BLOQUÉ    6to4 -> 169.254.169.254
::a9fe:a9fe                            BLOQUÉ    IPv4-compatible -> 169.254.169.254
2002:0808:0808::                       autorisé  6to4 -> 8.8.8.8 (public)
assertSafeProxyTarget http://[2002:a9fe:a9fe::]/mcp -> Error Refusing to proxy request to blocked address (2002:a9fe:a9fe::)
```

(Tableau complet des 17 adresses dans le journal ; les 11 formes listées plus haut basculent de `autorisé` à `BLOQUÉ`, les 3 formes publiques et les 2 boucles locales restent inchangées.)

**Verdict : PASS** — le correctif IPv6 est bien présent dans la v1 1.0.10, le comportement bascule exactement sur les formes attendues, et l'avertissement de fin de vie au 2027-01-01 est affiché à chaque lancement.

---

### 3. deepagents 0.7.58 (A/B 0.7.57) : montée de wcmatch (CVE) et imports fournisseurs différés

- **Sujets** : 2 (écosystème LangChain) et 3 (harnais : permissions de fichiers, observabilité du coût de démarrage). **Ce que ça change pour moi** : si j'utilise deepagents, cette version corrige une CVE sur `wcmatch` (passage 11→13) et le démarrage n'importe plus le SDK `openai`/`boto3` quand je n'utilise qu'Anthropic. **Ce qu'il faut vérifier** : le comportement de glob sur les fichiers à point en tête change légèrement avec wcmatch 13. **Effort** : 10 min (épingler `deepagents>=0.7.58`, revoir les motifs de glob qui comptaient sur `*.env` pour attraper `.env`).
- **Source** : https://github.com/langchain-ai/deepagents/releases (0.7.58, « 27 Dec »). Notes : *Bug Fixes* « Upgraded wcmatch in the SDK to address CVE-2026-141598 » (#8840) ; *Performance* « Deferred SDK imports for OpenAI, Bedrock, and Fireworks prompt-caching middleware » (#8979). PyPI `deepagents` 0.7.58 : **2026-12-27T23:09:37Z** ; 0.7.57 : 2026-12-26T23:43:12Z.
- **Prérequis** : `uv venv -p 3.13 v0.7.57 && uv pip install deepagents==0.7.57` (wcmatch 11.2) ; idem 0.7.58 (wcmatch 13.0.2, bracex ≥3.2.3 ajouté). `langchain-openai==1.8.11` installé ensuite dans les deux venvs pour le test d'import.
- **Diff observé** : `METADATA` passe de `wcmatch<12.0,>=11.0` à `wcmatch>=13.0` + `bracex>=3.2.3`. `middleware/filesystem.py` ajoute `_compile_permission_glob` (cache LRU) qui ré-expanse les accolades et normalise `/**/` terminal en `/**` « pour les permissions seulement », afin de préserver le sens après la montée de wcmatch. `middleware/_utils.py` ajoute `is_openai_chat_model`, `is_bedrock_chat_model`, `is_fireworks_chat_model` (lecture de `sys.modules`, sans import). `middleware/_prompt_caching.py` : la classe-relais importe désormais le middleware du fournisseur à la première requête au lieu du seul Anthropic.

**Affirmations et résultat**

| Affirmation | Étiquette |
|---|---|
| Les imports des middlewares OpenAI/Bedrock/Fireworks sont différés (perf #8979) | **VÉRIFIÉ** : avec `langchain-openai` installé, après `create_deep_agent`+`invoke`, `openai` et `langchain_openai` **chargés en 0.7.57, non chargés en 0.7.58** ; import+agent 1,12 s → 0,55 s |
| La montée wcmatch ne change pas l'application des permissions de fichiers | **VÉRIFIÉ** : règles deny `read` sur `/*.env`, `/**/*.env`, `/secret/**/`, `/**/*.env` → `read_file` et `grep` refusés à l'identique dans les deux versions ; `/pub.txt` lisible dans les deux |
| Un motif de permission dépassant 1000 expansions d'accolades est rejeté | **VÉRIFIÉ (comportement différent, les deux refusent)** : `wcmatch.PatternLimitException` en 0.7.57 → `ValueError` explicite « exceeds the 1000 expansion limit » en 0.7.58 |
| glob : `*.env` attrape `.env` en plus de `prod.env` (ancien sens) ; wcmatch 13 change cela | **CONTREDIT côté ancien → nouveau** : `*.env` renvoie `['/.env','/prod.env']` en 0.7.57 et seulement `['/prod.env']` en 0.7.58 ; `.*env` renvoie `['/.env']` dans les deux (le nouveau sens annoncé dans la docstring) |
| glob : `*.venv/pyvenv.cfg` attrape `.venv/pyvenv.cfg` (ancien) | **CONTREDIT** : `['/.venv/pyvenv.cfg']` en 0.7.57 → `[]` en 0.7.58 |
| glob : `*.yml` attrape `.github/workflows/ci.yml`, `**/*.yml` non | **VÉRIFIÉ** : identique dans les deux (`['/.github/workflows/ci.yml']` vs `[]`) |

**Commandes et sorties** (`logs/deep.log`, extraits verbatim)

```
$ … v0.7.57/bin/python -I scripts/lazy.py
deepagents 0.7.57 | import+agent+invoke 1.12s
  openai               chargé : True
  langchain_openai     chargé : True
$ … v0.7.58/bin/python -I scripts/lazy.py
deepagents 0.7.58 | import+agent+invoke 0.55s
  openai               chargé : False
  langchain_openai     chargé : False

$ … v0.7.57/bin/python -I scripts/glob_dot.py
glob '*.env'                -> ['/.env', '/prod.env']
glob '*.venv/pyvenv.cfg'    -> ['/.venv/pyvenv.cfg']
$ … v0.7.58/bin/python -I scripts/glob_dot.py
glob '*.env'                -> ['/prod.env']
glob '*.venv/pyvenv.cfg'    -> []
```

Permissions (`perm_dot.py`) : `deny '/*.env'` et `deny '/**/*.env'` refusent `read_file /.env` et `read_file /prod.env` et donnent `No matches found` pour `grep SECRET` dans les deux versions. Le fichier « secret » est factice (`SECRET-FACTICE:…`).

**Verdict : PASS** — les imports fournisseurs sont bien différés (gain mesuré, `openai` plus chargé), les permissions restent appliquées à l'identique, et le changement de sens de glob sur les points-en-tête est confirmé (conforme à la docstring réécrite). Le correctif CVE lui-même n'est vérifié que par le passage de version wcmatch 11.2 → 13.0.2, pas par un PoC de la vulnérabilité.

---

## Radar (NON TESTÉ)

| Élément | Version, date, source | Statut |
|---|---|---|
| MCP Inspector (branche 2.x) | 2.21.0 (npm 2026-12-26T07:10:59Z) ; https://github.com/modelcontextprotocol/inspector/releases | NON TESTÉ : déjà testé le 2026-12-27 (même version), pas de nouvelle release 2.x depuis. C'est la cible de migration de la v1. |
| langchain-core / langgraph | langchain-core 1.9.7 (PyPI 2026-12-26), langgraph 1.3.6 (2026-12-22) ; https://github.com/langchain-ai/langchain/releases | NON TESTÉ : déjà testés (1.9.7 le 27 déc., 1.3.6 le 25 déc.), pas de version plus récente. Minimums repris par deepagents 0.7.58. |
| crewAI 1.15.56.dev | 1.15.56.dev20261227 (PyPI 2026-12-27T06:09:29Z) ; https://pypi.org/project/crewai/ | NON TESTÉ : build de développement, antérieur à la release stable 1.15.56 testée. |
| Hermes Agent | v1.1.1 stable (24 déc.) + canaris jusqu'au 27 déc. ; https://github.com/NousResearch/hermes-agent/releases | NON TESTÉ : v1.1.1 (déjà au Radar hier) est un patch de connexion mobile ; canaris v1.1.1 seulement depuis. Notes complètes annoncées pour v1.2.0. |
| vLLM | 0.36.0 (PyPI 2026-12-25T10:16:47Z) ; https://pypi.org/project/vllm/0.36.0/ | NON TESTÉ : sujet 7, veille seulement (pas de GPU). |

Claude Code / Agent SDK : pas de nouvelle version depuis 2.1.358 / TS 0.3.358 (npm 2026-12-24) / Python 0.2.205 — déjà au Radar les jours précédents.

## Limites

- **Pas de GPU** : aucun test de performance. vLLM (sujet 7) reste au Radar.
- **Aucun appel de modèle réel** : modèles factices (`GenericFakeChatModel`) et pas de serveur MCP/HTTP réel ; les tests portent sur la construction de schémas, la garde d'adresses (fonction pure) et le chargement de modules.
- **crewAI** : le canari est écrit dans le répertoire de travail `/tmp` ; je n'ai pas évalué de charge réellement nuisible, seulement démontré qu'une expression contenue dans le schéma s'exécute en 1.15.55 et plus en 1.15.56. Les autres correctifs de 1.15.56 (`SeleniumScrapingTool`, `create_model_from_schema` sur d'autres cas, tours de chat planifiés) ne sont pas testés.
- **Inspector v1** : garde testée en isolant `isBlockedProxyAddress`/`assertSafeProxyTarget` du build, sans vraie connexion. Teredo reste non bloqué (risque réel non évalué). OAuth (#3408) et focus clavier (#3410) non testés (UI web non lancée).
- **deepagents** : la CVE-2026-141598 n'est vérifiée que par le changement de version de wcmatch, pas par un déclencheur de la vulnérabilité. `is_bedrock_chat_model`/`is_fireworks_chat_model` non exercés (paquets non installés) ; seul OpenAI a servi au test d'import différé.
- **Notes de version** : lues via WebFetch, qui résume ; les citations peuvent ne pas être littérales. Les faits testés viennent du code installé et des diffs, pas des notes. L'année n'apparaît pas sur les pages de release GitHub : les dates complètes viennent de PyPI et npm.

## Sécurité

- Aucune TENTATIVE D'INJECTION relevée dans les pages, notes de version, PR ou sorties lues.
- Tous les tests ont tourné dans `/tmp/veille-work-2026-12-28/`, avec `env -i` pour les exécutions Python et Node. Aucun fichier d'identifiants ni variable d'environnement secrète n'a été lu. Les valeurs `SECRET-FACTICE:…`, `owned`, `owned-mcp` et `CONTENU:…` sont factices et créées par les tests eux-mêmes ; les fichiers canari restent sous le répertoire de travail `/tmp`.

## Sources

- crewAI 1.15.56 : https://github.com/crewAIInc/crewAI/releases/tag/1.15.56 (27 Dec, « Harden `create_model_from_schema` against untrusted schemas ») ; https://pypi.org/project/crewai/1.15.56/ (2026-12-27T21:57:14Z) ; 1.15.55 2026-12-26T22:02:38Z (lus le 2026-12-28).
- MCP Inspector v1 1.0.10 : https://github.com/modelcontextprotocol/inspector/releases (release 1.0.10, 26 Dec ; EOL v1 2027-01-01 ; PR #3407, #3408, #3410) ; npm `@modelcontextprotocol/inspector` 1.0.10 2026-12-26T01:33:52Z, 1.0.9 2026-12-11T10:45:17Z ; `dist-tags` v1-latest=1.0.10, latest=2.21.0.
- deepagents 0.7.58 : https://github.com/langchain-ai/deepagents/releases (0.7.58, 27 Dec ; #8840 CVE-2026-141598 wcmatch ; #8979 imports différés) ; https://pypi.org/project/deepagents/0.7.58/ (2026-12-27T23:09:37Z) ; 0.7.57 2026-12-26T23:43:12Z ; wcmatch 13.0.2 (PyPI 2026-12-19), bracex 3.4.
- Radar : https://github.com/modelcontextprotocol/inspector/releases (2.21.0, 2026-12-26) ; https://github.com/langchain-ai/langchain/releases (langchain-core 1.9.7, 2026-12-26) ; https://github.com/NousResearch/hermes-agent/releases (v1.1.1, 24 Dec + canaris) ; https://pypi.org/project/vllm/0.36.0/ (2026-12-25) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.358, 2026-12-24).

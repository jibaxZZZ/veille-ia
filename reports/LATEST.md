# Veille IA — 2026-12-23

## TL;DR

- **Run du 2026-12-23** (fenêtre du 2026-12-16 au 2026-12-23) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Claude Code 2.1.355 et 2.1.356 n'annoncent que « Bug fixes and reliability improvements » : rien à tester.
- **anthropic SDK Python 2.25.0 : PASS (A/B 2.24.0).** `BetaAutoResumeMiddleware` reprend un tour coupé à `max_tokens` avec le jeton `resumption` : 3 requêtes donnent 1 seule réponse, `usage` cumulé, et ça marche aussi en streaming. ⚠ Si la reprise échoue (500), l'appel lève une exception et **le texte déjà reçu est perdu**. Le contenu reste en **3 blocs texte séparés** : un code qui ne lit que `content[0].text` ne voit que le début.
- **fastmcp 4.2.11 : PASS (A/B 4.2.10).** Un outil ou une ressource désactivé après mise en cache n'est plus servi par `ResponseCachingMiddleware` (avant : servi depuis le cache). Mais **`list_tools` montre encore l'outil désactivé** dans les deux versions. Le modèle `x://{a*}/{b*}/{a*}` répond en 0,014 s sur 12 805 caractères, contre 21,2 s en 4.2.10.
- **mcp SDK Python 2.4.1 : PASS (A/B 2.4.0).** En transport 2026-07-28, des arguments imbriqués sur plus de 197 niveaux sont refusés (`Parse error`, avec l'`id` de la requête). La 2.4.0 acceptait 5 000 niveaux. Les logs de `configure_logging()` sont coupés à 4 096 caractères.
- Aucune tentative d'injection. Aucun appel de modèle réel : le SDK anthropic visait un faux serveur local. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-23/<élément>/` (`py`, `fm`, `mcp`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` (code de sortie de toute la ligne shell, donc du dernier élément d'un tube) et la sortie tronquée à 40 lignes. Dans les `case.sh`, `py_exit` / `client_exit` donnent le code du programme testé.
- **Machine** : Linux x86_64, Python 3.13.18, un venv par version (`v<version>/`), installation par `pip install <paquet>==<version>`. Pas de GPU.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de `https://pypi.org/pypi/<paquet>/json`. Les notes viennent des CHANGELOG officiels (raw.githubusercontent.com) et des pages de release GitHub (lues avec WebFetch).
- **Sélection** : (1) anthropic 2.25.0, sujets 1 et 3 : la reprise d'un tour coupé, c'est de la reprise sur erreur pour mes harnais. (2) fastmcp 4.2.11, sujets 3 et 4 : correctifs de sécurité sur un serveur MCP que j'utilise. (3) mcp 2.4.1, sujet 3 : ça durcit le SDK MCP officiel, avec un risque de compatibilité. Claude Code 2.1.355/2.1.356 et Agent SDK 0.3.355/0.3.356 n'ont aucune note testable. pydantic-ai 2.84.0 est une très grosse release (Harness 1.0). Je l'ai mise au Radar parce que ses changements de rupture demandent plus de 10 min de montage.
- **B5** : dans `tested.md`, les dernières versions testées sont anthropic 2.24.0, fastmcp 4.2.10 et mcp 2.4.0. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-23/`](scripts-2026-12-23/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-23/bin/` et les scripts dans `/tmp/veille-work-2026-12-23/<élément>/scripts/`, créer `logs/`, puis créer les venvs `v<version>` avec les versions indiquées. Lancer ensuite les commandes ci-dessous depuis `/tmp/veille-work-2026-12-23/<élément>/`.
- **Durée** : la commande la plus longue a pris environ 25 s (4.2.10, URI de 12 805 car.). L'ensemble des tests a pris environ 25 min.

---

## Tests

### 1. anthropic SDK Python 2.25.0 (A/B 2.24.0) : `resumption` et `BetaAutoResumeMiddleware`

- **Sujets** : 1 et 3. **Ce que ça change pour moi** : une réponse longue coupée à `max_tokens` peut être terminée en un seul appel, sans recoller le texte moi-même. En revanche, une reprise qui échoue fait perdre la partie déjà reçue, et il faut concaténer tous les blocs texte. **Effort** : 30 min pour l'ajouter à un client et adapter la lecture de `content`.
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md, section 2.25.0 (2026-12-22). PyPI : 2.25.0 publié le **2026-12-22T18:33:59Z**, 2.24.0 le 2026-12-21T19:32:26Z. Doc testée : le changelog plus la docstring de `anthropic/lib/middleware/_auto_resume.py` (installée avec le paquet).
- **Montage** : `scripts/mock_api.py` est un faux `/v1/messages` sur le port 18991. Sans jeton, il répond `"Bonjour "` avec `stop_reason: max_tokens` et `stop_details.resumption = {type: available, token: T1}`. Avec `T1`, il répond `"le "` (jeton `T2`), puis `"monde"` avec `end_turn`. Modes : `loop` coupe toujours, `fail` renvoie 500 à toute reprise, `nores` envoie `resumption: unavailable`. Le serveur consigne l'en-tête `anthropic-beta`, le champ `resumption` et le dernier message reçu. `scripts/client.py <cas>` utilise la fausse clé `fausse-cle-test` et `max_retries=1`, avec `max_tokens=5`. `scripts/case.sh <version> <mode> <cas>` enchaîne le tout.

**Affirmations et résultat**

| Affirmation (changelog / docstring) | Étiquette |
|---|---|
| « When a response stops at `max_tokens` … the middleware resumes the turn … You get all the output as one response » | **VÉRIFIÉ** : 3 requêtes, `content= ['Bonjour ', 'le ', 'monde']`, `stop_reason= end_turn`. Le contenu reste en **3 blocs texte séparés**, pas fusionnés |
| La reprise renvoie le contenu en message `assistant` et le jeton dans `resumption` | **VÉRIFIÉ** : 2e requête `resumption={"type": "enabled", "token": "T1"}`, `dernier_role=assistant`, contenu `Bonjour ` |
| Le middleware ajoute la bêta `resumption-2026-10-08` et active `resumption` | **VÉRIFIÉ** : `beta=resumption-2026-10-08 resumption={"type": "enabled"}` dès la 1re requête |
| « `usage` is the total of the turn » | **VÉRIFIÉ** : `usage.output_tokens= 15` (3 × 5), `iterations= 3` |
| `max_resumes` borne les reprises ; un tour non repris « is returned as it is » | **VÉRIFIÉ** : avec `max_resumes=1` et des coupures sans fin, 2 requêtes, retour `stop_reason= max_tokens` avec 2 blocs |
| « pass `resumption={"type": "disabled"}` » pour l'éteindre sur un appel | **VÉRIFIÉ** : 1 seule requête, `resumption={"type": "disabled"}`. L'en-tête bêta est quand même envoyé |
| « It applies to … `client.beta.messages` » (pas au client non bêta) | **VÉRIFIÉ** : `client.messages.create` → 1 requête, `beta=None resumption=null` |
| `should_resume` reçoit `message`, `resumes_taken`, `request_id` | **VÉRIFIÉ** : `[('max_tokens', {'max_tokens': 0}, 'req_0'), ('max_tokens', {'max_tokens': 1}, 'req_1')]`, et `False` arrête la reprise |
| Fonctionne avec `stream()` | **VÉRIFIÉ** : `text_stream= ['Bonjour ', 'le ', 'monde']`, 3 requêtes `stream=True` |
| « If a request that resumes the turn fails, the call raises its error » | **VÉRIFIÉ** : 500 à la reprise → 1 nouvel essai (`max_retries=1`), puis `InternalServerError`. Le `"Bonjour "` déjà reçu n'est pas rendu |
| Resumption `unavailable` → le tour est rendu tel quel | **VÉRIFIÉ** : 1 requête, `stop_reason= max_tokens` |
| « Required unless you pass `should_resume` » (`max_resumes`) | **VÉRIFIÉ** : `TypeError Expected at least one of max_resumes or should_resume` |
| « `stop_details` is now a union, so check its type » | **VÉRIFIÉ** : `type(stop_details)= BetaMaxTokensStopDetails`, `resumption= BetaResumptionAvailable(token='T1', …)` |
| Bloc coupé dans `incomplete_content` / `BetaIncompleteContentBlock`, `server_timeout_minutes`, threads, `pause_turn` | **NON VÉRIFIÉ** (non testé, voir Limites) |
| A/B : absent en 2.24.0 | **VÉRIFIÉ** : `ImportError` sur `BetaAutoResumeMiddleware` ; `resumption=` → `TypeError … unexpected keyword argument 'resumption'` |

**Commandes et sorties** (`logs/py.log`, verbatim)

```
$ v2.24.0/bin/pip show anthropic | head -2; v2.25.0/bin/pip show anthropic | head -2
[exit=0]
Name: anthropic
Version: 2.24.0
ERROR: Pipe to stdout was broken
Name: anthropic
Version: 2.25.0
ERROR: Pipe to stdout was broken

$ scripts/case.sh 2.25.0 two auto
[exit=0]
anthropic 2.25.0
content= ['Bonjour ', 'le ', 'monde'] stop_reason= end_turn stop_details.type= None usage.output_tokens= 15 iterations= 3
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T1"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}] stream=False
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T2"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}, {"type": "text", "text": "le "}] stream=False

$ scripts/case.sh 2.24.0 two auto
[exit=0]
anthropic 2.24.0
ImportError: cannot import name 'BetaAutoResumeMiddleware' from 'anthropic' (/tmp/veille-work-2026-12-23/py/v2.24.0/lib/python3.13/site-packages/anthropic/__init__.py)
content= ['Bonjour '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 5 iterations= 0
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=None resumption=null dernier_role=user dernier_contenu="dis bonjour" stream=False

$ scripts/case.sh 2.25.0 loop max1
[exit=0]
anthropic 2.25.0
content= ['Bonjour ', 'le '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 10 iterations= 2
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T1"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}] stream=False

$ scripts/case.sh 2.25.0 two off
[exit=0]
anthropic 2.25.0
content= ['Bonjour '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 5 iterations= 0
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "disabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False

$ scripts/case.sh 2.25.0 two nonbeta
[exit=0]
anthropic 2.25.0
content= ['Bonjour '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 5 iterations= 0
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=None resumption=null dernier_role=user dernier_contenu="dis bonjour" stream=False

$ scripts/case.sh 2.25.0 loop should
[exit=0]
anthropic 2.25.0
content= ['Bonjour ', 'le '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 10 iterations= 2
should_resume vu: [('max_tokens', {'max_tokens': 0}, 'req_0'), ('max_tokens', {'max_tokens': 1}, 'req_1')]
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T1"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}] stream=False

$ scripts/case.sh 2.25.0 two stream
[exit=0]
anthropic 2.25.0
text_stream= ['Bonjour ', 'le ', 'monde']
content= ['Bonjour ', 'le ', 'monde'] stop_reason= end_turn stop_details.type= None usage.output_tokens= 15 iterations= 3
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=True
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T1"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}] stream=True
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T2"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}, {"type": "text", "text": "le "}] stream=True

$ scripts/case.sh 2.25.0 fail fail
[exit=0]
anthropic 2.25.0
EXC InternalServerError 500 boom (path: /v1/messages, type: api_error)
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T1"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}] stream=False
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled", "token": "T1"} dernier_role=assistant dernier_contenu=[{"type": "text", "text": "Bonjour "}] stream=False

$ scripts/case.sh 2.25.0 nores auto
[exit=0]
anthropic 2.25.0
content= ['Bonjour '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 5 iterations= 0
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False

$ scripts/case.sh 2.25.0 two noargs
[exit=0]
anthropic 2.25.0
EXC TypeError Expected at least one of `max_resumes` or `should_resume`
py_exit=0
--- requetes faux serveur:

$ scripts/case.sh 2.25.0 two brut
[exit=0]
anthropic 2.25.0
content= ['Bonjour '] stop_reason= max_tokens stop_details.type= max_tokens usage.output_tokens= 5 iterations= 0
type(stop_details)= BetaMaxTokensStopDetails resumption= BetaResumptionAvailable(token='T1', type='available')
py_exit=0
--- requetes faux serveur:
POST /v1/messages beta=resumption-2026-10-08 resumption={"type": "enabled"} dernier_role=user dernier_contenu="dis bonjour" stream=False

$ scripts/case.sh 2.24.0 two brut
[exit=0]
anthropic 2.24.0
ImportError: cannot import name 'BetaAutoResumeMiddleware' from 'anthropic' (/tmp/veille-work-2026-12-23/py/v2.24.0/lib/python3.13/site-packages/anthropic/__init__.py)
Traceback (most recent call last):
  File "/tmp/veille-work-2026-12-23/py/scripts/client.py", line 18, in <module>
    m = client().beta.messages.create(**P, resumption={"type": "enabled"}, betas=["resumption-2026-10-08"]); show(m)
  File "/tmp/veille-work-2026-12-23/py/v2.24.0/lib/python3.13/site-packages/anthropic/_utils/_utils.py", line 294, in wrapper
    return func(*args, **kwargs)
TypeError: Messages.create() got an unexpected keyword argument 'resumption'
py_exit=1
--- requetes faux serveur:
```

(Le `[exit=0]` du dernier cas vient de `case.sh`, qui se termine par `cat`. Le code du client est `py_exit=1`.)

**Verdict : PASS.** Les 14 affirmations testées (A/B comprise) sont toutes VÉRIFIÉES, mais avec deux pièges à connaître : la sortie déjà reçue est perdue si la reprise échoue, et le texte arrive en plusieurs blocs.

---

### 2. fastmcp 4.2.11 (A/B 4.2.10) : cache après désactivation, modèle à joker répété

- **Sujets** : 3 et 4. **Ce que ça change pour moi** : avec 4.2.11, désactiver un outil sensible coupe tout de suite ses appels, même s'ils sont déjà en cache. Mais la liste des outils reste périmée jusqu'à 5 min (TTL par défaut). Un modèle de ressource à joker répété ne peut plus servir à bloquer le serveur. **Effort** : 5 min (mise à jour). Si je masque des outils à chaud, il faut aussi régler `list_tools_settings`.
- **Source** : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.11. Changelog : https://raw.githubusercontent.com/PrefectHQ/fastmcp/main/docs/changelog.mdx (`<Update label="v4.2.11" description="2026-12-22">`). PyPI : 4.2.11 publié le **2026-12-22T05:11:42Z**, 4.2.10 le 2026-12-16.
- **Montage** : `scripts/cache.py` crée un serveur en mémoire avec `ResponseCachingMiddleware()`, un outil `secret` qui compte ses exécutions et une ressource `data://r`. Le script appelle l'outil 2 fois, lit la ressource, fait `mcp.disable(names={"secret","data://r"})`, puis rappelle les deux. `scripts/template.py N…` chronomètre `match_uri_template` sur `x://s/s/…/s/!` (N segments, pas de correspondance attendue). `scripts/template_ok.py` vérifie qu'une URI légitime `x://A/q/A` correspond toujours.

| Affirmation (changelog v4.2.11) | Étiquette |
|---|---|
| « `ResponseCachingMiddleware` looks a component up again before serving its cached result, so disabling or hiding it takes effect immediately » (appels et lectures) | **VÉRIFIÉ** : en 4.2.10, l'appel et la lecture après `disable` sont **SERVIS** depuis le cache (`valeur-1`, `contenu-r`). En 4.2.11 : `ToolError Unknown tool: 'secret'` et `MCPError Resource not found` |
| … « takes effect immediately » (étendu à la liste) | **CONTREDIT** pour `tools/list` : `liste après disable: ['secret']` dans les deux versions (liste en cache) |
| « A template that uses one wildcard name twice, like `x://{a*}/{b*}/{a*}`, no longer matches URIs longer than a few hundred characters » (lu comme : le temps de calcul explosif est corrigé) | **VÉRIFIÉ** : 6 405 car. → 2,704 s et 12 805 car. → 21,232 s en 4.2.10 (croissance ×8 quand la taille double). En 4.2.11 : 0,017 s, 0,014 s, et 0,041 s pour 60 005 car. |
| Lecture littérale : ce modèle ne correspond plus aux longues URIs | **NON VÉRIFIÉ** (pas observé) : `x://A/q/A` avec un segment de 1 000 car. correspond encore en 4.2.11, comme en 4.2.10 |
| OAuth 413 au-delà de 4 MiB, refus de `.`/`..` par le proxy, tâches en arrière-plan, jetons sans `sub` | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/fm.log`, verbatim)

```
$ timeout 120 v4.2.10/bin/python -I scripts/cache.py 2>&1 | grep -v '^\s*$' | tail -12
[exit=0]
fastmcp 4.2.10
appel 1: valeur-1 exécutions: 1
appel 2 (cache): valeur-1 exécutions: 1
lecture 1: contenu-r
liste après disable: ['secret']
appel 3 après disable : SERVI -> valeur-1 exécutions: 1
lecture 2 après disable : SERVI -> contenu-r exécutions: 1

$ timeout 120 v4.2.11/bin/python -I scripts/cache.py 2>&1 | grep -v '^\s*$' | tail -12
[exit=0]
fastmcp 4.2.11
appel 1: valeur-1 exécutions: 1
appel 2 (cache): valeur-1 exécutions: 1
lecture 1: contenu-r
liste après disable: ['secret']
appel 3 après disable : REFUSÉ -> ToolError Unknown tool: 'secret'
lecture 2 après disable : REFUSÉ -> MCPError Resource not found: 'data://r'

$ timeout 300 v4.2.10/bin/python -I scripts/template.py 100 400 800 1600; echo py_exit=$?
[exit=0]
fastmcp 4.2.10
court qui correspond: {'a': 'p', 'b': 'q'}
longueur=205 résultat=None durée=0.000s
longueur=805 résultat=None durée=0.007s
longueur=1605 résultat=None durée=0.048s
longueur=3205 résultat=None durée=0.357s
py_exit=0

$ timeout 300 v4.2.11/bin/python -I scripts/template.py 100 400 800 1600; echo py_exit=$?
[exit=0]
fastmcp 4.2.11
court qui correspond: {'a': 'p', 'b': 'q'}
longueur=205 résultat=None durée=0.009s
longueur=805 résultat=None durée=0.018s
longueur=1605 résultat=None durée=0.019s
longueur=3205 résultat=None durée=0.020s
py_exit=0

$ timeout 200 v4.2.10/bin/python -I scripts/template.py 3200 6400; echo py_exit=$?
[exit=0]
fastmcp 4.2.10
court qui correspond: {'a': 'p', 'b': 'q'}
longueur=6405 résultat=None durée=2.704s
longueur=12805 résultat=None durée=21.232s
py_exit=0

$ timeout 200 v4.2.11/bin/python -I scripts/template.py 3200 6400 30000; echo py_exit=$?
[exit=0]
fastmcp 4.2.11
court qui correspond: {'a': 'p', 'b': 'q'}
longueur=6405 résultat=None durée=0.017s
longueur=12805 résultat=None durée=0.014s
longueur=60005 résultat=None durée=0.041s
py_exit=0

$ v4.2.10/bin/python -I scripts/template_ok.py 10 256 257 1000
[exit=0]
fastmcp 4.2.10
segment=10 car. -> correspond
segment=256 car. -> correspond
segment=257 car. -> correspond
segment=1000 car. -> correspond

$ v4.2.11/bin/python -I scripts/template_ok.py 10 256 257 1000
[exit=0]
fastmcp 4.2.11
segment=10 car. -> correspond
segment=256 car. -> correspond
segment=257 car. -> correspond
segment=1000 car. -> correspond
```

Ma 1re série de mesures (N = 10 à 22, moins de 50 car.) ne montrait aucun écart, 0,000 s dans les deux versions : les URIs étaient trop courtes. J'ai allongé les URIs pour les séries ci-dessus. La 1re série est dans `logs/fm.log`.

**Verdict : PASS.** Les deux correctifs testés sont VÉRIFIÉS avec un écart A/B net. Une limite est CONTREDITE : la liste d'outils en cache n'est pas rafraîchie.

---

### 3. mcp SDK Python 2.4.1 (A/B 2.4.0) : JSON trop imbriqué en Streamable HTTP 2026-07-28, logs bornés

- **Sujet** : 3. **Ce que ça change pour moi** : un serveur MCP officiel en 2.4.1 refuse les requêtes dont les arguments sont imbriqués sur plus de 197 niveaux. Un outil qui reçoit des arbres JSON très profonds casserait, mais un usage normal n'est pas concerné. Les logs géants ne bloquent plus la boucle d'événements. **Effort** : 5 min (mise à jour), rien à changer côté client.
- **Source** : https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1 (#4170, #4173, #4166). PyPI : 2.4.1 publié le **2026-12-23T00:59:11Z**. La page de release affiche « 21 Dec 13:12 », ce qui doit être la date de création du tag ou du brouillon ; la date de publication retenue est celle de PyPI. 2.4.0 : PyPI 2026-12-18T23:43:52Z.
- **Montage** : `scripts/server.py <port>` lance un `MCPServer` en Streamable HTTP (`json_response=True, stateless_http=True`) avec uvicorn sur le port 18995. L'outil `profondeur(x: list)` renvoie la profondeur reçue. `scripts/nested.py` envoie un `tools/call` brut au format 2026-07-28 : en-têtes `MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name` et `params._meta` obligatoires. Je les ai découverts par les erreurs 400 du serveur (`scripts/probe.sh`, ci-dessous). `x` y est imbriqué N fois. `scripts/case.sh <version> <N…>` démarre le serveur de la version, envoie les requêtes puis l'arrête. `scripts/logtrunc.py` appelle `configure_logging("INFO")` puis émet un message de 10 000 `X` + `FIN`.

| Affirmation (release v2.4.1) | Étiquette |
|---|---|
| #4170 : les corps 2026-07-28 passent par `pydantic_core.from_json()`, et le JSON trop imbriqué est refusé avant la validation | **VÉRIFIÉ** : en 2.4.0, 2 000 et 5 000 niveaux sont acceptés (HTTP 200, l'outil reçoit la profondeur). En 2.4.1, la limite est entre 197 (200) et 198 (400 `-32700 Parse error`) |
| #4170 : `recover_request_id()` marche encore sur les erreurs d'analyse | **VÉRIFIÉ** pour la profondeur : l'erreur porte `"id":200` en 2.4.1, alors que la 2.4.0 ne produisait pas d'erreur. Pour un JSON tronqué, `"id":null` dans les deux versions (id non récupérable) |
| #4166 : `configure_logging()` tronque les messages à 4 096 caractères | **VÉRIFIÉ** : 10 000 `X` émis et `FIN` présent en 2.4.0 ; 4 096 `X` et `FIN` absent en 2.4.1 |
| #4166 : surlignage des mots-clés désactivé dans `RichHandler` | **NON VÉRIFIÉ** (non testé) |
| #4173 : listes multi-choix de `ElicitResult.content` bornées à 1 000 | **NON VÉRIFIÉ** (non testé : il faut un client qui répond à une élicitation) |
| Le transport historique (avant 2026-07-28) utilisait déjà `from_json` | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/mcp.log`, verbatim)

```
$ scripts/probe.sh
[exit=0]
1) sans _meta:
{"jsonrpc":"2.0","id":7,"error":{"code":-32602,"message":"params._meta must be an object carrying the required 'io.modelcontextprotocol/protocolVersion' and 'io.modelcontextprotocol/clientCapabilities' envelope keys"}} HTTP=400
2) avec _meta, sans Mcp-Method:
{"jsonrpc":"2.0","id":7,"error":{"code":-32020,"message":"mcp-method header does not match the request body's method"}} HTTP=400
3) complète:
{"jsonrpc":"2.0","id":7,"result":{"content":[{"text":"profondeur re\u00e7ue=1","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{"result":"profondeur re\u00e7ue=1"},"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"t","version":""}}}} HTTP=200
curl_exit=0

$ scripts/case.sh 2.4.0 10 100 200 300 600 2000 malforme
[exit=0]
Version: 2.4.0
cas=10 HTTP=200 réponse={"jsonrpc":"2.0","id":10,"result":{"content":[{"text":"profondeur re\u00e7ue=10","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{"r
cas=100 HTTP=200 réponse={"jsonrpc":"2.0","id":100,"result":{"content":[{"text":"profondeur re\u00e7ue=100","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{
cas=200 HTTP=200 réponse={"jsonrpc":"2.0","id":200,"result":{"content":[{"text":"profondeur re\u00e7ue=200","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{
cas=300 HTTP=200 réponse={"jsonrpc":"2.0","id":300,"result":{"content":[{"text":"profondeur re\u00e7ue=300","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{
cas=600 HTTP=200 réponse={"jsonrpc":"2.0","id":600,"result":{"content":[{"text":"profondeur re\u00e7ue=600","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{
cas=2000 HTTP=200 réponse={"jsonrpc":"2.0","id":2000,"result":{"content":[{"text":"profondeur re\u00e7ue=2000","type":"text"}],"isError":false,"resultType":"complete","structuredContent"
cas=malforme HTTP=400 réponse={"jsonrpc":"2.0","error":{"code":-32700,"message":"Parse error"},"id":null}
client_exit=0
--- stderr serveur (5 dernières lignes):
StreamableHTTP session manager started
StreamableHTTP session manager shutting down

$ scripts/case.sh 2.4.1 10 100 200 300 600 2000 malforme
[exit=0]
Version: 2.4.1
cas=10 HTTP=200 réponse={"jsonrpc":"2.0","id":10,"result":{"content":[{"text":"profondeur re\u00e7ue=10","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{"r
cas=100 HTTP=200 réponse={"jsonrpc":"2.0","id":100,"result":{"content":[{"text":"profondeur re\u00e7ue=100","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{
cas=200 HTTP=400 réponse={"jsonrpc":"2.0","id":200,"error":{"code":-32700,"message":"Parse error"}}
cas=300 HTTP=400 réponse={"jsonrpc":"2.0","id":300,"error":{"code":-32700,"message":"Parse error"}}
cas=600 HTTP=400 réponse={"jsonrpc":"2.0","id":600,"error":{"code":-32700,"message":"Parse error"}}
cas=2000 HTTP=400 réponse={"jsonrpc":"2.0","id":2000,"error":{"code":-32700,"message":"Parse error"}}
cas=malforme HTTP=400 réponse={"jsonrpc":"2.0","error":{"code":-32700,"message":"Parse error"},"id":null}
client_exit=0
--- stderr serveur (5 dernières lignes):
StreamableHTTP session manager started
StreamableHTTP session manager shutting down

$ scripts/case.sh 2.4.1 190 194 195 196 197 198 | grep -o 'cas=[0-9]* HTTP=[0-9]*'
[exit=0]
cas=190 HTTP=200
cas=194 HTTP=200
cas=195 HTTP=200
cas=196 HTTP=200
cas=197 HTTP=200
cas=198 HTTP=400

$ scripts/case.sh 2.4.0 5000 20000 | cut -c1-90
[exit=0]
Version: 2.4.0
cas=5000 HTTP=200 réponse={"jsonrpc":"2.0","id":5000,"result":{"content":[{"text":"profon
cas=20000 HTTP=400 réponse={"jsonrpc":"2.0","error":{"code":-32700,"message":"Parse error
client_exit=0
--- stderr serveur (5 dernières lignes):
StreamableHTTP session manager started
StreamableHTTP session manager shutting down

$ v2.4.0/bin/python -I scripts/logtrunc.py 2>&1 >/dev/null | tr -d ' \n' | python3 -c 'import sys;s=sys.stdin.read();print("X émis:",s.count("X"),"FIN présent:","FIN" in s)'
[exit=0]
X émis: 10000 FIN présent: True

$ v2.4.1/bin/python -I scripts/logtrunc.py 2>&1 >/dev/null | tr -d ' \n' | python3 -c 'import sys;s=sys.stdin.read();print("X émis:",s.count("X"),"FIN présent:","FIN" in s)'
[exit=0]
X émis: 4096 FIN présent: False
```

J'ai d'abord fait ces sondes à la main, hors wrapper. Je les ai relancées ensuite dans `scripts/probe.sh` pour consigner leurs codes ; c'est la sortie ci-dessus. En 2.4.0, le cas `20000` est refusé (`Parse error`). Le code 2.4.0 intercepte `(ValueError, RecursionError)`, donc la cause est probablement une `RecursionError`, NON VÉRIFIÉ. En revanche, 5 000 niveaux passent jusqu'à l'outil.

**Verdict : PASS.** Les 3 affirmations testées sont VÉRIFIÉES avec un écart A/B. La nouvelle limite (197 niveaux d'arguments) est un changement de comportement à connaître.

---

## Radar (NON TESTÉ)

| Élément | Version, date (source) | Pourquoi pas testé |
|---|---|---|
| Claude Code | 2.1.355 (npm 2026-12-22T05:44:20Z) et 2.1.356 (npm 2026-12-22T18:39:24Z) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md | NON TESTÉ : les deux notes disent seulement « Bug fixes and reliability improvements ». Aucune affirmation à tester. |
| Claude Agent SDK TypeScript | 0.3.355 (npm 2026-12-22T05:45:37Z), 0.3.356 (npm 2026-12-22T18:41:53Z) ; https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md | NON TESTÉ : « Updated to parity with Claude Code » seulement. |
| pydantic-ai (+ Harness 1.0) | 2.84.0, PyPI 2026-12-23T00:23:47Z ; https://github.com/pydantic/pydantic-ai/releases/tag/v2.84.0 | NON TESTÉ (quota de 3 atteint, montage trop long). **Ça touche une décision** : Harness 1.0 supprime les anciens chemins 0.x, et les résultats d'outils de fond arrivent maintenant dans l'ordre des appels. Des runs durables enregistrés avant cette version peuvent échouer à la relecture. Correctifs annoncés sur les règles de permission (#17504, #18961), et Opus/Sonnet 5.6 pris en charge. |
| langgraph / langgraph-checkpoint | 1.3.6 (PyPI 2026-12-22T18:54:26Z) / 4.4.2 (PyPI 2026-12-22T18:39:46Z) ; https://github.com/langchain-ai/langgraph/releases | NON TESTÉ : option de texte de recherche pour `TranscriptChannel` (#10282), plus un correctif sur les messages perdus quand on change de canal (#10221). Impact faible pour moi. |
| deepagents | 0.7.56, PyPI 2026-12-23T00:43:55Z ; https://pypi.org/project/deepagents/0.7.56/ | NON TESTÉ : la page PyPI ne décrit pas les changements, et je n'ai pas lu le CHANGELOG. |

## Limites

- **Pas de GPU** : aucun test de performance. Le sujet 7 (inférence) n'a rien donné de testable cette semaine (vllm 0.35.0 date du 2026-12-08, hors fenêtre).
- **Faux serveur** : la reprise anthropic n'a été testée que contre mon faux `/v1/messages`. Le format réel des jetons, leur taille, leur durée (24 h), les blocs incomplets (`BetaIncompleteContentBlock`), `server_timeout_minutes`, `pause_turn` et les threads : NON VÉRIFIÉ. Le test async n'a pas été fait.
- **fastmcp** : seuls 2 des correctifs ont été testés. OAuth (413, rafraîchissement de jeton), proxy `.`/`..`, tâches en arrière-plan et jetons sans `sub` demandent un montage OAuth ou docket hors délai.
- **mcp** : élicitation (#4173) et transport historique non testés. Les en-têtes requis par le transport 2026-07-28 ont été trouvés par essais successifs, pas dans une doc.
- **Horloge** : les dates viennent des registres npm et PyPI et des pages officielles. L'heure de la machine n'a pas été vérifiée face à une source externe.

## Sources

- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md : 2.25.0 (2026-12-22), lu le 2026-12-23. https://pypi.org/project/anthropic/2.25.0/ : 2026-12-22T18:33:59Z.
- https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.11 et https://raw.githubusercontent.com/PrefectHQ/fastmcp/main/docs/changelog.mdx : v4.2.11 (2026-12-22). https://pypi.org/project/fastmcp/4.2.11/ : 2026-12-22T05:11:42Z.
- https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1 : lue le 2026-12-23. https://pypi.org/project/mcp/2.4.1/ : 2026-12-23T00:59:11Z.
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md : 2.1.355 / 2.1.356. npm `@anthropic-ai/claude-code` : 2026-12-22T05:44:20Z / 2026-12-22T18:39:24Z.
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md : 0.3.355 / 0.3.356 (npm 2026-12-22).
- https://github.com/pydantic/pydantic-ai/releases/tag/v2.84.0 : release du 2026-12-22 (23:46). PyPI 2026-12-23T00:23:47Z.
- https://github.com/langchain-ai/langgraph/releases : 1.3.6 et checkpoint 4.4.2 (2026-12-22).
- https://pypi.org/project/deepagents/0.7.56/ : 2026-12-23T00:43:55Z.

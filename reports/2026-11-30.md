# Veille IA — 2026-11-30

## TL;DR

- **Run du 2026-11-30** (fenêtre du 2026-11-23 au 2026-11-30) : **6 éléments détectés, 3 testés (2 PASS, 1 FAIL), 3 au Radar.** Tests A/B contre la version précédente, hors réseau (faux IdP, faux LangSmith, faux endpoint de modèle en local). Aucune vraie API appelée.
- **FastMCP 4.2.7a2 : PASS, avec une régression.** Révoquer un refresh token déjà tourné coupe enfin le grant, et un lifespan qui garde un task group ne fait plus planter l'arrêt. Mais si ce lifespan est annulé (Ctrl-C), son nettoyage asynchrone est maintenant coupé (`CancelledError`), alors qu'il passait en 4.2.7a1.
- **LangSmith 0.16.3 : PASS.** `wrap_mcp_client` et `wrap_mcp_server` tracent les appels d'outils MCP. Avec `distributed_tracing`, le run serveur s'imbrique dans la trace du client. Piège : sur un serveur **FastMCP**, le wrapper est accepté sans erreur, puis chaque appel d'outil renvoie « Internal server error ».
- **Codex CLI 0.172.0 : FAIL.** `codex exec resume` restaure bien le dossier de travail. Il ne restaure pas le mode sandbox : `workspace-write` redevient `read-only` sauf si on repasse `-s`. Dans ce cas seulement, les racines `--add-dir` sont restaurées.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- Répertoire de travail : `/tmp/veille-work-2026-11-30/<élément>/` (`fmcp`, `ls`, `codex`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`, qui consigne la commande, le code de sortie `[exit=…]` et la sortie tronquée à 40 lignes.
- Machine : Linux x86_64, uv, Python 3.11, Node 22 (`/opt/node22/bin`), sans GPU.
- **Isolation** : chaque programme tourne sous `env -i HOME=<répertoire de travail> PATH=…` avec `python -I`. Aucune variable d'environnement de la machine n'est lue et aucune clé réelle n'est utilisée. Les « secrets » visibles dans les scripts (`faux-secret-test`, `secret-client-factice`, `cle-factice-de-test`, `cle-jwt-factice-de-test-…`) sont des chaînes factices écrites pour le test.
- **Détection** : versions et dates tirées des registres officiels (API JSON de PyPI, `npm view <paquet> time --json`, `git ls-remote --tags`). Notes lues sur les pages de releases GitHub, puis recoupées avec le diff des paquets installés.
- **Sélection** : Claude Code (2.1.332), Agent SDK TS (0.3.332) et Python (0.2.189), anthropic (2.14.0), langchain-core (1.8.5), langchain-anthropic (1.7.13), LangGraph (1.2.24), deepagents (0.7.43), pydantic-ai (2.77.0), openai-agents (0.26.0), MCP Inspector (2.17.0) et Hermes Agent (v0.23.5) n'ont **aucune version plus récente** que celles déjà dans `tested.md`. J'ai retenu :
  - FastMCP 4.2.7a2 (sujet 3 : auth OAuth, arrêt propre). C'est une préversion, mais 4.2.7a1 a déjà été suivie le 2026-11-27 ;
  - LangSmith 0.16.3 (sujet 3 : observabilité ; sujet 4 : MCP). Elle était au Radar le 2026-11-29 en 0.16.2 ;
  - Codex CLI 0.172.0 (sujet 5 : concurrent de Claude Code ; sujet 3 : sandbox et reprise).

  Aucun de ces éléments ne figure dans `tested.md` à ces versions.
- **Scripts** : copie exacte dans [`reports/scripts-2026-11-30/`](scripts-2026-11-30/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-11-30/bin/` et chaque script dans `/tmp/veille-work-2026-11-30/<élément>/scripts/`. Pour Codex, `config.toml` va dans `/tmp/veille-work-2026-11-30/codex/home/`.
- Durée des tests : environ 35 minutes, sous la limite de 45 minutes. Aucun test n'a dépassé 10 minutes.

---

## Tests

### 1. FastMCP 4.2.7a2 — révocation d'un refresh token tourné, lifespan avec task group

- **Sujet** : 3 (harnais : auth, reprise et arrêt propre). **Ce que ça change pour moi** : un client qui révoque un vieux refresh token coupe maintenant toute la session OAuth, ce qui comble un vrai trou de sécurité. En revanche, ne pas monter en 4.2.7a2 si un lifespan garde un task group et doit vider un tampon à l'arrêt. **Effort** : ~10 min pour monter et vérifier son lifespan ; attendre 4.2.7 stable pour la prod.
- **Source** : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.7a2 (« 29 Nov 23:43 », #6840 « Close refresh token revocation races in OAuthProxy », #6864 « Fix lifespan shutdown crash when a lifespan holds a task group », #6851 « Hide credentials in TaskContextSnapshot repr »). Date vérifiée sur PyPI : 4.2.7a2 publiée le 2026-11-30T00:46:10Z (4.2.7a1 : 2026-11-26T03:30:30Z). Tag `v4.2.7a2` présent (`git ls-remote`).
- **Prérequis** : `uv venv -q -p 3.11 v<v> && VIRTUAL_ENV=v<v> uv pip install -q --prerelease=allow fastmcp==<v>` pour 4.2.7a1 et 4.2.7a2 (le flag `--prerelease=allow` est nécessaire, sinon `fastmcp-slim` refuse de s'installer). FastMCP 4.2.x dépend de `httpx2`, pas de `httpx`.
- **Diff des paquets installés** : `oauth_proxy/revocation.py` reconstruit le refresh token à partir du JWT signé au lieu du stockage. `jwt_issuer.py` ajoute un claim `grant`. `proxy.py` met fin au grant **avant** de supprimer le jeton. `mixins/lifespan.py` remplace le `CancelScope(shield=True)` ouvert à l'arrêt par un scope ouvert dès le départ et blindé seulement à l'arrêt.

**a) Révocation d'un refresh token déjà tourné, A/B** (`scripts/revoke_rotated.py`)

OAuthProxy avec un faux IdP sur 127.0.0.1. Les routes `/token` et `/revoke` sont les vraies, appelées en ASGI. Étapes : code → RT1 ; refresh RT1 → AT2/RT2 ; révocation de RT1 (déjà tourné) ; AT2 et RT2 sont-ils encore valides ?

```
$ cd /tmp/veille-work-2026-11-30/fmcp && env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a1/bin/python -I scripts/revoke_rotated.py
[exit=0]
fastmcp 4.2.7a1
1. refresh RT1 -> HTTP 200
2. AT2 valide avant révocation : True
3. RT1 (tourné) réutilisé pour /token -> HTTP 401 invalid_grant
4. /revoke RT1 (tourné) -> HTTP 200 
5. AT2 valide après révocation de RT1 : True
6. refresh RT2 après révocation -> HTTP 200 jetons émis
appels faux IdP : ['/token', '/token']

$ cd /tmp/veille-work-2026-11-30/fmcp && env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a2/bin/python -I scripts/revoke_rotated.py
[exit=0]
fastmcp 4.2.7a2
1. refresh RT1 -> HTTP 200
2. AT2 valide avant révocation : True
3. RT1 (tourné) réutilisé pour /token -> HTTP 401 invalid_grant
4. /revoke RT1 (tourné) -> HTTP 200 
5. AT2 valide après révocation de RT1 : False
6. refresh RT2 après révocation -> HTTP 401 invalid_grant
appels faux IdP : ['/token', '/revoke']
```
Deux premières exécutions écartées et consignées dans le journal. La 1re a échoué avec `ModuleNotFoundError: No module named 'httpx'` (exit 1), corrigé en important `httpx2`. La 2e a renvoyé `/revoke` → HTTP 400 dans les deux versions (corps non affiché par le journal). J'ai donc lancé le script hors wrapper, en affichant le corps de la réponse (version intermédiaire du script, client `token_endpoint_auth_method="none"`). Le code de sortie n'a pas été relevé :

```
$ cd /tmp/veille-work-2026-11-30/fmcp && env -i HOME=$PWD PATH=/usr/bin:/bin v4.2.7a2/bin/python -I scripts/revoke_rotated.py | grep "4\."
fastmcp 4.2.7a2
4. /revoke RT1 (tourné) -> HTTP 400 {"error":"invalid_request","error_description":"client_secret: Field required"}
```
Corrigé en enregistrant le client avec `client_secret_post`.

**b) Lifespan qui garde un task group anyio, A/B** (`scripts/lifespan_tg.py <client|cancel>`)

Le lifespan ouvre un task group, `yield`, puis fait un nettoyage asynchrone (`sleep 0.05`) dans `finally`. Mode `client` : connexion en mémoire, un appel, sortie normale. Mode `cancel` : le client est annulé après 0,5 s (équivalent de Ctrl-C).

```
$ cd /tmp/veille-work-2026-11-30/fmcp && timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a1/bin/python -I scripts/lifespan_tg.py client
[exit=1]
fastmcp 4.2.7a1 | mode: client
  appel ping -> pong
  arrêt : EXCEPTION RuntimeError Attempted to exit a cancel scope that isn't the current tasks's current cancel scope
  nettoyage du lifespan exécuté : True

$ cd /tmp/veille-work-2026-11-30/fmcp && timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a2/bin/python -I scripts/lifespan_tg.py client
[exit=0]
fastmcp 4.2.7a2 | mode: client
  appel ping -> pong
  arrêt : OK | nettoyage du lifespan exécuté : True

$ cd /tmp/veille-work-2026-11-30/fmcp && timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a1/bin/python -I scripts/lifespan_tg.py cancel
[exit=0]
fastmcp 4.2.7a1 | mode: cancel
  annulé après 0,5 s
  arrêt : OK | nettoyage du lifespan exécuté : True

$ cd /tmp/veille-work-2026-11-30/fmcp && timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a2/bin/python -I scripts/lifespan_tg.py cancel
[exit=0]
fastmcp 4.2.7a2 | mode: cancel
  annulé après 0,5 s
  arrêt : OK | nettoyage du lifespan exécuté : False
```
Répétition du mode `cancel`, 3 fois par version :

```
$ cd /tmp/veille-work-2026-11-30/fmcp && for v in 4.2.7a1 4.2.7a2; do for i in 1 2 3; do echo "$v #$i: $(timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v$v/bin/python -I scripts/lifespan_tg.py cancel | tail -1)"; done; done
[exit=0]
4.2.7a1 #1:   arrêt : OK | nettoyage du lifespan exécuté : True
4.2.7a1 #2:   arrêt : OK | nettoyage du lifespan exécuté : True
4.2.7a1 #3:   arrêt : OK | nettoyage du lifespan exécuté : True
4.2.7a2 #1:   arrêt : OK | nettoyage du lifespan exécuté : False
4.2.7a2 #2:   arrêt : OK | nettoyage du lifespan exécuté : False
4.2.7a2 #3:   arrêt : OK | nettoyage du lifespan exécuté : False
```

Diagnostic (`lifespan_tg_diag.py`, qui affiche l'exception levée dans le nettoyage) et témoin sans task group (`lifespan_plain.py`) :

```
$ cd /tmp/veille-work-2026-11-30/fmcp && timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a2/bin/python -I scripts/lifespan_tg_diag.py cancel
[exit=0]
fastmcp 4.2.7a2 | mode: cancel
  annulé après 0,5 s
  exception dans le nettoyage : CancelledError
  arrêt : OK | nettoyage du lifespan exécuté : False

$ cd /tmp/veille-work-2026-11-30/fmcp && timeout 60 env -i HOME=/tmp/veille-work-2026-11-30/fmcp PATH=/usr/bin:/bin v4.2.7a2/bin/python -I scripts/lifespan_plain.py
[exit=0]
fastmcp 4.2.7a2 | lifespan simple, annulation
  nettoyage du lifespan exécuté : True
```
(La même commande diag en 4.2.7a1 n'affiche aucune exception et `nettoyage … : True` ; le témoin simple donne `True` dans les deux versions.)

**Doc contre réalité** :

| Affirmation | Étiquette |
|---|---|
| Révoquer un refresh token déjà tourné met aussi fin au grant (#6840, docstring de `revoke_token`) | `VÉRIFIÉ` (AT2 et RT2 restent valides en a1, refusés en a2 ; l'IdP reçoit `/revoke` en a2 seulement) |
| Le grant est terminé avant la suppression du jeton, pour qu'une révocation interrompue puisse être refaite | `NON VÉRIFIÉ` (panne de stockage non simulée) |
| Un lifespan qui garde un task group ne fait plus planter l'arrêt (#6864) | `VÉRIFIÉ` (RuntimeError et exit 1 en a1, arrêt propre en a2) |
| « Shield teardown from cancellation so Ctrl-C doesn't abort async cleanup in lifespan finally blocks » (commentaire du code a2) | `CONTREDIT` pour un lifespan avec task group : nettoyage coupé par `CancelledError` en a2, exécuté en a1. `VÉRIFIÉ` pour un lifespan sans task group |
| Identifiants masqués dans le `repr` de `TaskContextSnapshot` (#6851) | `NON VÉRIFIÉ` (classe absente des fichiers du paquet `fastmcp` installé ; elle vit probablement dans un autre paquet) |

**Verdict : `PASS`** — les deux correctifs annoncés fonctionnent, mais une régression d'arrêt sous annulation apparaît avec un task group dans le lifespan (à signaler avant la 4.2.7).

---

### 2. LangSmith 0.16.3 — traçage des clients et serveurs MCP

- **Sujet** : 3 (observabilité) et 4 (MCP). **Ce que ça change pour moi** : je peux tracer mes appels d'outils MCP de bout en bout dans LangSmith avec deux lignes, à condition d'utiliser le SDK MCP officiel (`mcp>=2`) côté serveur. Sur un serveur FastMCP, ne pas utiliser `wrap_mcp_server` : il casse tous les appels d'outils. **Effort** : ~30 min côté client ; côté serveur FastMCP, attendre une intégration dédiée.
- **Source** : https://github.com/langchain-ai/langsmith-python/releases/tag/v0.16.3 (« 29 Nov 2026 », commit `36c0092` « python: trace MCP clients and servers »). Le SDK a changé de dépôt : `langsmith-sdk` s'arrête à v0.14.9, et PyPI pointe vers `langsmith-python`. Date vérifiée sur PyPI : 0.16.3 publiée le 2026-11-29T17:51:48Z (0.16.2 : 2026-11-24T15:03:05Z). Tag `v0.16.3` présent (`git ls-remote`).
- **Prérequis** : `uv venv -q -p 3.11 v<v> && VIRTUAL_ENV=v<v> uv pip install -q langsmith==<v> fastmcp==4.2.6` (FastMCP apporte `mcp==2.3.0`) pour 0.16.2 et 0.16.3.
- **Diff des paquets installés** : nouveau module `langsmith/integrations/mcp/` (`wrap_mcp_client`, `wrap_mcp_server`, middleware `_ToolTracingMiddleware`).
- **Scénario** (`scripts/ls_mcp.py <scénario>`) : `MCPServer` officiel avec un outil `meteo`, `mcp.Client` en mémoire. Les runs partent vers un **faux endpoint LangSmith** local (`Client(api_url=http://127.0.0.1:…, auto_batch_tracing=False)`), qui les enregistre. Un `@traceable` « agent » appelle l'outil.

**a) Quickstart (traçage distribué des deux côtés), A/B**

```
$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.2/bin/python -I scripts/ls_mcp.py dist
[exit=3]
langsmith 0.16.2 | scénario: dist
  import langsmith.integrations.mcp : ImportError No module named 'langsmith.integrations.mcp'

$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.3/bin/python -I scripts/ls_mcp.py dist
[exit=0]
langsmith 0.16.3 | scénario: dist
  résultat : beau a Paris
  run agent  type=chain trace=T0 parent=None projet=veille-test meta.ls_integration=None error=None
  run meteo  type=tool trace=T0 parent=agent projet=veille-test meta.ls_integration=mcp error=None
  run meteo  type=tool trace=T0 parent=meteo projet=veille-test meta.ls_integration=mcp error=None
  traces distinctes : 1 | runs : 3
```

**b) Cas limites (0.16.3)** : serveur sans `distributed_tracing` (`srv_off`), `_meta` de trace malformé envoyé sans wrapper client (`malforme`), outil qui lève une erreur (`erreur`)

```
$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.3/bin/python -I scripts/ls_mcp.py srv_off
[exit=0]
langsmith 0.16.3 | scénario: srv_off
  résultat : beau a Paris
  run agent  type=chain trace=T0 parent=None projet=veille-test meta.ls_integration=None error=None
  run meteo  type=tool trace=T0 parent=agent projet=veille-test meta.ls_integration=mcp error=None
  run meteo  type=tool trace=T1 parent=None projet=veille-test meta.ls_integration=mcp error=None
  traces distinctes : 2 | runs : 3

$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.3/bin/python -I scripts/ls_mcp.py malforme
[exit=0]
langsmith 0.16.3 | scénario: malforme
  résultat : beau a Lyon
  run meteo  type=tool trace=T0 parent=None projet=veille-test meta.ls_integration=mcp error=None
  traces distinctes : 1 | runs : 1

$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.3/bin/python -I scripts/ls_mcp.py erreur
[exit=0]
langsmith 0.16.3 | scénario: erreur
  résultat : Error executing tool meteo
  run agent  type=chain trace=T0 parent=None projet=veille-test meta.ls_integration=None error=None
  run meteo  type=tool trace=T0 parent=agent projet=veille-test meta.ls_integration=mcp error=MCP tool returned an error
  run meteo  type=tool trace=T0 parent=meteo projet=veille-test meta.ls_integration=mcp error=MCP tool returned an error
  traces distinctes : 1 | runs : 3
```

**c) Cas d'usage : `wrap_mcp_server` sur un serveur FastMCP 4.2.6** (`scripts/ls_fastmcp.py [temoin]`)

```
$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.3/bin/python -I scripts/ls_fastmcp.py
[exit=0]
langsmith 0.16.3 | fastmcp 4.2.6
  type(middleware) : list
  wrap_mcp_server(FastMCP) : accepté, middleware = ['DereferenceRefsMiddleware', '_ToolTracingMiddleware']
  appel meteo -> EXCEPTION MCPError Internal server error
  runs envoyés au faux LangSmith : 0 []

$ cd /tmp/veille-work-2026-11-30/ls && timeout 120 env -i HOME=/tmp/veille-work-2026-11-30/ls PATH=/usr/bin:/bin v0.16.3/bin/python -I scripts/ls_fastmcp.py temoin
[exit=0]
langsmith 0.16.3 | fastmcp 4.2.6
  type(middleware) : list
  wrap_mcp_server(FastMCP) : accepté, middleware = ['DereferenceRefsMiddleware']
  appel meteo -> beau a Paris
  runs envoyés au faux LangSmith : 0 []
```
En mode `temoin`, le wrapper n'est pas appelé : le libellé « accepté » est figé dans le script, mais la liste des middlewares montre qu'aucun traceur n'a été ajouté.

**Doc contre réalité** (docstrings du module) :

| Affirmation | Étiquette |
|---|---|
| Chaque `call_tool` du client devient un run `tool`, imbriqué sous la trace courante | `VÉRIFIÉ` (run `meteo` enfant de `agent`) |
| Avec `distributed_tracing` des deux côtés, le run du serveur continue la trace du client | `VÉRIFIÉ` (1 trace, run serveur enfant du run client) |
| Par défaut, le serveur ne suit pas le contexte envoyé par le client | `VÉRIFIÉ` (`srv_off` : run serveur dans une 2e trace) |
| Un contexte de trace malformé est ignoré, l'outil s'exécute dans une nouvelle trace | `VÉRIFIÉ` (`malforme` : résultat rendu, 1 run racine) |
| Un résultat d'outil en erreur marque le run « MCP tool returned an error » | `VÉRIFIÉ` |
| Sur HTTP streamable avec état, un `thread_id` dérivé (haché) de la session groupe les appels | `NON VÉRIFIÉ` (transport en mémoire seulement) |
| `wrap_mcp_server` lève `TypeError` si on ne lui passe pas un `MCPServer` ou un `Server` bas niveau `mcp>=2` | `CONTREDIT` pour FastMCP : accepté sans erreur, puis tous les appels d'outils échouent |
| Traçage des chemins d'annulation du Claude Agent SDK et statut `cancelled` (même release) | `NON VÉRIFIÉ` (non testé) |

**Verdict : `PASS`** — le traçage MCP annoncé fonctionne avec le SDK MCP officiel, y compris les cas limites. Le cas FastMCP est un piège à connaître, pas une promesse de la doc.

---

### 3. Codex CLI 0.172.0 — `codex exec resume` restaure-t-il sandbox, dossier et racines ?

- **Sujet** : 5 (concurrent de Claude Code) et 3 (sandbox, reprise sur erreur). **Ce que ça change pour moi** : dans un script qui reprend une session Codex, il faut toujours repasser `-s` explicitement, sinon la reprise tourne en `read-only`. Pour Claude Code, à comparer avec `--resume` si je mets les deux en concurrence. **Effort** : ~5 min (ajouter `-s` aux scripts de reprise).
- **Source** : https://github.com/openai/codex/releases/tag/rust-v0.172.0 (« 24 Nov », Bug Fixes : « `codex exec resume` restores saved sandbox permissions, working directory, and workspace roots unless overridden »). Date vérifiée sur npm : `@openai/codex@0.172.0` publiée le 2026-11-24T00:09:39Z (0.171.0 : 2026-11-20T00:51:29Z). Tags `rust-v0.172.0` et `rust-v0.171.0` présents.
- **Prérequis** : `mkdir n<v> && cd n<v> && npm i @openai/codex@<v>` pour 0.171.0 et 0.172.0. Faux endpoint Responses (`scripts/fake_responses.py 18931 requests.log`, SSE minimal qui répond « ok »). `CODEX_HOME` jetable par exécution avec `config.toml` (fournisseur `faux`, `base_url = "http://127.0.0.1:18931/v1"`, `wire_api = "responses"`, `requires_openai_auth = false`). Stdin fermé (`</dev/null`) : sans cela, `codex exec` attend stdin. Le 1er essai, lancé hors wrapper, a été tué par `timeout` :

```
$ timeout 120 env -i HOME=$W/home CODEX_HOME=$W/home PATH=/usr/bin:/bin:/usr/local/bin $W/n0.172.0/node_modules/.bin/codex exec --skip-git-repo-check -s workspace-write -C $W/dirA "dis ok" 2>&1 | head -30; echo exit=${PIPESTATUS[0]}
Terminated
exit=124
```
(`W=/tmp/veille-work-2026-11-30/codex`. Le relancer avec `</dev/null` et `/opt/node22/bin` dans `PATH` l'a fait passer : bannière puis réponse « ok », exit 0.) La cause exacte (attente de stdin, et non `PATH` sans Node) est `NON VÉRIFIÉ` : j'ai corrigé les deux à la fois.
- **Scénario** (`scripts/resume_ab.sh <version> [options de reprise]`) : depuis `dirB`, session créée avec `exec -s workspace-write -C dirA --add-dir extra`. On la reprend ensuite depuis `dirB` par `exec resume <id>`, avec ou sans option. On lit la bannière (`workdir:`, `sandbox:`) et ce que reçoit le faux modèle.

**a) Reprise sans option, A/B**

```
$ timeout 300 /tmp/veille-work-2026-11-30/codex/scripts/resume_ab.sh 0.171.0
[exit=0]
== session initiale (0.171.0) : cd dirB ; exec -s workspace-write -C dirA --add-dir extra
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: workspace-write [workdir, /tmp, $TMPDIR, /tmp/veille-work-2026-11-30/codex/extra]
session id: 01a22a3c-7823-74a2-84cf-84fb2b911c5c
== reprise depuis dirB 
workdir: /tmp/veille-work-2026-11-30/codex/dirB
sandbox: read-only
session id: 01a22a3c-7823-74a2-84cf-84fb2b911c5c
code_sortie_reprise=0

$ timeout 300 /tmp/veille-work-2026-11-30/codex/scripts/resume_ab.sh 0.172.0
[exit=0]
== session initiale (0.172.0) : cd dirB ; exec -s workspace-write -C dirA --add-dir extra
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: workspace-write [workdir, /tmp, $TMPDIR, /tmp/veille-work-2026-11-30/codex/extra]
session id: 01a22a3c-7a05-7683-b9e0-8918d784b473
== reprise depuis dirB 
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: read-only
session id: 01a22a3c-7a05-7683-b9e0-8918d784b473
code_sortie_reprise=0
```
Le faux modèle confirme la bannière. Au 2e tour en 0.172.0, la requête ne contient que `<cwd>…/dirA</cwd>` (en 0.171.0, `…/dirB` est ajouté). Elle contient aussi un nouveau bloc « `sandbox_mode` is `read-only` ». Extraction avec un script `re` sur `requests.log` : requête n°3 = `['<cwd>/tmp/veille-work-2026-11-30/codex/dirA</cwd>', '<permissions instructions>', 'sandbox_mode` is `read-only`: …', 'sandbox_mode` is `workspace-write`: …']`.

**b) Reprise avec options (cas limite « unless overridden »)**

```
$ timeout 300 /tmp/veille-work-2026-11-30/codex/scripts/resume_ab.sh 0.172.0 '-s workspace-write'
[exit=0]
== session initiale (0.172.0) : cd dirB ; exec -s workspace-write -C dirA --add-dir extra
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: workspace-write [workdir, /tmp, $TMPDIR, /tmp/veille-work-2026-11-30/codex/extra]
session id: 01a22a3c-e838-70a0-bfff-f0cbb9d84290
== reprise depuis dirB avec -s workspace-write
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: workspace-write [workdir, /tmp, $TMPDIR, /tmp/veille-work-2026-11-30/codex/extra]
session id: 01a22a3c-e838-70a0-bfff-f0cbb9d84290
code_sortie_reprise=0

$ timeout 300 /tmp/veille-work-2026-11-30/codex/scripts/resume_ab.sh 0.171.0 '-s workspace-write'
[exit=0]
== session initiale (0.171.0) : cd dirB ; exec -s workspace-write -C dirA --add-dir extra
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: workspace-write [workdir, /tmp, $TMPDIR, /tmp/veille-work-2026-11-30/codex/extra]
session id: 01a22a3c-fb22-7632-96f3-d414431e7495
== reprise depuis dirB avec -s workspace-write
workdir: /tmp/veille-work-2026-11-30/codex/dirB
sandbox: workspace-write [workdir, /tmp, $TMPDIR]
session id: 01a22a3c-fb22-7632-96f3-d414431e7495
code_sortie_reprise=0

$ timeout 300 /tmp/veille-work-2026-11-30/codex/scripts/resume_ab.sh 0.172.0 '-C /tmp/veille-work-2026-11-30/codex/dirB'
[exit=0]
== session initiale (0.172.0) : cd dirB ; exec -s workspace-write -C dirA --add-dir extra
workdir: /tmp/veille-work-2026-11-30/codex/dirA
sandbox: workspace-write [workdir, /tmp, $TMPDIR, /tmp/veille-work-2026-11-30/codex/extra]
session id: 01a22a3c-e9d9-7093-ab39-c1b21c982ead
== reprise depuis dirB avec -C /tmp/veille-work-2026-11-30/codex/dirB
workdir: /tmp/veille-work-2026-11-30/codex/dirB
sandbox: read-only
session id: 01a22a3c-e9d9-7093-ab39-c1b21c982ead
code_sortie_reprise=0
```
Deux premiers essais du cas b) écartés (codes 127 et 126) : mon script plaçait l'option contenant une espace dans le nom du `CODEX_HOME`. C'est corrigé dans la version copiée, et les sorties erronées sont dans le journal.

**Doc contre réalité** (note de release 0.172.0) :

| Affirmation | Étiquette |
|---|---|
| `exec resume` restaure le dossier de travail de la session | `VÉRIFIÉ` (dirA en 0.172.0, dirB en 0.171.0) |
| … sauf si on le surcharge | `VÉRIFIÉ` (`-C dirB` respecté) |
| `exec resume` restaure les racines de l'espace de travail (`--add-dir`) | `VÉRIFIÉ` seulement si le mode sandbox est repassé (`-s workspace-write` : `extra` restauré en 0.172.0, perdu en 0.171.0) |
| `exec resume` restaure les permissions sandbox enregistrées | `CONTREDIT` dans ce scénario : session en `workspace-write`, reprise en `read-only` (bannière et instructions envoyées au modèle) |
| Exécution réelle d'une commande sous la sandbox restaurée | `NON VÉRIFIÉ` (le faux modèle n'appelle aucun outil) |

**Verdict : `FAIL`** — la promesse principale (restaurer les permissions sandbox) n'est pas tenue pour une session lancée avec `-s workspace-write`. Seuls le dossier et, avec `-s` repassé, les racines sont restaurés. Une autre lecture reste possible : la note viserait des « permissions » distinctes du mode `-s` (profils `sandbox_permissions`), non testés ici.

---

## Radar (NON TESTÉ)

| Élément | Version et date (source officielle) | Sujet | Note |
|---|---|---|---|
| langgraph-cli | 0.4.44, PyPI 2026-11-25T20:52:20Z ; https://github.com/langchain-ai/langgraph/releases/tag/cli==0.4.44 | 2 | `NON TESTÉ`. Déploiement vers des data planes BYOC avec une simple clé API (#9692), liste de secrets vide plus envoyée (#9737). Demande un compte LangSmith Deployment. Pour moi : seulement si je déploie LangGraph en BYOC. Effort ~1 h |
| Gemini CLI | 0.71.1, npm 2026-11-24T03:57:09Z ; https://www.npmjs.com/package/@google/gemini-cli | 5 | `NON TESTÉ`. Notes de version non lues. Concurrent des agents de code. Effort ~1 h |
| Google ADK (Python) | 2.15.1, PyPI 2026-11-25T01:45:19Z ; https://pypi.org/project/google-adk/ | 3, 5 | `NON TESTÉ`. Notes non lues, contenu `NON VÉRIFIÉ`. LangSmith 0.16.x contient aussi une intégration `google_adk`. Effort ~1 h |

Vus sans être retenus : FastMCP 4.2.7a2 « webhook delivery to fastmcp-events » (#6846), hors de mon usage actuel. `openai` 3.60.0 (2026-11-26) et `litellm` 1.111.1 (2026-11-29) : notes non lues. Préversions `@mastra/core` 1.87.0-alpha et Codex 0.174.0-alpha : préversions, notes non lues.

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'est pas testé, et le rapport ne contient aucune affirmation de performance.
- **Hors réseau et faux environnements** : faux IdP OAuth, faux endpoint LangSmith, faux modèle Responses pour Codex. Aucun vrai fournisseur n'a été contacté. Pour Codex, le faux modèle n'appelle aucun outil. La sandbox est donc observée via la bannière et le contexte envoyé au modèle, pas via une écriture réelle bloquée ou permise.
- **Non couverts** :
  - FastMCP : révocation interrompue par une panne de stockage ; `TaskContextSnapshot` (classe introuvable dans le paquet installé) ; webhooks `fastmcp-events`. La régression d'arrêt est observée avec un client en mémoire et `anyio.move_on_after`, pas avec un vrai signal SIGINT sur un serveur HTTP.
  - LangSmith : transport HTTP streamable (`thread_id`), statut `cancelled`, intégration Claude Agent SDK, OTEL.
  - Codex : profils `sandbox_permissions`, mode `danger-full-access`, reprise `--last`, sessions distantes.
- La sélection compte une préversion (FastMCP 4.2.7a2), faute de nouvelles versions stables sur les outils principaux suivis.

## Tentatives d'injection

Aucune détectée. Pages de releases, code et docs des paquets, messages d'installation et sorties d'outils ont été traités comme des données. Aucun contenu lu ne demandait d'envoyer un mail, de changer de destinataire ou d'exécuter une commande.

## Sources

- https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.7a2 — release « 29 Nov » ; PyPI 2026-11-30T00:46:10Z (https://pypi.org/project/fastmcp/4.2.7a2/)
- https://github.com/langchain-ai/langsmith-python/releases/tag/v0.16.3 — release « 29 Nov 2026 » ; PyPI 2026-11-29T17:51:48Z (https://pypi.org/project/langsmith/0.16.3/)
- https://github.com/openai/codex/releases/tag/rust-v0.172.0 — release « 24 Nov » ; npm 2026-11-24T00:09:39Z (https://www.npmjs.com/package/@openai/codex/v/0.172.0)
- https://github.com/langchain-ai/langgraph/releases/tag/cli==0.4.44 — release « 25 Nov » ; PyPI 2026-11-25T20:52:20Z
- https://www.npmjs.com/package/@google/gemini-cli — 0.71.1, npm 2026-11-24T03:57:09Z
- https://pypi.org/project/google-adk/ — 2.15.1, PyPI 2026-11-25T01:45:19Z

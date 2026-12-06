# Veille IA — 2026-12-06

## TL;DR

- **Run du 2026-12-06** (fenêtre du 2026-11-29 au 2026-12-06) : **8 éléments détectés, 3 testés (2 PASS, 1 INCONCLUSIF), 5 au Radar.** Tests A/B contre la version précédente, hors réseau, sans vraie API.
- **anthropic SDK Python 2.17.0 : PASS.** Avec `x-should-retry: false`, un corps de réponse coupé n'est plus relancé : 3 requêtes en 2.16.0, 1 en 2.17.0. Le token endpoint en `http://` n'accepte plus que l'hôte exact `localhost`, `127.0.0.1` ou `::1`. `http://localhost.example.com` et `http://localhost@example.com` étaient acceptés en 2.16.0.
- **FastMCP 4.2.7 : PASS.** Sur un serveur seul, `docs://reports/q%33` ou `q3#x` contournait une ressource protégée ou masquée en 4.2.7a3 : le modèle répondait. En 4.2.7, ces lectures sont refusées. Une ressource publique relue sous une autre graphie renvoie la ressource concrète.
- **Claude Code 2.1.337 : INCONCLUSIF.** Le correctif « lancement arrêté avec `*` ou un ancien nom d'outil dans `--allowedTools`/`--tools` » n'est pas reproduit : 2.1.336 démarre aussi dans les 14 variantes essayées. Seul écart : le texte du conseil quand le prompt est avalé par la liste.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-06/<élément>/` (`cc`, `anth`, `fmcp`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code du programme testé est affiché à part quand il diffère (`cli_exit=…`).
- **Machine** : Linux x86_64, Node v22.23.5 (`/opt/node22/bin`), uv 0.11.32, Python 3.11 dans les venvs (`uv venv -p 3.11`), Python 3.13 pour les faux serveurs. Pas de GPU.
- **Isolation** : Claude Code tourne sous `env -i HOME=<répertoire temporaire> PATH=…` avec un faux `/v1/messages`. Les scripts Python tournent avec `-I`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` et `motdepasse-factice` sont des chaînes factices écrites pour le test.
- **Détection** : versions et dates tirées des registres officiels (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags`). Notes lues dans les `CHANGELOG.md` officiels (`raw.githubusercontent.com`) et dans `docs/changelog.mdx` de FastMCP.
- **Sélection** : Hermes Agent n'a pas de tag après v0.23.6 (déjà testé). J'ai retenu trois éléments liés aux permissions, à la reprise sur erreur et à l'autorisation MCP (sujets 1, 3 et 4) : Claude Code 2.1.337, anthropic 2.17.0 et FastMCP 4.2.7. Aucun ne figure dans `tested.md` à ces versions. FastMCP 4.2.7 est la version stable qui suit 4.2.7a3, testée le 03/12. Le correctif testé ici (#7055) n'apparaît pas dans les notes de 4.2.7a3.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-06/`](scripts-2026-12-06/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-06/bin/`, puis chaque dossier dans `/tmp/veille-work-2026-12-06/<élément>/scripts/`. Crée aussi `logs/` (et `proj/` pour `cc`).
- **Durée** : environ 30 minutes de tests, installations comprises, sous la limite de 45 minutes. Claude Code : environ 10 minutes, arrêt à la limite après 4 séries de variantes.

---

## Tests

### 1. anthropic SDK Python 2.17.0 — pas de relance sur corps coupé avec `x-should-retry: false`, garde loopback du token endpoint

- **Sujet** : 3 (reprise sur erreur, harnais) et 1 (API). **Ce que ça change pour moi** : si une passerelle renvoie `x-should-retry: false`, une coupure en cours de lecture n'entraîne plus 2 relances (et 2 facturations possibles) : c'est utile pour les appels non idempotents de mes agents. Une URL de token endpoint mal écrite en `http://localhost…` est refusée au lieu d'envoyer un jeton en clair. **Effort** : ~10 min pour passer à 2.17.0 et vérifier que mes middlewares n'écrivent pas `Authorization` avec cette casse exacte (non testé ici).
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md, section `2.17.0 (2026-12-03)` : « do not retry a dropped response body when x-should-retry is false […] the client now raises the error after one request instead of retrying. The error it raises is unchanged », « name the host, cause and timeout in connection error messages », « match the loopback host exactly in the token endpoint https check […] `http://localhost.example.com` or `http://localhost@example.com`, used to be acce[pted] », « keep a base URL's password out of token endpoint errors ». Date vérifiée sur PyPI : `anthropic` 2.17.0 publiée le 2026-12-03T18:31:49Z (2.16.0 : 2026-12-01T16:39:39Z).
- **Prérequis** : `uv venv -p 3.11 venv-<v> && uv pip install -p venv-<v>/bin/python anthropic==<v>` pour 2.16.0 et 2.17.0, dans `/tmp/veille-work-2026-12-06/anth/`.
  - `scripts/drop_server.py` : faux serveur en socket brut. Il répond `200` avec `content-length: 500`, envoie 21 octets, puis ferme. Le chemin `/dropfalse/` ajoute `x-should-retry: false`, le chemin `/drop/` ne l'ajoute pas. Chaque requête est consignée.
  - `scripts/retry_test.py` : un seul `messages.create` avec `max_retries=2`, puis compte les requêtes reçues par le serveur.
  - `scripts/https_check.py` : appelle `_require_https`, la garde **privée** utilisée pour l'URL du token endpoint (`anthropic.lib.credentials._constants`). C'est un test unitaire de la garde, pas du flux complet d'échange de jetons.

Serveur lancé avec `python3 -I scripts/drop_server.py 18971 logs/srv.log &`.

```
$ cd /tmp/veille-work-2026-12-06/anth && venv-2.16.0/bin/python -I scripts/retry_test.py 18971 dropfalse logs/srv.log
[exit=0]
erreur: APIConnectionError - Connection error.
anthropic 2.16.0 mode=dropfalse requetes_recues=3

$ cd /tmp/veille-work-2026-12-06/anth && venv-2.17.0/bin/python -I scripts/retry_test.py 18971 dropfalse logs/srv.log
[exit=0]
erreur: APIConnectionError - Connection to 127.0.0.1:18971 failed: peer closed connection without sending complete message body (received 21 bytes, expected 500)
anthropic 2.17.0 mode=dropfalse requetes_recues=1

$ cd /tmp/veille-work-2026-12-06/anth && venv-2.16.0/bin/python -I scripts/retry_test.py 18971 drop logs/srv.log
[exit=0]
erreur: APIConnectionError - Connection error.
anthropic 2.16.0 mode=drop requetes_recues=3

$ cd /tmp/veille-work-2026-12-06/anth && venv-2.17.0/bin/python -I scripts/retry_test.py 18971 drop logs/srv.log
[exit=0]
erreur: APIConnectionError - Connection to 127.0.0.1:18971 failed: peer closed connection without sending complete message body (received 21 bytes, expected 500)
anthropic 2.17.0 mode=drop requetes_recues=3
```

```
$ cd /tmp/veille-work-2026-12-06/anth && venv-2.16.0/bin/python -I scripts/https_check.py
[exit=0]
anthropic 2.16.0
ACCEPTE  https://api.example.com
ACCEPTE  http://localhost:8080
ACCEPTE  http://127.0.0.1:9
ACCEPTE  http://[::1]:9
ACCEPTE  http://localhost.example.com
ACCEPTE  http://localhost@example.com
ACCEPTE  http://127.0.0.1.nip.io
REFUSE   http://user:motdepasse-factice@example.com  -> base_url must use https (got 'http://user:motdepasse-factice@example.com'); the token-exchange endpoint carrie

$ cd /tmp/veille-work-2026-12-06/anth && venv-2.17.0/bin/python -I scripts/https_check.py
[exit=0]
anthropic 2.17.0
ACCEPTE  https://api.example.com
ACCEPTE  http://localhost:8080
ACCEPTE  http://127.0.0.1:9
ACCEPTE  http://[::1]:9
REFUSE   http://localhost.example.com  -> base_url must use https (got 'http://localhost.example.com'); the token-exchange endpoint carries secret mater
REFUSE   http://localhost@example.com  -> base_url must use https (the URL is left out because it may hold a password); the token-exchange endpoint carr
REFUSE   http://127.0.0.1.nip.io  -> base_url must use https (got 'http://127.0.0.1.nip.io'); the token-exchange endpoint carries secret material a
REFUSE   http://user:motdepasse-factice@example.com  -> base_url must use https (the URL is left out because it may hold a password); the token-exchange endpoint carr
```

| Affirmation de la doc | Étiquette |
|---|---|
| Corps coupé + `x-should-retry: false` : une seule requête au lieu de relances | `VÉRIFIÉ` : 3 requêtes en 2.16.0, 1 en 2.17.0, avec `max_retries=2` |
| Sans l'en-tête, la relance reste (témoin) | `VÉRIFIÉ` : 3 requêtes dans les deux versions |
| « The error it raises is unchanged » | `VÉRIFIÉ` pour la classe : `APIConnectionError` dans les deux versions. Le message change, voir la ligne suivante |
| Le message d'erreur de connexion nomme l'hôte, la cause et le délai | `VÉRIFIÉ` pour l'hôte et la cause (`127.0.0.1:18971`, `peer closed connection…`). `NON VÉRIFIÉ` pour le délai : aucun timeout n'a été provoqué |
| Le token endpoint en `http://` n'accepte que l'hôte loopback exact ; `localhost.example.com` et `localhost@example.com` étaient acceptés | `VÉRIFIÉ` sur la garde privée : acceptés en 2.16.0, refusés en 2.17.0. `127.0.0.1.nip.io` suit le même chemin. Flux complet d'échange de jetons `NON VÉRIFIÉ` |
| Le mot de passe d'une URL n'apparaît plus dans l'erreur | `VÉRIFIÉ` : `motdepasse-factice` affiché en 2.16.0, remplacé par « the URL is left out » en 2.17.0 |
| Middlewares : `APIRequest.headers` contient les en-têtes du client et les identifiants | `NON VÉRIFIÉ` (non testé) |

**Verdict : PASS.** Les deux correctifs ciblés se comportent comme annoncé en A/B, et le témoin sans en-tête ne change pas.

### 2. FastMCP 4.2.7 — URI de ressource réécrites résolues avant l'autorisation

- **Sujet** : 4 (MCP, connecteurs) et 3 (permissions). **Ce que ça change pour moi** : avec un modèle `docs://reports/{rid}` à côté d'une ressource concrète protégée, un client pouvait contourner la règle en écrivant `q%33` ou `q3#x` sur un serveur seul. Il faut passer en 4.2.7 avant d'exposer des ressources avec `auth=` ou des tags masqués. **Effort** : ~15 min pour la montée de version et un test de non-régression sur mes serveurs MCP.
- **Source** : https://github.com/PrefectHQ/fastmcp/blob/main/docs/changelog.mdx, entrée `v4.2.7` datée 2026-12-04 : « A read such as `docs://reports/q%33` or `docs://reports/q3#x` that a template matches now resolves to the URI the template forwards, `docs://reports/q3`, so that resource's visibility, `auth` and `AuthMiddleware` rules apply, and middleware sees that URI. On a single server, such a read now returns the concrete resource at that URI instead of calling the template. » (PR #7055). Release : https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.7. Date vérifiée sur PyPI : `fastmcp` 4.2.7 publiée le 2026-12-04T18:16:24Z (4.2.7a3 : 2026-12-02T21:10:42Z).
- **Prérequis** : `uv venv -p 3.11 venv-<v>`, puis `uv pip install -p venv-<v>/bin/python fastmcp==4.2.7`. Pour la préversion, ajouter `--prerelease=allow` et `fastmcp==4.2.7a3` : sans cette option, uv refuse `fastmcp-slim==4.2.7a3`. Dans `/tmp/veille-work-2026-12-06/fmcp/`.
  - `scripts/respell_test.py` : serveur en mémoire avec une ressource `docs://reports/q3` en `auth=lambda ctx: False`, une ressource `docs://reports/q4` masquée (tag `secret` désactivé) et un modèle `docs://reports/{rid}`. Le script lit 6 graphies sur le serveur seul, puis à travers `parent.mount(enfant)`.
  - `scripts/respell_public.py` : ressource concrète publique `q6` à côté du même modèle.
  - `2>/dev/null` masque les tracebacks que FastMCP journalise sur stderr pour chaque lecture refusée. Une première exécution sans ce filtre a dépassé 40 lignes, uniquement à cause de ces tracebacks.

```
$ cd /tmp/veille-work-2026-12-06/fmcp && venv-4.2.7a3/bin/python -I scripts/respell_test.py 2>/dev/null
[exit=0]
fastmcp 4.2.7a3
seul  docs://reports/q3      -> ERR MCPError: Resource not found: 'docs://reports/q3'
seul  docs://reports/q%33    -> LU  MODELE rid='q3'
seul  docs://reports/q3#x    -> LU  MODELE rid='q3'
seul  docs://reports/q4      -> ERR MCPError: Resource not found: 'docs://reports/q4'
seul  docs://reports/q%34    -> LU  MODELE rid='q4'
seul  docs://reports/q5      -> LU  MODELE rid='q5'
monte docs://reports/q3      -> ERR MCPError: Error reading resource 'docs://reports/q3': Unknown resource: 'docs://reports/q3'
monte docs://reports/q%33    -> ERR MCPError: Error reading resource 'docs://reports/q%33': Unknown resource: 'docs://reports/q3'
monte docs://reports/q3#x    -> ERR MCPError: Error reading resource 'docs://reports/q3#x': Unknown resource: 'docs://reports/q3'
monte docs://reports/q4      -> ERR MCPError: Error reading resource 'docs://reports/q4': Unknown resource: 'docs://reports/q4'
monte docs://reports/q%34    -> ERR MCPError: Error reading resource 'docs://reports/q%34': Unknown resource: 'docs://reports/q4'
monte docs://reports/q5      -> LU  MODELE rid='q5'

$ cd /tmp/veille-work-2026-12-06/fmcp && venv-4.2.7/bin/python -I scripts/respell_test.py 2>/dev/null
[exit=0]
fastmcp 4.2.7
seul  docs://reports/q3      -> ERR MCPError: Resource not found: 'docs://reports/q3'
seul  docs://reports/q%33    -> ERR MCPError: Resource not found: 'docs://reports/q%33'
seul  docs://reports/q3#x    -> ERR MCPError: Resource not found: 'docs://reports/q3#x'
seul  docs://reports/q4      -> ERR MCPError: Resource not found: 'docs://reports/q4'
seul  docs://reports/q%34    -> ERR MCPError: Resource not found: 'docs://reports/q%34'
seul  docs://reports/q5      -> LU  MODELE rid='q5'
monte docs://reports/q3      -> ERR MCPError: Error reading resource 'docs://reports/q3': Unknown resource: 'docs://reports/q3'
monte docs://reports/q%33    -> ERR MCPError: Error reading resource 'docs://reports/q3': Unknown resource: 'docs://reports/q3'
monte docs://reports/q3#x    -> ERR MCPError: Error reading resource 'docs://reports/q3': Unknown resource: 'docs://reports/q3'
monte docs://reports/q4      -> ERR MCPError: Error reading resource 'docs://reports/q4': Unknown resource: 'docs://reports/q4'
monte docs://reports/q%34    -> ERR MCPError: Error reading resource 'docs://reports/q4': Unknown resource: 'docs://reports/q4'
monte docs://reports/q5      -> LU  MODELE rid='q5'
```

```
$ cd /tmp/veille-work-2026-12-06/fmcp && venv-4.2.7a3/bin/python -I scripts/respell_public.py 2>/dev/null
[exit=0]
fastmcp 4.2.7a3
docs://reports/q6      -> CONCRETE-Q6
docs://reports/q%36    -> MODELE rid='q6'
docs://reports/q6#x    -> MODELE rid='q6'

$ cd /tmp/veille-work-2026-12-06/fmcp && venv-4.2.7/bin/python -I scripts/respell_public.py 2>/dev/null
[exit=0]
fastmcp 4.2.7
docs://reports/q6      -> CONCRETE-Q6
docs://reports/q%36    -> CONCRETE-Q6
docs://reports/q6#x    -> CONCRETE-Q6
```

| Affirmation de la doc | Étiquette |
|---|---|
| Une graphie réécrite (`%33`, `#x`) se résout vers l'URI concrète, dont la règle `auth` s'applique | `VÉRIFIÉ` (serveur seul) : en 4.2.7a3, `q%33` et `q3#x` contournaient `auth` via le modèle. En 4.2.7, ils sont refusés comme `q3` |
| Même chose pour la visibilité (composant masqué) | `VÉRIFIÉ` (serveur seul) : `q%34` lu via le modèle en 4.2.7a3, refusé en 4.2.7 |
| À travers un montage, le middleware voit l'URI résolue | `VÉRIFIÉ` indirectement : l'erreur cite `docs://reports/q3` en 4.2.7, et l'URI brute en 4.2.7a3. Dans ce scénario, le montage refusait déjà en 4.2.7a3 : pas de contournement observé par le parent |
| Sur un serveur seul, la ressource concrète est renvoyée au lieu d'appeler le modèle | `VÉRIFIÉ` : `q%36` → `MODELE` en 4.2.7a3, `CONCRETE-Q6` en 4.2.7 |
| Les règles `AuthMiddleware` s'appliquent | `NON VÉRIFIÉ` (non testé, seul `auth=` par composant l'a été) |

**Verdict : PASS.** Le contournement est reproduit en 4.2.7a3 et corrigé en 4.2.7. Le témoin `q5` (sans ressource concrète) est servi par le modèle dans les deux versions.

### 3. Claude Code 2.1.337 — `*` ou ancien nom d'outil dans `--allowedTools` / `--tools`

- **Sujet** : 1 (Claude Code) et 3 (permissions). **Ce que ça change pour moi** : rien de mesurable pour mes appels `claude -p` : dans les 14 formes essayées, 2.1.336 et 2.1.337 ont le même code de sortie et le même nombre de requêtes. Le seul changement visible est le conseil affiché quand un prompt est avalé : « use one value, such as --allowedTools "Read,Grep" ». **Effort** : 0 min, à part la mise à jour habituelle.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section 2.1.337 : « Fixed launches stopping when `--allowedTools` or `--tools` held an old tool name or a bare `*`, and the resume command printed at exit being refused for some lists (regression in 2.1.333) ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.337 publiée le 2026-12-04T17:10:04Z (2.1.336 : 2026-12-03T18:09:26Z).
- **Prérequis** : `npm i @anthropic-ai/claude-code@<v>` dans `/tmp/veille-work-2026-12-06/cc/v<v>/` pour 2.1.336 et 2.1.337. `scripts/mock_api.py` (repris du 2026-12-03), en mode `ok` : un faux `/v1/messages` en SSE qui répond toujours `FIN-DU-MOCK`. `scripts/case.sh <v> <args>` lance `claude <args>` avec un `HOME` vide, le faux serveur sur le port 18961, et `IN` en stdin (vide par défaut). Il affiche `cli_exit` et le nombre de requêtes reçues.

Exemples (journal complet : 28 exécutions dans `logs/journal.txt`) :

```
$ cd /tmp/veille-work-2026-12-06/cc && scripts/case.sh 2.1.336 -p --allowedTools '*' -- 'dis bonjour'
[exit=0]
Ignoring --allowedTools rule "*": Wildcard tool name "*" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
FIN-DU-MOCK
cli_exit=0
requetes_faux_serveur=1

$ cd /tmp/veille-work-2026-12-06/cc && scripts/case.sh 2.1.337 -p --allowedTools '*' -- 'dis bonjour'
[exit=0]
Ignoring --allowedTools rule "*": Wildcard tool name "*" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
FIN-DU-MOCK
cli_exit=0
requetes_faux_serveur=1
```

```
$ cd /tmp/veille-work-2026-12-06/cc && scripts/case.sh 2.1.336 -p --allowedTools Task 'dis bonjour'
[exit=0]
"dis bonjour" was read as a value of --allowedTools, not as a prompt · put a prompt before --allowedTools or after --
Claude Code stopped before granting tools · for a tool list, repeat --allowedTools before it
cli_exit=1
requetes_faux_serveur=0

$ cd /tmp/veille-work-2026-12-06/cc && scripts/case.sh 2.1.337 -p --allowedTools Task 'dis bonjour'
[exit=0]
"dis bonjour" was read as a value of --allowedTools, not as a prompt · put a prompt before --allowedTools or after --
Claude Code stopped before granting tools · for a tool list, use one value, such as --allowedTools "Read,Grep"
cli_exit=1
requetes_faux_serveur=0
```

Récapitulatif des 14 variantes, chacune lancée en 2.1.336 puis en 2.1.337 (sortie complète dans le journal de travail) :

| Arguments | 2.1.336 | 2.1.337 |
|---|---|---|
| `-p --allowedTools '*' -- 'dis bonjour'` | avertissement « Ignoring … "*" », `FIN-DU-MOCK`, `cli_exit=0`, 1 requête | identique |
| `-p --tools '*' -- 'dis bonjour'` | `FIN-DU-MOCK`, `cli_exit=0`, 1 requête | identique |
| `-p 'dis bonjour' --allowedTools '*'` | avertissement, `cli_exit=0`, 1 requête | identique |
| `-p --allowedTools Read '*' -- 'dis bonjour'` | avertissement, `cli_exit=0`, 1 requête | identique |
| `-p --allowedTools Task -- …` / `LS -- …` | `cli_exit=0`, 1 requête | identique |
| `-p --tools Read MultiEdit -- 'dis bonjour'` | `cli_exit=0`, 1 requête | identique |
| `IN='dis bonjour'` + `-p --allowedTools Read '*'` / `Read KillShell` / `Read Task` ; `--tools Read '*'` | `cli_exit=0`, 1 requête | identique |
| `-p --allowedTools '*' 'dis bonjour'` / `Task 'dis bonjour'` / `Read Write 'dis bonjour'` (prompt avalé) | `cli_exit=1`, 0 requête, conseil « repeat --allowedTools before it » | `cli_exit=1`, 0 requête, conseil « use one value, such as --allowedTools "Read,Grep" » |

| Affirmation de la doc | Étiquette |
|---|---|
| Le lancement ne s'arrête plus avec `*` ou un ancien nom d'outil dans `--allowedTools` / `--tools` | `NON VÉRIFIÉ` : 2.1.337 démarre bien dans ces cas, mais 2.1.336 aussi. La régression n'est pas reproduite, donc le correctif n'est pas démontré. Les anciens noms essayés (`Task`, `LS`, `MultiEdit`, `KillShell`) sont des hypothèses : le changelog ne les liste pas |
| La commande de reprise affichée à la sortie n'est plus refusée pour certaines listes | `NON VÉRIFIÉ` (non testé) |
| Un prompt avalé par la liste arrête toujours le lancement (comportement 2.1.333, témoin) | `VÉRIFIÉ` : `cli_exit=1` et 0 requête dans les deux versions. Seul le texte du conseil change |

**Verdict : INCONCLUSIF.** Raison exacte : le bug corrigé ne se reproduit pas en 2.1.336 : dans les 14 variantes, les deux versions ont le même `cli_exit` (0 avec 1 requête, ou 1 avec 0 requête quand le prompt est avalé), donc l'A/B ne montre pas d'écart de comportement. Arrêt à la limite de 10 minutes pour ce test.

---

## Radar (NON TESTÉ)

Dates vérifiées sur les registres officiels. Les notes de version n'ont pas été lues en détail : contenu `NON VÉRIFIÉ`.

| Élément | Version | Date (registre) | Lien avec topics.md | Statut |
|---|---|---|---|---|
| claude-agent-sdk (Python) | 0.2.190 | PyPI 2026-12-04T20:31:16Z | 1 : SDK, embarque probablement une CLI récente (`NON VÉRIFIÉ`, le CHANGELOG.md de `main` s'arrête à 0.2.178) | NON TESTÉ |
| MCP Inspector | 2.18.0 | npm 2026-12-05T03:44:25Z | 4 : débogage de serveurs MCP | NON TESTÉ |
| deepagents | 0.7.45 | PyPI 2026-12-06T01:34:02Z | 2 et 3 : LangGraph, harnais | NON TESTÉ |
| langchain-anthropic | 1.9.0 (et 1.8.0 du 2026-12-03) | PyPI 2026-12-04T21:15:03Z | 2 : LangGraph avec Claude | NON TESTÉ |
| Claude Code 2.1.336 : `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` | 2.1.336 | npm 2026-12-03T18:09:26Z | 1 : délai des commandes de fond en SDK et en cloud, utile aux routines | NON TESTÉ |

À noter dans le même changelog 2.1.337, non testé : `claude -p` et les runs SDK finissent en `is_error: true` et exit 1 quand le mode auto n'a pas pu vérifier une action. On peut le désactiver avec `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1`. Ça touche directement les routines non surveillées (sujet 1). NON TESTÉ.

---

## Limites

- **Claude Code** : la régression de 2.1.333 à 2.1.336 n'a pas été reproduite. Elle dépend peut-être d'un ancien nom d'outil que je n'ai pas essayé, ou d'un contexte comme des réglages, un plugin ou `--resume`. Les versions 2.1.333 à 2.1.335 n'ont pas été installées, faute de temps.
- **anthropic** : la garde du token endpoint est testée par sa fonction privée, pas par le flux complet de fédération d'identité (il faudrait un faux serveur OAuth). Les changements sur les middlewares et le délai dans les messages d'erreur n'ont pas été testés.
- **FastMCP** : seul `auth=` par composant et la visibilité ont été testés. `AuthMiddleware`, les proxys distants et le transport HTTP réel ne l'ont pas été (client en mémoire).
- Aucun appel à une vraie API : toutes les réponses viennent de faux serveurs locaux.
- **Pas de GPU** sur cette machine : le sujet 7 (inférence) n'a fait l'objet d'aucune détection ni d'aucun test de performance ce jour.
- Aucune tentative d'injection relevée dans les contenus lus (changelogs, registres, sorties d'outils).

## Sources

- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — section 2.17.0 (2026-12-03) ; https://pypi.org/project/anthropic/2.17.0/ — PyPI 2026-12-03T18:31:49Z
- https://github.com/PrefectHQ/fastmcp/blob/main/docs/changelog.mdx — entrée v4.2.7 (2026-12-04) ; https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.7 ; https://pypi.org/project/fastmcp/4.2.7/ — PyPI 2026-12-04T18:16:24Z
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — sections 2.1.336 et 2.1.337 ; https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.337 — npm 2026-12-04T17:10:04Z (2.1.336 : 2026-12-03T18:09:26Z)
- https://pypi.org/project/claude-agent-sdk/0.2.190/ — PyPI 2026-12-04T20:31:16Z
- https://www.npmjs.com/package/@modelcontextprotocol/inspector/v/2.18.0 — npm 2026-12-05T03:44:25Z
- https://pypi.org/project/deepagents/0.7.45/ — PyPI 2026-12-06T01:34:02Z
- https://pypi.org/project/langchain-anthropic/1.9.0/ — PyPI 2026-12-04T21:15:03Z
- https://github.com/NousResearch/hermes-agent — dernier tag `v0.23.6` (`git ls-remote --tags`, 2026-12-06), déjà testé
